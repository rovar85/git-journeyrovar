---
track: jenkins
title: "Advanced declarative pipelines: parallel, matrix, when, approvals, retries and test reports"
short: Advanced pipelines
sub: Grow one real Jenkinsfile for the arcsvc service step by step on a live Jenkins. Run checks in parallel, publish JUnit results, pass files between stages with stash, deploy only when a condition holds, wait for a human approval that times out, bind credentials without leaking them, test every server in a matrix, and survive flaky steps with retry and timeout.
---

:::goals
- run independent checks side by side with `parallel`, and publish their results with `junit`
- hand files from one stage to another with `stash` and `unstash`
- skip or run stages with `when`, and pause for a human with `input` wrapped in a `timeout`
- bind credentials with `credentials()` and `withCredentials`, and see what masking does and does not protect
- react to every outcome with `post` conditions, and test a grid of combinations with `matrix`
- make a flaky step survivable with `retry`, and a hanging step harmless with `timeout`
:::

## The lab: a real Jenkins, run natively

Lessons 3 and 4 explained the Jenkinsfile and ran the stage commands as a script. This lesson runs **real pipelines on a real Jenkins LTS controller** with the Pipeline plugins installed. It runs as a normal program with Java (no container), as the lab user, on `127.0.0.1:8086`, with a fresh home folder for every run of the lesson. Security is switched off because nothing outside this machine can reach it; never do that on a shared server.

The controller is configured by **Configuration as Code** (lesson 6): every YAML file in `~/lab/casc` is read at start-up. Before starting it, we add one more file that creates the two credentials the pipelines will need. The secret values are read from environment variables, so they never appear in the YAML file or in Git.

@setup jenkinslab

```run
cat > ~/lab/casc/10-credentials.yaml <<'EOF'
credentials:
  system:
    domainCredentials:
      - credentials:
          - usernamePassword:
              scope: GLOBAL
              id: ma-sql
              description: "arcsvc login for SQL01"
              username: arcsvc
              password: "${MA_SQL_PASSWORD}"
          - string:
              scope: GLOBAL
              id: ma-deploy-token
              description: "token for the MailArchive deploy API"
              secret: "${MA_DEPLOY_TOKEN}"
EOF
export MA_SQL_PASSWORD='Arc-Sql-2026!' MA_DEPLOY_TOKEN='ma-tok-7f3e9a'
jenkins_start
curl -sI $JENKINS/ | grep -i '^x-jenkins:'
curl -sg "$JENKINS/pluginManager/api/json?depth=1&tree=plugins[shortName,version]" | python3 -c '
import sys, json
wanted = ["workflow-aggregator", "pipeline-model-definition", "junit", "credentials-binding", "pipeline-input-step", "configuration-as-code", "git"]
have = {p["shortName"]: p["version"] for p in json.load(sys.stdin)["plugins"]}
for w in wanted: print(w.ljust(28), have.get(w, "missing"))
print(len(have), "plugins in total, including dependencies")'
curl -s "$JENKINS/credentials/store/system/domain/_/api/json?depth=1" | python3 -c '
import sys, json
for c in json.load(sys.stdin)["credentials"]: print("credential:", c["id"], "-", c["description"])'
```

The `credential:` lines prove the YAML was applied: Jenkins knows the IDs `ma-sql` and `ma-deploy-token`, and the API shows their descriptions but never their values. (The number after each plugin name is its version; yours may be newer.)

## The project: arcsvc in a Git repository

The pipelines build **arcsvc**, the Acme MailArchive service that runs on MA01, MA02 and MA03. The repository holds a small Python package that reads and checks `arcsvc.conf`, its unit tests, and a pretend deployment script that "installs" the package into `~/lab/servers/<server>`. It is served by a real Git server on the lab machine (`git daemon`), the same way Jenkins would clone from GitHub or GitLab.

```run
mkdir -p ~/lab/src/arcsvc && cd ~/lab/src/arcsvc && git init -q -b main
git config user.name "MA Dev"; git config user.email "dev@acme.example"
mkdir -p arcsvc tests
cat > arcsvc.conf <<'EOF'
# Acme MailArchive service settings
server_name = MA01
sql_server = SQL01
max_index_threads = 4
log_level = info
EOF
touch arcsvc/__init__.py
cat > arcsvc/config.py <<'EOF'
"""Read and check arcsvc.conf: 'key = value' lines, '#' starts a comment."""
REQUIRED = ["server_name", "sql_server", "max_index_threads", "log_level"]
LEVELS = {"debug", "info", "warn", "error"}

def parse(text):
    cfg = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            key, _, value = line.partition("=")
            cfg[key.strip()] = value.strip()
    return cfg

def problems(cfg):
    found = [f"missing {key}" for key in REQUIRED if key not in cfg]
    if cfg.get("log_level", "info") not in LEVELS:
        found.append(f"bad log_level: {cfg['log_level']}")
    threads = cfg.get("max_index_threads", "1")
    if not threads.isdigit() or not 1 <= int(threads) <= 16:
        found.append(f"max_index_threads must be 1 to 16, not {threads}")
    return found
EOF
cat > arcsvc/check.py <<'EOF'
import sys
from arcsvc.config import parse, problems
cfg = parse(open(sys.argv[1]).read())
errors = problems(cfg)
for e in errors: print(f"{sys.argv[1]}: {e}")
print(f"{sys.argv[1]}: {'ok' if not errors else 'NOT ok'} (server {cfg.get('server_name', '?')})")
sys.exit(1 if errors else 0)
EOF
cat > tests/test_config.py <<'EOF'
from arcsvc.config import parse, problems

GOOD = "server_name = MA01\nsql_server = SQL01\nmax_index_threads = 4\nlog_level = info\n"

def test_comments_are_ignored():
    assert parse("# hello\nlog_level = info  # inline\n") == {"log_level": "info"}

def test_complete_config_has_no_problems():
    assert problems(parse(GOOD)) == []

def test_missing_key_is_reported():
    assert problems(parse("server_name = MA01\n")) == ["missing sql_server", "missing max_index_threads", "missing log_level"]

def test_thread_limit():
    assert problems(parse(GOOD.replace("= 4", "= 64"))) == ["max_index_threads must be 1 to 16, not 64"]
EOF
cat > deploy.sh <<'EOF'
#!/bin/bash
# Pretend deployment: unpack the package into ~/lab/servers/SERVER and set the server name.
set -eu
server=$1; pkg=$(ls dist/arcsvc-*.tar.gz)
mkdir -p ~/lab/servers/$server && tar xzf "$pkg" -C ~/lab/servers/$server
sed -i "s/^server_name = .*/server_name = $server/" ~/lab/servers/$server/arcsvc.conf
echo "$server: installed $(basename "$pkg") (SQL login: ${SQL_USR:-none})"
EOF
chmod +x deploy.sh
git add -A && git commit -q -m "arcsvc config checker, tests and deploy script"
git clone -q --bare . ~/lab/git/arcsvc.git && git remote add origin ~/lab/git/arcsvc.git
git_serve
git ls-remote git://127.0.0.1:9418/arcsvc.git
```

`git ls-remote` asks the Git server which branches it has: `main` is there, so Jenkins can clone `git://127.0.0.1:9418/arcsvc.git`.

## Version 1: parallel checks, JUnit results, stash and unstash

Three checks do not depend on each other: a lint (does the Python even compile), the unit tests, and a check of the real config file. Run one after another they take the sum of their times; inside `parallel` they take the time of the slowest. The unit tests write a JUnit XML report, and the `junit` step turns it into test results that Jenkins keeps and graphs per build.

After the checks, `Package` builds a tarball and **stashes** it: Jenkins copies the files to the controller under a name. Any later stage, even one on a different agent with an empty workspace, can **unstash** that name to get the exact same files. Here the `Deliver` stage unstashes into an empty folder to prove it works without anything else from the workspace.

```run
mkdir -p ~/lab/pipelines && cd ~/lab/pipelines
cat > ci.groovy <<'EOF'
pipeline {
    agent any
    options {
        timeout(time: 10, unit: 'MINUTES')            // the whole build may take at most 10 minutes
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }
    environment {
        VERSION = "1.4.${BUILD_NUMBER}"
    }
    stages {
        stage('Checkout') {
            steps { git url: 'git://127.0.0.1:9418/arcsvc.git', branch: 'main' }
        }
        stage('Checks') {
            parallel {
                stage('Lint') {
                    steps { sh 'python3 -m py_compile arcsvc/*.py && echo "lint: all modules compile"' }
                }
                stage('Unit tests') {
                    steps { sh 'python3 -m pytest -q -p no:cacheprovider --junitxml=reports/unit.xml tests/' }
                    post { always { junit 'reports/unit.xml' } }
                }
                stage('Config check') {
                    steps { sh 'python3 -m arcsvc.check arcsvc.conf' }
                }
            }
        }
        stage('Package') {
            steps {
                sh 'rm -rf dist && mkdir dist && tar czf dist/arcsvc-$VERSION.tar.gz arcsvc arcsvc.conf && ls dist'
                stash name: 'pkg', includes: 'dist/*.tar.gz'
            }
        }
        stage('Deliver') {
            steps {
                dir('delivery') {
                    deleteDir()                      // start from an empty folder
                    unstash 'pkg'
                    sh 'find . -type f'
                }
            }
        }
    }
    post {
        success { echo "arcsvc ${VERSION}: all stages passed" }
        failure { echo "arcsvc ${VERSION} FAILED: tell the MailArchive team" }
    }
}
EOF
jjob ma-ci ci.groovy
jbuild ma-ci
jstages ma-ci
jtests ma-ci
```

`jjob` creates a Pipeline job from the file through the REST API, `jbuild` starts it and waits, `jstages` lists every stage with its result (a stage that only holds parallel branches shows as `(group)`) and `jtests` reads back the test report Jenkins recorded. (They are small lab helpers around `curl`; in the browser you would see the same thing in the stage view and the *Test Result* page.) The console log shows the parallel branches interleaving, and the stash and unstash. Note the `rm -rf dist` before packaging: Jenkins **reuses the workspace** between builds of a job, so without it the `dist` folder would collect every old package, and the stash would carry them all.

```run
jlog ma-ci | grep -E '^(\+ |lint|\.|4 passed|arcsvc\.conf|Stashed|Recording|dist|\./dist|arcsvc 1)'
```

Now a developer raises the thread limit to 32 but forgets the unit test that checks the old limit. The unit tests fail, and so does the whole `Checks` stage, so nothing is packaged:

```run
cd ~/lab/src/arcsvc
sed -i 's/<= 16/<= 32/; s/1 to 16/1 to 32/' arcsvc/config.py
git commit -qam "Allow up to 32 index threads" && git push -q origin main
jbuild ma-ci
jstages ma-ci
jtests ma-ci
jlog ma-ci | grep -E '^(FAILED|E  |Finished|arcsvc 1)' | cut -c1-110
```

Read it like an on-call engineer: the `Unit tests` branch failed, `Lint` and `Config check` still finished (parallel branches run to the end unless you set `failFast true`), `Package` and `Deliver` were skipped, and the test report names exactly one failing test. The `junit` step ran anyway because it sits in `post { always { } }`; put it there, or a failing test run publishes no report at all, which is exactly when you need it.

A note on colours: when `sh` exits non-zero the build is **FAILURE** (red). The `junit` step on its own marks a build **UNSTABLE** (yellow) when the report contains failures but the command that produced it succeeded. Teams choose: red stops the pipeline, yellow lets it continue but flags the build. Fix the test (the new limit is intended) and the pipeline is green again:

```run
cd ~/lab/src/arcsvc
sed -i 's/= 64"/= 99"/; s/not 64/not 99/; s/1 to 16/1 to 32/' tests/test_config.py
git commit -qam "Update the thread limit test" && git push -q origin main
jbuild ma-ci
jtests ma-ci | head -1
```

## Version 2: when, input with a timeout, credentials and post conditions

Next the same pipeline deploys. Two **parameters** choose where: `TARGET=test` deploys to MA03 straight away; `TARGET=prod` deploys to MA01 and MA02, but only after a person approves. Every new idea is one directive:

- `when { ... }` decides whether a stage runs. A skipped stage shows as *skipped*, not failed. Conditions include `expression { }` (any Groovy test), `environment name:, value:`, `branch`, `changeRequest`, `tag`, and combinations with `allOf`, `anyOf` and `not`.
- `input` pauses the build until someone clicks *Deploy* or *Abort*. Always wrap it in `timeout`: a forgotten approval would otherwise hold the build (and in older setups an executor) forever.
- `credentials('ma-sql')` in an `environment` block sets `SQL` to `user:password` plus `SQL_USR` and `SQL_PSW`. `withCredentials` does the same for one block of steps. Jenkins **masks** the values in the log.
- `post` runs after the stages, by outcome: `always`, `success`, `failure`, `unstable`, `aborted`, `changed`, `fixed`, `regression` and finally `cleanup`.

```run
cd ~/lab/pipelines
python3 - <<'EOF'
ci = open("ci.groovy").read()
ci = ci.replace("    agent any\n", """    agent any
    parameters {
        choice(name: 'TARGET', choices: ['test', 'prod'], description: 'test = MA03, prod = MA01 and MA02')
    }
""", 1)
deploy = """        stage('Deploy to test') {
            when { expression { params.TARGET == 'test' } }
            environment { SQL = credentials('ma-sql') }
            steps {
                dir('delivery') { sh '../deploy.sh MA03' }
            }
        }
        stage('Approval') {
            when { environment name: 'TARGET', value: 'prod' }
            steps {
                timeout(time: 20, unit: 'SECONDS') {
                    input id: 'Approve', message: "Deploy arcsvc ${VERSION} to MA01 and MA02?", ok: 'Deploy'
                }
            }
        }
        stage('Deploy to production') {
            when { environment name: 'TARGET', value: 'prod' }
            environment { SQL = credentials('ma-sql') }
            steps {
                dir('delivery') {
                    sh '../deploy.sh MA01 && ../deploy.sh MA02'
                }
                withCredentials([string(credentialsId: 'ma-deploy-token', variable: 'TOKEN')]) {
                    sh 'echo "calling the deploy API with token $TOKEN and SQL password $SQL_PSW"'
                }
            }
        }
    }
    post {
        always  { echo "deploy to ${params.TARGET} finished: ${currentBuild.currentResult}" }
        aborted { echo 'Nobody approved in time: production was not touched' }"""
ci = ci.replace("    }\n    post {", deploy, 1)
open("ci.groovy", "w").write(ci)
EOF
sed -n '/Deploy to test/,/aborted/p' ci.groovy | head -12
jjob ma-ci ci.groovy
jbuild ma-ci
jbuild ma-ci TARGET=test
jstages ma-ci
jlog ma-ci | grep -E '^(MA03|deploy to)'
cat ~/lab/servers/MA03/arcsvc.conf | grep server_name
```

The first build after adding `parameters` matters: Jenkins only learns the parameters of a declarative pipeline **by running it once**, so that build ran with the default (`test`). From then on the job has a *Build with Parameters* form. In the test deployment the two production stages show as skipped: their `when` was false, and the build is still green. The deploy script printed the SQL login `arcsvc`: the user name is not a secret, so it is not masked.

Now production. The build stops at `Approval`; a release manager approves it (here with the same REST call the *Deploy* button sends):

```run
n=$(jstart ma-ci TARGET=prod)
until curl -s "$JENKINS/job/ma-ci/$n/wfapi/pendingInputActions" | grep -q Approve; do sleep 1; done
curl -s "$JENKINS/job/ma-ci/$n/wfapi/pendingInputActions" | python3 -c 'import sys,json; [print("waiting for:", a["message"]) for a in json.load(sys.stdin)]'
jinput ma-ci $n Approve proceed
echo "ma-ci #$n: $(jwait ma-ci $n)"
jlog ma-ci $n | grep -E '^(Deploy arcsvc|Deploy or|MA0|calling|deploy to)'
grep -H server_name ~/lab/servers/MA0*/arcsvc.conf
```

Two things to notice. First, *who* approved: security is off in this lab, so the approval is anonymous and the log shows only the question and its `Deploy or Abort` prompt. On a real controller Jenkins records the user who clicked, and `input submitter: 'ma-release-managers'` restricts who is allowed to. Second, in the API call line both secrets came out as `****`. Masking replaces the exact secret text in the log, which protects against accidents, but it is **not a security boundary**: a pipeline that writes the secret to a file, base64-encodes it, or prints it one character at a time leaks it. Control who may change Jenkinsfiles.

Finally the case the timeout exists for: a production build that nobody approves.

```run
jbuild ma-ci TARGET=prod
jstages ma-ci | grep -E 'Approval|production|Post'
jlog ma-ci | grep -E '^(Deploy arcsvc|Timeout has|Nobody|deploy to|Finished)'
```

After 20 seconds the `timeout` aborted the input, the production stage never started, the build ended **ABORTED** (grey, not red: nothing was broken), and the `aborted` post condition said so. The servers still run the previously approved version.

## Matrix: one stage, every combination

Before a release, the MailArchive team smoke-tests arcsvc on each server and on both platforms it supports. Writing six nearly identical parallel stages is error-prone; a `matrix` declares the **axes** and Jenkins generates one parallel branch per combination. `excludes` removes combinations that do not exist: MA03 runs only on Linux.

```run
cd ~/lab/pipelines
cat > matrix.groovy <<'EOF'
pipeline {
    agent any
    stages {
        stage('Smoke tests') {
            matrix {
                axes {
                    axis { name 'SERVER';   values 'MA01', 'MA02', 'MA03' }
                    axis { name 'PLATFORM'; values 'linux', 'windows' }
                }
                excludes {
                    exclude {
                        axis { name 'SERVER';   values 'MA03' }
                        axis { name 'PLATFORM'; values 'windows' }
                    }
                }
                stages {
                    stage('Smoke') {
                        steps { sh 'echo "smoke test: arcsvc on $SERVER ($PLATFORM) answers"' }
                    }
                }
            }
        }
    }
}
EOF
jjob ma-matrix matrix.groovy
jbuild ma-matrix
jstages ma-matrix | grep -E '^(Matrix|Smoke )'
jlog ma-matrix | grep '^smoke' | sort
```

Three servers times two platforms is six, minus one exclusion: five branches (the `Matrix - ...` groups), each running its own copy of the inner `Smoke` stage with the axis values as environment variables. Add a value to an axis and the grid grows without copying a single stage.

## Retry and timeout: flaky and hanging steps

SQL01 sometimes refuses the first connection after a failover, and the nightly export occasionally hangs. `retry(3)` re-runs its block up to three times in total and fails only if the last attempt fails. `timeout` aborts a block that runs too long. The script below fails on its first two attempts on purpose, using a file to count them:

```run
cd ~/lab/pipelines
cat > nightly.groovy <<'EOF'
pipeline {
    agent any
    stages {
        stage('Fetch index from SQL01') {
            steps {
                sh 'rm -f attempts'
                retry(3) {
                    sh '''
                        n=$(( $(cat attempts 2>/dev/null || echo 0) + 1 )); echo $n > attempts
                        echo "attempt $n: connecting to SQL01"
                        if [ $n -lt 3 ]; then echo "SQL connection timeout (SQL01)"; exit 1; fi
                        echo "index fetched: 3400 items"
                    '''
                }
            }
        }
        stage('Nightly export') {
            options { timeout(time: 5, unit: 'SECONDS') }
            steps { sh 'echo "exporting the archive index..."; sleep 60; echo "export done"' }
        }
    }
    post {
        aborted { echo 'Nightly export was stopped by its time limit' }
    }
}
EOF
jjob ma-nightly nightly.groovy
jbuild ma-nightly
jlog ma-nightly | grep -E '^(attempt|SQL|ERROR|Retrying|index|exporting|export done|Timeout|Sending|Nightly|Finished)'
```

Attempts 1 and 2 failed and were retried; attempt 3 succeeded, so the stage is green. Then the export ran into its 5 second limit: Jenkins sent an interrupt to the `sleep`, `export done` never printed, and the build ended ABORTED. Use `retry` only for failures that really are temporary (network, a busy service), never to hide a failing test, and give every step that talks to the outside world a `timeout`.

<!-- deeper -->
## Worked solution: fail fast, and the classic credentials mistake

Task: add a `Security scan` branch that fails, make the other parallel branches stop as soon as it does, and find out why Jenkins warns about one way of using a secret.

```run
cd ~/lab/pipelines
cat > failfast.groovy <<'EOF'
pipeline {
    agent any
    stages {
        stage('Checks') {
            failFast true
            parallel {
                stage('Security scan') { steps { sh 'sleep 1; echo "found a hard-coded password"; exit 1' } }
                stage('Slow tests')    { steps { sh 'sleep 30; echo "slow tests done"' } }
            }
        }
        stage('Secrets') {
            steps {
                withCredentials([string(credentialsId: 'ma-deploy-token', variable: 'TOKEN')]) {
                    sh 'echo "good: the shell expands $TOKEN"'
                    sh "echo \"bad: Groovy expands ${TOKEN}\""
                }
            }
        }
    }
}
EOF
jjob ma-failfast failfast.groovy
jbuild ma-failfast
jstages ma-failfast
jlog ma-failfast | grep -E '^(found|slow tests|Sending|Failed in branch)'
sed -i 's/exit 1/exit 0/' failfast.groovy && jjob ma-failfast failfast.groovy > /dev/null
jbuild ma-failfast
jlog ma-failfast | grep -E '^(good|bad|Warning|Affected)'
```

With `failFast true` the failing scan interrupted `Slow tests` after about a second instead of letting it run for 30. In the second build both `echo` lines show `****`, but only the second one triggers a **warning**: with double quotes, Groovy pastes the secret into the command text *before* the shell runs, so it can appear in places masking does not cover (the process list on the agent, error messages, the replay screen). Single quotes leave `$TOKEN` for the shell to expand from its environment. That is the rule: secrets in `sh` steps always in single quotes.

:::warn Common mistakes
- **`input` without `timeout`.** A forgotten approval keeps the build open for days. Wrap every `input` in `timeout`, and handle the `aborted` outcome in `post`.
- **`junit` only in `steps`.** When the tests fail, the step after them never runs, so the report is missing exactly when you need it. Put `junit` in `post { always { } }`.
- **Secrets in double-quoted `sh` strings.** Use single quotes so the shell, not Groovy, expands the variable; and never rely on masking as protection.
- **`retry` around a real failure.** It turns a broken test into a slow broken test, or worse, a flaky green one. Retry only temporary, external failures.
- **Expecting parameters before the first run.** A declarative `parameters` block takes effect after the job has run once with the new Jenkinsfile.
- **Putting several `post` conditions on one line.** `post { aborted { } always { } }` does not parse as you expect; give each condition its own line.
:::
<!-- /deeper -->

:::recap
- `parallel` runs independent stages side by side; `failFast true` stops the rest when one fails.
- `junit` in `post { always }` keeps test results for every build; failures in the report make the build UNSTABLE, a failing command makes it FAILURE.
- `stash` and `unstash` carry files between stages and agents.
- `when` skips stages cleanly; `input` inside `timeout` is a safe approval gate; an expired approval ends ABORTED.
- `credentials()` and `withCredentials` bind secrets; masking helps against accidents only; use single quotes in `sh`.
- `post` conditions react to the result: always, success, failure, unstable, aborted, changed, fixed, regression, cleanup.
- `matrix` generates one branch per axis combination; `excludes` prunes it.
- `retry` for temporary failures, `timeout` for anything that can hang.
:::

:::try Your turn
Add a `DRY_RUN` boolean parameter to `ci.groovy`. When it is true, both deploy stages must be skipped (combine conditions with `allOf { ... ; not { expression { params.DRY_RUN } } }`) and a new `Plan` stage must print which servers would have been changed. Then add a `PLATFORM` axis value `arm64` to the matrix that only MA02 supports, and check with `jstages` that exactly six branches run.
:::

:::quiz
? Where should the `junit` step go so that results are published even when tests fail?
- At the start of the stage
+ In `post { always { } }` of the test stage or the pipeline
- After the deploy stage
- In a separate job
! When the test command fails, later steps in the same block do not run, but `post { always }` does.
? A production deploy waits at `input` and nobody answers. What should happen?
- The build waits forever
- The build deploys automatically after an hour
+ A `timeout` around the `input` aborts the build, and nothing is deployed
- Jenkins restarts
! Wrap every `input` in `timeout`; the build ends ABORTED.
? Why is `sh "echo ${TOKEN}"` worse than `sh 'echo $TOKEN'` even though both are masked in the log?
+ With double quotes Groovy puts the secret into the command text before the shell runs, so it can leak outside the log
- Double quotes are slower
- Single quotes disable masking
- There is no difference
! Jenkins even prints a warning for the double-quoted form.
? A matrix has axes SERVER (MA01, MA02, MA03) and PLATFORM (linux, windows) and excludes MA03 on windows. How many branches run?
- 3
- 6
+ 5
- 9
! Every combination, minus the excluded one.
? When is `retry(3)` the right tool?
+ For a step that fails temporarily, such as a first connection to a service after a failover
- To make a failing unit test pass
- To speed up a slow step
- To approve deployments
! Retrying a real failure hides a bug.
:::
