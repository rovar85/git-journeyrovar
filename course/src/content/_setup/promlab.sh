# Monitoring lab with native binaries (no Docker): Prometheus on 127.0.0.1:9190, Alertmanager on :9193,
# node_exporter on :9195, blackbox_exporter on :9196, Loki on :9197. All run as the lab user and stop when the lesson ends.
pkill -u "$(id -u)" -f '^(prometheus|alertmanager|node_exporter|blackbox_exporter|loki) ' 2>/dev/null
pkill -u "$(id -u)" -f 'python3 (shop|receiver|batch)\.py' 2>/dev/null
sleep 1
PROM=http://127.0.0.1:9190
AM=http://127.0.0.1:9193
# promq 'expr'  -> "labels  value" lines for an instant query (labels sorted, job/instance hidden)
promq() { curl -s --data-urlencode "query=$1" $PROM/api/v1/query | python3 -c '
import sys, json
d = json.load(sys.stdin)
if d["status"] != "success": print("error:", d.get("error")); sys.exit()
res = d["data"]["result"]
if d["data"]["resultType"] == "scalar": print(round(float(res[1]), 3)); sys.exit()
if not res: print("(no data)")
for r in sorted(res, key=lambda r: sorted(r["metric"].items())):
    lab = ",".join(f"{k}={v}" for k, v in sorted(r["metric"].items()) if k not in ("instance","job"))
    v = float(r["value"][1])
    print((lab or "(no labels)") + "  " + (str(round(v, 3)) if v == v else "NaN"))
'; }
# prom_start CONFIG [extra flags]: start Prometheus on :9190 with a fresh data folder and wait until it is ready
prom_start() { rm -rf ~/lab/promdata; prometheus --config.file="$1" --storage.tsdb.path="$HOME/lab/promdata" --web.listen-address=127.0.0.1:9190 --web.enable-lifecycle "${@:2}" > ~/lab/prometheus.log 2>&1 &
  for i in $(seq 1 30); do curl -s $PROM/-/ready 2>/dev/null | grep -qi ready && return 0; sleep 0.5; done; echo "prometheus did not start"; tail -5 ~/lab/prometheus.log; }
# targets: one line per scrape target with its health
targets() { curl -s $PROM/api/v1/targets | python3 -c '
import sys, json
for t in sorted(json.load(sys.stdin)["data"]["activeTargets"], key=lambda t: t["labels"]["job"]):
    print(t["labels"]["job"], t["health"], (t["lastError"] or "")[:60])'; }
mkdir -p ~/lab && cd ~/lab
