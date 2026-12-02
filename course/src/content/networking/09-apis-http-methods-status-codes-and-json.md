---
track: networking
title: "APIs: HTTP methods, status codes and JSON"
short: APIs and HTTP
sub: What an API is, the HTTP methods and status codes you will see every day, and a small working API you call with curl: list, read, create, delete, missing login, bad JSON and validation errors.
---

:::goals
- explain what an API is and what REST means in practice
- use GET, POST, PUT/PATCH and DELETE correctly
- read status codes and know which side is at fault
- call an API with curl, headers, a token and a JSON body
:::

## 1. An API is a menu for programs

A website is made for people; an **API** (application programming interface) is made for programs. The app on your phone asks an API "give me my orders" and gets back **JSON** ([data formats](#start-6)), not a web page. Almost everything you will run, cloud platforms, Kubernetes, CI tools, AI models, is controlled through an API over **HTTP** ([lesson 8](#networking-8)).

A **REST**-style API names **resources** with URLs (`/tasks`, `/tasks/2`) and uses the HTTP **method** to say what to do with them:

| Method | Meaning | Example |
| --- | --- | --- |
| GET | read (never changes anything) | `GET /tasks`, `GET /tasks/2` |
| POST | create | `POST /tasks` with a JSON body |
| PUT / PATCH | replace / change part of | `PATCH /tasks/2` with `{"done": true}` |
| DELETE | remove | `DELETE /tasks/2` |

## 2. Status codes: who is at fault

| Range | Meaning | Common ones |
| --- | --- | --- |
| **2xx** | it worked | 200 OK, 201 Created, 204 No Content |
| **3xx** | look elsewhere | 301/302 redirect, 304 not modified |
| **4xx** | **the caller** made a mistake | 400 bad request, 401 not logged in, 403 not allowed, 404 not found, 409 conflict, 422 invalid data, 429 too many requests |
| **5xx** | **the server** failed | 500 error, 501 not implemented, 502 bad gateway, 503 unavailable, 504 gateway timeout |

On call, this split is the first clue: a spike of 5xx means our service is broken; a spike of 4xx often means a client or a release sends bad requests.

## 3. A real API, called with curl

The server below is a few lines of standard Python. It runs in the background while `curl` calls it; `-w` prints the status code after each answer.

```run
mkdir -p ~/lab/api && cd ~/lab/api
cat > api.py <<'EOF'
# A tiny JSON API with only the standard library: list, read, create and delete "tasks".
# Real projects use a framework such as FastAPI or Flask, but the HTTP underneath is exactly this.
import json, re
from http.server import BaseHTTPRequestHandler, HTTPServer

TASKS = {1: {"id": 1, "title": "Learn HTTP", "done": False}}
TOKEN = "demo-token"                                   # in real life: a secret from the environment

class API(BaseHTTPRequestHandler):
    def send(self, code, body=None):
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(code)
        if body is not None: self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def task_id(self):
        m = re.fullmatch(r"/tasks/(\d+)", self.path); return int(m.group(1)) if m else None
    def do_GET(self):
        if self.path == "/tasks": return self.send(200, list(TASKS.values()))
        tid = self.task_id()
        if tid in TASKS: return self.send(200, TASKS[tid])
        self.send(404, {"error": "no such task"})
    def do_POST(self):
        if self.path != "/tasks": return self.send(404, {"error": "not found"})
        if self.headers.get("Authorization") != f"Bearer {TOKEN}": return self.send(401, {"error": "log in first"})
        try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError: return self.send(400, {"error": "body is not valid JSON"})
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            return self.send(422, {"error": "title is required"})
        tid = max(TASKS) + 1; TASKS[tid] = {"id": tid, "title": data["title"], "done": False}
        self.send(201, TASKS[tid])
    def do_DELETE(self):
        if self.headers.get("Authorization") != f"Bearer {TOKEN}": return self.send(401, {"error": "log in first"})
        tid = self.task_id()
        if tid not in TASKS: return self.send(404, {"error": "no such task"})
        del TASKS[tid]; self.send(204)
    def log_message(self, *a): pass                     # keep the terminal quiet

HTTPServer(("127.0.0.1", 8765), API).serve_forever()
EOF
python3 api.py & sleep 1
curl -s -w ' -> %{http_code}\n' http://127.0.0.1:8765/tasks
curl -s -w ' -> %{http_code}\n' http://127.0.0.1:8765/tasks/7
curl -s -w ' -> %{http_code}\n' -X POST http://127.0.0.1:8765/tasks -d '{"title": "Write an API"}'
curl -s -w ' -> %{http_code}\n' -X POST http://127.0.0.1:8765/tasks -H "Authorization: Bearer demo-token" -d '{"title": "Write an API"}'
curl -s -w ' -> %{http_code}\n' -X POST http://127.0.0.1:8765/tasks -H "Authorization: Bearer demo-token" -d '{"title": '
curl -s -w ' -> %{http_code}\n' -X POST http://127.0.0.1:8765/tasks -H "Authorization: Bearer demo-token" -d '{"title": ""}'
curl -s -w ' -> %{http_code}\n' -X DELETE http://127.0.0.1:8765/tasks/1 -H "Authorization: Bearer demo-token"
curl -s -w ' -> %{http_code}\n' http://127.0.0.1:8765/tasks
curl -s -o /dev/null -w 'PUT -> %{http_code}\n' -X PUT http://127.0.0.1:8765/tasks/2
kill %1
```

Each line is a different outcome: **200** with the list; **404** for a task that does not exist; **401** because the create had no token; **201 Created** with the new task once the token is sent; **400** for broken JSON; **422** for JSON that is valid but has an empty title; **204** for a delete (success, nothing to send back); and **501** for a method this server does not implement.

## 4. Habits for working with APIs

- Read the API's documentation (often an **OpenAPI** page you can try in the browser).
- Send `Content-Type: application/json` with JSON bodies; check the status code before reading the body.
- Keep tokens out of scripts and shell history: use environment variables ([secrets](#secops-6)).
- Retry only on **5xx and 429**, with growing waits; never blindly retry a 4xx.
- In code, Python's `requests` or `httpx` does what curl does: `requests.get(url, headers={...}, timeout=5).json()`.

Securing APIs (rate limits, CORS, CSRF, SSRF) is in [API security](#secops-15).

## Common misconceptions

- "GET and POST are interchangeable." GET must never change data; crawlers, caches and prefetching assume that.
- "A 4xx means the server is broken." 4xx means the request was wrong; 5xx means the server failed.
- "An API needs a big framework." The framework helps, but underneath it is HTTP requests and JSON responses.

## Practice (answers below)

1. Add `PATCH /tasks/<id>` to `api.py` that sets `done` from the JSON body. Which status codes should it return?
2. Your dashboard shows a jump in 503s after a deploy. Whose problem is it, and what do you check?
3. Write the curl command to create a task with a token stored in `$TOKEN`.

:::recap
- An **API** is a menu for programs: resources as URLs, **methods** say what to do.
- **2xx** worked, **4xx** the caller is wrong, **5xx** the server failed.
- curl with `-X`, `-H` and `-d` exercises any API; keep tokens in environment variables.
:::

:::note Answers
1. 200 with the updated task, 404 if the id does not exist, 401 without a token, 400 for broken JSON, 422 if `done` is not true/false. 2. The server side: 503 means unavailable, often no healthy instances behind the load balancer; check health checks, pods or instances, and roll back if the deploy caused it. 3. `curl -X POST http://127.0.0.1:8765/tasks -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"title": "x"}'`.
:::

```quiz
? Which method should never change data?
+ GET
- POST
- DELETE
- PATCH
! Reads must be safe to repeat.

? What does 401 mean?
+ The caller is not authenticated (no or bad login)
- The server crashed
- The resource was created
- Too many requests
! 403 is logged in but not allowed.

? A response of 201 means:
+ A new resource was created
- Nothing to return
- Redirect
- Server error
! POST success usually returns 201.
```
