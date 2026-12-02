---
track: monitoring
title: "Logs with Loki, traces with OpenTelemetry, and SLO burn-rate alerts"
short: Logs, traces, burn rate
sub: Ship structured logs to Loki and query them with LogQL, create real traces with the OpenTelemetry SDK and follow one request across two services, link a trace to its log lines, and replace threshold alerts with multi-window burn-rate alerts that page fast for real outages and stay quiet for blips.
---

:::goals
- push structured logs to Loki and query them with LogQL: stream selectors, filters, parsers, metric queries
- explain spans, trace IDs and context propagation, and produce them with the OpenTelemetry SDK
- correlate a trace with its log lines through the trace ID
- compute an error budget and a burn rate, and write multi-window burn-rate alerts
- prove the alerts behave correctly with `promtool test rules`
:::

## Three signals, one incident

Lesson 4 introduced the three signals: **metrics** say that something is wrong and how much, **traces** say where in a request the time or the error went, and **logs** say exactly what happened at that point. The skill is moving between them during an incident: an alert fires on an error-rate metric, an exemplar or a slow request leads to a trace, and the trace ID leads to the log lines. This lesson builds each piece for real and connects them.

@setup promlab

## Logs with Loki

Loki stores logs cheaply by indexing only a few **labels** per stream (app, environment, host) and keeping the log text compressed and unindexed. A query first selects streams by label, then filters and parses the text. That design is why labels in Loki must stay low-cardinality, exactly like Prometheus labels: put `app="shop"` in a label, never `order_id`.

```run
mkdir -p ~/lab/mon8 && cd ~/lab/mon8
cat > loki.yml <<'EOF'
auth_enabled: false
server:
  http_listen_address: 127.0.0.1
  http_listen_port: 9197
  grpc_listen_address: 127.0.0.1
  grpc_listen_port: 9198
  log_level: warn
common:
  instance_addr: 127.0.0.1
  path_prefix: /home/student/lab/mon8/loki
  storage:
    filesystem:
      chunks_directory: /home/student/lab/mon8/loki/chunks
      rules_directory: /home/student/lab/mon8/loki/rules
  replication_factor: 1
  ring: {kvstore: {store: inmemory}}
schema_config:
  configs:
    - {from: 2024-01-01, store: tsdb, object_store: filesystem, schema: v13, index: {prefix: index_, period: 24h}}
analytics: {reporting_enabled: false}
EOF
rm -rf loki
loki -config.file=loki.yml > loki.log 2>&1 &
for i in $(seq 1 90); do [ "$(curl -s 127.0.0.1:9197/ready)" = "ready" ] && break; sleep 1; done
curl -s 127.0.0.1:9197/ready; echo
```

Real systems ship logs with an agent (Grafana Alloy, Promtail, Fluent Bit, the OpenTelemetry Collector) that tails files or container output and sends them on. Our "agent" is a script that sends structured **logfmt** lines (`key=value` pairs) from the shop service through Loki's push API, the same API those agents use:

```run
cd ~/lab/mon8
cat > ship_logs.py <<'EOF'
import json, random, time, urllib.request
random.seed(11)
now = time.time_ns()
streams = {}
for i in range(400):
    ts = now - (400 - i) * 500_000_000                  # one line every 0.5 s over the last 200 s
    route = random.choice(["/", "/search", "/checkout"])
    bad = route == "/checkout" and random.random() < 0.15
    level = "error" if bad else random.choice(["info"] * 9 + ["warn"])
    ms = random.randint(300, 1800) if route == "/checkout" else random.randint(5, 120)
    trace = "%032x" % random.getrandbits(128)
    msg = "payment provider timeout" if bad else "request served"
    line = f'level={level} route={route} status={500 if bad else 200} duration_ms={ms} trace_id={trace} msg="{msg}"'
    streams.setdefault(level, []).append([str(ts), line])
body = {"streams": [{"stream": {"app": "shop", "env": "prod", "level": lvl}, "values": v} for lvl, v in streams.items()]}
req = urllib.request.Request("http://127.0.0.1:9197/loki/api/v1/push", json.dumps(body).encode(), {"Content-Type": "application/json"})
print("push status:", urllib.request.urlopen(req).status, "| lines:", sum(len(v) for v in streams.values()))
EOF
python3 ship_logs.py
sleep 2
export LOKI_ADDR=http://127.0.0.1:9197
logcli labels --quiet
logcli labels --quiet level
```

### LogQL: select, filter, parse

A LogQL query always starts with a **stream selector** in braces, then a pipeline of stages:

| Stage | Example | Does |
|---|---|---|
| line filter | `\|= "timeout"`, `!= "health"`, `\|~ "5[0-9]{2}"` | keep lines containing (or matching) text; fastest, use first |
| parser | `\| logfmt`, `\| json`, `\| pattern "<ip> - <_>"` | turn the text into fields |
| label filter | `\| status >= 500`, `\| duration_ms > 1000` | filter on parsed fields, with number comparisons |
| format | `\| line_format "{{.route}} {{.duration_ms}}ms"` | rewrite what is shown |

```run
cd ~/lab/mon8
export LOKI_ADDR=http://127.0.0.1:9197
echo "--- errors containing 'timeout', newest 3:"
logcli query --quiet --limit=3 --since=10m '{app="shop", level="error"} |= "timeout"' | cut -c22- | cut -c1-90
echo "--- slow checkouts, reformatted:"
logcli query --quiet --limit=3 --since=10m '{app="shop"} | logfmt | route="/checkout" | duration_ms > 1500 | line_format "{{.route}} took {{.duration_ms}} ms (status {{.status}})"' | cut -c22-
```

### Metric queries: numbers from logs

Wrapping a log query in a range function turns it into a metric, which you can graph and alert on, just like PromQL:

```run
cd ~/lab/mon8
export LOKI_ADDR=http://127.0.0.1:9197
echo "--- log lines per level in the last 10 minutes:"
logcli instant-query --quiet 'sum by (level) (count_over_time({app="shop"}[10m]))' | python3 -c 'import sys,json; [print(r["metric"]["level"], r["value"][1]) for r in sorted(json.load(sys.stdin), key=lambda r: r["metric"]["level"])]'
echo "--- error ratio of /checkout from the logs:"
logcli instant-query --quiet 'sum(count_over_time({app="shop"} | logfmt | route="/checkout" | status="500" [10m])) / sum(count_over_time({app="shop"} | logfmt | route="/checkout" [10m]))' | python3 -c 'import sys,json; print(round(float(json.load(sys.stdin)[0]["value"][1]), 3))'
echo "--- p95 checkout duration from a parsed field (ms):"
logcli instant-query --quiet 'quantile_over_time(0.95, {app="shop"} | logfmt | route="/checkout" | unwrap duration_ms [10m]) by (app)' | python3 -c 'import sys,json; print(round(float(json.load(sys.stdin)[0]["value"][1])))'
```

`unwrap` uses a numeric field from the log line as the value, so you can compute percentiles of anything you log. It is powerful but expensive; for numbers you need on every dashboard, emit a real metric.

## Traces with OpenTelemetry

A **trace** is the story of one request, made of **spans**. Each span is one unit of work (an HTTP handler, a database query, a call to another service) with a start, a duration, attributes and a status. All spans of one request share a **trace ID**, and each span records its **parent**, so a tracing backend (Jaeger, Grafana Tempo, Zipkin, a vendor) can draw the request as a waterfall.

**OpenTelemetry** is the vendor-neutral standard: one SDK in your code, and you choose the backend by configuration. Here the SDK prints finished spans as JSON on the console, so we can read exactly what a backend would receive.

```run
cd ~/lab/mon8
cat > traced.py <<'EOF'
import json, time
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.sdk.resources import Resource
from opentelemetry.propagate import inject, extract
from opentelemetry.trace import Status, StatusCode

class Collect(SpanExporter):                      # keep finished spans so we can print a summary
    spans = []
    def export(self, spans): Collect.spans.extend(spans); return SpanExportResult.SUCCESS

def tracer_for(service):
    p = TracerProvider(resource=Resource.create({"service.name": service}))
    p.add_span_processor(SimpleSpanProcessor(Collect()))
    return p.get_tracer(service)

shop, payments = tracer_for("shop"), tracer_for("payments")

def payments_service(headers):                    # a second service: continues the trace from the headers
    ctx = extract(headers)
    with payments.start_as_current_span("POST /charge", context=ctx, kind=trace.SpanKind.SERVER) as s:
        s.set_attribute("payment.provider", "acme-pay")
        time.sleep(0.12)
        s.set_status(Status(StatusCode.ERROR, "provider timeout"))
        return 504

with shop.start_as_current_span("POST /checkout", kind=trace.SpanKind.SERVER) as root:
    root.set_attribute("http.route", "/checkout")
    with shop.start_as_current_span("SELECT cart"):
        time.sleep(0.02)
    with shop.start_as_current_span("call payments", kind=trace.SpanKind.CLIENT):
        headers = {}
        inject(headers)                           # adds the W3C 'traceparent' header
        print("traceparent sent:", headers["traceparent"][:3] + "<trace id>-<span id>" + headers["traceparent"][-3:])
        code = payments_service(headers)
    root.set_attribute("http.status_code", 500)
    root.set_status(Status(StatusCode.ERROR))

spans = sorted(Collect.spans, key=lambda s: s.start_time)
t0 = spans[0].start_time
ids = {s.context.span_id: s.name for s in spans}
print("trace ids in this request:", len({s.context.trace_id for s in spans}))
for s in spans:
    parent = ids.get(s.parent.span_id, "-") if s.parent else "-"
    print(f'{s.resource.attributes["service.name"]:<9} {s.name:<15} parent={parent:<15} start=+{(s.start_time - t0) // 10**7 * 10:>3}ms  dur={(s.end_time - s.start_time) // 10**7 * 10:>3}ms  status={s.status.status_code.name}')
open("trace_id.txt", "w").write("%032x" % spans[0].context.trace_id)
EOF
python3 traced.py
```

Read the output as a waterfall: `POST /checkout` is the root; `SELECT cart` and `call payments` are its children; `POST /charge` ran in **another service**, yet has the same trace ID and the right parent, because the client injected a `traceparent` header and the server extracted it. That header (the W3C Trace Context standard) is the whole trick of distributed tracing: every service must pass it on, which the OpenTelemetry instrumentation libraries for HTTP clients and servers do automatically. The error status on the payments span shows where the failure started.

In a real service you would not print spans; you would export them over OTLP to the **OpenTelemetry Collector**, which batches, samples and forwards them to the tracing backend. Sampling matters: tracing every request is expensive, so keep all errors and slow requests and a small percentage of the rest (tail-based sampling in the Collector).

## Connecting traces and logs

If every log line carries the trace ID, a trace links straight to its logs. Log the trace ID with every line (the OpenTelemetry logging integrations do this for you) and the query is one filter:

```run
cd ~/lab/mon8
export LOKI_ADDR=http://127.0.0.1:9197
tid=$(cat trace_id.txt)
python3 - "$tid" <<'EOF'
import json, sys, time, urllib.request
tid = sys.argv[1]; now = time.time_ns()
lines = [f'level=info route=/checkout trace_id={tid} msg="cart loaded items=3"',
         f'level=error route=/checkout trace_id={tid} msg="payments returned 504 provider timeout"']
body = {"streams": [{"stream": {"app": "shop", "env": "prod", "level": "trace-demo"}, "values": [[str(now + i), l] for i, l in enumerate(lines)]}]}
urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:9197/loki/api/v1/push", json.dumps(body).encode(), {"Content-Type": "application/json"}))
EOF
sleep 2
logcli query --quiet --forward --since=5m "{app=\"shop\"} |= \"$tid\"" | cut -c22- | sed "s/$tid/<this trace>/"
```

From an alert, to the slow trace, to the exact log lines of that one request, with no guessing about timestamps. Grafana does this jump with one click when the data sources are linked.

## SLOs and error budgets, as alerts

An **SLO** (service level objective) is a target such as "99.9% of checkout requests succeed, over 30 days". The **error budget** is what remains: 0.1% of requests may fail, about 43 minutes of total outage in 30 days. The **burn rate** says how fast you are spending it:

`burn rate = current error ratio / (1 - SLO)`

A burn rate of 1 spends exactly the budget in 30 days. A burn rate of 14.4 spends 2% of the monthly budget in **one hour**; at that speed the budget is gone in about two days. That is the number behind the standard alerting scheme from Google's SRE workbook:

| Alert | Condition (both windows must be true) | Means | Action |
|---|---|---|---|
| fast burn | burn > 14.4 over 1h **and** over 5m | 2% of the budget in an hour | page now |
| slow burn | burn > 6 over 6h **and** over 30m | 5% of the budget in six hours | page or urgent ticket |
| background | burn > 1 over 3 days | on track to miss the SLO | ticket |

The long window makes the alert meaningful (a single bad minute does not page); the short window makes it **stop** quickly once the problem is fixed, instead of firing for another hour. Compared with "error rate > 1% for 5 minutes", it pages faster for big outages and not at all for small blips that the budget can absorb.

```run
cd ~/lab/mon8
cat > slo-rules.yml <<'EOF'
groups:
  - name: checkout-slo
    rules:
      # error ratio of checkout over several windows (recorded once, reused by both alerts)
      - record: slo:checkout_errors:ratio_rate5m
        expr: sum(rate(shop_requests_total{route="/checkout",status=~"5.."}[5m])) / sum(rate(shop_requests_total{route="/checkout"}[5m]))
      - record: slo:checkout_errors:ratio_rate30m
        expr: sum(rate(shop_requests_total{route="/checkout",status=~"5.."}[30m])) / sum(rate(shop_requests_total{route="/checkout"}[30m]))
      - record: slo:checkout_errors:ratio_rate1h
        expr: sum(rate(shop_requests_total{route="/checkout",status=~"5.."}[1h])) / sum(rate(shop_requests_total{route="/checkout"}[1h]))
      - record: slo:checkout_errors:ratio_rate6h
        expr: sum(rate(shop_requests_total{route="/checkout",status=~"5.."}[6h])) / sum(rate(shop_requests_total{route="/checkout"}[6h]))
      # SLO 99.9%  ->  budget 0.001
      - alert: CheckoutErrorBudgetFastBurn
        expr: slo:checkout_errors:ratio_rate1h > (14.4 * 0.001) and slo:checkout_errors:ratio_rate5m > (14.4 * 0.001)
        labels: {severity: page}
        annotations: {summary: "Checkout is burning its 30-day error budget at over 14x"}
      - alert: CheckoutErrorBudgetSlowBurn
        expr: slo:checkout_errors:ratio_rate6h > (6 * 0.001) and slo:checkout_errors:ratio_rate30m > (6 * 0.001)
        labels: {severity: ticket}
        annotations: {summary: "Checkout is burning its 30-day error budget at over 6x"}
EOF
promtool check rules slo-rules.yml
```

Now test both alerts against three stories with synthetic data: a total outage, a slow leak, and a two-minute blip.

```run
cd ~/lab/mon8
cat > slo-test.yml <<'EOF'
rule_files: [slo-rules.yml]
evaluation_interval: 1m
tests:
  - name: "outage: 20% errors starting at 2h"
    interval: 1m
    input_series:
      - series: 'shop_requests_total{route="/checkout",status="200"}'
        values: '0+1000x120 120000+800x60'
      - series: 'shop_requests_total{route="/checkout",status="500"}'
        values: '0+0x120 0+200x60'
    alert_rule_test:
      - {eval_time: 2h, alertname: CheckoutErrorBudgetFastBurn, exp_alerts: []}
      - eval_time: 2h10m
        alertname: CheckoutErrorBudgetFastBurn
        exp_alerts: [{exp_labels: {severity: page}, exp_annotations: {summary: "Checkout is burning its 30-day error budget at over 14x"}}]
  - name: "slow leak: 1% errors for hours"
    interval: 1m
    input_series:
      - series: 'shop_requests_total{route="/checkout",status="200"}'
        values: '0+990x480'
      - series: 'shop_requests_total{route="/checkout",status="500"}'
        values: '0+10x480'
    alert_rule_test:
      - {eval_time: 7h, alertname: CheckoutErrorBudgetFastBurn, exp_alerts: []}
      - eval_time: 7h
        alertname: CheckoutErrorBudgetSlowBurn
        exp_alerts: [{exp_labels: {severity: ticket}, exp_annotations: {summary: "Checkout is burning its 30-day error budget at over 6x"}}]
  - name: "blip: errors for 2 minutes only"
    interval: 1m
    input_series:
      - series: 'shop_requests_total{route="/checkout",status="200"}'
        values: '0+1000x180'
      - series: 'shop_requests_total{route="/checkout",status="500"}'
        values: '0+0x100 0+300x2 600+0x78'
    alert_rule_test:
      - {eval_time: 1h50m, alertname: CheckoutErrorBudgetFastBurn, exp_alerts: []}
      - {eval_time: 1h50m, alertname: CheckoutErrorBudgetSlowBurn, exp_alerts: []}
EOF
promtool test rules slo-test.yml
```

All three stories behave as designed: the outage pages within ten minutes; the 1% leak (ten times the allowed error rate, but no emergency) raises a ticket and never pages; the two-minute blip, which a "error rate > 5% for 1 minute" alert would have paged on, triggers nothing, because by the time the long window would notice, the short window shows the problem is over. Tools such as Sloth and Pyrra generate these rule sets from a short SLO definition.

<!-- deeper -->
## A worked solution and common mistakes

Task: for an SLO of 99.5% (budget 0.005), how long until the 30-day budget is gone at an error ratio of 3.5%, and what is the burn rate?

```run
python3 - <<'EOF'
slo, error_ratio, days = 0.995, 0.035, 30
budget = 1 - slo
burn = error_ratio / budget
print(f"budget: {budget:.3%} of requests may fail")
print(f"burn rate: {burn:.1f}")
print(f"budget exhausted after: {days / burn * 24:.0f} hours")
print("fast-burn page (14.4)?", "yes" if burn > 14.4 else "no", "| slow-burn alert (6)?", "yes" if burn > 6 else "no")
EOF
```

A burn rate of 7 empties the budget in about four days: urgent, but not a 3 a.m. page by the fast-burn rule. The slow-burn alert (above 6) catches it. Note the boundary: at exactly 3% the burn rate is exactly 6, and `> 6` would not fire.

:::warn Common mistakes
- **High-cardinality labels in Loki** (`order_id`, `user`, `trace_id` as labels). Keep them in the line and filter on them; labels must stay few and bounded.
- **Starting a LogQL query with a regex over everything.** Narrow the stream selector first, then a line filter (`|=`), then parse.
- **Not propagating trace context** through queues or custom HTTP clients. The trace breaks into pieces; pass `traceparent` everywhere.
- **Tracing 100% of traffic into an expensive backend.** Sample, but keep errors and slow requests.
- **Threshold alerts on error rate with a fixed `for`.** They page for blips and are slow for outages. Use multi-window burn-rate alerts tied to an SLO.
- **An SLO nobody agreed with.** The target and the window must be agreed with the people who own the product; otherwise the budget changes nothing.
:::
<!-- /deeper -->

:::recap
- Loki indexes a few labels per stream and filters the text at query time: selector, line filter, parser, label filter, format; `count_over_time` and `unwrap` turn logs into numbers.
- A trace is spans sharing a trace ID; `traceparent` carries the context between services; OpenTelemetry is the vendor-neutral SDK and Collector.
- Put the trace ID in every log line to jump from a trace to its logs.
- Burn rate = error ratio / (1 − SLO). Page when it is above 14.4 over 1h and 5m; alert or ticket above 6 over 6h and 30m.
- Test SLO alerts with `promtool test rules` against an outage, a leak and a blip.
:::

:::try Your turn
Add a `warn` stream filter to the LogQL queries and compute the share of warnings per route over 10 minutes. Then change the SLO in `slo-rules.yml` to 99% (budget 0.01), update the thresholds, and adjust the tests so the slow leak at 1% no longer raises anything. Explain why.
:::

:::quiz
? Why should `order_id` not be a Loki label?
+ Every value creates a new stream, so cardinality and cost explode; keep it in the log line and filter on it
- Loki labels cannot contain numbers
- It would make logs unreadable
- Labels are encrypted
! Same rule as Prometheus: labels must be few and bounded.
? How does a downstream service join the caller's trace?
- It guesses from timestamps
+ It reads the `traceparent` header the caller injected and continues that context
- Both services use the same database
- The tracing backend merges similar spans
! W3C Trace Context carries the trace ID and parent span ID.
? With a 99.9% SLO, what is the burn rate at a 1.44% error ratio?
- 1.44
- 0.999
+ 14.4
- 144
! 0.0144 / 0.001 = 14.4: the fast-burn paging threshold.
? Why does a burn-rate alert use both a long and a short window?
- To use more memory
+ The long window makes it significant; the short window makes it stop soon after the problem ends
- Prometheus cannot evaluate one window
- To page twice
! That is what keeps it fast for outages and quiet for blips.
:::
