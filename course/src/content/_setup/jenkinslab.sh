# A real Jenkins LTS controller run natively with Java (no Docker) as the lab user on 127.0.0.1:8086, with the Pipeline,
# JUnit, Credentials Binding, Pipeline: Groovy Libraries, Input Step, Configuration as Code and Git plugins.
# The war and plugins are installed once in /opt/jenkins (see the comment at the end). Security is off: loopback lab only.
# Every lesson gets a fresh JENKINS_HOME in ~/lab/jenkins-home; Jenkins stops when the lesson ends.
pkill -u "$(id -u)" -f 'jenkins\.war' 2>/dev/null; pkill -u "$(id -u)" -f 'git daemon' 2>/dev/null; sleep 1
JENKINS=http://127.0.0.1:8086
export JENKINS_HOME=~/lab/jenkins-home
CASC=~/lab/casc                                   # Configuration as Code reads every *.yaml in this folder
rm -rf "$JENKINS_HOME" "$CASC" ~/.jenkins-cookies; mkdir -p "$JENKINS_HOME/plugins" "$CASC"
cp /opt/jenkins/plugins/*.jpi "$JENKINS_HOME/plugins/"
cat > "$CASC/00-base.yaml" <<'EOF'
jenkins:
  systemMessage: "Acme MailArchive CI (lab)"
  numExecutors: 4
  mode: NORMAL
unclassified:
  location:
    url: "http://127.0.0.1:8086/"
EOF
# jenkins_start: start the controller and wait until it answers (about 30 seconds)
jenkins_start() {
  CASC_JENKINS_CONFIG="$CASC" nohup java -Xmx1g -Djava.awt.headless=true -Djenkins.install.runSetupWizard=false \
    -Dhudson.model.DirectoryBrowserSupport.CSP= -jar /opt/jenkins/jenkins.war \
    --httpListenAddress=127.0.0.1 --httpPort=8086 > ~/lab/jenkins.log 2>&1 &
  for i in $(seq 1 120); do
    [ "$(curl -s -o /dev/null -w '%{http_code}' $JENKINS/api/json)" = 200 ] && return 0; sleep 1
  done; echo "jenkins did not start"; tail -20 ~/lab/jenkins.log
}
JAR=~/.jenkins-cookies
# jcurl = curl with a CSRF crumb and the cookie of the web session it belongs to (needed for every POST)
jcurl() { local c; c=$(curl -s -c $JAR "$JENKINS/crumbIssuer/api/json" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["crumbRequestField"]+":"+d["crumb"])'); curl -s -b $JAR -H "$c" "$@"; }
jpost() { jcurl -o /dev/null -w "%{http_code}\n" -X POST "$@"; }
# jjob NAME JENKINSFILE: create (or replace) a Pipeline job whose script is that file
jjob() {
  python3 - "$2" > ~/lab/.job.xml <<'PY'
import sys
from xml.sax.saxutils import escape
s = open(sys.argv[1]).read()
print(f"""<?xml version='1.1' encoding='UTF-8'?>
<flow-definition plugin="workflow-job"><keepDependencies>false</keepDependencies>
<definition class="org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition" plugin="workflow-cps"><script>{escape(s)}</script><sandbox>true</sandbox></definition>
<disabled>false</disabled></flow-definition>""")
PY
  if curl -s -o /dev/null -f "$JENKINS/job/$1/api/json"; then
    jcurl -o /dev/null -w "updated job $1: %{http_code}\n" -X POST -H 'Content-Type: application/xml' --data-binary @$HOME/lab/.job.xml "$JENKINS/job/$1/config.xml"
  else
    jcurl -o /dev/null -w "created job $1: %{http_code}\n" -X POST -H 'Content-Type: application/xml' --data-binary @$HOME/lab/.job.xml "$JENKINS/createItem?name=$1"
  fi
}
# jnext NAME: the number the next build of NAME will get
jnext() { curl -s "$JENKINS/job/$1/api/json?tree=nextBuildNumber" | python3 -c 'import sys,json; print(json.load(sys.stdin)["nextBuildNumber"])'; }
# jwait NAME [N]: wait until build N (default: the last one) has finished and print its result
jwait() { local b=${2:-lastBuild}; for i in $(seq 1 180); do r=$(curl -s "$JENKINS/job/$1/$b/api/json?tree=building,result" | python3 -c 'import sys,json; d=json.load(sys.stdin); print("building" if d["building"] else d["result"])' 2>/dev/null); [ -n "$r" ] && [ "$r" != "building" ] && { echo "$r"; return; }; sleep 1; done; echo timeout; }
# jstart NAME [param=value ...]: start a build without waiting; prints its number once it exists
jstart() {
  local job=$1; shift; local n; n=$(jnext "$job"); local args=()
  for p in "$@"; do args+=(--data-urlencode "$p"); done
  if [ ${#args[@]} -gt 0 ]; then jcurl -o /dev/null -X POST "${args[@]}" "$JENKINS/job/$job/buildWithParameters"
  else jcurl -o /dev/null -X POST "$JENKINS/job/$job/build"; fi
  for i in $(seq 1 30); do curl -s -o /dev/null -f "$JENKINS/job/$job/$n/api/json" && break; sleep 1; done
  echo "$n"
}
# jbuild NAME [param=value ...]: start a build, wait for it, print "NAME #N: RESULT"
jbuild() { local n; n=$(jstart "$@"); echo "$1 #$n: $(jwait "$1" "$n")"; }
# jinput NAME N ID proceed|abort: wait until build N is paused at the input step with that id, then answer it
jinput() {
  for i in $(seq 1 60); do curl -s "$JENKINS/job/$1/$2/wfapi/pendingInputActions" | grep -q "\"id\":\"$3\"" && break; sleep 1; done
  if [ "$4" = abort ]; then jpost "$JENKINS/job/$1/$2/input/$3/abort"; else jpost "$JENKINS/job/$1/$2/input/$3/proceedEmpty"; fi
}
# git_serve: a read-only Git server for the bare repositories in ~/lab/git, at git://127.0.0.1:9418/NAME.git
git_serve() {
  mkdir -p ~/lab/git
  git daemon --reuseaddr --listen=127.0.0.1 --port=9418 --base-path="$HOME/lab/git" --export-all "$HOME/lab/git" > ~/lab/git-daemon.log 2>&1 &
  sleep 1
}
# jlog NAME [N]: the console log of a build, without the [Pipeline] bookkeeping lines and blank lines
jlog() { curl -s "$JENKINS/job/$1/${2:-lastBuild}/consoleText" | grep -v '^\[Pipeline\]' | grep -v -e '^$' -e 'ErrorAction$ErrorId' | sed -E 's#/home/student/lab/jenkins-home#$JENKINS_HOME#g'; }
# jrawlog NAME [N]: the full console log, exactly as Jenkins stores it
jrawlog() { curl -s "$JENKINS/job/$1/${2:-lastBuild}/consoleText" | sed -E 's#/home/student/lab/jenkins-home#$JENKINS_HOME#g'; }
# jstages NAME [N]: every stage of a build with its result, as the stage view shows it. Stages that only group
# parallel or matrix branches are marked "(group)"; skipped stages say why they were skipped.
jstages() { python3 - "$JENKINS/job/$1/${2:-lastBuild}" <<'PY'
import sys, json, re, urllib.request
base = sys.argv[1]
get = lambda p: urllib.request.urlopen(base + p).read().decode()
log = get("/consoleText")
for s in json.loads(get("/wfapi/describe"))["stages"]:
    name, status = s["name"], s["status"]
    if f'Stage "{name}" skipped due to when conditional' in log or status == "NOT_EXECUTED": status = "SKIPPED (when was false)"
    elif f'Stage "{name}" skipped due to earlier failure' in log: status = "SKIPPED (earlier failure)"
    elif not json.loads(get(f"/execution/node/{s['id']}/wfapi/describe")).get("stageFlowNodes"): status = "(group)"
    print("%-28s %s" % (name, status))
PY
}
# jtests NAME [N]: the JUnit test summary Jenkins recorded for a build
jtests() { curl -s "$JENKINS/job/$1/${2:-lastBuild}/testReport/api/json" | python3 -c '
import sys, json
d = json.load(sys.stdin)
print("passed %d, failed %d, skipped %d" % (d["passCount"], d["failCount"], d["skipCount"]))
for s in d["suites"]:
    for c in s["cases"]:
        print("  %-8s %s.%s" % (c["status"], c["className"], c["name"]))'; }
mkdir -p ~/lab && cd ~/lab
# Installed once on the lab machine (as root), from archives.jenkins.io:
#   /opt/jenkins/jenkins.war            Jenkins LTS
#   /opt/jenkins/plugins/*.jpi          workflow-aggregator, pipeline-model-definition, junit, credentials-binding,
#                                       pipeline-groovy-lib, pipeline-input-step, configuration-as-code, git and their dependencies
