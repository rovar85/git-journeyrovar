---
track: monitoring
title: "Alertmanager: routing, grouping, inhibition and silences"
short: Alertmanager
sub: Prometheus decides that something is wrong; Alertmanager decides who hears about it, how often, and in how many messages. Build a routing tree, test it before deploying, watch twenty alerts arrive as one notification, mute a known problem with a silence, and stop symptom alerts while the root cause is firing.
---

:::goals
- explain the split between Prometheus (evaluates rules) and Alertmanager (notifies people)
- write a routing tree with `matchers`, `group_by`, `group_wait`, `group_interval` and `repeat_interval`
- test routing offline with `amtool config routes test`
- see grouping, silences and inhibition happen with a real Alertmanager and webhook receiver
- design alerts that page only for what needs a human now
:::

## Two jobs, two programs

Prometheus evaluates alert rules and sends every firing alert, every few seconds, to Alertmanager. Alertmanager then:

1. **routes** each alert to a receiver (the database team's channel, the on-call pager, a ticket queue) based on its labels;
2. **groups** related alerts into one notification, so a failing rack produces one message instead of forty;
3. **deduplicates and repeats**: it does not resend the same group until something changes or `repeat_interval` passes;
4. **inhibits** alerts that are symptoms of another firing alert, and honours **silences** that people create during maintenance.

Keeping this out of Prometheus means you can run several Prometheus servers for redundancy and still get one notification, and change who gets paged without touching any rule.

@setup promlab

## The lab: Alertmanager and a webhook receiver

Real receivers are Slack, email, PagerDuty, Opsgenie or Microsoft Teams. All of them follow the same idea as the generic **webhook** receiver: Alertmanager POSTs a JSON message to a URL. Our receiver is a 15-line program that writes one line per notification, so we can see exactly what would have reached a person.

```run
mkdir -p ~/lab/mon6 && cd ~/lab/mon6
cat > receiver.py <<'EOF'
import http.server, json
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        names = sorted({a["labels"].get("instance", a["labels"]["alertname"]) for a in msg["alerts"]})
        line = f'to={self.path[1:]:<9} status={msg["status"]:<8} group={dict(msg["groupLabels"])} alerts={len(msg["alerts"])} {",".join(names)}'
        open("notifications.log", "a").write(line + "\n")
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 9210), H).serve_forever()
EOF
cat > alertmanager.yml <<'EOF'
route:
  receiver: ops-tickets            # default: anything not matched below
  group_by: [alertname, cluster]
  group_wait: 2s                   # production: 30s
  group_interval: 5s               # production: 5m
  repeat_interval: 1h              # production: 4h or more
  routes:
    - matchers: [severity="page"]
      receiver: oncall-pager
      routes:
        - matchers: [team="database"]
          receiver: db-pager
    - matchers: [team="database"]
      receiver: db-tickets

inhibit_rules:
  - source_matchers: [alertname="ClusterDown"]
    target_matchers: [severity=~"warning|page"]
    equal: [cluster]

receivers:
  - name: ops-tickets
    webhook_configs: [{url: "http://127.0.0.1:9210/ops-tix"}]
  - name: oncall-pager
    webhook_configs: [{url: "http://127.0.0.1:9210/pager"}]
  - name: db-pager
    webhook_configs: [{url: "http://127.0.0.1:9210/db-pager"}]
  - name: db-tickets
    webhook_configs: [{url: "http://127.0.0.1:9210/db-tix"}]
EOF
amtool check-config alertmanager.yml
```

`amtool check-config` validates the file and lists what it found. Run it in CI on every change, just like `promtool check rules`.

## Read the routing tree, then test it offline

Routing starts at the top-level `route` and walks down: an alert goes to the **first** child route whose matchers all match, then keeps descending into that route's children. If no child matches, the alert stays with the parent's receiver. (Add `continue: true` to a route to keep looking at the next siblings too, for example to send a copy to an audit channel.)

`amtool config routes test` answers "who receives an alert with these labels?" without sending anything:

```run
cd ~/lab/mon6
amtool config routes show --config.file=alertmanager.yml
for labels in "alertname=DiskFull severity=warning" "alertname=ApiDown severity=page" "alertname=ReplicaLag severity=page team=database" "alertname=SlowQuery severity=warning team=database"; do
  printf '%-52s -> ' "$labels"; amtool config routes test --config.file=alertmanager.yml $labels
done
```

The database page went to `db-pager` because it matched `severity="page"` first and then the nested `team="database"` route. A database warning skipped the page branch and landed in `db-tickets`. Test cases like these belong in CI too: a misplaced route silently sends pages to a ticket queue.

## Grouping: twenty alerts, one message

Start Alertmanager and the receiver, then fire alerts directly with `amtool alert add` (in production Prometheus sends them; the effect is identical). Five hosts in the same cluster lose their disk at once:

```run
cd ~/lab/mon6
rm -f notifications.log
python3 receiver.py > /dev/null 2>&1 &
alertmanager --config.file=alertmanager.yml --storage.path=$HOME/lab/mon6/am-data --web.listen-address=127.0.0.1:9193 --cluster.listen-address= > am.log 2>&1 &
for i in $(seq 1 30); do curl -s $AM/-/ready | grep -qi ok && break; sleep 0.5; done
for h in ma01 ma02 ma03 ma04 ma05; do
  amtool --alertmanager.url=$AM alert add alertname=DiskFull severity=warning cluster=pune instance=$h
done
sleep 4
cat notifications.log
amtool --alertmanager.url=$AM alert query | sed 's/  \+/  /g'
```

Five alerts, **one** notification: they share `alertname` and `cluster`, the `group_by` labels. `group_wait` (2 seconds here, 30 seconds in production) is how long Alertmanager waits after the first alert of a new group so that the others can join it.

When a sixth host joins the same group, Alertmanager does not send immediately; it waits until `group_interval` has passed since the last notification for that group, then sends the updated group:

```run
cd ~/lab/mon6
amtool --alertmanager.url=$AM alert add alertname=DiskFull severity=warning cluster=pune instance=ma06
sleep 7
tail -1 notifications.log
```

The second message carries all six alerts. Grouping is the single biggest weapon against alert fatigue: the on-call engineer reads one message about a cluster, not six about servers.

## Silences: mute what you already know

During planned maintenance, or while you are already working on a known problem, a **silence** mutes matching alerts for a fixed time. It lives in Alertmanager, not in the rules, and it expires by itself, so nobody forgets to turn alerting back on.

```run
cd ~/lab/mon6
id=$(amtool --alertmanager.url=$AM silence add cluster=mumbai --duration=2h --author=asha --comment="Mumbai storage maintenance, change CHG-1042")
amtool --alertmanager.url=$AM silence query | awk 'NR==1 || /mumbai/ {print $2, $3, $4, $5, $6}' | sed 's/  */ /g'
before=$(wc -l < notifications.log)
amtool --alertmanager.url=$AM alert add alertname=DiskFull severity=warning cluster=mumbai instance=mu01
sleep 4
echo "new notifications for the silenced cluster: $(( $(wc -l < notifications.log) - before ))"
amtool --alertmanager.url=$AM alert query --silenced -o extended | grep -c 'instance="mu01"' | awk '{print "alerts present but silenced:", $1}'
amtool --alertmanager.url=$AM silence expire "$id" && echo "silence expired early: maintenance finished"
sleep 4
tail -1 notifications.log
```

The alert reached Alertmanager and is visible as silenced, but no notification was sent. When the silence was expired, the alert was **still firing**, so it was delivered within seconds: a silence hides notifications, it does not resolve anything. Always write who and why in the comment: a silence with no explanation is the first thing someone deletes at 3 a.m.

## Inhibition: hide the symptoms while the cause is firing

When a whole cluster is down, every service in it alerts too. Those alerts are true but useless: they all have one cause. An **inhibit rule** says "while an alert matching the source is firing, suppress alerts matching the target that have the same values for the `equal` labels". Ours: while `ClusterDown` fires for a cluster, suppress warnings and pages from that **same** cluster.

```run
cd ~/lab/mon6
before=$(wc -l < notifications.log)
amtool --alertmanager.url=$AM alert add alertname=ClusterDown severity=critical cluster=delhi
sleep 3
amtool --alertmanager.url=$AM alert add alertname=ApiDown severity=page cluster=delhi instance=api1
amtool --alertmanager.url=$AM alert add alertname=ApiDown severity=page cluster=chennai instance=api9
sleep 4
tail -n +$((before + 1)) notifications.log
amtool --alertmanager.url=$AM alert query --inhibited -o extended | grep ApiDown | grep -o 'cluster="[a-z]*"' | sed 's/^/inhibited ApiDown, /'
```

Two notifications: the root cause in Delhi went to the ticket queue (its severity is `critical`, which our routes do not treat as a page; in a real setup you would route it to the pager), and the API outage in **Chennai** paged on-call, because that one is real. The Delhi API alert was inhibited: it exists, it would have paged, but it is a symptom. `equal: [cluster]` is essential; without it, one cluster going down would silence pages from every cluster.

## Connecting Prometheus

Prometheus is told where Alertmanager is in its own configuration. List every Alertmanager instance; Alertmanagers in a cluster share silences and deduplicate, so each alert is sent once.

Example (not run here: this lab sends alerts with amtool instead):

```
# prometheus.yml
alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager-1:9093", "alertmanager-2:9093"]
rule_files:
  - "rules/*.yml"
```

## What deserves a page

Routing and grouping only help if the alerts themselves are good. A practical standard most teams converge on:

| Goes to the pager | Goes to a ticket or chat |
|---|---|
| users are affected **now**, or will be within the hour | something will need attention this week |
| a human must act; automation cannot fix it | informational, or self-healing |
| based on symptoms users feel (error rate, latency, availability) | based on causes (CPU high, one pod restarted) |

Every page should carry a `summary`, a link to a dashboard and a link to a **runbook** (`annotations.runbook_url`) that says what to check first. If an alert fires and the right response is "ignore it", delete or demote the alert.

<!-- deeper -->
## A worked solution and common mistakes

Task: route anything from the `payments` team with severity `page` to a `payments-pager` receiver, everything else from payments to `payments-tix`, and prove it with tests before deploying.

```run
cd ~/lab/mon6
cat > worked.yml <<'EOF'
route:
  receiver: ops-tickets
  group_by: [alertname, cluster]
  routes:
    - matchers: [team="payments"]
      receiver: payments-tix
      routes:
        - matchers: [severity="page"]
          receiver: payments-pager
receivers:
  - name: ops-tickets
  - name: payments-tix
  - name: payments-pager
EOF
amtool check-config worked.yml | grep -E 'SUCCESS|Found'
for labels in "team=payments severity=page" "team=payments severity=warning" "team=search severity=page"; do
  printf '%-32s -> ' "$labels"; amtool config routes test --config.file=worked.yml $labels
done
```

The last case shows a gap you might not have intended: a page from the search team goes to `ops-tickets`, not to any pager. Tests make such gaps visible before an incident does.

:::warn Common mistakes
- **No `group_by`, or grouping by `instance`.** Every host sends its own message and on-call drowns. Group by what a human handles as one problem: alert name, cluster, service.
- **`repeat_interval` of a few minutes.** The same page every 5 minutes trains people to ignore it.
- **Inhibit rules without `equal`.** One failing cluster suppresses alerts from every cluster.
- **Silences without an end or a comment.** Use a duration and say who and why.
- **Changing routing without tests.** `amtool config routes test` in CI catches pages sent to the wrong place.
- **Paging on causes** (CPU 90%) instead of symptoms users feel. Page on error rate, latency and availability; send causes to tickets.
:::
<!-- /deeper -->

:::recap
- Prometheus fires alerts; Alertmanager routes, groups, deduplicates, inhibits and silences them.
- Routes match top-down, first match wins, then descend; `continue: true` keeps matching siblings.
- `group_by` plus `group_wait` turns many alerts into one message; `group_interval` and `repeat_interval` control follow-ups.
- Silences mute known problems for a set time; inhibit rules hide symptoms while the cause fires, scoped with `equal`.
- `amtool check-config` and `amtool config routes test` make the configuration testable.
:::

:::try Your turn
Add a route so that alerts with `env="staging"` never page anyone, whatever their severity, and go to a `staging-chat` receiver. Prove it with `amtool config routes test`, then fire three staging alerts with `amtool alert add` and confirm they arrive as one notification at the right receiver.
:::

:::quiz
? Who decides which team receives a firing alert?
- Prometheus, in the alert rule
+ Alertmanager, through its routing tree
- Grafana
- The exporter
! Rules only decide that something is wrong; routing decides who hears about it.
? Five servers in the same cluster fire `DiskFull` at once, with `group_by: [alertname, cluster]`. How many notifications are sent first?
+ One, containing five alerts
- Five
- None until repeat_interval
- Two
! They share the group labels, so they form one group.
? What does an inhibit rule with `equal: [cluster]` do while `ClusterDown{cluster="delhi"}` fires?
- Suppresses alerts from every cluster
+ Suppresses matching target alerts only from the delhi cluster
- Deletes the ClusterDown alert
- Pages everyone twice
! Without `equal`, one cluster's outage would hide all other clusters' alerts.
? Which command shows which receiver an alert with given labels would reach, without sending anything?
- `amtool alert add`
- `amtool silence add`
+ `amtool config routes test`
- `promtool test rules`
! It walks the routing tree offline.
:::
