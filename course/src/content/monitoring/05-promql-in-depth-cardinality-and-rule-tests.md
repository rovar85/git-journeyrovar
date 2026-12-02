---
track: monitoring
title: "PromQL in depth: rates, aggregation, percentiles done right, joins, cardinality and testing your rules"
short: PromQL in depth
sub: Write the queries real dashboards and alerts are made of, avoid the two classic percentile mistakes, join metrics by label, see how one careless label multiplies your series, and unit-test alert rules with promtool before they ever page anyone.
---

:::goals
- choose between `rate`, `irate` and `increase`, and aggregate with `by` and `without`
- compute an error ratio and a latency percentile from a histogram without the classic mistakes
- join two metrics with `on` and `group_left`, and use `absent`, `offset` and `topk`
- measure series cardinality and explain why a `user_id` label is dangerous
- check and unit-test recording and alerting rules with `promtool`
:::

## The lab: a real instrumented service

Lesson 3 hand-wrote the exposition format to show what it contains. Real services use a client library. Here is a small "shop" service using the official Python `prometheus_client`: a counter for requests by route and status, a histogram for durations, a gauge for queue depth, and an "info" metric carrying the build version. It generates its own traffic so the numbers move.

This lab runs Prometheus as a normal program (not in a container) on port 9190, scraping every second so that a few seconds of data are enough.

@setup promlab

```run
mkdir -p ~/lab/mon5 && cd ~/lab/mon5
cat > shop.py <<'EOF'
import random, threading, time
from prometheus_client import Counter, Gauge, Histogram, Info, start_http_server

REQS = Counter("shop_requests_total", "Requests served", ["route", "status"])
DUR = Histogram("shop_request_duration_seconds", "Request duration", ["route"],
                buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0])
QUEUE = Gauge("shop_queue_depth", "Orders waiting to be processed")
Info("shop_build", "Build information").info({"version": "2.4.1", "commit": "a1b2c3d"})
ROUTES = {"/": (0.005, 0.03, 0.001), "/search": (0.02, 0.12, 0.01), "/checkout": (0.05, 0.6, 0.08)}

def traffic():
    random.seed(7)
    while True:
        route = random.choices(list(ROUTES), weights=[6, 3, 1])[0]
        lo, hi, err = ROUTES[route]
        DUR.labels(route).observe(random.uniform(lo, hi))
        REQS.labels(route, "500" if random.random() < err else "200").inc()
        QUEUE.set(random.randint(0, 40))
        time.sleep(0.01)

start_http_server(9201, addr="127.0.0.1")
threading.Thread(target=traffic, daemon=True).start()
while True: time.sleep(60)
EOF
cat > prometheus.yml <<'EOF'
global:
  scrape_interval: 1s
  evaluation_interval: 1s
scrape_configs:
  - job_name: shop
    static_configs:
      - targets: ["127.0.0.1:9201"]
EOF
python3 shop.py > /dev/null 2>&1 &
prom_start prometheus.yml
sleep 20
targets
curl -s http://127.0.0.1:9201/metrics | grep -E '^shop_(requests_total|build_info|queue_depth)' | head -6
```

## rate, irate and increase

A counter only goes up (and resets to zero when the process restarts). Its raw value is almost never what you want; you want how fast it grows. All three functions below handle resets correctly:

| Function | Answers | Use it for |
|---|---|---|
| `rate(x[5m])` | average per-second increase over the window | dashboards and alerts: smooth and reliable |
| `irate(x[5m])` | per-second increase between the last two samples only | spotting short spikes on a graph; too jumpy for alerts |
| `increase(x[1h])` | total increase over the window | "how many orders in the last hour" |

`increase(x[1h])` is just `rate(x[1h]) * 3600`. The window must contain at least two samples, so it should be **at least four times the scrape interval**. In production that means `[1m]` or more for a 15 second scrape; in this lab, with 1 second scrapes, `[10s]` works.

```run
cd ~/lab/mon5
echo "--- requests per second, all routes:"; promq 'sum(rate(shop_requests_total[10s]))'
echo "--- by route:"; promq 'sum by (route) (rate(shop_requests_total[10s]))'
echo "--- the same with without(): job and instance are kept"; promq 'count by (job, instance, route) (sum without (status) (rate(shop_requests_total[10s])))' | sed 's/  1$//'
echo "--- requests in the last 15 seconds:"; promq 'round(sum(increase(shop_requests_total[15s])))'
```

`sum by (route)` keeps only the `route` label; `sum without (status)` drops `status` and keeps everything else (including `instance` and `job`). `without` is safer in shared rules because it does not accidentally throw away labels you add later.

(These numbers are from the recorded run; yours will differ a little, because the traffic is random.)

## Error ratio

The error ratio is errors divided by everything, both as rates over the **same** window:

```run
cd ~/lab/mon5
promq 'sum by (route) (rate(shop_requests_total{status=~"5.."}[30s])) / sum by (route) (rate(shop_requests_total[30s]))' 
```

`/checkout` fails far more often than the other routes, which a single overall error rate would hide. Note that a route with no errors at all simply has **no series** for `status=~"5.."`, so the division returns nothing for it rather than 0. Add `or vector(0)` style fallbacks only where a missing value would break a dashboard.

## Percentiles from histograms: the two classic mistakes

`histogram_quantile(0.95, ...)` estimates the 95th percentile from the cumulative buckets. It needs the **rate** of the `_bucket` series, and the aggregation must **keep the `le` label**, because `le` is what tells it which bucket is which.

```run
cd ~/lab/mon5
echo "--- correct: p95 per route"
promq 'histogram_quantile(0.95, sum by (le, route) (rate(shop_request_duration_seconds_bucket[30s])))'
echo "--- mistake 1: le dropped by the aggregation"
promq 'histogram_quantile(0.95, sum by (route) (rate(shop_request_duration_seconds_bucket[30s])))'
echo "--- mistake 2: averaging percentiles across routes"
promq 'avg(histogram_quantile(0.95, sum by (le, route) (rate(shop_request_duration_seconds_bucket[30s]))))'
echo "--- the real p95 over all traffic"
promq 'histogram_quantile(0.95, sum by (le) (rate(shop_request_duration_seconds_bucket[30s])))'
```

Without `le`, the query returns nothing: there are no buckets left to interpolate. And an average of percentiles is not a percentile: an average of the three routes' p95 is not the p95 of anything. To combine routes, sum the bucket rates first, then take the quantile once, as in the last query. In the recorded run the average of the per-route values is noticeably higher than the real p95 of all traffic, because the slow `/checkout` route is only a tenth of the requests yet counts as a full third of the average.

The estimate is only as good as the buckets: Prometheus interpolates linearly inside a bucket, so put bucket boundaries close around your latency target (for example 0.1, 0.25 and 0.5 seconds around a 250 ms objective).

## Joins, absent, offset and topk

Metrics with different labels can be combined with `on(...)` (match only on these labels) and `group_left(...)` (copy labels from the right side). The usual case is an `_info` metric that carries metadata such as a version: multiply by it (its value is always 1) and the version label appears on your result.

```run
cd ~/lab/mon5
echo "--- request rate labelled with the running version:"
promq 'sum by (instance) (rate(shop_requests_total[30s])) * on (instance) group_left (version) shop_build_info' | sed 's/  .*//'
echo "--- is anything serving /refund at all? (absent returns 1 when no series exist)"
promq 'absent(shop_requests_total{route="/refund"})'
echo "--- the two busiest routes:"
promq 'topk(2, sum by (route) (rate(shop_requests_total[10s])))'
echo "--- compared with 10 seconds ago (offset):"
promq 'sum(rate(shop_requests_total[10s])) / sum(rate(shop_requests_total[10s] offset 10s))'
```

`absent()` is how you alert on a metric **disappearing**: a crashed exporter does not report an error rate of zero, it reports nothing at all, and an alert on `rate(...) > x` simply never fires. In production, `offset 1w` compares with the same time last week.

## Cardinality: the label that takes Prometheus down

Every unique combination of a metric name and label values is a separate **series**, stored and indexed in memory. `route` with 3 values and `status` with 2 gives at most 6 series. Add a label like `user_id` or `order_id` and the count grows with your users: one careless label can create millions of series, exhaust Prometheus's memory, and slow every query. Here is the effect in miniature:

```run
cd ~/lab/mon5
promq 'count({__name__=~"shop_.*"})' | awk '{print "series before:", $NF}'
cat > leak.py <<'EOF'
import time
from prometheus_client import Counter, start_http_server
LOGINS = Counter("shop_logins_total", "Logins", ["user_id"])
for uid in range(2000):
    LOGINS.labels(str(uid)).inc()
start_http_server(9202, addr="127.0.0.1")
while True: time.sleep(60)
EOF
python3 leak.py > /dev/null 2>&1 &
cat >> prometheus.yml <<'EOF'
  - job_name: leak
    static_configs:
      - targets: ["127.0.0.1:9202"]
EOF
curl -s -X POST $PROM/-/reload
sleep 5
promq 'count({__name__=~"shop_.*"})' | awk '{print "series after: ", $NF}'
promq 'topk(3, count by (__name__) ({__name__=~"shop_.*"}))' | sed 's/__name__=//'
```

One label on one metric added about 4,000 series, nearly a hundred times the whole rest of the service: 2,000 for the counter itself, and 2,000 more `_created` series that the Python client adds for every label combination (it records when each counter started). The rule: labels are for values with a small, bounded set (route, method, status code, region). Anything unbounded (user, email, order, full URL with IDs, error message text) belongs in logs or traces, not in metric labels. `/api/v1/status/tsdb` and `promtool tsdb analyze` show the worst offenders on a real server.

## Testing rules with promtool

Alert rules are code, and they can be wrong in quiet ways: a typo in a label, a threshold that never triggers. `promtool check rules` catches syntax errors, and `promtool test rules` runs your rules against **synthetic series** and checks exactly which alerts fire when. It needs no running Prometheus, so it belongs in CI.

```run
cd ~/lab/mon5
cat > rules.yml <<'EOF'
groups:
  - name: shop
    rules:
      - record: route:shop_requests:rate5m
        expr: sum by (route) (rate(shop_requests_total[5m]))
      - alert: ShopCheckoutErrors
        expr: |
          sum(rate(shop_requests_total{route="/checkout",status=~"5.."}[5m]))
            / sum(rate(shop_requests_total{route="/checkout"}[5m])) > 0.05
        for: 10m
        labels:
          severity: page
        annotations:
          summary: "Checkout errors above 5% for 10 minutes"
EOF
cat > rules_test.yml <<'EOF'
rule_files: [rules.yml]
evaluation_interval: 1m
tests:
  - interval: 1m
    input_series:
      # 100 requests a minute; errors jump from 1 to 10 a minute after 30 minutes
      - series: 'shop_requests_total{route="/checkout",status="200"}'
        values: '0+99x30 3060+90x29'
      - series: 'shop_requests_total{route="/checkout",status="500"}'
        values: '0+1x30 40+10x29'
    alert_rule_test:
      - eval_time: 25m
        alertname: ShopCheckoutErrors
        exp_alerts: []
      - eval_time: 38m
        alertname: ShopCheckoutErrors
        exp_alerts: []
      - eval_time: 50m
        alertname: ShopCheckoutErrors
        exp_alerts:
          - exp_labels: {severity: page}
            exp_annotations: {summary: "Checkout errors above 5% for 10 minutes"}
    promql_expr_test:
      - expr: route:shop_requests:rate5m
        eval_time: 20m
        exp_samples:
          - labels: 'route:shop_requests:rate5m{route="/checkout"}'
            value: 1.6666666666666665
EOF
promtool check rules rules.yml
promtool test rules rules_test.yml
```

The test reads like a story: at 25 minutes the error rate is 1% and nothing fires; at 38 minutes errors are high but have not lasted 10 minutes (`for: 10m`), so the alert is still pending, not firing; at 50 minutes it fires with the expected labels. Now break the rule the way people really do, with a typo in a label value, and watch the test catch it:

```run
cd ~/lab/mon5
sed 's#route="/checkout",status#route="/check-out",status#' rules.yml > rules.yml.tmp && mv rules.yml.tmp rules.yml
promtool test rules rules_test.yml 2>&1 | grep -E 'FAILED|alertname|exp:|got:' | head -4 | cut -c1-110
```

Without the test, that typo would have produced an alert that can never fire, and nobody would notice until the outage it was meant to catch.

<!-- deeper -->
## A worked solution and common mistakes

Task: write and test a rule that fires when the `shop` target has been down (no successful scrape) for 2 minutes.

```run
cd ~/lab/mon5
cat > down.yml <<'EOF'
groups:
  - name: availability
    rules:
      - alert: ShopDown
        expr: up{job="shop"} == 0 or absent(up{job="shop"})
        for: 2m
        labels: {severity: page}
EOF
cat > down_test.yml <<'EOF'
rule_files: [down.yml]
evaluation_interval: 1m
tests:
  - interval: 1m
    input_series:
      - series: 'up{job="shop",instance="a"}'
        values: '1 1 1 0 0 0 0'
    alert_rule_test:
      - {eval_time: 4m, alertname: ShopDown, exp_alerts: []}
      - eval_time: 6m
        alertname: ShopDown
        exp_alerts:
          - exp_labels: {severity: page, job: shop, instance: a}
EOF
promtool test rules down_test.yml
```

`up` is a series Prometheus creates for every target: 1 when the last scrape worked, 0 when it failed. The `absent()` branch covers the case where the target disappeared from service discovery entirely.

:::warn Common mistakes
- **`rate()` over a window shorter than four scrape intervals.** You get gaps and jumps. Use `[1m]` or more for a 15 second scrape.
- **`rate()` of a gauge** (or `deriv()` of a counter). `rate` is for counters only.
- **Dropping `le` before `histogram_quantile`**, or averaging percentiles across instances.
- **Unbounded label values** (user IDs, full URLs, error messages) causing a cardinality explosion.
- **Alerting on `rate(errors) > x` without `absent()` or `up == 0`.** A dead service reports nothing, so that alert stays silent.
- **Rules without tests.** `promtool test rules` in CI catches typos that make alerts impossible.
:::
<!-- /deeper -->

:::recap
- `rate` for alerts and dashboards, `irate` for spiky graphs, `increase` for totals; windows of at least four scrape intervals.
- Aggregate with `by` or `without`; compute ratios from rates over the same window.
- `histogram_quantile` needs bucket rates aggregated **by `le`**; never average percentiles.
- `on`/`group_left` joins metrics; `absent` detects missing series; `offset` compares with the past; `topk` finds the biggest.
- Every label value combination is a series: keep label values bounded.
- `promtool check rules` and `promtool test rules` make alert rules testable code.
:::

:::try Your turn
Add a `/refund` route to `shop.py` with a 20% error rate. Write the query for its p99 latency and its error ratio, then write an alert rule for "refund errors above 10% for 5 minutes" and a `promtool` test proving it fires at the right time and not before.
:::

:::quiz
? Which query gives a correct 95th percentile across all routes?
- `avg(histogram_quantile(0.95, sum by (le, route) (rate(x_bucket[5m]))))`
- `histogram_quantile(0.95, sum by (route) (rate(x_bucket[5m])))`
+ `histogram_quantile(0.95, sum by (le) (rate(x_bucket[5m])))`
- `quantile(0.95, x_sum)`
! Sum the bucket rates keeping `le`, then take the quantile once.
? A service crashes and stops exporting metrics. What does `rate(errors_total[5m]) > 1` do?
- Fires immediately
- Fires after 5 minutes
+ Never fires, because there are no series to evaluate
- Returns an error
! Alert on `up == 0` or `absent(...)` to catch missing data.
? Why is a `user_id` label on a request counter a bad idea?
+ Every user creates a new series, so memory and query cost grow with your user count
- Prometheus cannot store numbers in labels
- It makes rate() return negative values
- Labels must be at most 8 characters
! Keep label values to small, bounded sets; put per-user detail in logs or traces.
? What does `promtool test rules` need?
- A running Prometheus server
- Access to production data
+ The rule files and a test file with synthetic input series
- Grafana
! That is why it can run in CI on every change.
:::
