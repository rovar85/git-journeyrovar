"""Animated track scenes: one small SVG per kind of track, animated with CSS classes from style.css (mv-*).
Used by build.py (the app, window.SCENES) and build_site.py (static track pages). Decorative only: aria-hidden."""

KIND = {
    "start": "terminal", "linux": "terminal", "windows": "terminal", "reference": "terminal",
    "networking": "network", "git": "git", "docker": "containers", "kubernetes": "pods", "scenarios": "pods",
    "jenkins": "pipeline", "ansible": "pipeline", "capstone": "pipeline",
    "terraform": "cloud", "cloud": "cloud", "aws": "cloud", "cloudsenior": "cloud",
    "monitoring": "chart", "secops": "shield", "aisec": "shield",
    "dataeng": "data", "sqlprac": "data", "systems": "data", "sysdesign": "network",
    "ai": "neural", "aibasics": "neural", "aideep": "neural", "aifield": "neural", "aiinfra": "neural", "lectures": "neural",
    "python": "code", "dsa": "code",
    "qbank": "cards", "aibank": "cards", "seniorqa": "cards",
}

def _svg(body, label=""):
    return ('<div class="scene" aria-hidden="true"><svg viewBox="0 0 640 150" preserveAspectRatio="xMidYMid meet" '
            'xmlns="http://www.w3.org/2000/svg">' + body + "</svg></div>")

def terminal():
    lines = ["$ whoami", "student", "$ ls -l ~/lab", "notes.txt  app.py  logs/", "$ grep ERROR logs/app.log", "09:31 ERROR disk full"]
    t = '<rect x="120" y="8" width="400" height="134" rx="12" class="mv-panel"/><circle cx="140" cy="24" r="5" class="mv-bad"/><circle cx="156" cy="24" r="5" class="mv-sun"/><circle cx="172" cy="24" r="5" class="mv-good"/>'
    for i, s in enumerate(lines):
        cls = "mv-cmd" if s.startswith("$") else "mv-out"
        t += f'<text x="140" y="{52 + i * 16}" class="mv-mono {cls} mv-type" style="animation-delay:{i * 0.7:.1f}s">{s}</text>'
    t += '<rect x="140" y="138" width="9" height="3" class="mv-accent mv-blink"/>'
    return _svg(t)

def network():
    nodes = [(90, 75), (230, 35), (230, 115), (390, 75), (540, 40), (540, 112)]
    links = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5)]
    t = ""
    for a, b in links:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        t += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="mv-link"/>'
    for i, (a, b) in enumerate([(0, 1), (1, 3), (3, 4), (0, 2), (2, 3), (3, 5)]):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        t += (f'<circle r="5" class="mv-sun"><animateMotion dur="2.4s" begin="{i * 0.4:.1f}s" repeatCount="indefinite" '
              f'path="M{x1},{y1} L{x2},{y2}"/></circle>')
    for i, (x, y) in enumerate(nodes):
        t += f'<rect x="{x - 18}" y="{y - 14}" width="36" height="28" rx="6" class="mv-node mv-pulse" style="animation-delay:{i * 0.3:.1f}s"/>'
    return _svg(t)

def git():
    t = '<line x1="60" y1="95" x2="580" y2="95" class="mv-link mv-draw"/>'
    t += '<path d="M200 95 C240 95 240 45 280 45 L420 45 C460 45 460 95 500 95" class="mv-branch mv-draw" style="animation-delay:.8s"/>'
    for i, x in enumerate([80, 140, 200, 340, 500, 560]):
        t += f'<circle cx="{x}" cy="95" r="9" class="mv-commit mv-pop" style="animation-delay:{i * 0.45:.2f}s"/>'
    for i, x in enumerate([300, 360]):
        t += f'<circle cx="{x}" cy="45" r="9" class="mv-commit2 mv-pop" style="animation-delay:{1.2 + i * 0.5:.2f}s"/>'
    t += '<text x="440" y="30" class="mv-mono mv-out mv-type" style="animation-delay:2.4s">merge feature</text>'
    return _svg(t)

def containers():
    t = '<path d="M150 125 L490 125 L460 145 L180 145 Z" class="mv-panel"/>'
    cols = ["mv-accent", "mv-sun", "mv-good", "mv-note"]
    k = 0
    for row in range(2):
        for col in range(5):
            x, y = 175 + col * 60, 95 - row * 30
            t += f'<rect x="{x}" y="{y}" width="54" height="26" rx="3" class="{cols[(row + col) % 4]} mv-drop" style="animation-delay:{k * 0.25:.2f}s"/>'
            k += 1
    return _svg(t)

def pods():
    t = ""
    xs = [140, 230, 320, 410, 500]
    for i, x in enumerate(xs):
        cls = "mv-pod-dies" if i == 2 else "mv-pod"
        t += f'<polygon points="{x},45 {x + 30},62 {x + 30},96 {x},113 {x - 30},96 {x - 30},62" class="{cls}" style="animation-delay:{i * 0.2:.1f}s"/>'
    t += '<polygon points="320,45 350,62 350,96 320,113 290,96 290,62" class="mv-pod-new"/>'
    t += '<text x="320" y="138" text-anchor="middle" class="mv-mono mv-out mv-replace">replaced automatically</text>'
    return _svg(t)

def pipeline():
    names = ["build", "test", "scan", "deploy"]
    t = '<line x1="90" y1="75" x2="560" y2="75" class="mv-link"/>'
    t += '<line x1="90" y1="75" x2="560" y2="75" class="mv-flow"/>'
    for i, n in enumerate(names):
        x = 110 + i * 140
        t += f'<rect x="{x - 50}" y="50" width="100" height="50" rx="10" class="mv-stage" style="animation-delay:{i * 0.8:.1f}s"/>'
        t += f'<text x="{x}" y="80" text-anchor="middle" class="mv-mono mv-label">{n}</text>'
        t += f'<path d="M{x - 8} 116 l6 6 l12 -14" class="mv-check" style="animation-delay:{i * 0.8 + 0.4:.1f}s"/>'
    return _svg(t)

def cloud():
    t = ('<path d="M220 70 C200 70 190 50 210 40 C215 15 255 10 270 30 C285 5 340 10 345 40 C380 35 395 65 370 75 Z" '
         'class="mv-cloud mv-float" transform="translate(40 0)"/>')
    for i, x in enumerate([200, 270, 340, 410]):
        t += f'<rect x="{x}" y="100" width="44" height="40" rx="5" class="mv-node mv-rise" style="animation-delay:{i * 0.4:.1f}s"/>'
        t += f'<line x1="{x + 8}" y1="112" x2="{x + 36}" y2="112" class="mv-link mv-rise" style="animation-delay:{i * 0.4:.1f}s"/>'
        t += f'<line x1="{x + 22}" y1="100" x2="{x + 22}" y2="76" class="mv-flow" style="animation-delay:{i * 0.4:.1f}s"/>'
    return _svg(t)

def chart():
    t = '<line x1="80" y1="125" x2="580" y2="125" class="mv-link"/><line x1="80" y1="40" x2="580" y2="40" class="mv-threshold"/>'
    t += '<polyline points="80,105 140,100 200,108 260,96 320,102 380,95 420,60 450,30 480,92 540,98 580,94" class="mv-line mv-draw"/>'
    t += '<circle cx="450" cy="30" r="8" class="mv-bad mv-alert"/>'
    t += '<text x="470" y="25" class="mv-mono mv-alerttext">alert firing</text>'
    return _svg(t)

def shield():
    t = '<path d="M320 18 L380 40 L376 92 C370 118 345 134 320 142 C295 134 270 118 264 92 L260 40 Z" class="mv-shield mv-pulse"/>'
    t += '<path d="M298 80 l16 16 l30 -34" class="mv-check" style="animation-delay:.6s"/>'
    for i, y in enumerate([40, 75, 110]):
        t += (f'<circle r="6" class="mv-bad"><animateMotion dur="2.2s" begin="{i * 0.6:.1f}s" repeatCount="indefinite" '
              f'keyPoints="0;1" keyTimes="0;1" path="M80,{y} L250,{y}"/></circle>')
        t += (f'<circle r="6" class="mv-good"><animateMotion dur="2.2s" begin="{i * 0.6 + 0.3:.1f}s" repeatCount="indefinite" '
              f'path="M390,{y} L560,{y}"/></circle>')
    return _svg(t)

def data():
    t = '<path d="M90 30 L250 30 L200 85 L140 85 Z" class="mv-panel"/>'
    t += '<ellipse cx="470" cy="45" rx="70" ry="16" class="mv-cloud"/><path d="M400 45 L400 115 C400 135 540 135 540 115 L540 45" class="mv-cloud"/>'
    t += '<line x1="170" y1="85" x2="170" y2="110" class="mv-flow"/><line x1="170" y1="110" x2="400" y2="110" class="mv-flow"/>'
    for i in range(5):
        t += (f'<rect width="18" height="10" rx="2" class="mv-sun"><animateMotion dur="3s" begin="{i * 0.6:.1f}s" repeatCount="indefinite" '
              f'path="M160,35 L160,100 L390,100"/></rect>')
    for i, y in enumerate([70, 88, 106]):
        t += f'<line x1="420" y1="{y}" x2="520" y2="{y}" class="mv-link mv-rise" style="animation-delay:{i * 0.5:.1f}s"/>'
    return _svg(t)

def neural():
    layers = [[40, 75, 110], [25, 60, 90, 125], [40, 75, 110], [75]]
    xs = [140, 260, 380, 500]
    t = ""
    for li in range(len(layers) - 1):
        for y1 in layers[li]:
            for y2 in layers[li + 1]:
                t += f'<line x1="{xs[li]}" y1="{y1}" x2="{xs[li + 1]}" y2="{y2}" class="mv-link"/>'
    for li, ys in enumerate(layers):
        for y in ys:
            t += f'<circle cx="{xs[li]}" cy="{y}" r="11" class="mv-neuron" style="animation-delay:{li * 0.45:.2f}s"/>'
    for i, (a, b) in enumerate([(40, 60), (110, 125), (75, 90)]):
        t += (f'<circle r="4" class="mv-sun"><animateMotion dur="2s" begin="{i * 0.5:.1f}s" repeatCount="indefinite" '
              f'path="M140,{a} L260,{b} L380,75 L500,75"/></circle>')
    return _svg(t)

def code():
    rows = [("def", "with_tax(amount):", 0), ("", "rate = 0.18", 1), ("return", "round(amount * (1 + rate), 2)", 1), ("", "", 0), ("assert", "with_tax(100) == 118.0  # passes", 0)]
    t = '<rect x="110" y="10" width="420" height="130" rx="12" class="mv-panel"/>'
    for i, (kw, rest, ind) in enumerate(rows):
        if not kw and not rest: continue
        x = 135 + ind * 24
        t += f'<text x="{x}" y="{40 + i * 22}" class="mv-mono mv-type" style="animation-delay:{i * 0.6:.1f}s"><tspan class="mv-kw">{kw}</tspan> <tspan class="mv-out">{rest}</tspan></text>'
    return _svg(t)

def cards():
    t = ""
    for i, (x, q) in enumerate([(130, "What is a pod?"), (320, "Why did it fail?"), (510, "How would you scale it?")]):
        t += f'<g class="mv-card" style="animation-delay:{i * 0.9:.1f}s"><rect x="{x - 80}" y="30" width="160" height="90" rx="12" class="mv-node"/>'
        t += f'<text x="{x}" y="70" text-anchor="middle" class="mv-mono mv-cmd">Q{i + 1}</text><text x="{x}" y="95" text-anchor="middle" class="mv-mono mv-out mv-small">{q}</text></g>'
    return _svg(t)

SCENES = {k: f() for k, f in [("terminal", terminal), ("network", network), ("git", git), ("containers", containers), ("pods", pods),
          ("pipeline", pipeline), ("cloud", cloud), ("chart", chart), ("shield", shield), ("data", data), ("neural", neural),
          ("code", code), ("cards", cards)]}

def scene_for(track_id):
    return SCENES.get(KIND.get(track_id, "terminal"), "")
