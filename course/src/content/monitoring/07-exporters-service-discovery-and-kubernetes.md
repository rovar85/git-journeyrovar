---
track: monitoring
title: "Exporters, service discovery and relabeling: monitoring machines, endpoints, batch jobs and Kubernetes"
short: Exporters and discovery
sub: Measure a Linux machine with node_exporter and the USE method, probe a website and its TLS certificate from outside with blackbox_exporter, watch a nightly backup with the textfile collector, add targets without restarting Prometheus, clean up labels with relabeling, and see how the same pieces work on Kubernetes.
---

:::goals
- read machine health from `node_exporter` with the USE method (utilisation, saturation, errors)
- probe HTTP endpoints and certificate expiry with `blackbox_exporter`
- monitor batch jobs with the textfile collector and a "last success" timestamp
- discover targets from a file and change them without a restart
- use `relabel_configs` and `metric_relabel_configs`
- name the Kubernetes equivalents: kube-state-metrics, cAdvisor, ServiceMonitor
:::

## Exporters: metrics for things you cannot change

Your own services expose metrics because you added a client library (lessons 3 and 5). For everything else, such as the Linux kernel, a database, a load balancer or a website you do not own, you run an **exporter**: a small program that collects numbers from the thing and serves them in Prometheus format. There are hundreds; the ones every team runs are `node_exporter` (the machine), `blackbox_exporter` (probes from outside), and one per database or broker (`postgres_exporter`, `mysqld_exporter`, `redis_exporter`, `kafka_exporter`).

In this lab every component runs as a normal program on its own port: Prometheus on 9190, node_exporter on 9195, blackbox_exporter on 9196.

@setup promlab

```run
mkdir -p ~/lab/mon7/textfile && cd ~/lab/mon7
node_exporter --web.listen-address=127.0.0.1:9195 --collector.textfile.directory=$HOME/lab/mon7/textfile > node.log 2>&1 &
sleep 1
curl -s 127.0.0.1:9195/metrics | grep -c '^node_' | awk '{print "node_ metric lines:", $1}'
curl -s 127.0.0.1:9195/metrics | grep -E '^node_(cpu_seconds_total\{cpu="0"|memory_MemAvailable_bytes|load1 )' | head -5
```

## The USE method for machines

For every resource (CPU, memory, disk, network) ask three questions: how busy is it (**U**tilisation), how much work is waiting (**S**aturation), and is anything failing (**E**rrors). It turns "the server is slow" into a checklist.

| Resource | Utilisation | Saturation | Errors |
|---|---|---|---|
| CPU | `1 - avg(rate(node_cpu_seconds_total{mode="idle"}[1m]))` | `node_load1` compared with the CPU count | (rare) |
| Memory | `1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes` | `rate(node_vmstat_pswpin[1m])` (swapping) | OOM kills in logs |
| Disk space | `1 - node_filesystem_avail_bytes / node_filesystem_size_bytes` | time until full (`predict_linear`) | `node_filesystem_device_error` |
| Network | `rate(node_network_receive_bytes_total[1m])` | `node_network_receive_drop_total` | `node_network_receive_errs_total` |

```run
cd ~/lab/mon7
cat > prometheus.yml <<'EOF'
global: {scrape_interval: 1s, evaluation_interval: 1s}
scrape_configs:
  - job_name: node
    static_configs: [{targets: ["127.0.0.1:9195"]}]
EOF
prom_start prometheus.yml
sleep 8
echo "--- CPU busy (fraction):";  promq 'round(1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5s])), 0.01)'
echo "--- CPUs and load:";        promq 'count(count by (cpu) (node_cpu_seconds_total))'; promq 'node_load1'
echo "--- memory used (fraction):"; promq 'round(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes, 0.01)'
echo "--- root filesystem (fraction used):"
promq 'round(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}, 0.01)' | sed 's/device=[^,]*,//'
```

Disk space deserves a prediction, not a threshold: 85% full and growing 1% a week is fine; 60% full and growing 10% an hour is an emergency. `predict_linear(node_filesystem_avail_bytes[6h], 4 * 3600) < 0` alerts when the disk will be full **within 4 hours** at the current rate.

## Batch jobs: the textfile collector

A nightly backup is not a server Prometheus can scrape; it runs for five minutes and exits. The robust pattern is to have the job write its result to a `.prom` file in node_exporter's textfile directory, and alert on the **age of the last success**, not on failures (a job that never starts produces no failures at all).

```run
cd ~/lab/mon7
cat > backup.sh <<'EOF'
#!/bin/bash
# pretend backup: on success, record when it finished and how big it was
size=$((RANDOM * 1000))
tmp=$(mktemp ~/lab/mon7/textfile/.backup.XXXX)
cat > "$tmp" <<PROM
# HELP ma_backup_last_success_timestamp_seconds When the MailArchive backup last succeeded.
# TYPE ma_backup_last_success_timestamp_seconds gauge
ma_backup_last_success_timestamp_seconds $(date +%s)
# TYPE ma_backup_size_bytes gauge
ma_backup_size_bytes $size
PROM
mv "$tmp" ~/lab/mon7/textfile/backup.prom   # rename is atomic: the exporter never reads half a file
EOF
chmod +x backup.sh && ./backup.sh
sleep 3
echo "--- seconds since the last successful backup:"
promq 'round(time() - ma_backup_last_success_timestamp_seconds)'
echo "--- the alert expression (26 hours, so one late run is not a page):"
promq '(time() - ma_backup_last_success_timestamp_seconds) > 26 * 3600'
```

`(no data)` for the alert expression means the condition is false: the backup is fresh. Write to a temporary file and rename it, as the script does; otherwise node_exporter can read a half-written file. For short jobs that run somewhere without node_exporter, the **Pushgateway** plays the same role, but it keeps the last value forever, so alert on the timestamp there too.

## Probing from outside: blackbox_exporter

Metrics from inside a service cannot tell you that users cannot reach it: DNS broken, the load balancer misconfigured, the certificate expired. `blackbox_exporter` makes real requests (HTTP, TCP, ICMP, DNS) from where your users are, and reports `probe_success`, timings and certificate details. Prometheus tells it **what** to probe through URL parameters, so one exporter probes many targets.

```run
cd ~/lab/mon7
openssl req -x509 -newkey rsa:2048 -nodes -keyout site.key -out site.crt -days 10 -subj "/CN=127.0.0.1" -addext "subjectAltName=IP:127.0.0.1" 2>/dev/null
cat > site.py <<'EOF'
import http.server, ssl, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if self.path in ("/", "/health") else 404
        self.send_response(code); self.end_headers(); self.wfile.write(b"MailArchive portal\n")
    def log_message(self, *a): pass
s = http.server.HTTPServer(("127.0.0.1", 9443), H)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain("site.crt", "site.key")
s.socket = ctx.wrap_socket(s.socket, server_side=True)
s.serve_forever()
EOF
python3 site.py > /dev/null 2>&1 &
cat > blackbox.yml <<'EOF'
modules:
  https_2xx:
    prober: http
    timeout: 5s
    http:
      valid_status_codes: []        # empty means any 2xx
      tls_config:
        ca_file: /home/student/lab/mon7/site.crt
EOF
blackbox_exporter --config.file=blackbox.yml --web.listen-address=127.0.0.1:9196 > bb.log 2>&1 &
sleep 2
curl -s '127.0.0.1:9196/probe?module=https_2xx&target=https://127.0.0.1:9443/health' | grep -E '^probe_(success|http_status_code|ssl_earliest_cert_expiry) '
curl -s '127.0.0.1:9196/probe?module=https_2xx&target=https://127.0.0.1:9443/missing' | grep -E '^probe_(success|http_status_code) '
```

The health page probed successfully; the missing page returned 404, so `probe_success` is 0. Now let Prometheus drive the probes. The `relabel_configs` below are the standard blackbox pattern: they move the real URL into the `target` URL parameter and point the scrape at the exporter.

```run
cd ~/lab/mon7
cat >> prometheus.yml <<'EOF'
  - job_name: blackbox
    metrics_path: /probe
    params: {module: [https_2xx]}
    static_configs:
      - targets: ["https://127.0.0.1:9443/health", "https://127.0.0.1:9443/missing"]
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target      # the URL becomes ?target=...
      - source_labels: [__param_target]
        target_label: instance            # keep the URL as the instance label
      - target_label: __address__
        replacement: 127.0.0.1:9196       # but actually scrape the exporter
EOF
curl -s -X POST $PROM/-/reload; sleep 4
promq 'label_replace(probe_success, "url", "$1", "instance", "(.*)")' | sed 's/__name__=probe_success,//'
echo "--- days until the certificate expires:"
promq 'round((min(probe_ssl_earliest_cert_expiry) - time()) / 86400)'
```

The certificate was made to last 10 days, so an alert such as `(probe_ssl_earliest_cert_expiry - time()) / 86400 < 21` would already be firing, three weeks before customers see a browser warning.

## Service discovery: targets without restarts

Listing targets by hand does not scale, and servers come and go. Prometheus discovers targets from Kubernetes, AWS EC2, Azure, GCE, Consul, DNS and more. The simplest form, and the one every other system can feed, is **file-based discovery**: a JSON or YAML file of targets that Prometheus re-reads whenever it changes. A provisioning script or a CMDB export writes the file; nobody restarts anything.

```run
cd ~/lab/mon7
cat > targets.json <<'EOF'
[{"targets": ["127.0.0.1:9195"], "labels": {"env": "prod", "role": "mailarchive"}}]
EOF
cat > prom-sd.yml <<'EOF'
global: {scrape_interval: 1s}
scrape_configs:
  - job_name: nodes
    file_sd_configs:
      - files: [/home/student/lab/mon7/targets.json]
        refresh_interval: 2s
    metric_relabel_configs:
      - source_labels: [__name__]
        regex: node_scrape_collector_.*   # drop exporter self-metrics we never use
        action: drop
EOF
curl -s -X POST $PROM/-/quit > /dev/null; sleep 2
prom_start prom-sd.yml; sleep 6
targets
echo '[{"targets": ["127.0.0.1:9195"], "labels": {"env": "prod", "role": "mailarchive"}}, {"targets": ["127.0.0.1:9299"], "labels": {"env": "staging", "role": "mailarchive"}}]' > targets.json
sleep 5
targets
promq 'count by (env) (up{job="nodes"})'
promq 'count({__name__=~"node_scrape_collector_.*"}) or vector(0)'
```

The second target appeared without a restart; it is `down` because nothing listens on 9299, which is itself useful: `up == 0` is how you learn that a machine in the inventory is not reporting. The `env` and `role` labels from the file are on every series, and `metric_relabel_configs` dropped the collector self-metrics after scraping, before storage.

| Setting | Runs | Typical use |
|---|---|---|
| `relabel_configs` | before the scrape, on target labels | choose targets, set `instance`, copy discovery metadata into labels, drop targets |
| `metric_relabel_configs` | after the scrape, on every series | drop expensive or useless metrics and labels |

## On Kubernetes

The same ideas, with Kubernetes doing the discovery:

- **node_exporter** runs as a DaemonSet (one per node).
- **cAdvisor**, built into the kubelet, provides per-container CPU and memory (`container_cpu_usage_seconds_total`, `container_memory_working_set_bytes`).
- **kube-state-metrics** turns the state of Kubernetes objects into metrics: desired versus available replicas, pod phase, restarts, `kube_pod_container_status_waiting_reason{reason="CrashLoopBackOff"}`.
- The **Prometheus Operator** (usually installed with the kube-prometheus-stack Helm chart) adds `ServiceMonitor` and `PodMonitor` objects, so each team declares what to scrape next to its own Deployment, and `PrometheusRule` objects for alert rules.

Example (not run here: it needs a cluster with the Prometheus Operator):

```
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: shop
  labels: {release: kube-prometheus-stack}
spec:
  selector:
    matchLabels: {app: shop}
  endpoints:
    - port: http-metrics
      interval: 15s
```

Useful queries there: `kube_deployment_status_replicas_available / kube_deployment_spec_replicas < 1` (a Deployment is not fully available) and `increase(kube_pod_container_status_restarts_total[1h]) > 3` (a container keeps restarting).

<!-- deeper -->
## A worked solution and common mistakes

Task: alert when any probed URL has failed for 2 minutes, and when any certificate expires within 21 days; check the rules and prove the second one would fire in this lab.

```run
cd ~/lab/mon7
cat > probe-rules.yml <<'EOF'
groups:
  - name: probes
    rules:
      - alert: EndpointDown
        expr: probe_success == 0
        for: 2m
        labels: {severity: page}
        annotations: {summary: "{{ $labels.instance }} is failing its probe"}
      - alert: CertificateExpiresSoon
        expr: (probe_ssl_earliest_cert_expiry - time()) / 86400 < 21
        labels: {severity: ticket}
        annotations: {summary: "Certificate for {{ $labels.instance }} expires in {{ $value | humanize }} days"}
EOF
promtool check rules probe-rules.yml
cat > prom-rules.yml <<'EOF'
global: {scrape_interval: 1s, evaluation_interval: 1s}
rule_files: [/home/student/lab/mon7/probe-rules.yml]
scrape_configs:
  - job_name: blackbox
    metrics_path: /probe
    params: {module: [https_2xx]}
    static_configs: [{targets: ["https://127.0.0.1:9443/health"]}]
    relabel_configs:
      - {source_labels: [__address__], target_label: __param_target}
      - {source_labels: [__param_target], target_label: instance}
      - {target_label: __address__, replacement: 127.0.0.1:9196}
EOF
curl -s -X POST $PROM/-/quit > /dev/null; sleep 2
prom_start prom-rules.yml; sleep 10
curl -s $PROM/api/v1/alerts | python3 -c 'import sys,json; [print(a["labels"]["alertname"], a["state"]) for a in json.load(sys.stdin)["data"]["alerts"]]'
```

`CertificateExpiresSoon` is firing (it has no `for`, so it fires at once), and `EndpointDown` is absent because the health page works.

:::warn Common mistakes
- **Monitoring only from inside.** A service can report perfect metrics while DNS or the certificate is broken. Probe from outside too.
- **Alerting on batch job failures instead of last success.** A job that stops running never fails. Alert on `time() - last_success > interval + margin`.
- **Writing textfile `.prom` files in place.** Write a temporary file and rename it.
- **Using `metric_relabel_configs` to drop targets** (too late, the scrape already happened) or `relabel_configs` to drop metrics (it cannot see them). Know which runs when.
- **Static target lists in a dynamic environment.** Use service discovery, and alert on `up == 0`.
:::
<!-- /deeper -->

:::recap
- Exporters translate systems you do not control into metrics; node_exporter, blackbox_exporter and one per database are the usual set.
- USE method: utilisation, saturation and errors for every resource; predict disk exhaustion with `predict_linear`.
- Batch jobs: write a last-success timestamp through the textfile collector and alert on its age.
- blackbox_exporter probes from outside, including certificate expiry; relabeling routes the target URL to it.
- Service discovery (file, Kubernetes, cloud) adds targets without restarts; `relabel_configs` act on targets, `metric_relabel_configs` on series.
- Kubernetes: node_exporter DaemonSet, cAdvisor, kube-state-metrics, ServiceMonitor.
:::

:::try Your turn
Add a TCP probe module to `blackbox.yml` (`prober: tcp`) and probe the lab SSH port 2222 and a closed port. Then make `backup.sh` write its timestamp only when a pretend "backup" command succeeds, run it with a failing command, and show that the alert expression stays based on the older successful run.
:::

:::quiz
? Which question does the "S" in the USE method ask?
- Is the resource secure?
+ How much work is waiting (saturation)?
- How many servers share it?
- Is it scaled out?
! Utilisation, Saturation, Errors.
? A nightly backup stops running entirely. Which alert still catches it?
- `backup_failures_total > 0`
+ `time() - ma_backup_last_success_timestamp_seconds > 26 * 3600`
- `rate(backup_runs_total[5m]) == 0` without absent
- `up{job="backup"} == 0`
! A job that never starts produces no failures; the age of the last success keeps growing.
? What can blackbox_exporter tell you that the service's own metrics cannot?
+ Whether users can reach it from outside, including DNS, TLS and the certificate's expiry
- Its internal queue depth
- Its garbage collection time
- Its code coverage
! It makes real requests from the outside.
? You want to stop storing one expensive metric. Where do you drop it?
- `relabel_configs`
+ `metric_relabel_configs`
- `file_sd_configs`
- `alerting`
! metric_relabel_configs runs after the scrape, on each series.
:::
