/* Resume builder: editor, live preview, ATS check, text-based PDF and Word (.docx) export, Rs 49 unlock.
   Everything runs in the browser. Config comes from window.RZ (written by build_site.py). */
(function(){
"use strict";
var RZ = window.RZ || {}, SAMPLES = RZ.samples || [];
var $ = function(s, r){ return (r || document).querySelector(s); }, $$ = function(s, r){ return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
var DRAFT = "agentschool-resume", LKEY = "agentschool-resume-license", COURSE_KEY = "agentschool-license", EMAIL = "agentschool-email";
function store(k, v){ try{ if(v === undefined) return localStorage.getItem(k); if(v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); }catch(e){ return null; } }
function esc(s){ return String(s == null ? "" : s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]; }); }
function lines(s){ return String(s || "").split(/\r?\n/).map(function(l){ return l.replace(/^\s*[-•*·–]\s*/, "").trim(); }).filter(Boolean); }
function words(s){ return (String(s || "").match(/[A-Za-z0-9][A-Za-z0-9+#./'-]*/g) || []); }

var EMPTY = {name: "", title: "", email: "", phone: "", location: "", links: "", summary: "", skills: "", experience: [], projects: [], education: [], certs: "", template: "classic"};
var LISTS = {
  experience: [["role", "Job title"], ["company", "Company"], ["location", "City"], ["start", "Start (e.g. Mar 2023)"], ["end", "End (e.g. Present)"], ["bullets", "Achievements, one per line", true]],
  projects: [["name", "Project name"], ["tech", "Technologies"], ["bullets", "What you built and the result, one per line", true]],
  education: [["degree", "Degree"], ["school", "College or university"], ["start", "Start year"], ["end", "End year"], ["detail", "Grade or honours (optional)"]]
};
var state = load();
function load(){
  var d = null; try{ d = JSON.parse(store(DRAFT) || "null"); }catch(e){}
  return normalise(d || (SAMPLES[0] ? JSON.parse(JSON.stringify(Object.assign({template: SAMPLES[0].template}, SAMPLES[0].data))) : EMPTY));
}
function normalise(d){ var o = JSON.parse(JSON.stringify(EMPTY)); Object.keys(o).forEach(function(k){ if(d && d[k] != null) o[k] = d[k]; }); Object.keys(LISTS).forEach(function(k){ if(!Array.isArray(o[k])) o[k] = []; }); return o; }
var saveTimer;
function save(){ clearTimeout(saveTimer); saveTimer = setTimeout(function(){ store(DRAFT, JSON.stringify(state)); var s = $("#rz-saved"); if(s) s.textContent = "Saved in this browser."; }, 400); }

/* ---------- the resume as HTML (preview and sample thumbnails) ---------- */
function paperHTML(d){
  var h = [], contact = [d.email, d.phone, d.location].concat(String(d.links || "").split(",")).map(function(s){ return String(s || "").trim(); }).filter(Boolean);
  h.push("<h1>" + (esc(d.name) || '<span class="p-empty">Your name</span>') + "</h1>");
  if(d.title) h.push('<p class="p-title">' + esc(d.title) + "</p>");
  if(contact.length) h.push('<p class="p-contact">' + contact.map(esc).join("  |  ") + "</p>");
  if(String(d.summary || "").trim()) h.push("<h2>Summary</h2><p>" + esc(d.summary.trim()) + "</p>");
  var sk = lines(d.skills);
  if(sk.length) h.push("<h2>Skills</h2>" + sk.map(function(l){ var i = l.indexOf(":"); return '<p class="p-skill">' + (i > 0 && i < 40 ? "<b>" + esc(l.slice(0, i)) + ":</b>" + esc(l.slice(i + 1)) : esc(l)) + "</p>"; }).join(""));
  var ex = d.experience.filter(function(e){ return e.role || e.company; });
  if(ex.length) h.push("<h2>Work Experience</h2>" + ex.map(function(e){
    return '<div class="p-row"><span>' + esc(e.role) + (e.company ? ", " + esc(e.company) : "") + "</span><span>" + esc(dates(e)) + "</span></div>" + (e.location ? '<p class="p-sub">' + esc(e.location) + "</p>" : "") + ul(e.bullets); }).join(""));
  var pr = d.projects.filter(function(p){ return p.name; });
  if(pr.length) h.push("<h2>Projects</h2>" + pr.map(function(p){ return '<div class="p-row"><span>' + esc(p.name) + "</span><span>" + esc(p.tech) + "</span></div>" + ul(p.bullets); }).join(""));
  var ed = d.education.filter(function(e){ return e.degree || e.school; });
  if(ed.length) h.push("<h2>Education</h2>" + ed.map(function(e){ return '<div class="p-row"><span>' + esc(e.degree) + "</span><span>" + esc(dates(e)) + "</span></div>" + (e.school || e.detail ? '<p class="p-sub">' + esc([e.school, e.detail].filter(Boolean).join(" · ")) + "</p>" : ""); }).join(""));
  var ce = lines(d.certs);
  if(ce.length) h.push("<h2>Certifications</h2>" + "<ul>" + ce.map(function(c){ return "<li>" + esc(c) + "</li>"; }).join("") + "</ul>");
  return h.join("");
}
function ul(b){ var l = lines(b); return l.length ? "<ul>" + l.map(function(x){ return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>" : ""; }
function dates(e){ return [e.start, e.end].map(function(s){ return String(s || "").trim(); }).filter(Boolean).join(" – "); }

/* ---------- editor ---------- */
var form = $("#rz-form");
function fillForm(){
  $$("input[name], textarea[name]", form).forEach(function(el){ if(!el.closest(".rz-item")) el.value = state[el.name] || ""; });
  $("#rz-template").value = state.template || "classic";
  Object.keys(LISTS).forEach(renderList);
}
function renderList(kind){
  var box = $("#rz-" + kind); box.innerHTML = "";
  state[kind].forEach(function(item, i){
    var d = document.createElement("div"); d.className = "rz-item";
    d.innerHTML = '<div class="rz-item-tools"><button type="button" data-up title="Move up" aria-label="Move up">↑</button><button type="button" data-del title="Remove" aria-label="Remove">✕</button></div>' +
      '<div class="rz-row2">' + LISTS[kind].map(function(f){ return f[2] ? "" : "<label>" + esc(f[1]) + '<input data-f="' + f[0] + '" value="' + esc(item[f[0]] || "") + '"></label>'; }).join("") + "</div>" +
      LISTS[kind].filter(function(f){ return f[2]; }).map(function(f){ return "<label>" + esc(f[1]) + '<textarea rows="4" data-f="' + f[0] + '">' + esc(item[f[0]] || "") + "</textarea></label>"; }).join("");
    d.addEventListener("input", function(ev){ var f = ev.target.getAttribute("data-f"); if(f){ item[f] = ev.target.value; changed(); } });
    $("[data-del]", d).addEventListener("click", function(){ state[kind].splice(i, 1); renderList(kind); changed(); });
    $("[data-up]", d).addEventListener("click", function(){ if(i){ state[kind].splice(i - 1, 0, state[kind].splice(i, 1)[0]); renderList(kind); changed(); } });
    box.appendChild(d);
  });
}
form.addEventListener("input", function(ev){ var el = ev.target; if(el.name && !el.closest(".rz-item")){ state[el.name] = el.value; changed(); } });
$$("[data-add]").forEach(function(b){ b.addEventListener("click", function(){ var k = b.getAttribute("data-add"), o = {}; LISTS[k].forEach(function(f){ o[f[0]] = ""; }); state[k].push(o); renderList(k); changed(); var inp = $$("#rz-" + k + " .rz-item"); inp = inp[inp.length - 1]; if(inp) $("input", inp).focus(); }); });
$("#rz-template").addEventListener("change", function(){ state.template = this.value; changed(); });
$("#rz-clear").addEventListener("click", function(){ if(!confirm("Clear every field? This cannot be undone.")) return; state = normalise(EMPTY); fillForm(); changed(); markSample(null); });
var dirty;
function changed(){ save(); clearTimeout(dirty); dirty = setTimeout(update, 120); }

/* ---------- preview ---------- */
var paper = $("#rz-paper");
function update(){
  paper.className = "rz-paper t-" + (state.template || "classic");
  paper.innerHTML = paperHTML(state);
  fit(); check();
}
function fit(){
  var box = $(".rz-preview-box"), sc = $("#rz-preview-scale"); if(!box || !box.clientWidth) return;
  var s = Math.min(1, (box.clientWidth - 28) / 794);
  sc.style.transform = "scale(" + s + ")"; sc.style.height = (paper.offsetHeight * s) + "px";
  var pages = Math.max(1, Math.ceil((paper.scrollHeight - 2) / 1123));
  $("#rz-pages").textContent = pages + (pages === 1 ? " page" : " pages") + " (A4)" + (pages > 2 ? ". Aim for one or two." : "");
  $$(".rz-thumb").forEach(function(t){ var p = t.firstChild, k = (t.clientWidth - 24) / 794; p.style.transform = "scale(" + k + ")"; p.style.left = "12px"; });
}
window.addEventListener("resize", function(){ clearTimeout(fit.t); fit.t = setTimeout(fit, 100); });

/* ---------- samples ---------- */
function drawSamples(){
  var box = $("#rz-samples"); if(!box) return;
  SAMPLES.forEach(function(s){
    var b = document.createElement("button"); b.type = "button"; b.className = "rz-sample"; b.dataset.id = s.id;
    b.innerHTML = '<div class="rz-thumb"><div class="rz-paper t-' + esc(s.template) + '">' + paperHTML(normalise(s.data)) + '</div></div><div class="rz-sample-meta"><b>' + esc(s.label) + "</b><span>" + esc(s.level) + " · " + esc(s.template) + " template</span></div>";
    b.addEventListener("click", function(){
      if(hasContent() && !confirm("Load the " + s.label + " sample? It replaces what is in the editor now.")) return;
      state = normalise(Object.assign({template: s.template}, JSON.parse(JSON.stringify(s.data)))); fillForm(); changed(); markSample(s.id);
      document.getElementById("builder").scrollIntoView({behavior: "smooth"});
    });
    box.appendChild(b);
  });
}
function markSample(id){ $$(".rz-sample").forEach(function(b){ b.classList.toggle("on", b.dataset.id === id); }); }
function hasContent(){ var d = JSON.stringify(state), m = SAMPLES.some(function(s){ return JSON.stringify(normalise(Object.assign({template: s.template}, s.data))) === d; }); return !m && JSON.stringify(normalise(EMPTY)) !== d; }
var blank = $("[data-blank]"); if(blank) blank.addEventListener("click", function(){ if(hasContent() && !confirm("Start blank? This clears the editor.")) return; state = normalise(EMPTY); fillForm(); changed(); markSample(null); });

/* ---------- ATS check ---------- */
var VERBS = "accelerated achieved added administered analysed analyzed architected audited automated balanced boosted built captured championed coached collaborated compiled completed configured consolidated containerised containerized converted coordinated created cut debugged decreased defined delivered deployed designed developed diagnosed directed documented doubled drove eliminated enabled engineered enhanced established evaluated expanded experimented extended facilitated fixed forecast founded generated grew guided halved hardened identified implemented improved increased initiated installed instrumented integrated introduced invented launched led lowered maintained managed mentored merged migrated modernised modernized monitored moved negotiated onboarded optimised optimized orchestrated organised organized overhauled owned partnered piloted planned presented prevented prioritised prioritized produced profiled programmed provisioned published raised ran rebuilt reduced refactored released remediated removed replaced researched resolved restructured revamped saved scaled scripted secured shipped simplified solved spearheaded standardised standardized streamlined strengthened supervised supported taught tested trained transformed tripled troubleshot tuned unified upgraded validated wrote".split(" ");
var VERBSET = {}; VERBS.forEach(function(v){ VERBSET[v] = 1; });
var WEAK = ["responsible for", "worked on", "helped with", "duties included", "involved in", "tasked with", "assisted in"];
var TERMS = ("aws,azure,gcp,google cloud,amazon web services,kubernetes,k8s,docker,helm,argo cd,argocd,flux,terraform,ansible,puppet,chef,packer,pulumi,cloudformation,jenkins,github actions,gitlab ci,circleci,ci/cd,ci,cd,git,linux,bash,shell scripting,python,go,golang,java,javascript,typescript,node.js,react,c++,c#,.net,rust,scala,ruby,php,sql,nosql,postgresql,mysql,mongodb,redis,cassandra,elasticsearch,opensearch,kafka,rabbitmq,spark,pyspark,hadoop,airflow,dbt,snowflake,databricks,bigquery,redshift,delta lake,etl,elt,data warehouse,data lake,data modeling,data pipelines,prometheus,grafana,datadog,new relic,splunk,elk,loki,opentelemetry,observability,monitoring,logging,alerting,slo,sli,sre,incident management,on-call,postmortem,chaos engineering,capacity planning,high availability,disaster recovery,load balancing,nginx,istio,service mesh,microservices,serverless,lambda,ec2,s3,eks,ecs,rds,iam,vpc,cloudwatch,route 53,networking,tcp/ip,dns,http,tls,vpn,firewall,security,devsecops,vault,secrets management,sast,dast,owasp,vulnerability management,compliance,soc 2,iso 27001,gdpr,iac,infrastructure as code,gitops,automation,scripting,agile,scrum,jira,confluence,rest,api,apis,graphql,grpc,machine learning,deep learning,nlp,llm,llms,generative ai,rag,retrieval-augmented generation,agents,prompt engineering,fine-tuning,lora,pytorch,tensorflow,scikit-learn,hugging face,transformers,langchain,llamaindex,vector database,embeddings,mlops,mlflow,kubeflow,model serving,vllm,evaluation,a/b testing,statistics,pandas,numpy,tableau,power bi,excel,windows server,active directory,powershell,vmware,openshift,rancher,finops,cost optimization,performance tuning,troubleshooting,mentoring,leadership,stakeholder management,communication,problem solving,system design,distributed systems,scalability,reliability").split(",");
var ALIAS = {"k8s": "kubernetes", "argocd": "argo cd", "golang": "go", "amazon web services": "aws", "google cloud": "gcp", "llms": "llm", "apis": "api", "retrieval-augmented generation": "rag", "infrastructure as code": "iac"};
var STOP = {"the":1,"and":1,"for":1,"with":1,"you":1,"our":1,"are":1,"will":1,"this":1,"that":1,"have":1,"from":1,"your":1,"who":1,"what":1,"we":1,"in":1,"of":1,"to":1,"a":1,"an":1,"or":1,"as":1,"is":1,"on":1,"at":1,"be":1,"by":1,"it":1,"years":1,"year":1,"experience":1,"team":1,"role":1,"work":1,"strong":1,"skills":1,"ability":1,"knowledge":1,"responsibilities":1,"requirements":1,"preferred":1,"plus":1,"good":1,"must":1,"job":1,"company":1,"candidate":1,"about":1,"us":1,"we're":1,"looking":1,"join":1,"including":1,"etc":1,"location":1,"india":1,"benefits":1,"ci":1,"cd":1,"ci/cd":1};
function reTerm(t){ return new RegExp("(^|[^a-z0-9+#])" + t.replace(/[.*+?^${}()|[\]\\\/]/g, "\\$&") + "(?![a-z0-9+#])", "i"); }
function canonical(t){ return ALIAS[t] || t; }
function jdKeywords(jd){
  var low = " " + jd.toLowerCase() + " ", found = {}, order = [];
  TERMS.forEach(function(t){ if(t.length < 2 || (t === "ci" || t === "cd")) return; var m = low.match(new RegExp(reTerm(t).source, "gi")); if(m){ var c = canonical(t); if(!found[c]){ found[c] = 0; order.push(c); } found[c] += m.length; } });
  /* capitalised product names and acronyms the list does not know, used at least twice */
  var caps = {}; (jd.match(/\b[A-Z][A-Za-z0-9+#.]{1,20}\b/g) || []).forEach(function(w){ var k = w.toLowerCase().replace(/\.$/, ""); if(!STOP[k] && !found[canonical(k)]) caps[k] = (caps[k] || 0) + 1; });
  Object.keys(caps).forEach(function(k){ if(caps[k] >= 2 && !/^(we|you|our|the|this|if|in|as|for|and|with|join|about|what|who|why|how|key|role|team|job|day|apply)$/.test(k)){ found[k] = caps[k]; order.push(k); } });
  return order.sort(function(a, b){ return found[b] - found[a]; }).slice(0, 30);
}
function resumeText(d){
  var t = [d.name, d.title, d.email, d.phone, d.location, d.links, d.summary, d.skills, d.certs];
  d.experience.forEach(function(e){ t.push(e.role, e.company, e.location, e.start, e.end, e.bullets); });
  d.projects.forEach(function(p){ t.push(p.name, p.tech, p.bullets); });
  d.education.forEach(function(e){ t.push(e.degree, e.school, e.start, e.end, e.detail); });
  return t.filter(Boolean).join("\n");
}
function hasTerm(text, k){ if(reTerm(k).test(text)) return true; for(var a in ALIAS) if(ALIAS[a] === k && reTerm(a).test(text)) return true; return false; }
var DATE = /^((jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.? \d{4}|\d{4}|present|current|now)$/i;

function check(){
  var d = state, text = resumeText(d), all = [];
  function add(weight, frac, label, detail){ all.push({w: weight, f: Math.max(0, Math.min(1, frac)), label: label, detail: detail}); }
  var em = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(String(d.email || "").trim()), ph = /\d[\d\s()+-]{8,}\d/.test(d.phone || "");
  var li = /linkedin\.com|github\.com|gitlab\.com|portfolio|\.dev\b|\.io\b/i.test(d.links || "");
  add(12, (em ? .45 : 0) + (ph ? .35 : 0) + (d.location ? .1 : 0) + (li ? .1 : 0), "Contact details in the body",
    em && ph ? (li ? "Email, phone and a profile link are plain text, where every parser finds them." : "Add a LinkedIn or GitHub link; recruiters open it.") : "Add " + [em ? "" : "a valid email", ph ? "" : "a phone number"].filter(Boolean).join(" and ") + ". Without them nobody can call you.");
  add(4, d.title ? 1 : 0, "Target job title under your name", d.title ? "Matches the title recruiters search for." : "Add the exact title you are applying for, as written in the job post.");
  var sw = words(d.summary).length;
  add(8, sw === 0 ? 0 : sw < 20 ? .5 : sw > 100 ? .6 : 1, "Summary of two to four sentences", sw === 0 ? "Add a short summary with your strongest result." : sw < 20 ? "A little short: add your strongest result with a number." : sw > 100 ? "Shorten it to under about 90 words." : "Good length (" + sw + " words).");
  var skills = lines(d.skills).join(",").split(/[,;]|:/).map(function(s){ return s.trim(); }).filter(function(s){ return s && s.length < 40; });
  add(8, Math.min(1, skills.length / 10), "Skills section with the exact tool names", skills.length >= 10 ? skills.length + " skills listed." : "Only " + skills.length + " skills found; list the tools you have really used, grouped by area.");
  var ex = d.experience.filter(function(e){ return e.role || e.company; }), pr = d.projects.filter(function(p){ return p.name; });
  add(8, ex.length || pr.length ? 1 : 0, "Standard sections: Work Experience or Projects, Education", (ex.length || pr.length ? "Present, with standard headings the software recognises." : "Add at least one job, internship or project.") + (d.education.some(function(e){ return e.degree || e.school; }) ? "" : " Education is missing."));
  var bullets = []; ex.forEach(function(e){ bullets = bullets.concat(lines(e.bullets)); }); pr.forEach(function(p){ bullets = bullets.concat(lines(p.bullets)); });
  var nb = bullets.length || 1;
  var verbs = bullets.filter(function(b){ var w = (b.split(/\s+/)[0] || "").toLowerCase().replace(/[^a-z]/g, ""); return VERBSET[w] || /^(re|co|over|under)?[a-z]{3,}ed$/.test(w); }).length;
  add(10, bullets.length ? verbs / nb / .8 : 0, "Bullets start with an action verb", bullets.length ? verbs + " of " + bullets.length + " do. " + (verbs / nb >= .8 ? "Good." : "Begin each with a verb such as Built, Reduced, Automated or Led.") : "Add bullet points under your jobs or projects.");
  var nums = bullets.filter(function(b){ return /\d/.test(b); }).length;
  add(12, bullets.length ? nums / nb / .6 : 0, "Results with numbers", bullets.length ? nums + " of " + bullets.length + " bullets include a number. " + (nums / nb >= .6 ? "Strong." : "Add time saved, percent, money, users or scale to more bullets.") : "No bullets yet.");
  var weak = bullets.filter(function(b){ var l = b.toLowerCase(); return WEAK.some(function(w){ return l.indexOf(w) >= 0; }); });
  var longb = bullets.filter(function(b){ var n = words(b).length; return n < 6 || n > 38; });
  add(6, bullets.length ? 1 - (weak.length + longb.length) / nb : 0, "Clear, achievement-focused bullets", weak.length ? 'Replace "' + WEAK.filter(function(w){ return weak.join(" ").toLowerCase().indexOf(w) >= 0; })[0] + '" with what you achieved.' : longb.length ? longb.length + " bullet(s) are very short or longer than two lines." : "No weak phrases, good lengths.");
  var pron = (text.match(/\b(I|me|my|myself)\b/g) || []).length;
  add(4, pron ? 0 : 1, "No first-person pronouns", pron ? "Found " + pron + ' "I" or "my". Write "Built..." rather than "I built...".' : "Written in the usual resume style.");
  var ds = []; ex.forEach(function(e){ ds.push(e.start, e.end); }); d.education.forEach(function(e){ ds.push(e.start, e.end); }); ds = ds.map(function(s){ return String(s || "").trim(); }).filter(Boolean);
  var badD = ds.filter(function(s){ return !DATE.test(s); });
  add(6, ex.length ? (ds.length ? 1 - badD.length / ds.length : 0) : 1, "Dates the parser can read", badD.length ? 'Use "Mar 2023" or "2023"; these were unclear: ' + badD.slice(0, 3).join(", ") : ex.length && !ds.length ? "Add start and end dates to your jobs." : "Consistent month and year format.");
  var wc = words(text).length, pages = Math.max(1, Math.ceil((paper.scrollHeight - 2) / 1123)), senior = ex.length >= 3;
  add(6, wc < 180 ? .4 : pages > (senior ? 2 : 2) ? .5 : 1, "Length", wc + " words, " + pages + (pages > 1 ? " pages" : " page") + ". " + (wc < 180 ? "Too thin: add results and projects." : pages > 2 ? "Cut to two pages at most." : "Good."));
  var odd = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B50}\u{2705}]/u.test(text);
  add(4, odd ? 0 : 1, "Plain text, no emoji or symbols", odd ? "Remove emoji and decorative symbols; parsers turn them into junk." : "Only plain characters.");
  /* keyword match with the job post */
  var jd = ($("#rz-jd") || {}).value || "", kw = jd.trim().length > 40 ? jdKeywords(jd) : [], hits = kw.filter(function(k){ return hasTerm(text, k); });
  var kbox = $("#rz-keywords");
  if(kw.length){
    add(20, hits.length / kw.length / .75, "Keywords from the job post", hits.length + " of " + kw.length + " found (" + Math.round(100 * hits.length / kw.length) + "%). " + (hits.length / kw.length >= .75 ? "Strong match." : "Add the missing ones you really have, in your skills and bullets."));
    kbox.innerHTML = "<h4>In your resume</h4>" + (hits.map(function(k){ return '<span class="rz-chip hit">' + esc(k) + "</span>"; }).join("") || '<span class="muted">none yet</span>') +
      "<h4>Missing</h4>" + (kw.filter(function(k){ return hits.indexOf(k) < 0; }).map(function(k){ return '<span class="rz-chip miss">' + esc(k) + "</span>"; }).join("") || '<span class="muted">nothing: every keyword is there</span>') +
      '<p class="muted" style="font-size:.85rem">Only add a keyword if it is true for you. Interviewers ask about everything on the page.</p>';
  } else kbox.innerHTML = '<p class="muted">Paste a job description to see which of its keywords your resume already has and which are missing.</p>';
  var tw = 0, got = 0; all.forEach(function(c){ tw += c.w; got += c.w * c.f; });
  var score = Math.round(100 * got / tw);
  $("#rz-score").textContent = score;
  var fg = $("#rz-ring-fg"); fg.style.strokeDashoffset = String(326.7 * (1 - score / 100)); fg.style.stroke = score >= 85 ? "var(--good)" : score >= 65 ? "#D69E2E" : "var(--bad)";
  $("#rz-ring").setAttribute("aria-label", "ATS score " + score + " of 100");
  $("#rz-verdict").textContent = score >= 85 ? "Ready to send" + (kw.length ? "" : ". Paste the job post to tailor it.") : score >= 65 ? "Good. Fix the items marked below." : "Needs work. Start with the red items.";
  $("#rz-checks").innerHTML = all.sort(function(a, b){ return a.f - b.f; }).map(function(c){ var k = c.f >= .95 ? "ok" : c.f >= .5 ? "warn" : "bad";
    return '<li class="' + k + '"><span class="ic" aria-hidden="true">' + (k === "ok" ? "✓" : k === "warn" ? "!" : "✕") + "</span><span><b>" + esc(c.label) + "</b><small>" + esc(c.detail) + "</small></span></li>"; }).join("");
  return score;
}
var jdEl = $("#rz-jd"); if(jdEl){ jdEl.value = store(DRAFT + "-jd") || ""; jdEl.addEventListener("input", function(){ store(DRAFT + "-jd", jdEl.value); clearTimeout(jdEl.t); jdEl.t = setTimeout(check, 250); }); }

/* ---------- export: shared layout model ---------- */
function model(d){                                  /* the resume as a list of typed blocks, shared by the PDF and Word writers */
  var b = [], contact = [d.email, d.phone, d.location].concat(String(d.links || "").split(",")).map(function(s){ return String(s || "").trim(); }).filter(Boolean);
  b.push({t: "name", text: d.name || ""}); if(d.title) b.push({t: "title", text: d.title}); if(contact.length) b.push({t: "contact", text: contact.join("  |  ")});
  if(String(d.summary || "").trim()){ b.push({t: "h", text: "Summary"}); b.push({t: "p", text: d.summary.trim()}); }
  var sk = lines(d.skills); if(sk.length){ b.push({t: "h", text: "Skills"}); sk.forEach(function(l){ var i = l.indexOf(":"); b.push(i > 0 && i < 40 ? {t: "p", bold: l.slice(0, i + 1), text: l.slice(i + 1)} : {t: "p", text: l}); }); }
  var ex = d.experience.filter(function(e){ return e.role || e.company; });
  if(ex.length){ b.push({t: "h", text: "Work Experience"}); ex.forEach(function(e){ b.push({t: "row", left: (e.role || "") + (e.company ? ", " + e.company : ""), right: dates(e)}); if(e.location) b.push({t: "sub", text: e.location}); lines(e.bullets).forEach(function(x){ b.push({t: "li", text: x}); }); }); }
  var pr = d.projects.filter(function(p){ return p.name; });
  if(pr.length){ b.push({t: "h", text: "Projects"}); pr.forEach(function(p){ b.push({t: "row", left: p.name, right: p.tech || ""}); lines(p.bullets).forEach(function(x){ b.push({t: "li", text: x}); }); }); }
  var ed = d.education.filter(function(e){ return e.degree || e.school; });
  if(ed.length){ b.push({t: "h", text: "Education"}); ed.forEach(function(e){ b.push({t: "row", left: e.degree || e.school, right: dates(e)}); var s = [e.degree ? e.school : "", e.detail].filter(Boolean).join(" · "); if(s) b.push({t: "sub", text: s}); }); }
  var ce = lines(d.certs); if(ce.length){ b.push({t: "h", text: "Certifications"}); ce.forEach(function(c){ b.push({t: "li", text: c}); }); }
  return b;
}
function fileBase(){ return (String(state.name || "resume").trim().replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "") || "resume") + "_Resume"; }
function saveBlob(blob, name){ var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1500); }

/* ---------- PDF: real text in the standard Helvetica fonts, so every parser can read it ---------- */
var WIN = {"€":128,"‚":130,"„":132,"…":133,"‰":137,"‹":139,"‘":145,"’":146,"“":147,"”":148,"•":149,"–":150,"—":151,"™":153,"›":155,"·":183,"₹":-1};
function winAnsi(s){                                /* text -> WinAnsi byte string; characters outside it are replaced so the text stays readable */
  var o = "";
  for(var i = 0; i < s.length; i++){ var ch = s[i], c = s.charCodeAt(i);
    if(ch === "₹"){ o += "Rs "; continue; }
    if(WIN[ch] > 0) o += String.fromCharCode(WIN[ch]);
    else if(c >= 32 && c < 127 || c >= 160 && c <= 255) o += ch;
    else if(c === 9) o += " ";
    else if(c >= 0xD800 && c <= 0xDBFF){ i++; o += "?"; }
    else o += "?";
  }
  return o;
}
function pdfStr(s){ return "(" + s.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)") + ")"; }
var cv = document.createElement("canvas").getContext("2d");
function widthPt(s, bold, size){ cv.font = (bold ? "bold " : "") + "100px Helvetica, Arial, 'Liberation Sans', sans-serif"; return cv.measureText(s).width / 100 * size; }
function wrap(text, bold, size, max){
  var out = [], line = "";
  String(text).split(/\s+/).filter(Boolean).forEach(function(w){
    var t = line ? line + " " + w : w;
    if(widthPt(t, bold, size) <= max || !line){ line = t; while(widthPt(line, bold, size) > max && line.length > 1){ var k = line.length - 1; while(k > 1 && widthPt(line.slice(0, k), bold, size) > max) k--; out.push(line.slice(0, k)); line = line.slice(k); } }
    else { out.push(line); line = w; }
  });
  if(line) out.push(line);
  return out;
}
function makePDF(d){
  var tpl = d.template || "classic", compact = tpl === "compact";
  var accent = tpl === "modern" ? "0.176 0.125 0.769" : "0.067 0.067 0.067";
  var W = 595.28, H = 841.89, M = compact ? 40 : 46, R = W - M, body = compact ? 9.5 : 10, lh = body * 1.32;
  var pages = [], ops = [], y = H - M;
  function page(){ if(ops.length) pages.push(ops.join("\n")); ops = []; y = H - M; }
  function need(h){ if(y - h < M) page(); }
  function text(s, x, yy, bold, size, color, italic){ ops.push("BT " + (color || "0.1 0.1 0.1") + " rg /" + (bold ? "F2" : italic ? "F3" : "F1") + " " + size + " Tf " + x.toFixed(2) + " " + yy.toFixed(2) + " Td " + pdfStr(winAnsi(s)) + " Tj ET"); }
  function para(s, bold, size, indent, color, italic, prefixBold){
    var x = M + (indent || 0), max = R - x, first = true, pb = prefixBold ? prefixBold + " " : "";
    var ls = wrap(pb + s, bold, size, max);
    ls.forEach(function(l){ need(size * 1.32);
      if(first && pb && l.indexOf(pb.trim()) === 0){ text(pb.trim(), x, y - size, true, size, color); var wpb = widthPt(pb, true, size); text(l.slice(pb.length), x + wpb, y - size, false, size, color, italic); }
      else text(l, x, y - size, bold, size, color, italic);
      y -= size * 1.32; first = false; });
  }
  model(d).forEach(function(b){
    if(b.t === "name"){ text(b.text || " ", M, y - (compact ? 19 : 21), true, compact ? 19 : 21, accent); y -= (compact ? 19 : 21) * 1.2; }
    else if(b.t === "title"){ para(b.text, false, compact ? 11 : 11.5, 0, "0.2 0.2 0.2"); }
    else if(b.t === "contact"){ y -= 2; para(b.text, false, 9.5, 0, "0.2 0.2 0.2"); }
    else if(b.t === "h"){ need(body * 4.2); y -= compact ? 7 : 10; text(b.text.toUpperCase(), M, y - 11, true, 11, accent); y -= 15; ops.push(accent + " RG " + (tpl === "modern" ? 1.4 : 0.9) + " w " + M + " " + y.toFixed(2) + " m " + R + " " + y.toFixed(2) + " l S"); y -= 5; }
    else if(b.t === "p"){ para(b.text.trim(), false, body, 0, null, false, b.bold); y -= 1.5; }
    else if(b.t === "row"){ need(lh * 2.2); y -= 3; var rw = b.right ? widthPt(b.right, false, body) : 0, lw = R - M - rw - 12;
      var ls = wrap(b.left, true, body, lw); if(b.right) text(b.right, R - rw, y - body, false, body, "0.2 0.2 0.2");
      ls.forEach(function(l){ text(l, M, y - body, true, body); y -= lh; }); }
    else if(b.t === "sub"){ para(b.text, false, body - .5, 0, "0.25 0.25 0.25", true); }
    else if(b.t === "li"){ var ls2 = wrap(b.text, false, body, R - M - 13); ls2.forEach(function(l, i){ need(lh); if(i === 0) text("•", M + 2, y - body, false, body); text(l, M + 13, y - body, false, body); y -= lh; }); y -= 1; }
  });
  page();
  /* assemble the file */
  var objs = [], n = 0;
  function obj(s){ objs.push(s); return ++n; }
  var f1 = obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>");
  var f2 = obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");
  var f3 = obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>");
  var pagesId = n + 1 + pages.length * 2, kids = [];
  pages.forEach(function(c){ var cid = obj("<< /Length " + c.length + " >>\nstream\n" + c + "\nendstream"); kids.push(obj("<< /Type /Page /Parent " + pagesId + " 0 R /MediaBox [0 0 " + W + " " + H + "] /Resources << /Font << /F1 " + f1 + " 0 R /F2 " + f2 + " 0 R /F3 " + f3 + " 0 R >> >> /Contents " + cid + " 0 R >>")); });
  obj("<< /Type /Pages /Kids [" + kids.map(function(k){ return k + " 0 R"; }).join(" ") + "] /Count " + kids.length + " >>");
  var cat = obj("<< /Type /Catalog /Pages " + pagesId + " 0 R /Lang (en) >>");
  var info = obj("<< /Title " + pdfStr(winAnsi((d.name || "Resume") + " - Resume")) + " /Author " + pdfStr(winAnsi(d.name || "")) + " /Creator " + pdfStr(winAnsi(RZ.name || "Resume builder")) + " >>");
  var out = "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n", offs = [];
  objs.forEach(function(s, i){ offs.push(out.length); out += (i + 1) + " 0 obj\n" + s + "\nendobj\n"; });
  var xref = out.length;
  out += "xref\n0 " + (n + 1) + "\n0000000000 65535 f \n" + offs.map(function(o){ return ("000000000" + o).slice(-10) + " 00000 n \n"; }).join("");
  out += "trailer\n<< /Size " + (n + 1) + " /Root " + cat + " 0 R /Info " + info + " 0 R >>\nstartxref\n" + xref + "\n%%EOF\n";
  var bytes = new Uint8Array(out.length); for(var i = 0; i < out.length; i++) bytes[i] = out.charCodeAt(i) & 255;
  return {blob: new Blob([bytes], {type: "application/pdf"}), pages: pages.length};
}

/* ---------- Word (.docx): a minimal Office Open XML package in a stored zip ---------- */
var CRC = (function(){ var t = new Uint32Array(256); for(var n = 0; n < 256; n++){ var c = n; for(var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b){ var c = 0xFFFFFFFF; for(var i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
function zip(files){
  var enc = new TextEncoder(), parts = [], central = [], off = 0;
  function u16(v){ return [v & 255, (v >>> 8) & 255]; } function u32(v){ return [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255]; }
  files.forEach(function(f){
    var name = enc.encode(f[0]), data = enc.encode(f[1]), crc = crc32(data);
    var common = [].concat(u16(20), u16(0x0800), u16(0), u16(0), u16(0x21), u32(crc), u32(data.length), u32(data.length), u16(name.length), u16(0));
    var local = new Uint8Array([0x50, 0x4b, 0x03, 0x04].concat(common));
    parts.push(local, name, data);
    central.push(new Uint8Array([0x50, 0x4b, 0x01, 0x02].concat(u16(20), common, u16(0), u16(0), u16(0), u32(0), u32(off))), name);
    off += local.length + name.length + data.length;
  });
  var cdSize = central.reduce(function(s, a){ return s + a.length; }, 0);
  var end = new Uint8Array([0x50, 0x4b, 0x05, 0x06].concat(u16(0), u16(0), u16(files.length), u16(files.length), u32(cdSize), u32(off), u16(0)));
  return new Blob(parts.concat(central, [end]), {type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document"});
}
function x(s){ return String(s).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c]; }).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ""); }
function makeDOCX(d){
  var tpl = d.template || "classic", accent = tpl === "modern" ? "2D20C4" : "111111", sz = tpl === "compact" ? 19 : 20;
  function run(t, o){ o = o || {}; return "<w:r><w:rPr>" + (o.b ? "<w:b/>" : "") + (o.i ? "<w:i/>" : "") + (o.color ? '<w:color w:val="' + o.color + '"/>' : "") + (o.sz ? '<w:sz w:val="' + o.sz + '"/>' : "") + '</w:rPr><w:t xml:space="preserve">' + x(t) + "</w:t></w:r>"; }
  function p(inner, ppr){ return "<w:p><w:pPr>" + (ppr || "") + "</w:pPr>" + inner + "</w:p>"; }
  var body = model(d).map(function(b){
    if(b.t === "name") return p(run(b.text, {b: 1, sz: 40, color: accent}), '<w:spacing w:after="40"/>');
    if(b.t === "title") return p(run(b.text, {sz: 23}), '<w:spacing w:after="40"/>');
    if(b.t === "contact") return p(run(b.text, {sz: 19}), '<w:spacing w:after="120"/>');
    if(b.t === "h") return p(run(b.text), '<w:pStyle w:val="Heading1"/>');
    if(b.t === "p") return p((b.bold ? run(b.bold, {b: 1}) : "") + run(b.text), '<w:spacing w:after="40"/>');
    if(b.t === "row") return p(run(b.left, {b: 1}) + (b.right ? "<w:r><w:tab/></w:r>" + run(b.right) : ""), '<w:tabs><w:tab w:val="right" w:pos="9746"/></w:tabs><w:spacing w:before="100" w:after="20"/><w:keepNext/>');
    if(b.t === "sub") return p(run(b.text, {i: 1}), '<w:spacing w:after="20"/>');
    if(b.t === "li") return p(run(b.text), '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="20"/>');
    return "";
  }).join("");
  var W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"';
  var doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document ' + W + ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>' + body +
    '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1000" w:right="1080" w:bottom="1000" w:left="1080" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>';
  var styles = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles ' + W + '><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="' + sz + '"/><w:szCs w:val="' + sz + '"/><w:lang w:val="en-IN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>' +
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>' +
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="1" w:color="' + accent + '"/></w:pBdr><w:spacing w:before="220" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:caps/><w:color w:val="' + accent + '"/><w:sz w:val="23"/></w:rPr></w:style>' +
    '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360"/></w:pPr></w:style></w:styles>';
  var numbering = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering ' + W + '><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="270"/></w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>';
  var now = new Date().toISOString().replace(/\.\d+Z$/, "Z");
  return zip([
    ["[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'],
    ["_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'],
    ["word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>'],
    ["word/document.xml", doc], ["word/styles.xml", styles], ["word/numbering.xml", numbering],
    ["docProps/core.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>' + x((d.name || "Resume") + " - Resume") + "</dc:title><dc:creator>" + x(d.name || "") + '</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">' + now + "</dcterms:created></cp:coreProperties>"]
  ]);
}
window.RZtest = {makePDF: function(){ return makePDF(state); }, makeDOCX: function(){ return makeDOCX(state); }, check: check, state: function(){ return state; }, load: function(d){ state = normalise(d); fillForm(); update(); }};

/* ---------- unlock (Rs 49 once, or the course licence) ---------- */
var unlocked = false;
function b64u(s){ s = s.replace(/-/g, "+").replace(/_/g, "/"); while(s.length % 4) s += "="; var bin = atob(s), a = new Uint8Array(bin.length); for(var i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i); return a; }
function verify(token){
  try{
    var parts = String(token || "").trim().split("."); if(parts.length !== 2 || !RZ.licenseKey || !window.crypto || !crypto.subtle) return Promise.resolve(null);
    var data = b64u(parts[0]), sig = b64u(parts[1]);
    return crypto.subtle.importKey("jwk", RZ.licenseKey, {name: "ECDSA", namedCurve: "P-256"}, false, ["verify"])
      .then(function(k){ return crypto.subtle.verify({name: "ECDSA", hash: "SHA-256"}, k, sig, data); })
      .then(function(ok){ if(!ok) return null; var p = JSON.parse(new TextDecoder().decode(data)); return p && (p.product === "resume" || p.product === "course") ? p : null; })
      .catch(function(){ return null; });
  }catch(e){ return Promise.resolve(null); }
}
function setUnlocked(){ unlocked = true; document.body.classList.add("rz-unlocked"); $("#rz-pay").hidden = true; $("#rz-dl-text").textContent = "Downloads are unlocked on this device. Download as often as you like."; }
function doDownload(kind){
  if(kind === "pdf") saveBlob(makePDF(state).blob, fileBase() + ".pdf"); else saveBlob(makeDOCX(state), fileBase() + ".docx");
}
var pending = null;
$$("[data-dl]").forEach(function(b){ b.addEventListener("click", function(){ var k = b.getAttribute("data-dl"); if(unlocked) return doDownload(k); pending = k; payCard(); }); });
function payCard(){
  var d = $("#rz-pay"); d.hidden = false; if(d.dataset.built) return; d.dataset.built = "1";
  d.innerHTML = '<p><b>One payment of ₹' + esc(RZ.price || 49) + '</b> unlocks unlimited PDF and Word downloads on this device. No subscription. Bought the ₹' + esc(RZ.coursePrice || 99) + ' interview answers here? Use "I already paid": downloads are included.</p>' +
    '<label>Email for your receipt<input type="email" class="rz-email" autocomplete="email" placeholder="you@example.com"></label>' +
    '<p style="margin-top:10px"><button type="button" class="btn sun" data-pay>Pay ₹' + esc(RZ.price || 49) + ' and download</button> <button type="button" class="btn ghost small" data-have>I already paid</button></p>' +
    '<div class="rz-restore" hidden><label>Payment ID from your receipt (starts with pay_)<input class="rz-pid" placeholder="pay_..."></label><p><button type="button" class="btn ghost small" data-restore>Restore</button></p><label>Or paste your licence key<textarea class="rz-key" rows="2"></textarea></label><p><button type="button" class="btn ghost small" data-usekey>Use this key</button></p></div>' +
    '<p class="rz-msg" role="status"></p><p class="muted" style="font-size:.82rem">Payments are handled by Razorpay (UPI, cards, net banking). See the <a href="' + esc(RZ.base || "") + 'refund.html">refund policy</a>.</p>';
  var msg = $(".rz-msg", d), email = $(".rz-email", d); email.value = store(EMAIL) || "";
  function say(t, bad){ msg.textContent = t; msg.style.color = bad ? "var(--bad)" : ""; }
  function api(path, body){ return fetch(RZ.api + path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}).then(function(r){ return r.json().then(function(j){ if(!r.ok) throw new Error(j.error || ("HTTP " + r.status)); return j; }); }); }
  function accept(token){ return verify(token).then(function(p){ if(!p){ say("That licence could not be verified.", true); return; } store(p.product === "course" ? COURSE_KEY : LKEY, token); setUnlocked(); if(pending) doDownload(pending); }); }
  function mail(){ var v = email.value.trim(); if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)){ say("Enter a valid email address first.", true); email.focus(); return null; } store(EMAIL, v); return v; }
  $("[data-have]", d).addEventListener("click", function(){ $(".rz-restore", d).hidden = false; });
  $("[data-usekey]", d).addEventListener("click", function(){ accept($(".rz-key", d).value); });
  $("[data-restore]", d).addEventListener("click", function(){ var v = mail(); if(!v) return; if(!RZ.api) return say("Payments are not set up on this copy of the site yet.", true); say("Checking your payment...");
    var pid = $(".rz-pid", d).value.trim();
    api("/restore", {payment_id: pid, email: v, product: "resume"}).catch(function(){ return api("/restore", {payment_id: pid, email: v, product: "course"}); })
      .then(function(j){ return accept(j.license); }).catch(function(e){ say("Could not restore: " + e.message, true); }); });
  $("[data-pay]", d).addEventListener("click", function(){
    var v = mail(); if(!v) return; if(!RZ.api || !RZ.licenseKey){ say("Payments are not set up on this copy of the site yet.", true); return; }
    say("Opening the payment window...");
    Promise.all([api("/order", {email: v, product: "resume"}), new Promise(function(res, rej){ if(window.Razorpay) return res(); var sc = document.createElement("script"); sc.src = "https://checkout.razorpay.com/v1/checkout.js"; sc.onload = res; sc.onerror = function(){ rej(new Error("could not load the payment window")); }; document.head.appendChild(sc); })])
      .then(function(r){ var o = r[0];
        new window.Razorpay({key: o.key_id, order_id: o.order_id, amount: o.amount, currency: "INR", name: RZ.name, description: "Resume downloads (PDF and Word)", prefill: {email: v},
          handler: function(resp){ say("Payment received. Preparing your download...");
            api("/verify", {razorpay_order_id: resp.razorpay_order_id, razorpay_payment_id: resp.razorpay_payment_id, razorpay_signature: resp.razorpay_signature, email: v, product: "resume"})
              .then(function(j){ return accept(j.license); }).catch(function(e){ say("Paid, but unlocking failed: " + e.message + '. Use "I already paid" with payment ID ' + resp.razorpay_payment_id + ".", true); }); },
          modal: {ondismiss: function(){ say("Payment window closed. Nothing was charged."); }}}).open(); })
      .catch(function(e){ say("Could not start the payment: " + e.message, true); });
  });
}

/* ---------- small screens: one pane at a time ---------- */
$$(".rz-mobile-tabs button").forEach(function(b){ b.addEventListener("click", function(){
  var p = b.getAttribute("data-pane"); document.body.setAttribute("data-pane", p);
  $$(".rz-mobile-tabs button").forEach(function(o){ o.setAttribute("aria-selected", String(o === b)); });
  if(p === "check") document.getElementById("check").scrollIntoView(); else document.getElementById("builder").scrollIntoView();
  setTimeout(fit, 30);
}); });
document.body.setAttribute("data-pane", "form");

/* ---------- start ---------- */
drawSamples(); fillForm(); update();
Promise.all([verify(store(LKEY)), verify(store(COURSE_KEY))]).then(function(r){ if(r[0] || r[1]) setUnlocked(); });
if(document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
})();
