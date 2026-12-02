#!/usr/bin/env python3
"""Assemble the single-page course from src/ pieces into index.html.

Chapters 1-14 (AI) and 15-26 (Python) are hand-written HTML. Every other track is written as
markdown lessons in src/content/<track>/NN-slug.md (see tools/mdconv.py) and converted here.
"""
import glob, html, json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "tools"))
import mdconv
import gen_roundups

src = os.path.join(here, "src")
rd = lambda p: open(os.path.join(src, p), encoding="utf-8").read()
tracks = json.loads(rd("tracks.json"))
EXCLUDE = set(x for x in os.environ.get("COURSE_EXCLUDE", "").split(",") if x)      # tracks left out of a public site build
OUT = os.environ.get("COURSE_OUT") or os.path.join(here, "index.html")
SITE_JSON = os.environ.get("COURSE_SITE", "")                                        # public site settings, exposed as window.SITE
studymaps = json.loads(rd("study/maps.json"))
gen_roundups.generate(tracks, studymaps, os.path.join(src, "content"))
tracks = [t for t in tracks if t["id"] not in EXCLUDE]
studymaps = {k: v for k, v in studymaps.items() if k not in EXCLUDE}
track_by_id = {t["id"]: t for t in tracks}

fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@700;800;900'
         '&family=Red+Hat+Mono:wght@400;600&family=Red+Hat+Text:ital,wght@0,400;0,500;0,700;1,400&display=swap" rel="stylesheet">')

def expand(text):
    def sub(m):
        return html.escape(open(os.path.join(here, m.group(1)), encoding="utf-8").read().rstrip("\n"), quote=False)
    return re.sub(r"<!--include:(.+?)-->", sub, text)

# ---- chapters -----------------------------------------------------------
chapter_html = []
counts = {t["id"]: 0 for t in tracks}

legacy = sorted(glob.glob(os.path.join(src, "ch[0-9][0-9].html")))
for path in legacy:
    num = int(re.search(r"ch(\d\d)\.html", path).group(1))
    track = "ai" if num <= 14 else "python"
    if track in EXCLUDE: continue
    counts[track] += 1
    text = expand(open(path, encoding="utf-8").read())
    text = re.sub(r'<section class="chapter" id="(ch\d+)"', rf'<section class="chapter" id="\1" data-track="{track}" data-n="{counts[track]}"', text, count=1)
    chapter_html.append((track, counts[track], text))

for t in tracks:
    files = sorted(glob.glob(os.path.join(src, "content", t["id"], "[0-9][0-9]-*.md")))
    for f in files:
        n = int(os.path.basename(f).split("-")[0])
        counts[t["id"]] = max(counts[t["id"]], n)
        chapter_html.append((t["id"], n, mdconv.convert(f, t["id"], t["name"], n)))

order = {t["id"]: i for i, t in enumerate(tracks)}
# AI chapters keep their original order, python next; other tracks in tracks.json order
chapter_html.sort(key=lambda x: (0 if x[0] == "ai" else 1 if x[0] == "python" else 2 + order[x[0]], x[1]))
for t in tracks:
    t["count"] = sum(1 for c in chapter_html if c[0] == t["id"])

# ---- page ---------------------------------------------------------------
out = ['<meta charset="utf-8">', "<title>Agent School</title>", fonts,
       "<style>\n/* Layout concept: a classroom. Whiteboard in light mode, blackboard in dark mode. */\n" + rd("style.css") + "</style>",
       rd("shell.html")]
# Lessons are shipped as data and turned into page elements only when their track is opened: building all of them up front
# took over a minute on a phone. Each section keeps a light stub (title, track, quiz id) so progress, navigation and links work.
BODIES, PREQ = {}, {}
def lazify(html_text):
    m = re.match(r'(<section class="chapter" id="([a-z]+-\d+)"[^>]*>)(<header class="chapter-head">.*?</header>)(.*)</section>\s*$', html_text, re.S)
    if not m: return html_text                                # the hand-written legacy chapters stay as they are
    open_tag, lid, head, body = m.groups()
    q = re.search(r'<script type="application/json" class="quizdata" data-for="[^"]+">(.*?)</script>', body, re.S)
    if q:
        PREQ[lid] = json.loads(q.group(1)); body = body[:q.start()] + body[q.end():]
    BODIES[lid] = body
    stub_quiz = f'<div class="quiz" data-quiz="{lid}" data-stub="1" hidden></div>' if '<div class="quiz"' in body else ""
    return open_tag + head + '<div class="lazybody"></div>' + stub_quiz + "</section>"
out += [lazify(c[2]) for c in chapter_html]
out.append(rd("tail.html"))
out.append('<script type="application/json" id="lessonbodies">' + json.dumps(BODIES, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\u0021--") + "</script>")
subprocess.run([sys.executable, os.path.join(here, "gen_traces.py")], check=True, stdout=subprocess.DEVNULL, env=dict(os.environ, PYTHONHASHSEED="0"))   # fixed seed: sets print in the same order every build
import glossary
out.append("<script>window.CMDREF=" + json.dumps(list(glossary.GLOSSARY.values()), ensure_ascii=False).replace("</", "<\\/") + ";</script>")
out.append("<script>window.STUDYMAPS=" + json.dumps(studymaps, ensure_ascii=False).replace("</", "<\\/") + ";</script>")
out.append("<script>window.TRACES=" + rd("traces.json") + ";window.TRACKS=" + json.dumps(tracks) + ";</script>")
sys.path.insert(0, src); import motion
out.append("<script>window.SCENES=" + json.dumps(motion.SCENES).replace("</", "<\\/") + ";window.SCENEKIND=" + json.dumps(motion.KIND) + ";</script>")
if SITE_JSON: out.append("<script>window.SITE=" + SITE_JSON.replace("</", "<\\/") + ";</script>")
out.append("<script>\n" + rd("common.js") + "\n</script>")
out.append("<script>Object.assign(window.Q, " + json.dumps(PREQ, ensure_ascii=False).replace("</", "<\\/") + ");</script>")
for j in sorted(glob.glob(os.path.join(src, "js", "ch[0-9][0-9].js"))) + sorted(glob.glob(os.path.join(src, "js", "w_*.js"))):
    out.append("<script>\n(function(){\n\"use strict\";\nvar $=H.$,$$=H.$$,esc=H.esc;\n" + open(j, encoding="utf-8").read() + "\n})();\n</script>")
out.append("<script>H.init();</script>")
open(OUT, "w", encoding="utf-8").write("\n".join(out))
if mdconv.MISSING: print("commands without a glossary entry:", ", ".join(sorted(mdconv.MISSING)), file=sys.stderr)
print("built", len(chapter_html), "lessons;", {t["id"]: t["count"] for t in tracks if t["count"]})
