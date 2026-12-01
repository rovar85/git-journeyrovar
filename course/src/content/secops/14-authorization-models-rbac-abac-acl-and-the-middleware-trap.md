---
track: secops
title: "Authorization models: RBAC, ABAC, ACL, and the middleware trap"
short: Authorization models
sub: Three ways to decide what a logged-in user may do, run side by side on the same requests, then the 2025 Next.js bug that let one header skip the only check: why authorization must not live in one layer.
---

:::goals
- explain RBAC, ABAC and ACLs and when each fits
- see how the same request gets different answers under each model
- keep OAuth scopes and authorization models apart
- explain the Next.js middleware bypass and design checks that survive one layer failing
:::

## 1. Three models

- **RBAC (role-based):** permissions belong to **roles** (viewer, editor, admin); users get roles. Simple to understand and audit; it gets coarse ("editor of what?") and roles multiply.
- **ABAC (attribute-based):** a **rule** over attributes of the user, the resource and the context: "HR staff may read confidential HR documents during office hours". Fine-grained and flexible; harder to test and explain.
- **ACL (access control list):** each **resource** lists who may do what, like sharing a document. Precise per item; hard to answer "what can Zoe access?" across millions of items.

Real systems mix them: roles for broad duties, attributes for sensitive data, and per-item sharing. (**ReBAC**, relationship-based, as in Google Zanzibar and tools like OpenFGA, generalises sharing: "editors of the folder can edit the files in it".) Policy engines such as **OPA** or **Cedar** keep the rules in one place.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > authz.py <<'EOF'
# Three authorisation models deciding the same questions, then a framework bug that skipped the check entirely.
docs = {"payroll.xlsx": {"dept": "HR", "class": "confidential", "owner": "meera"},
        "handbook.pdf": {"dept": "HR", "class": "internal", "owner": "meera"},
        "roadmap.doc": {"dept": "Eng", "class": "internal", "owner": "arjun"}}
users = {"meera": {"role": "editor", "dept": "HR"}, "arjun": {"role": "editor", "dept": "Eng"},
         "zoe": {"role": "viewer", "dept": "Eng"}, "admin": {"role": "admin", "dept": "IT"}}

# RBAC: permissions belong to roles; users get roles
ROLES = {"viewer": {"read"}, "editor": {"read", "edit"}, "admin": {"read", "edit", "delete"}}
def rbac(u, action, doc): return action in ROLES[users[u]["role"]]

# ABAC: a rule over attributes of the user, the resource and the request
def abac(u, action, doc, hour=11):
    usr, d = users[u], docs[doc]
    if d["class"] == "confidential": return usr["dept"] == d["dept"] and action == "read" and 9 <= hour < 18
    if action == "read": return True
    return action == "edit" and usr["dept"] == d["dept"]

# ACL: each resource lists who may do what (like sharing a document)
ACL = {"payroll.xlsx": {"meera": {"read", "edit"}}, "handbook.pdf": {"*": {"read"}, "meera": {"read", "edit"}},
       "roadmap.doc": {"arjun": {"read", "edit"}, "zoe": {"read"}}}
def acl(u, action, doc): return action in ACL[doc].get(u, set()) | ACL[doc].get("*", set())

print(f"{'request':28} RBAC   ABAC   ACL")
for u, a, d in [("zoe", "read", "payroll.xlsx"), ("arjun", "edit", "handbook.pdf"), ("meera", "edit", "payroll.xlsx"),
                ("admin", "read", "payroll.xlsx"), ("zoe", "read", "roadmap.doc")]:
    print(f"{u + ' ' + a + ' ' + d:28} {str(rbac(u, a, d)):6} {str(abac(u, a, d)):6} {acl(u, a, d)}")
print("ABAC at 22:00, meera reads payroll ->", abac("meera", "read", "payroll.xlsx", hour=22))

print("\nA middleware-only check, and a header that skips it (the shape of the 2025 Next.js bug)")
def middleware(req):
    if req["headers"].get("x-middleware-subrequest") == "middleware":   # meant for the framework's own internal calls
        return "skip"
    return "ok" if req["user"] == "admin" else "403"
def handler(req, check_again):
    if check_again and req["user"] != "admin": return "403 (handler checked too)"
    return "admin dashboard data"
for headers, again in [({}, False), ({"x-middleware-subrequest": "middleware"}, False), ({"x-middleware-subrequest": "middleware"}, True)]:
    req = {"user": "guest", "headers": headers}
    m = middleware(req)
    out = m if m == "403" else handler(req, again)
    print(f"  guest, header={bool(headers)!s:5}, handler re-checks={again!s:5} -> {out}")
EOF
python3 authz.py
```

Read the table: RBAC lets every editor edit everything, including another department's handbook; ABAC refused because of department and classification, and even refused the HR owner at 22:00; the ACL said yes to Meera only because the payroll file was shared with her. The admin role can read payroll under RBAC, which may or may not be what you want: the model shapes the answer.

## 2. Tokens are not authorization models

OAuth **scopes** in a token (`repo:read`) say what the **app** was allowed to do on the user's behalf. The service still decides, with its own model, whether **this user** may touch **this object**. A valid token with the right scope does not mean the user owns invoice 8 ([IDOR](#secops-5)).

## 3. The middleware trap (Next.js, March 2025)

Frameworks have **middleware**: code that runs before every route, ideal for "is this user logged in and allowed here?". In March 2025 a critical bug (CVE-2025-29927, CVSS 9.1) was disclosed in Next.js: an internal header, `x-middleware-subrequest`, meant to stop middleware running twice on the framework's own sub-requests, was also accepted from **outside**. Send it with a guessable value and the middleware, including the auth check, was **skipped**. Apps that checked authorization only in middleware were wide open; self-hosted apps were most exposed. The last part of the script shows the shape of it, and the fix that limits the damage: the handler checks again.

Lessons that apply to any framework:

- **Check authorization close to the data** (in the handler or data-access layer), not only at the edge. Middleware is a convenience layer, not the only wall.
- **Strip internal headers at the edge** (load balancer, CDN) so outsiders cannot send them.
- **Patch fast**, and watch how long vendors take: this one took about three weeks from report to fix, which drew criticism.
- Test **negative cases**: a guest asking for an admin page should get 403, with and without odd headers.

## Common misconceptions

- "RBAC is always enough." It cannot express "only your own department's confidential files" without exploding the number of roles.
- "If the token has the scope, the request is allowed." Scopes limit the app; object-level checks still decide for this user and this object.
- "Middleware auth protects every route." Only if the middleware always runs; one bypass and every route behind it is open.

## Practice (answers below)

1. Add a rule to `abac` so that admins may read confidential files only with a ticket number in the request.
2. Which model would you use for a document app where users share files with each other? Why?
3. List two changes that would have protected an app from the Next.js bypass even before the patch.

:::recap
- **RBAC** = roles, **ABAC** = rules over attributes, **ACL** = per-resource lists; real systems combine them.
- OAuth **scopes** limit the app; the service's own model decides for the user and object.
- Do not rely on **one layer** for authorization: re-check near the data, strip internal headers, patch fast.
:::

:::note Answers
1. `if d['class'] == 'confidential' and usr['role'] == 'admin': return action == 'read' and bool(request_ticket)`, passing the ticket in as a new argument. 2. ACLs or ReBAC: access follows explicit sharing of each item and relationships such as folder membership. 3. Re-checking authorization in each route handler or data layer, and stripping `x-middleware-subrequest` (and other internal headers) at the CDN or load balancer.
:::

```quiz
? Which model fits "HR staff may read confidential HR files only during office hours"?
+ ABAC
- RBAC
- ACL
- Basic auth
! It needs attributes of user, resource and time.

? What did the 2025 Next.js bug let attackers do?
+ Skip middleware, including auth checks, by sending an internal header
- Read the source code
- Crash the server
- Steal TLS keys
! x-middleware-subrequest bypassed middleware.

? A token with scope invoices:read is presented for someone else's invoice. What should happen?
+ The service still checks the user may access that invoice
- Allow it, the scope matches
- Ask the token issuer
- Return the invoice without amounts
! Scopes are not object-level authorization.
```
