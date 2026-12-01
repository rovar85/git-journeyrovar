---
track: secops
title: "Zero trust: verify every request, trust no network"
short: Zero trust
sub: Why "inside the network" should earn nothing, the three principles, and a gateway that checks a signed identity, freshness, replay and policy on every call. Then how to adopt it step by step.
---

:::goals
- explain the problem with perimeter trust
- state the zero trust principles: verify explicitly, least privilege, assume breach
- see a gateway accept and reject requests by signed identity, not by network location
- plan zero trust for people, services and AI agents
:::

## 1. The castle and the moat

The old model: once you are on the office network or VPN, the wiki, file shares and internal tools trust you. One phished laptop, one compromised server, and the attacker is "inside" too, free to move sideways. **Zero trust** removes that free pass: **no request is trusted because of where it comes from**. Each request must prove **who** is calling, from **what** device or workload, and be **allowed** for that one action, every time.

The principles (as in NIST SP 800-207 and most vendor guidance):

- **Verify explicitly:** strong identity for every user and workload, device health, context.
- **Least privilege:** just enough access, just in time, for just long enough.
- **Assume breach:** segment, encrypt everywhere (mTLS), log and watch as if attackers are already in.

## 2. A gateway that does not care about your IP

All requests below come from the same internal address. Only signed identity, freshness and policy decide.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > zerotrust.py <<'EOF'
# Zero trust in miniature: the gateway ignores WHERE a request comes from and checks WHO signed it,
# WHEN, and WHETHER that identity may do this one thing. (AWS signs requests the same way with SigV4.)
import hashlib, hmac, time

KEYS = {"inventory-reader": b"k1-short-lived", "build-bot": b"k2-short-lived"}       # issued per workload, expire quickly
POLICY = {"inventory-reader": {("GET", "/inventory")}, "build-bot": {("POST", "/artifacts")}}
seen = set()

def sign(identity, method, path, ts, key):
    msg = f"{identity}\n{method}\n{path}\n{ts}".encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()

def gateway(req, now):
    ident = req.get("identity")
    if ident not in KEYS: return "403 unknown identity"
    if abs(now - req["ts"]) > 300: return "403 signature too old"
    good = sign(ident, req["method"], req["path"], req["ts"], KEYS[ident])
    if not hmac.compare_digest(good, req.get("sig", "")): return "403 bad signature"
    if req["sig"] in seen: return "403 replayed"
    seen.add(req["sig"])
    if (req["method"], req["path"]) not in POLICY[ident]: return "403 not allowed for this identity"
    return "200 OK"

now = 1_800_000_000
def req(ident, method, path, ts=now, key=None, src="10.0.3.7"):
    r = {"identity": ident, "method": method, "path": path, "ts": ts, "src": src}
    if key: r["sig"] = sign(ident, method, path, ts, key)
    return r
cases = [("signed, allowed", req("inventory-reader", "GET", "/inventory", key=KEYS["inventory-reader"])),
         ("same machine, same network, unsigned", req("inventory-reader", "GET", "/inventory")),
         ("signed, but deleting", req("inventory-reader", "DELETE", "/inventory", key=KEYS["inventory-reader"])),
         ("signed 10 minutes ago", req("inventory-reader", "GET", "/inventory", ts=now - 600, key=KEYS["inventory-reader"])),
         ("signed with a guessed key", req("build-bot", "POST", "/artifacts", key=b"guess"))]
replay = req("build-bot", "POST", "/artifacts", key=KEYS["build-bot"])
cases += [("build bot uploads", replay), ("the same request captured and resent", dict(replay))]
for label, r in cases: print(f"{label:38} from {r['src']} -> {gateway(r, now)}")
EOF
python3 zerotrust.py
```

- Unsigned from inside the network: **403**. Location earned nothing.
- Signed but **not allowed** (a reader trying to delete): 403. The identity is real; the permission is not there.
- **Old** or **replayed** signatures: 403. A captured request cannot be reused.

This is how AWS APIs already work (every call is signed with SigV4, checked against IAM), and how you can protect your own APIs: API Gateway with IAM authorization in front of a function whose role can only read ([AWS IAM](#aws-2)). For people, an **identity-aware proxy** (such as Google BeyondCorp-style access, Cloudflare Access, Teleport or AWS Verified Access) replaces the VPN: every app request is checked against the user's SSO identity, MFA and device. For services, **mTLS** with short-lived certificates (a service mesh, or SPIFFE identities) proves which workload is calling. For AI agents, the same rules apply with extra care ([AI security](#aisec-7)).

## 3. Adopting it without a big bang

1. Inventory users, devices, apps and data; decide what matters most.
2. Put **SSO and phishing-resistant MFA** in front of every app ([lesson 13](#secops-13)).
3. Move admin and internal apps behind an identity-aware proxy; shrink the VPN.
4. Give workloads identities (roles, service accounts, certificates); remove shared keys.
5. **Just-in-time** access for production (request, approve, expire), with session recording.
6. Segment networks and encrypt service-to-service traffic, then watch the logs ([lesson 11](#secops-11)).

## Common misconceptions

- "Zero trust is a product." It is an approach; products help with parts of it.
- "Zero trust means no network controls." Networks still segment and limit blast radius; they just do not grant trust.
- "A VPN is zero trust." A VPN typically grants broad network access after one login, the opposite idea.

## Practice (answers below)

1. Add a rule to `zerotrust.py` that `build-bot` may only upload between 01:00 and 05:00 UTC. Where does it go?
2. An attacker steals a laptop that is logged into the VPN. What does zero trust add that limits the damage?
3. Why do short-lived credentials matter so much in zero trust?

:::recap
- Zero trust: **no implicit trust from network location**.
- **Verify explicitly, least privilege, assume breach.**
- Signed identity + freshness + replay protection + policy on **every request**; identity-aware proxies for people, mTLS for services, JIT for admins.
:::

:::note Answers
1. In `gateway`, after the policy check: compute the hour from `req['ts']` and return 403 if it is outside 1-5 for build-bot; context is part of the decision. 2. Every app still checks identity, MFA and device health per request; sessions are short; access is per app, not the whole network; anomalies are logged. 3. A stolen credential stops working soon, so the attacker's window is small, and there is no long-lived secret to rotate or forget.
:::

```quiz
? In zero trust, what does being on the internal network grant?
+ Nothing by itself
- Full access
- Read access
- Admin access
! Every request proves identity and permission.

? Which is NOT a zero trust principle?
+ Trust devices on the corporate network
- Verify explicitly
- Least privilege
- Assume breach
! That is the perimeter model it replaces.

? Why include a timestamp in a signed request?
+ So old or captured requests can be rejected
- To make the signature shorter
- For billing
- To pick a region
! Freshness and replay protection.
```
