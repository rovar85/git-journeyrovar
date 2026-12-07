---
track: jenkins
title: "Shared libraries and testing pipelines"
short: Shared libraries
sub: Stop copying the same steps into every Jenkinsfile. Build a real shared library with vars/, src/ and resources/, register it with Configuration as Code, load it with @Library, release it with version tags, and test pipelines before they run in production by linting, replaying and unit testing.
---

:::goals
- explain what goes in `vars/`, `src/` and `resources/` of a shared library, and where library code runs
- register a library with Configuration as Code and load it with `@Library`
- release library versions as Git tags and pin pipelines to them, and see what a breaking change does
- lint a Jenkinsfile before committing it, and try a change with *Replay* without committing it
- unit test library code with plain Groovy and mocked pipeline steps, without a Jenkins server
:::

## Why a shared library

By now the MailArchive team has a dozen Jenkinsfiles: arcsvc, the indexer, the storage service, nightly jobs. Each one has its own copy of "check the config, deploy to the servers, tell the team". When the deploy procedure changes, someone edits twelve files and misses two.

A **shared library** is a Git repository of pipeline code that every Jenkinsfile can load. It has a fixed layout:

| Folder | Holds | Used as |
|---|---|---|
| `vars/` | one `name.groovy` per **custom step**, with a `call()` method | `maDeploy servers: [...]` in any Jenkinsfile |
| `src/` | ordinary Groovy classes in packages | `import com.acme.ma.ArcConfig` |
| `resources/` | non-Groovy files: templates, scripts, JSON | `libraryResource 'com/acme/ma/arcsvc.conf.template'` |

One fact shapes everything below: **library code runs on the controller**, inside the pipeline engine, like the Groovy in the Jenkinsfile itself. Only `sh`, `bat` and similar steps run on the agent. Keep heavy work (parsing huge files, network calls, loops over thousands of items) in `sh` steps, and keep library Groovy small: it decides *what* to run.

@setup jenkinslab

```run
jenkins_start
git_serve
curl -sI $JENKINS/ | grep -i '^x-jenkins:'
```

## The library: vars, src and resources

The library has one class (`ArcConfig`: parse `arcsvc.conf` and list its problems), three steps and one template.

```run
mkdir -p ~/lab/src/ma-pipeline-lib && cd ~/lab/src/ma-pipeline-lib && git init -q -b main
git config user.name "MA Platform Team"; git config user.email "platform@acme.example"
mkdir -p src/com/acme/ma vars resources/com/acme/ma
cat > src/com/acme/ma/ArcConfig.groovy <<'EOF'
package com.acme.ma

import com.cloudbees.groovy.cps.NonCPS

/** Reads arcsvc.conf ('key = value', '#' comments) and checks it. Pure functions: easy to unit test. */
class ArcConfig implements Serializable {
    static final List<String> REQUIRED = ['server_name', 'sql_server', 'max_index_threads', 'log_level']
    static final List<String> LEVELS = ['debug', 'info', 'warn', 'error']

    @NonCPS
    static Map<String, String> parse(String text) {
        Map<String, String> cfg = [:]
        for (String raw : text.readLines()) {
            String line = raw.split('#', 2)[0].trim()
            if (line) {
                String[] kv = line.split('=', 2)
                cfg[kv[0].trim()] = kv.length > 1 ? kv[1].trim() : ''
            }
        }
        return cfg
    }

    @NonCPS
    static List<String> problems(Map<String, String> cfg) {
        List<String> found = REQUIRED.findAll { !cfg.containsKey(it) }.collect { "missing ${it}".toString() }
        if (cfg.log_level && !(cfg.log_level in LEVELS)) found << "bad log_level: ${cfg.log_level}".toString()
        String threads = cfg.max_index_threads ?: '1'
        if (!threads.isInteger() || !(threads.toInteger() in 1..32)) found << "max_index_threads must be 1 to 32, not ${threads}".toString()
        return found
    }
}
EOF
cat > vars/maValidateConfig.groovy <<'EOF'
import com.acme.ma.ArcConfig

/** maValidateConfig 'arcsvc.conf': fail the build if the config has problems; returns the parsed config. */
def call(String path = 'arcsvc.conf') {
    Map cfg = ArcConfig.parse(readFile(path))
    List found = ArcConfig.problems(cfg)
    for (String p : found) { echo "config problem: ${p}" }
    if (found) { error "${path} has ${found.size()} problem(s)" }
    echo "${path}: ok (server ${cfg.server_name})"
    return cfg
}
EOF
cat > vars/maDeploy.groovy <<'EOF'
/** maDeploy servers: ['MA01'], version: '1.5.0': render arcsvc.conf for each server and install it. */
def call(Map args = [:]) {
    if (!args.servers) { error 'maDeploy: servers is required' }
    String version = args.version ?: env.BUILD_NUMBER
    String template = libraryResource 'com/acme/ma/arcsvc.conf.template'
    for (String server : args.servers) {
        writeFile file: "out/${server}/arcsvc.conf", text: template.replace('@SERVER@', server).replace('@VERSION@', version)
        sh "mkdir -p \$HOME/lab/servers/${server} && cp out/${server}/arcsvc.conf \$HOME/lab/servers/${server}/"
        echo "maDeploy: ${server} now runs arcsvc ${version}"
    }
}
EOF
cat > vars/maNotify.groovy <<'EOF'
/** maNotify currentBuild.currentResult: one standard message for the MailArchive team. */
def call(String result) {
    echo "[MailArchive CI] ${env.JOB_NAME} #${env.BUILD_NUMBER}: ${result}"
}
EOF
cat > resources/com/acme/ma/arcsvc.conf.template <<'EOF'
# generated by maDeploy - do not edit on the server
server_name = @SERVER@
arcsvc_version = @VERSION@
sql_server = SQL01
max_index_threads = 4
log_level = info
EOF
git add -A && git commit -q -m "ma-lib: ArcConfig, maValidateConfig, maDeploy, maNotify"
git tag v1.0
git clone -q --bare . ~/lab/git/ma-pipeline-lib.git && git remote add origin ~/lab/git/ma-pipeline-lib.git
find . -path ./.git -prune -o -type f -print | sort
git tag
```

Three details matter in this code:

- A file in `vars/` becomes a step named after the file. `maDeploy servers: ['MA01']` calls `call(Map args)` in `vars/maDeploy.groovy`.
- Pipeline Groovy is transformed so that a build can pause and survive a controller restart (this is called **CPS**). Some Groovy features, especially closures passed to `findAll` and `collect`, do not work correctly under that transformation. `@NonCPS` marks a method to run as plain Groovy; use it for small, pure functions such as `parse` and `problems`, and never call pipeline steps (`sh`, `echo`) from inside one.
- The version is a **Git tag**, `v1.0`. Pipelines ask for a tag, so the library authors can keep changing `main` without breaking anyone.

## Register the library with Configuration as Code

Jenkins must know where the library lives. In the UI this is *Manage Jenkins, System, Global Trusted Pipeline Libraries*; as code it is a few lines of YAML. `defaultVersion` is what a pipeline gets when it asks for the library without a version, and `allowVersionOverride` lets a pipeline ask for another tag. The running controller re-reads the YAML folder when told to, with no restart:

```run
cat > ~/lab/casc/20-libraries.yaml <<'EOF'
unclassified:
  globalLibraries:
    libraries:
      - name: "ma-lib"
        defaultVersion: "v1.0"
        allowVersionOverride: true
        implicit: false
        retriever:
          modernSCM:
            scm:
              git:
                remote: "git://127.0.0.1:9418/ma-pipeline-lib.git"
EOF
jpost $JENKINS/configuration-as-code/reload
jcurl -X POST $JENKINS/configuration-as-code/export | sed -n '/globalLibraries:/,/remote:/p'
```

The `302` (a redirect back to the configuration page) means the reload was accepted; the export is Jenkins's own view of its configuration, which now includes the library. It lists only values that differ from the defaults, which is why `allowVersionOverride: true` and `implicit: false` do not appear. Keep this YAML in Git with the rest of the controller's configuration (lesson 6): rebuilding the controller then brings the library setting back too. `implicit: false` means a pipeline must ask for the library; `implicit: true` loads it into every pipeline, which is convenient but makes every build depend on it silently.

## Use it from a Jenkinsfile

`@Library('ma-lib') _` at the top loads the library at its default version. The `_` is required: an annotation in Groovy must be attached to something, and `_` is a placeholder for "nothing else to import". The arcsvc Jenkinsfile shrinks to what is specific to arcsvc:

```run
mkdir -p ~/lab/src/arcsvc && cd ~/lab/src/arcsvc && git init -q -b main
git config user.name "MA Dev"; git config user.email "dev@acme.example"
printf '# Acme MailArchive service settings\nserver_name = MA01\nsql_server = SQL01\nmax_index_threads = 4\nlog_level = info\n' > arcsvc.conf
git add -A && git commit -q -m "arcsvc config" && git clone -q --bare . ~/lab/git/arcsvc.git && git remote add origin ~/lab/git/arcsvc.git
mkdir -p ~/lab/pipelines && cd ~/lab/pipelines
cat > app.groovy <<'EOF'
@Library('ma-lib') _

pipeline {
    agent any
    stages {
        stage('Checkout') { steps { git url: 'git://127.0.0.1:9418/arcsvc.git', branch: 'main' } }
        stage('Validate') { steps { maValidateConfig 'arcsvc.conf' } }
        stage('Deploy')   { steps { maDeploy servers: ['MA01', 'MA02'], version: "1.5.${BUILD_NUMBER}" } }
    }
    post {
        always { maNotify currentBuild.currentResult }
    }
}
EOF
jjob ma-app app.groovy
jbuild ma-app
jlog ma-app | grep -E '^(Loading library|Attempting|Checking out Revision|arcsvc.conf|maDeploy|\[MailArchive)' | sed -E 's/[0-9a-f]{40}/<commit>/'
cat ~/lab/servers/MA02/arcsvc.conf
```

The log shows the whole chain: Jenkins resolved `v1.0` to a commit in the library repository, checked it out, and the three custom steps ran. The file on MA02 came from the template in `resources/`.

A broken config is now caught by the shared step, with the same messages in every project that uses it:

```run
cd ~/lab/src/arcsvc
sed -i 's/^log_level = info/log_level = verbose/; /^sql_server/d' arcsvc.conf
git commit -qam "Change logging" && git push -q origin main
jbuild ma-app
jstages ma-app
jlog ma-app | grep -E '^(config problem|ERROR|\[MailArchive)'
```

## Versions: tags, pinning and a breaking change

The platform team now releases two new versions. `v1.1` adds the build URL to the notification, a compatible change. `v2.0` makes `maDeploy` require an `environment` argument: a **breaking** change, so the major version goes up.

```run
cd ~/lab/src/arcsvc && git revert --no-edit HEAD > /dev/null && git push -q origin main
cd ~/lab/src/ma-pipeline-lib
sed -i 's|#${env.BUILD_NUMBER}: ${result}"|#${env.BUILD_NUMBER}: ${result} (${env.BUILD_URL})"|' vars/maNotify.groovy
git commit -qam "maNotify: include the build URL" && git tag v1.1
python3 - <<'EOF'
p = "vars/maDeploy.groovy"; s = open(p).read()
s = s.replace("if (!args.servers) { error 'maDeploy: servers is required' }",
              "if (!args.servers) { error 'maDeploy: servers is required' }\n    if (!(args.environment in ['test', 'prod'])) { error \"maDeploy: environment must be 'test' or 'prod', got: ${args.environment}\" }")
s = s.replace('now runs arcsvc ${version}"', 'now runs arcsvc ${version} (${args.environment})"')
s = s.replace("maDeploy servers: ['MA01'], version: '1.5.0'", "maDeploy servers: ['MA01'], version: '1.5.0', environment: 'prod'")
open(p, "w").write(s)
EOF
git commit -qam "maDeploy: environment is now required (breaking)" && git tag v2.0
git push -q origin main --tags
git log --oneline --decorate | sed -E 's/^[0-9a-f]+ //'
```

Nothing changed for `ma-app`: it asks for the default version, and the default is still `v1.0`. A team that wants the new features opts in by naming a version. One pipeline asks for `v2.0` but has not been updated for the breaking change, one has:

```run
cd ~/lab/pipelines
jbuild ma-app > /dev/null; jlog ma-app | grep -E '^(Loading library|\[MailArchive)'
sed "s/@Library('ma-lib')/@Library('ma-lib@v2.0')/" app.groovy > app-v2.groovy
jjob ma-app-v2 app-v2.groovy > /dev/null && jbuild ma-app-v2
jlog ma-app-v2 | grep -E '^(Loading library|ERROR|\[MailArchive)'
sed -i "s/version: \"1.5.\${BUILD_NUMBER}\"/&, environment: 'prod'/" app-v2.groovy
grep maDeploy app-v2.groovy
jjob ma-app-v2 app-v2.groovy > /dev/null && jbuild ma-app-v2
jlog ma-app-v2 | grep -E '^(Loading library|maDeploy|\[MailArchive)'
```

This is the whole point of versioning: the library team could ship a breaking change on a Tuesday afternoon without breaking a single existing build, and each team upgraded when it was ready, getting a clear error message rather than a mysterious failure. The rules that make it work:

- Tag releases with **semantic versions**: patch for fixes, minor for compatible additions, major for breaking changes.
- Pin the default in Configuration as Code to a tag, and move it forward deliberately.
- `@Library('ma-lib@main')` (a branch) is useful while developing the library, but in production it means any merge to `main` changes every pipeline at once.
- A step that rejects bad arguments with a clear `error` turns an upgrade mistake into a one-line fix.

## Testing pipelines before they run for real

A pipeline that only fails when it runs is expensive to debug: each attempt is a commit, a push and a build. Three tools shorten the loop.

### 1. Lint the Jenkinsfile

The declarative pipeline plugin includes a validator. It checks the structure (sections, directives, step names) without running anything. Run it before committing, or in a Git pre-commit hook:

```run
cd ~/lab/pipelines
jcurl -X POST -F "jenkinsfile=<app.groovy" $JENKINS/pipeline-model-converter/validate
cat > broken.groovy <<'EOF'
pipeline {
    agent any
    stages {
        stage('Validate') {
            step { sh 'echo checking' }
        }
        stage('Deploy') {
            when { branch 'main' }
            steps { sh 'echo deploying' }
            post { allways { echo 'done' } }
        }
    }
}
EOF
jcurl -X POST -F "jenkinsfile=<broken.groovy" $JENKINS/pipeline-model-converter/validate
```

Two typos, two precise errors with line numbers: `step` instead of `steps`, and `allways`. With security on, the same call needs a user and an API token (`curl -u user:token ...`), and the Jenkins CLI offers the same check as `declarative-linter`. The linter checks structure only: a wrong shell command or a misspelt credential ID still passes.

### 2. Replay: try a change without committing it

*Replay* (on every Pipeline build page) reruns a build with an edited copy of its Jenkinsfile. It is ideal for "what if I change this one line": no commit, no push. The edit is not saved anywhere, so once it works, put it in Git. Here it is through the same REST endpoint the *Run* button posts to, replaying the last build of `ma-app` with MA03 instead of MA01 and MA02:

```run
cd ~/lab/pipelines
last=$(curl -s "$JENKINS/job/ma-app/api/json?tree=lastBuild%5Bnumber%5D" | python3 -c 'import sys,json; print(json.load(sys.stdin)["lastBuild"]["number"])')
sed "s/servers: \['MA01', 'MA02'\]/servers: ['MA03']/" app.groovy > replay.groovy
n=$(jnext ma-app)
jcurl -o /dev/null -w "replay: %{http_code}\n" -X POST --data-urlencode "json=$(python3 -c 'import json; print(json.dumps({"mainScript": open("replay.groovy").read()}))')" "$JENKINS/job/ma-app/$last/replay/run"
echo "ma-app #$n: $(jwait ma-app $n)"
curl -s "$JENKINS/job/ma-app/$n/api/json" | python3 -c 'import sys,json; d=json.load(sys.stdin); print([c["shortDescription"] for a in d["actions"] for c in a.get("causes", [])])'
jlog ma-app $n | grep -E '^maDeploy'
```

The `302` is the redirect to the new build. It records its cause, *Replayed #3*, and deployed only to MA03. The job's own Jenkinsfile is unchanged: the next normal build deploys to MA01 and MA02 again. Replay needs the *Run / Replay* permission, which on a real controller should be limited to the people who could also change the Jenkinsfile in Git.

### 3. Unit test the library, without Jenkins

`src/` classes are ordinary Groovy, and a `vars/` step is a Groovy script whose pipeline steps can be replaced by fakes that only record what they were asked to do. That is the whole idea behind **JenkinsPipelineUnit**, the usual test framework for shared libraries. Here it is in miniature, with the Groovy runtime that ships inside the Jenkins war, so that no build tool or download is needed. The only other piece is the small jar that defines `@NonCPS`, taken from the Pipeline plugin; that is also why `ArcConfig.groovy` imports `NonCPS` explicitly: Jenkins adds the import silently, plain Groovy does not.

```run
mkdir -p ~/lab/tools && cd ~/lab/tools
unzip -o -q -j /opt/jenkins/jenkins.war 'WEB-INF/lib/groovy-all-*.jar'
unzip -o -q -j /opt/jenkins/plugins/workflow-cps.jpi 'WEB-INF/lib/groovy-cps-*.jar'
ls ~/lab/tools
# groovy FILE: run a Groovy script with the two jars and the library's src/ folder on the class path
groovy() { java -cp "$(ls ~/lab/tools/*.jar | tr '\n' ':')src" groovy.ui.GroovyMain "$@"; }
cd ~/lab/src/ma-pipeline-lib && mkdir -p test
cat > test/LibraryTest.groovy <<'EOF'
// Unit tests for ma-lib. Run from the library folder: groovy test/LibraryTest.groovy
import com.acme.ma.ArcConfig

def tests = [:]
tests['parse ignores comments and spaces'] = {
    assert ArcConfig.parse('# c\nlog_level =  info  # inline\n') == [log_level: 'info']
}
tests['a complete config has no problems'] = {
    assert ArcConfig.problems(ArcConfig.parse('server_name = MA01\nsql_server = SQL01\nmax_index_threads = 4\nlog_level = info')) == []
}
tests['missing keys and bad values are reported'] = {
    assert ArcConfig.problems([server_name: 'MA01', max_index_threads: '64', log_level: 'loud']) ==
        ['missing sql_server', 'bad log_level: loud', 'max_index_threads must be 1 to 32, not 64']
}

// A fake pipeline: each step records its call instead of doing anything.
def runStep(String name, Map args) {
    def calls = []
    def binding = new Binding(env: [BUILD_NUMBER: '7'])
    binding.sh = { String cmd -> calls << 'sh ' + cmd }
    binding.echo = { String msg -> calls << 'echo ' + msg }
    binding.writeFile = { Map m -> calls << 'writeFile ' + m.file; binding.lastFile = m.text }
    binding.libraryResource = { String path -> new File("resources/${path}").text }
    binding.error = { String msg -> throw new IllegalStateException(msg) }
    def step = new GroovyShell(this.class.classLoader, binding).parse(new File("vars/${name}.groovy"))
    step.call(args)
    return [calls: calls, lastFile: binding.lastFile]
}
tests['maDeploy writes one config per server and copies it'] = {
    def r = runStep('maDeploy', [servers: ['MA01', 'MA02'], version: '2.0.1', environment: 'test'])
    assert r.calls.count { it.startsWith('sh ') } == 2
    assert r.calls.contains('echo maDeploy: MA02 now runs arcsvc 2.0.1 (test)')
    assert r.lastFile.contains('server_name = MA02') && r.lastFile.contains('arcsvc_version = 2.0.1')
}
tests['maDeploy rejects an unknown environment'] = {
    try { runStep('maDeploy', [servers: ['MA01'], environment: 'staging']); assert false, 'no error raised' }
    catch (IllegalStateException e) { assert e.message.contains("must be 'test' or 'prod'") }
}

int failed = 0
tests.each { name, body ->
    try { body(); println "PASS  ${name}" }
    catch (Throwable t) { failed++; println "FAIL  ${name}\n      ${t.message?.readLines()?.first()}" }
}
println "${tests.size() - failed} passed, ${failed} failed"
System.exit(failed ? 1 : 0)
EOF
groovy test/LibraryTest.groovy
```

Five tests in a second or two, with no Jenkins involved. Now a library developer makes a plausible mistake: they "simplify" the thread check and lose the upper limit. The tests catch it before anything is tagged:

```run
cd ~/lab/src/ma-pipeline-lib
sed -i 's/!(threads.toInteger() in 1..32)/threads.toInteger() < 1/' src/com/acme/ma/ArcConfig.groovy
groovy test/LibraryTest.groovy; echo "exit code: $?"
git checkout -q src/com/acme/ma/ArcConfig.groovy
```

The non-zero exit code is what makes this useful in CI: the library repository gets its own small pipeline that runs these tests on every push and refuses to tag a release when they fail. For bigger libraries, use JenkinsPipelineUnit with Gradle or Maven. **Example (not run here)**: it needs Gradle and access to the Maven Central repository.

```groovy:test/MaDeployTest.groovy (Example, not run here)
import com.lesfurets.jenkins.unit.BasePipelineTest
import org.junit.jupiter.api.*
import static org.junit.jupiter.api.Assertions.*

class MaDeployTest extends BasePipelineTest {
    @BeforeEach
    void setUp() {
        super.setUp()
        helper.registerAllowedMethod('libraryResource', [String]) { 'server_name = @SERVER@\n' }
    }

    @Test
    void deploysEachServer() {
        def step = loadScript('vars/maDeploy.groovy')
        step.call(servers: ['MA01', 'MA02'], version: '2.0.1', environment: 'prod')
        assertEquals(2, helper.callStack.findAll { it.methodName == 'sh' }.size())
        printCallStack()
    }
}
```

The last level is an **integration test**: a throwaway Jenkins (exactly like the one in this lab, or the `JenkinsRule` test harness) that runs a sample Jenkinsfile against a branch of the library before it is tagged.

<!-- deeper -->
## Worked solution: a new step, tested, released and used

Task: add `maSmokeTest servers: [...]` that checks each server's installed `arcsvc.conf` names that server, test it with a fake `sh`, release it as `v2.1`, and use it from `ma-app-v2`.

```run
cd ~/lab/src/ma-pipeline-lib
cat > vars/maSmokeTest.groovy <<'EOF'
/** maSmokeTest servers: ['MA01']: each server's installed config must name that server. */
def call(Map args = [:]) {
    for (String server : args.servers) {
        int rc = sh(script: "grep -qx 'server_name = ${server}' \$HOME/lab/servers/${server}/arcsvc.conf", returnStatus: true)
        if (rc != 0) { error "maSmokeTest: ${server} does not run a config for ${server}" }
        echo "maSmokeTest: ${server} ok"
    }
}
EOF
cat > test/SmokeTest.groovy <<'EOF'
def run(int rc) {
    def calls = []
    def b = new Binding()
    b.sh = { Map m -> calls << m.script; rc }
    b.echo = { String s -> calls << s }
    b.error = { String s -> throw new IllegalStateException(s) }
    new GroovyShell(b).parse(new File('vars/maSmokeTest.groovy')).call(servers: ['MA01', 'MA03'])
    calls
}
assert run(0) == ["grep -qx 'server_name = MA01' \$HOME/lab/servers/MA01/arcsvc.conf", 'maSmokeTest: MA01 ok',
                  "grep -qx 'server_name = MA03' \$HOME/lab/servers/MA03/arcsvc.conf", 'maSmokeTest: MA03 ok']
try { run(1); assert false } catch (IllegalStateException e) { assert e.message == 'maSmokeTest: MA01 does not run a config for MA01' }
println 'PASS  maSmokeTest checks every server and fails on the first bad one'
EOF
groovy test/SmokeTest.groovy
git add -A && git commit -qm "maSmokeTest step" && git tag v2.1 && git push -q origin main --tags
cd ~/lab/pipelines
sed -i "s/ma-lib@v2.0/ma-lib@v2.1/; s/stage('Deploy') .*/&\n        stage('Smoke test') { steps { maSmokeTest servers: ['MA01', 'MA02'] } }/" app-v2.groovy
jcurl -X POST -F "jenkinsfile=<app-v2.groovy" $JENKINS/pipeline-model-converter/validate
jjob ma-app-v2 app-v2.groovy > /dev/null && jbuild ma-app-v2
jlog ma-app-v2 | grep -E '^(Loading library|maDeploy|maSmokeTest|\[MailArchive)'
```

The order is the habit to keep: write the step, unit test it, tag a new minor version (adding a step is not breaking), lint the Jenkinsfile that uses it, then run it.

:::warn Common mistakes
- **Pinning to a branch in production.** `@Library('ma-lib@main')` means every merge changes every pipeline at once. Pin to tags.
- **Breaking a step without a major version.** Renaming an argument or making one required is a breaking change: new major tag, clear error message.
- **Heavy work in library Groovy.** It runs on the controller and slows every build on it. Do the work in `sh` on the agent.
- **Closures in CPS code, or steps inside `@NonCPS`.** Use `@NonCPS` for small pure helpers only, and call `sh`, `echo` and other steps only from normal (CPS) methods.
- **Forgetting the `_`** after `@Library('ma-lib')` when nothing is imported.
- **Treating Replay as a fix.** A replayed change is not stored anywhere; commit it, or the next build undoes it.
- **No tests for the library.** Every pipeline depends on it; a five-second unit test run on each push is the cheapest insurance you will buy.
:::
<!-- /deeper -->

:::recap
- A shared library is a Git repo: `vars/` for custom steps, `src/` for classes, `resources/` for files read with `libraryResource`.
- Library Groovy runs on the controller; real work belongs in `sh` steps on agents.
- Register the library with Configuration as Code (`unclassified.globalLibraries`), with a `defaultVersion` and `allowVersionOverride`.
- `@Library('name') _` loads the default version; `@Library('name@v2.0') _` asks for a tag.
- Release with semantic version tags; breaking changes get a new major version and clear errors.
- Lint with `pipeline-model-converter/validate`, experiment with Replay, unit test with fake steps (JenkinsPipelineUnit), integration test on a throwaway Jenkins.
:::

:::try Your turn
Add a `dryRun` argument to `maDeploy`: when it is `true`, the step only prints which file it would write for each server. Write a unit test that proves no `sh` call happens in dry-run mode, release it with the right version tag (is it breaking?), and use it from a pipeline with a `DRY_RUN` boolean parameter.
:::

:::quiz
? Where does a custom step called `maDeploy` live in a shared library?
+ `vars/maDeploy.groovy`, with a `call()` method
- `src/maDeploy.java`
- `resources/maDeploy.yaml`
- In the Jenkinsfile
! Each file in `vars/` becomes a step named after the file.
? Where does the Groovy code of a shared library run?
- On the agent that runs the stage
+ On the controller, inside the pipeline engine; only steps like `sh` run on the agent
- In the user's browser
- In a separate container
! Keep heavy work in `sh` steps.
? The library team makes the `environment` argument of `maDeploy` required. What should they do?
- Push to `main`; everyone gets it at once
+ Release it as a new major version tag, and keep old tags working
- Delete the old tags
- Change the default version immediately
! Pipelines pinned to older tags keep working until they opt in.
? What does the `pipeline-model-converter/validate` endpoint check?
+ The structure of a declarative Jenkinsfile: sections, directives and step names
- That every shell command succeeds
- That the credentials exist
- That the library tests pass
! It is a linter; it does not run anything.
? A colleague fixed a build with Replay. What is still missing?
- Nothing, Replay saves the change
+ Committing the change to the Jenkinsfile in Git, because Replay changes only that one build
- Restarting Jenkins
- Running Replay a second time
! The next normal build uses the Jenkinsfile from Git again.
:::
