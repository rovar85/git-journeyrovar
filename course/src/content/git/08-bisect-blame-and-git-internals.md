---
track: git
title: "Finding the bad commit, and how Git stores your work: bisect, blame, objects, worktrees and submodules"
short: Bisect and internals
sub: Let Git binary-search 100 commits for the one that broke a test, read who changed a line and why, look inside the object store to see what a commit really is, and work on two branches at once with worktrees.
---

:::goals
- find the commit that introduced a bug with `git bisect`, by hand and fully automatically
- read line history with `git blame` and search changes with `git log -S`
- explain blobs, trees, commits and refs, and inspect them with `git cat-file`
- check out two branches side by side with `git worktree`
- know when submodules and Git LFS are the right tool, and their traps
:::

## git bisect: binary search through history

A test passed at the last release and fails now. There are 100 commits in between. Checking each one would take hours. `git bisect` does a binary search: you mark one good commit and one bad one, Git checks out the commit in the middle, you say good or bad, and it halves the range again. 100 commits need at most 7 checks, because 2 to the power of 7 is 128.

```setup
git config --global user.name "Rohan Student"
git config --global user.email "student@example.com"
git config --global init.defaultBranch main
git config --global advice.detachedHead false
rm -rf ~/lab/ma-bisect
mkdir -p ~/lab/ma-bisect && cd ~/lab/ma-bisect
git init -q
cat > check.sh <<'EOF'
#!/bin/bash
# health check: the MailArchive config must keep retries at 3 or more
r=$(grep -o 'retries = [0-9]*' arcsvc.conf | grep -o '[0-9]*$')
[ "${r:-0}" -ge 3 ] && echo "ok: retries=$r" || { echo "FAIL: retries=$r"; exit 1; }
EOF
chmod +x check.sh
printf 'server_name = MA01\nretries = 5\n' > arcsvc.conf
git add . && git commit -q -m "v1.0: MailArchive config and health check" && git tag v1.0
for i in $(seq 1 40); do
  echo "# tuning note $i" >> arcsvc.conf
  [ $i -eq 27 ] && sed -i 's/retries = 5/retries = 2/' arcsvc.conf
  git commit -qam "Tuning change $i"
done
true
```

The lab repository has a release tag `v1.0` and 40 commits after it. Somewhere, someone lowered `retries` below the safe minimum, and the health check now fails:

```run
cd ~/lab/ma-bisect
./check.sh
git log --oneline v1.0..HEAD | wc -l
git checkout -q v1.0 && ./check.sh && git checkout -q main
```

Run the search by hand. `bisect start BAD GOOD`, then answer each step:

```run
cd ~/lab/ma-bisect
git bisect start HEAD v1.0 > /dev/null
steps=0
while true; do
  steps=$((steps+1))
  if ./check.sh > /dev/null; then out=$(git bisect good); else out=$(git bisect bad); fi
  echo "$out" | grep -q "is the first bad commit" && break
done
echo "checks needed: $steps"
git bisect view --format='%s' 2>/dev/null | head -1 || true
git show -s --format='first bad commit: %s' refs/bisect/bad
git bisect reset > /dev/null 2>&1
```

A handful of checks instead of forty (the count above). In real life each check might be a 10 minute test run, so that is an hour against most of a day.

### Fully automatic: bisect run

If a script can tell good from bad (exit code 0 means good, 1 to 127 except 125 means bad, 125 means "cannot test this one, skip it"), Git runs the whole search for you:

```run
cd ~/lab/ma-bisect
git bisect start HEAD v1.0 > /dev/null
git bisect run ./check.sh > /dev/null 2>&1 && echo "bisect run finished"
git show -s --format='%s' refs/bisect/bad
git show refs/bisect/bad -- arcsvc.conf | grep '^[-+]retries'
git bisect reset > /dev/null 2>&1
```

:::note Make bisect possible
Bisect only works if every commit builds and can be tested. That is one more reason for the clean, one-change-per-commit history from the previous lesson: a commit that half-applies a change makes bisect land on noise. If a commit genuinely cannot be tested, `git bisect skip` it.
:::

## Who changed this line, and why: blame and pickaxe

`git blame` shows, for each line, the last commit that changed it. Use it to find the **reason** for a line (the commit message, the linked ticket), not to find someone to blame.

```run
cd ~/lab/ma-bisect
git blame -s --abbrev=7 arcsvc.conf | sed -n '1,2p' | sed 's/^^\{0,1\}[0-9a-f]\{7,8\} /<commit> /'
git log -1 --format='%s by %an' $(git blame -L2,2 --porcelain arcsvc.conf | head -1 | cut -d' ' -f1)
```

Blame only shows the **last** change to each line. To find every commit that added or removed some text anywhere, use the "pickaxe", `git log -S`:

```run
cd ~/lab/ma-bisect
git log -S'retries = 2' --format='%s'
git log -G'retries = [0-9]' --format='%s' | head -3
```

`-S` finds commits where the number of occurrences of the text changed (it was added or removed). `-G` takes a regular expression and finds commits whose diff matches it.

## What a commit really is: the object store

Everything Git keeps lives in `.git/objects`, as four kinds of objects, each named by a hash of its content:

| Object | Holds |
|---|---|
| **blob** | the content of one file (no name, no permissions) |
| **tree** | a directory listing: names, permissions, and the blob or tree each name points to |
| **commit** | one tree (the whole project snapshot), the parent commit(s), author, date and message |
| **tag** | an annotated tag: a pointer to a commit with a message |

A **branch** is not an object at all. It is a tiny file holding one commit ID. That is why branches are cheap and why "a branch is a label" (lesson 2) is literally true.

```run
cd ~/lab/ma-bisect
git cat-file -t HEAD
git cat-file -p HEAD | sed 's/[0-9a-f]\{40\}/<id>/' | sed '/^author\|^committer/s/ [0-9]* [+-][0-9]*$//'
echo "--- the tree of that commit:"
git cat-file -p 'HEAD^{tree}' | sed 's/[0-9a-f]\{40\}/<id>/'
echo "--- a branch is a file with one commit id:"
cat .git/refs/heads/main | wc -c
```

Because names are content hashes, two files with identical content are stored once, and changing anything in history changes every commit ID after it. That is exactly why a rebase gives you new commit IDs.

```run
cd ~/lab/ma-bisect
echo "same content" > a.txt; echo "same content" > b.txt
git hash-object a.txt b.txt | uniq | wc -l
git count-objects -v | grep -E '^count|^size:'
rm a.txt b.txt
```

## Two branches at once: worktrees

You are in the middle of a feature when an urgent fix is needed on `main`. Instead of stashing, or cloning the whole repository again, add a **worktree**: a second working folder attached to the same repository, checked out on another branch.

```run
cd ~/lab/ma-bisect
rm -rf ~/lab/ma-hotfix
git worktree add -q -b hotfix/retries ~/lab/ma-hotfix main
cd ~/lab/ma-hotfix
sed -i 's/retries = 2/retries = 5/' arcsvc.conf && ./check.sh && git commit -qam "Restore safe retries"
cd ~/lab/ma-bisect
git worktree list | sed 's/ \+[0-9a-f]\{7,\} / <id> /' | sed "s#$HOME#~#"
git log --format='%s' -1 hotfix/retries
git worktree remove ~/lab/ma-hotfix
```

Both folders share one object store, so the commit made in the hotfix folder is immediately visible from the main folder. A branch can be checked out in only one worktree at a time.

## Submodules and Git LFS: know the traps

**Submodules** put one Git repository inside another at a fixed commit. They suit a shared library that must be pinned to an exact version. The traps: a fresh clone needs `git clone --recurse-submodules` (or `git submodule update --init`), the parent stores only a commit ID so forgetting to commit the bump is common, and many teams find a package manager simpler. Use them deliberately, not by default.

**Git LFS** (Large File Storage) keeps big binary files (videos, datasets, design files) on a separate server and stores only a small pointer file in Git, so clones stay fast. Install it, `git lfs track "*.psd"`, commit the generated `.gitattributes`, and work as usual. Without LFS, every version of every large file stays in history forever, and the repository becomes slow to clone.

Example (not run here):

```
git lfs install
git lfs track "*.mp4"
git add .gitattributes demo.mp4
git commit -m "Add demo video via LFS"
```

<!-- deeper -->
## A worked solution and common mistakes

Task: in a repository where a "health" script stops passing somewhere in 30 commits, find the bad commit automatically and show the exact line it changed.

```run
git config --global user.name "Rohan Student"; git config --global user.email "student@example.com"; git config --global init.defaultBranch main
rm -rf ~/lab/bis2 && mkdir ~/lab/bis2 && cd ~/lab/bis2 && git init -q
printf '#!/bin/bash\ngrep -q "enabled=yes" app.conf\n' > health.sh && chmod +x health.sh
echo "enabled=yes" > app.conf && git add . && git commit -qm "start" && git tag good
for i in $(seq 1 30); do echo "line $i" >> app.conf; [ $i -eq 19 ] && sed -i 's/enabled=yes/enabled=no/' app.conf; git commit -qam "change $i"; done
git bisect start HEAD good > /dev/null
git bisect run ./health.sh > /dev/null 2>&1
git show -s --format='bad commit: %s' refs/bisect/bad
git show refs/bisect/bad -- app.conf | grep '^[-+]enabled'
git bisect reset > /dev/null 2>&1
```

:::warn Common mistakes
- **Forgetting `git bisect reset`.** You stay on a detached commit in the middle of history and wonder where your work went.
- **A test script that fails for the wrong reason** (missing dependency, wrong folder) marks good commits bad. Run it once on a known good and a known bad commit first.
- **Treating `blame` as a verdict.** The last person to touch a line often only reformatted it; follow the history back with `git log -L 2,2:file`.
- **Committing large binaries without LFS.** They cannot be removed from history without rewriting it for everyone.
- **Cloning a repo with submodules and getting empty folders.** Run `git submodule update --init --recursive`.
:::
<!-- /deeper -->

:::recap
- `bisect` halves the range each step: 100 commits take about 7 checks; `bisect run SCRIPT` automates it; always `bisect reset`.
- `blame` shows the last change per line; `log -S` and `log -G` search all changes.
- Git stores blobs, trees, commits and tags named by content hashes; a branch is a file holding one commit ID.
- `worktree add` gives you a second checkout sharing one repository.
- Submodules pin another repository at a commit; LFS keeps big binaries out of history.
:::

:::try Your turn
Create a repository with 50 commits where commit 33 breaks a check script. Find it once by hand with `bisect good` and `bisect bad`, counting your steps, and once with `bisect run`. Then use `git cat-file -p` to walk from `HEAD` to its tree to one blob and print the file content.
:::

:::quiz
? About how many test runs does `git bisect` need to search 100 commits?
- 50
- 100
+ 7
- 2
! Each step halves the range: 2 to the power of 7 is 128, so 7 steps cover 100 commits.
? In `git bisect run`, what does an exit code of 125 from the script mean?
- The commit is good
- The commit is bad
+ This commit cannot be tested; skip it
- Stop the bisect
! 0 is good, 125 is skip, and other codes from 1 to 127 are bad.
? What is a Git branch, physically?
- A copy of every file
+ A small file holding one commit ID
- A tree object
- A blob with the branch name
! That is why creating a branch is instant.
? Which command finds every commit that added or removed the text `timeout = 45`?
- `git blame`
- `git diff`
+ `git log -S'timeout = 45'`
- `git grep timeout`
! The pickaxe searches the changes in history, not only the current files.
:::
