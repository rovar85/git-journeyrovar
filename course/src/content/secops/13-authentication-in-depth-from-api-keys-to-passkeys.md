---
track: secops
title: "Authentication in depth: API keys, OAuth, OIDC, SSO and passkeys"
short: Passkeys and SSO
sub: The common ways systems prove who is calling, what each is good for, and how passkeys stop phishing: a key pair per site, a fresh challenge per login, and the site's address signed into every answer.
---

:::goals
- compare basic auth, API keys, sessions and bearer tokens
- tell OAuth 2 (delegated access) from OpenID Connect (identity) and SSO
- explain step by step how a passkey login works
- show why passkeys resist phishing, replay and server breaches
:::

## 1. Seven ways to say who you are

| Method | How it works | Use it for | Watch out |
| --- | --- | --- | --- |
| Basic auth | username:password in every request (base64, not encrypted) | quick internal tools over TLS | the password travels every time |
| API key | a long random key in a header, stored **hashed** with its scopes | server-to-server, developer APIs | long-lived; rotate, scope, never in front-end code |
| Session cookie | a random ID pointing to server-side state (often in Redis) | web apps | needs CSRF protection and secure cookie flags ([15](#secops-15)) |
| Bearer token / JWT | "whoever holds it gets in"; a JWT is a signed bearer token | APIs, microservices | short access tokens + refresh tokens; see [lesson 5](#secops-5) |
| OAuth 2 | the user lets an app act **on their behalf** with limited scopes, via an access token | "let this app read my GitHub repos" | it is delegation, not login |
| OpenID Connect | OAuth plus an **ID token** (a JWT about the user) | "Sign in with Google" | validate issuer, audience, expiry, signature |
| SSO (OIDC or SAML) | one identity provider logs you into many apps | companies: one login, MFA once, central off-boarding | the IdP becomes the crown jewels |

Passwords sit under most of these, and passwords get phished, reused and leaked. **MFA** helps, but codes and push prompts can be phished or approved by a tired user. **Passkeys** remove the shared secret altogether.

## 2. How a passkey works

A passkey is a **key pair created for one site**. The private key stays in your device's authenticator (phone, laptop, security key, or a password manager that syncs it); the site stores only the **public key**.

1. **Register:** the authenticator makes a new key pair for `shop.example` and gives the site the public key and a credential ID.
2. **Log in:** the site sends a random **challenge**. The browser builds client data containing the challenge **and the origin it is really on**, the authenticator asks for your fingerprint or PIN, and signs it.
3. The site checks: the challenge is one it issued and not used before; the origin is its own; the signature verifies with the stored public key.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > passkey.py <<'EOF'
# How passkeys work, in miniature: a key pair per site, a fresh challenge per login, and the site's
# address signed into every answer. Real passkeys use the WebAuthn standard; the ideas are the same.
import hashlib, json, os
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

class Authenticator:                       # your phone, laptop or security key; private keys never leave it
    def __init__(self): self.keys = {}
    def register(self, rp_id, user):
        key = Ed25519PrivateKey.generate(); cred_id = os.urandom(8).hex()
        self.keys[(rp_id, cred_id)] = key
        return cred_id, key.public_key()
    def sign_in(self, rp_id, origin, challenge, user_ok=True):
        if not user_ok: raise PermissionError("no fingerprint / PIN")
        cred_id, key = next((c, k) for (r, c), k in self.keys.items() if r == rp_id)   # only keys for THIS site
        client_data = json.dumps({"challenge": challenge, "origin": origin}).encode()
        return cred_id, client_data, key.sign(hashlib.sha256(client_data).digest())

class Website:                             # the "relying party"
    def __init__(self, rp_id): self.rp_id, self.creds, self.pending = rp_id, {}, set()
    def challenge(self):
        c = os.urandom(16).hex(); self.pending.add(c); return c
    def verify(self, cred_id, client_data, sig):
        data = json.loads(client_data)
        if data["challenge"] not in self.pending: return "rejected: unknown or reused challenge"
        self.pending.discard(data["challenge"])
        if data["origin"] != "https://" + self.rp_id: return f"rejected: signed for {data['origin']}"
        try: self.creds[cred_id].verify(sig, hashlib.sha256(client_data).digest())
        except (KeyError, InvalidSignature): return "rejected: bad signature"
        return "signed in"

phone, shop = Authenticator(), Website("shop.example")
cred_id, public_key = phone.register("shop.example", "asha")
shop.creds[cred_id] = public_key
print("the server stores only a public key:", public_key.public_bytes_raw().hex()[:24] + "...")

c = shop.challenge()
answer = phone.sign_in("shop.example", "https://shop.example", c)
print("1) normal login                  ->", shop.verify(*answer))
print("2) replay the same answer        ->", shop.verify(*answer))
c = shop.challenge()                                         # a look-alike page relays the real challenge...
relayed = phone.sign_in("shop.example", "https://shop-example.help", c)   # ...but the browser signs the REAL origin it is on
print("3) phishing page relays it       ->", shop.verify(*relayed))
fresh = phone.sign_in("shop.example", "https://shop.example", shop.challenge())
tampered = (fresh[0], fresh[1], bytes(64))
print("4) forged signature              ->", shop.verify(*tampered))
try: phone.sign_in("shop.example", "https://shop.example", shop.challenge(), user_ok=False)
except PermissionError as e: print("5) stolen phone, no fingerprint  ->", e)
EOF
python3 passkey.py
```

Each line is a property passwords do not have:

- **Server breach:** the database holds public keys; there is nothing to crack or reuse.
- **Replay:** a captured answer is useless; the challenge was single-use.
- **Phishing:** the look-alike site can relay the real challenge, but the browser signs the **look-alike's origin**, so the real site rejects it. The user cannot be tricked into signing for the wrong site.
- **Forgery:** without the private key, no valid signature.
- **Stolen device:** the authenticator still needs your fingerprint or PIN.

The real standard is **WebAuthn** (part of FIDO2); in code you use a library such as `py_webauthn` or SimpleWebAuthn on the server and `navigator.credentials.create/get` in the browser. Plan for **recovery**: users lose phones, so allow several passkeys per account and a careful fallback.

## Common misconceptions

- "OAuth is a login protocol." OAuth 2 delegates access; OpenID Connect adds the identity layer for login.
- "A JWT is encrypted." Usually it is only signed; anyone can read it.
- "Passkeys are just biometrics." The fingerprint only unlocks the private key on your device; the site never receives it.

## Practice (answers below)

1. In `passkey.py`, register a second passkey for asha (a laptop) and log in with it. What does the server need to store?
2. Why can an attacker who phishes a 6-digit code still log in, but not with a passkey?
3. A company wants one login for 40 internal tools with MFA and instant off-boarding. What do you propose?

:::recap
- API keys for services (hashed, scoped), sessions for web apps, short-lived bearer tokens for APIs.
- **OAuth 2** delegates access; **OIDC** adds identity; **SSO** centralises login.
- A **passkey** is a per-site key pair: challenge, origin and signature make it resistant to **phishing, replay and breaches**.
:::

:::note Answers
1. Another credential ID with its public key for the same user; a user can have many passkeys, one per authenticator. 2. The code is not tied to the site, so a fake site can pass it on within its lifetime; a passkey signature includes the real origin, which the genuine site checks. 3. SSO through an identity provider (OIDC or SAML) with phishing-resistant MFA (passkeys or security keys) and automated deprovisioning (SCIM).
:::

```quiz
? What does a website store for a passkey?
+ A public key and a credential ID
- The user's fingerprint
- The private key
- A hashed password
! The private key never leaves the authenticator.

? Why does a passkey fail on a look-alike phishing site?
+ The signed data includes the origin the browser is actually on
- Phishing sites cannot use HTTPS
- The fingerprint is different
- Passkeys expire every minute
! The real site rejects answers signed for another origin.

? Which protocol adds an ID token for "Sign in with..."?
+ OpenID Connect
- OAuth 2 alone
- Basic auth
- CORS
! OIDC is the identity layer on OAuth 2.
```
