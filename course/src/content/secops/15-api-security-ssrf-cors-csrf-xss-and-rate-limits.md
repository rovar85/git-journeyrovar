---
track: secops
title: "API security: SSRF, CORS, CSRF, XSS and rate limits"
short: API security
sub: Seven defences for the doors into your system: rate limiting with a token bucket, what CORS really protects, CSRF and SameSite cookies, the three kinds of XSS and CSP, and SSRF with the cloud-metadata attack behind a major bank breach.
---

:::goals
- rate-limit an endpoint with a token bucket
- explain what CORS does and does not protect, and how CSRF is stopped
- tell stored, reflected and DOM XSS apart and fix them
- prevent SSRF with allow-lists, address checks and IMDSv2
:::

## 1. Rate limits, CORS and CSRF

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > browser_rules.py <<'EOF'
# What the browser enforces for you, and what it does not: CORS, SameSite cookies, CSRF tokens; then a rate limiter.
import hmac, hashlib, time

def cors_read_allowed(page_origin, api_origin, allow_origin_header):
    """Can JavaScript on page_origin READ the response from api_origin? (The request itself may still be sent.)"""
    return page_origin == api_origin or allow_origin_header in (page_origin, "*")

print("CORS: may the page's script read the API's answer?")
for page, header in [("https://shop.example", None), ("https://evil.example", None), ("https://evil.example", "https://shop.example"), ("https://partner.example", "https://partner.example")]:
    print(f"  page {page:26} API sends Access-Control-Allow-Origin={str(header):26} -> {cors_read_allowed(page, 'https://shop.example', header)}")
print("  note: CORS protects the READ. A plain form POST from evil.example is still SENT with cookies unless something else stops it.")

SECRET = b"server-side-secret"
def csrf_token(session_id): return hmac.new(SECRET, session_id.encode(), hashlib.sha256).hexdigest()[:20]
def bank_transfer(request):
    cookie_sent = request["samesite"] == "None" or request["from_site"] == "bank.example"   # Lax/Strict: no cookie on cross-site POST
    if not cookie_sent: return "rejected: not logged in (SameSite kept the cookie back)"
    if request.get("token") != csrf_token(request["session"]): return "rejected: missing or wrong CSRF token"
    return "transfer done"
print("\nCSRF: a hidden form on evil.example posts to bank.example/transfer")
for samesite, token in [("None", None), ("Lax", None), ("None", csrf_token("sess-42"))]:
    r = {"from_site": "evil.example", "samesite": samesite, "session": "sess-42", "token": token}
    label = "attacker somehow has the token" if token else "no token"
    print(f"  cookie SameSite={samesite:4} {label:30} -> {bank_transfer(r)}")
print("  the real page:", bank_transfer({"from_site": "bank.example", "samesite": "Lax", "session": "sess-42", "token": csrf_token("sess-42")}))

class TokenBucket:                         # each client may burst up to `size`, refilled at `rate` per second
    def __init__(self, size, rate): self.size, self.rate, self.tokens, self.t = size, rate, size, 0.0
    def allow(self, now):
        self.tokens = min(self.size, self.tokens + (now - self.t) * self.rate); self.t = now
        if self.tokens >= 1: self.tokens -= 1; return True
        return False
print("\nRate limit /login: 5 attempts burst, 1 more every 10 s, per account")
b = TokenBucket(size=5, rate=0.1); res = []
for i in range(12): res.append("ok" if b.allow(now=i * 0.5) else "429")
print("  12 guesses in 6 s:", " ".join(res))
print("  after waiting 30 s:", "ok" if b.allow(now=36) else "429", "ok" if b.allow(now=36) else "429", "ok" if b.allow(now=36) else "429", "ok" if b.allow(now=36) else "429")
EOF
python3 browser_rules.py
```

- **Rate limiting** per user, per IP and per endpoint (tighter on `/login` and password reset) stops brute force and protects capacity; return **429** with a `Retry-After`. A token bucket allows short bursts and a steady rate. At the edge add a WAF and DDoS protection.
- **CORS** is a browser rule about whether a page's script may **read** a response from another origin. It is not an access control on your API: `curl` ignores it, and a plain form POST is still **sent**. Never reflect any origin with credentials allowed; list the exact origins you trust.
- **CSRF** is a malicious page making the victim's browser send a request with their cookies. Stop it with **SameSite=Lax or Strict** cookies (the default in modern browsers for many cases, but set it explicitly) plus **CSRF tokens** for state-changing forms, and by not using GET for changes. Token-based APIs (Authorization header, no cookies) are not exposed to CSRF in the same way.

Also on the API checklist: validate input with a schema, use parameterised queries ([lesson 4](#secops-4)), keep admin and internal APIs on a private network or behind an identity-aware proxy ([zero trust](#secops-17)), and send security headers.

## 2. XSS, the three kinds

- **Stored:** the script is saved (a comment, a profile name) and runs for every visitor.
- **Reflected:** the script is in a link (`?q=<script>...`) and the server echoes it into the page.
- **DOM-based:** the browser's own JavaScript puts untrusted data into the page (`innerHTML = location.hash`), no server involved.

The prize is usually the **session**: a stolen session token lets an attacker act as the user even if they used MFA to log in. Fixes: **escape by default** (React's `{text}`, Jinja2 autoescape), avoid `innerHTML` and `dangerouslySetInnerHTML`, sanitise any HTML you must allow (DOMPurify), mark cookies **HttpOnly**, and add a **Content Security Policy** so injected scripts do not run. Scanners and AI-assisted pen-testing find many cases; untrusted data can arrive through surprising paths (file names, headers, a PDF's title).

## 3. SSRF: making the server fetch for you

**Server-side request forgery** abuses features like "preview this link", "import from URL", "fetch avatar" or webhooks. The server makes the request, from **inside** the network, so it can reach what the attacker cannot: admin panels on localhost, internal services, and the cloud **metadata endpoint** at `169.254.169.254`, which hands out the server role's credentials. In 2019 an attacker used SSRF through a misconfigured web application firewall at Capital One to get role credentials from metadata and copy data on about 100 million customers.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > ssrf.py <<'EOF'
# Server-side request forgery: a "fetch this URL for me" feature, a naive filter, and a filter that checks
# where the name really points. Nothing is fetched here; we only decide whether we WOULD fetch.
import ipaddress, socket, urllib.parse

FAKE_DNS = {"cdn.example.com": "93.184.215.14", "metadata.attacker.example": "169.254.169.254",
            "img.partner.example": "10.0.0.5"}           # an allowed name whose DNS was changed to point inside
def resolve(host):
    if host in FAKE_DNS: return FAKE_DNS[host]
    return socket.inet_ntoa(socket.inet_aton(host))               # also accepts odd forms like 2130706433 or 0x7f.1

def naive_ok(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    return not (host in ("localhost", "169.254.169.254") or host.startswith(("127.", "10.", "192.168.")))

ALLOWED_HOSTS = {"cdn.example.com", "img.partner.example"}
def safe_ok(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https": return "no: only https"
    if u.hostname not in ALLOWED_HOSTS: return "no: host not on the allow-list"
    ip = ipaddress.ip_address(resolve(u.hostname))
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
        return f"no: resolves to internal address {ip}"
    return f"yes (pin the connection to {ip}, do not follow redirects)"

urls = ["https://cdn.example.com/avatar.png",
        "https://169.254.169.254/latest/meta-data/iam/",
        "https://2130706433/admin",                         # 127.0.0.1 written as one number
        "https://0x7f.1/admin",                             # 127.0.0.1 in hex shorthand
        "https://metadata.attacker.example/latest/",        # a harmless-looking name for the metadata address
        "https://img.partner.example/logo.png",             # allowed name, but it now points inside
        "file:///etc/passwd"]
print(f"{'url':50} naive  safe")
for url in urls:
    host = urllib.parse.urlsplit(url).hostname
    where = resolve(host) if host else "-"
    print(f"{url[:48]:50} {'fetch' if naive_ok(url) else 'block':6} {safe_ok(url)}  [{host} -> {where}]")
EOF
python3 ssrf.py
```

The naive filter blocked only the obvious address. `2130706433` and `0x7f.1` are both 127.0.0.1; an attacker-controlled name can resolve to the metadata address; and even an allowed partner name can be re-pointed inside. Defences, strongest first:

1. **Do not take a URL from the user** if you can avoid it (let them pick from a list, upload the file instead).
2. **Allow-list** hosts and schemes (`https` only, no `file:`, `gopher:`).
3. **Resolve, then check the IP** is public; connect to **that** IP (so DNS cannot change between check and use) and do not follow redirects blindly.
4. Run fetchers in an **isolated network** with egress rules, and give the server role **least privilege**.
5. On AWS require **IMDSv2** (session token, hop limit 1), which blocks most SSRF access to metadata.

## Common misconceptions

- "CORS protects my API from other websites." It only stops browsers from letting scripts read responses; requests still arrive.
- "Blocking 127.0.0.1 and 169.254.169.254 by string stops SSRF." Alternate encodings, DNS and redirects get around string checks.
- "Input validation alone fixes XSS." Output encoding in the right context is the reliable fix; CSP is the safety net.

## Practice (answers below)

1. Change the token bucket to allow 3 attempts and 1 more every 60 s. How many of the 12 guesses succeed?
2. Why must the safe SSRF fetcher connect to the IP it checked rather than the hostname?
3. Name the XSS type: a search page puts `location.hash` into `innerHTML`.

:::recap
- **Rate limit** per user, IP and endpoint; return 429.
- **CORS** controls reads by browser scripts, not access; stop **CSRF** with SameSite cookies and tokens.
- **XSS** (stored, reflected, DOM): escape output, avoid innerHTML, HttpOnly cookies, CSP.
- **SSRF**: avoid user URLs, allow-list, resolve and check IPs, isolate fetchers, **IMDSv2**.
:::

:::note Answers
1. 3: the bucket starts with 3 tokens and refills only 0.1 token in the 6 seconds. 2. Otherwise DNS can return a public address for the check and an internal one for the real connection (DNS rebinding). 3. DOM-based XSS: the browser's own script writes untrusted data into the page.
:::

```quiz
? What does CORS control?
+ Whether a browser lets a page's script read a cross-origin response
- Whether the server receives the request
- Who may log in
- The rate of requests
! It is a browser read rule, not API access control.

? Why is 169.254.169.254 a favourite SSRF target in the cloud?
+ It is the metadata service that can return the server role's credentials
- It is the load balancer
- It is a DNS server
- It hosts the admin panel
! IMDSv2 and least privilege reduce the damage.

? Which cookie setting stops most CSRF?
+ SameSite=Lax or Strict
- HttpOnly
- Max-Age
- Path=/
! Cross-site POSTs then go without the session cookie.
```
