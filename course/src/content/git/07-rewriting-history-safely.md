---
track: git
title: "Rewriting history safely: interactive rebase, fixups, cherry-pick and force-with-lease"
short: Rewriting history
sub: Turn a messy branch into a clean, reviewable story before you open a pull request, copy a single fix to a release branch, and push rewritten history without destroying a colleague's work.
---

:::goals
- squash, reword, reorder and drop commits with interactive rebase
- use fixup commits and `--autosquash` so cleanup is automatic
- handle a conflict in the middle of a rebase, or back out with `--abort`
- copy one commit to another branch with `cherry-pick -x`
- push rewritten history with `--force-with-lease` and see why plain `--force` is dangerous
:::

## Why rewrite at all

While you work, you commit often: "wip", "fix typo", "try again". That is good practice, because small commits are easy to undo. But a reviewer does not want to read your diary. Before you open a pull request, you turn the branch into a short story where each commit does one thing and builds and passes tests on its own. That makes review faster, and it makes `git bisect` (next lesson) and `git revert` precise later.

:::warn The golden rule
Rewrite only commits that **nobody else has based work on**: your own feature branch before review, or after review with your team's agreement. Never rewrite `main` or a shared release branch. Rewriting creates new commits with new IDs; anyone who had the old ones now has a history that no longer matches.
:::

Rewriting never edits a commit in place. Commits cannot change. Git creates **new** commits with the same changes and moves the branch label to them. The old ones stay in the reflog for about 90 days, so a rewrite gone wrong is recoverable (lesson 4).

```setup
git config --global user.name "Rohan Student"
git config --global user.email "student@example.com"
git config --global init.defaultBranch main
git config --global advice.detachedHead false
rm -rf ~/lab/ma-rewrite
mkdir -p ~/lab/ma-rewrite && cd ~/lab/ma-rewrite
git init -q
printf 'server_name = MA01\nretries = 3\n' > arcsvc.conf
git add . && git commit -q -m "Add MailArchive config"
true
```

## A messy branch

Here is a realistic feature branch: one real change spread over four commits, one of them a typo fix and one a debug script that should never ship.

```run
cd ~/lab/ma-rewrite
git switch -q -c feature/timeouts
echo "timeout = 30" >> arcsvc.conf && git commit -qam "add timout"
echo "set -x" > debug.sh && git add debug.sh && git commit -qm "wip debug"
sed -i 's/timeout = 30/timeout = 45/' arcsvc.conf && git commit -qam "fix value"
echo "# timeout is in seconds" >> arcsvc.conf && git commit -qam "comment"
git log --format='%s' main..HEAD
```

`main..HEAD` means "commits on this branch that are not on main": exactly the commits a pull request would show.

## Interactive rebase: the to-do list

`git rebase -i main` opens a to-do list in your editor, one line per commit, **oldest first**. You change the word at the start of each line and save; Git replays the commits following your instructions.

| Word | What happens to that commit |
|---|---|
| `pick` | keep it as it is |
| `reword` | keep the change, edit the message |
| `squash` | merge into the commit above, combine both messages |
| `fixup` | merge into the commit above, keep only the message above |
| `drop` | remove the commit (its change disappears) |
| `edit` | stop here so you can amend or split it |

Moving a line up or down reorders the commits. In this lab there is no interactive editor, so we set `GIT_SEQUENCE_EDITOR` to a command that edits the list for us. First, just look at the list Git would show you:

```run
cd ~/lab/ma-rewrite
GIT_SEQUENCE_EDITOR="sed -n '/^[a-z]/p' " git rebase -i main 2>&1 | head -4
git rebase --abort 2>/dev/null; git log --format='%s' main..HEAD | head -1
```

Now the real cleanup: drop the debug commit, fold "fix value" and "comment" into the first commit, and correct its message. The `sed` lines do what you would type in the editor.

```run
cd ~/lab/ma-rewrite
export GIT_SEQUENCE_EDITOR="sed -i -e 's/^pick \(.*\) wip debug/drop \1 wip debug/' -e 's/^pick \(.*\) fix value/fixup \1 fix value/' -e 's/^pick \(.*\) comment/fixup \1 comment/'"
git rebase -q -i main
unset GIT_SEQUENCE_EDITOR
git commit -q --amend -m "Add a 45 second timeout to MailArchive"
git log --format='%s' main..HEAD
cat arcsvc.conf
```

Four commits became one, the debug file is gone, and the config has the final value. That single commit is what a reviewer will now read.

## Fixup commits and autosquash

Cleaning up by hand at the end is error-prone. Better: when you fix something that belongs to an earlier commit, say so at commit time with `--fixup`. Git names the commit `fixup! <original subject>`, and `rebase -i --autosquash` moves it into place and marks it `fixup` for you.

```run
cd ~/lab/ma-rewrite
echo "max_threads = 8" >> arcsvc.conf && git commit -qam "Add a thread limit"
target=$(git log --format='%h %s' | grep "45 second" | cut -d' ' -f1)
sed -i 's/timeout = 45/timeout = 60/' arcsvc.conf
git commit -q --fixup="$target" -a
git log --format='%s' main..HEAD
GIT_SEQUENCE_EDITOR=true git rebase -q -i --autosquash main
echo "--- after autosquash:"
git log --format='%s' main..HEAD
grep timeout arcsvc.conf | head -1
```

Dropping or reordering a commit can itself cause a conflict: if a later commit edits lines that only the dropped commit created, Git cannot replay it cleanly and stops (next section). That is why the debug script here lives in its own file.

`GIT_SEQUENCE_EDITOR=true` accepts the list as Git prepared it. Many teams set `git config --global rebase.autoSquash true` so this happens on every interactive rebase.

## When a rebase stops: conflicts

Rebasing replays your commits on top of a new base. If `main` changed the same lines, a replayed commit conflicts and the rebase **pauses** in the middle. You have three choices:

- fix the file, `git add` it, then `git rebase --continue`
- `git rebase --skip` to drop the commit that conflicts (rarely what you want)
- `git rebase --abort` to go back exactly to where you started

```run
cd ~/lab/ma-rewrite
git switch -q main
sed -i 's/retries = 3/retries = 5/' arcsvc.conf && git commit -qam "Raise retries on main"
git switch -q feature/timeouts
git rebase main > /dev/null 2>&1 || echo "rebase paused: conflict"
git status --short
grep -A4 '<<<<<<<' arcsvc.conf | sed 's/ [0-9a-f]\{7,\}.*//'
```

Git stopped while replaying our first commit. That commit added the timeout line directly under `retries`, and main changed the `retries` line itself, so Git cannot know how to combine the two edits. The markers show both sides: `HEAD` is main's version (during a rebase, "ours" is the branch you are rebasing onto), the other side is our commit. The right result keeps main's new value **and** our new lines:

```run
cd ~/lab/ma-rewrite
sed -i '/^<<<<<<<\|^=======\|^>>>>>>>/d; /retries = 3/d' arcsvc.conf
git add arcsvc.conf
GIT_EDITOR=true git rebase --continue 2>&1 | grep -o 'Successfully rebased.*'
git log --format='%s' main~1..HEAD
cat arcsvc.conf
```

The other two commits replayed cleanly after it. Notice the direction trap: in a rebase, `--ours` means the branch you are rebasing **onto** and `--theirs` means your own commits, the opposite of a merge.

:::note Rebase versus merge, one more time
After the rebase, the branch sits on top of the newest `main` with no merge commit: a straight line that is easy to read. The price is that your commits got new IDs. On a branch only you use, that is fine. On a branch others pull from, prefer `git merge main` (lesson 3).
:::

## cherry-pick: copy one commit somewhere else

A bug is fixed on `main`, and the same fix must go to the `release/1.0` branch that customers run. You do not want everything on main, only that one commit. `git cherry-pick` applies the change of one commit as a new commit on the current branch. Add `-x` so the new message records where it came from; auditors and future you will thank you.

```run
cd ~/lab/ma-rewrite
git switch -q -c release/1.0 main~1
git switch -q main
echo "log_level = warn" > logging.conf && git add logging.conf && git commit -qm "Quieter logs: log_level warn"
fix=$(git log -1 --format=%h)
git switch -q release/1.0
git cherry-pick -x "$fix" > /dev/null
git log -1 --format='%s%n%b' | sed 's/[0-9a-f]\{40\}/<commit id>/'
cat logging.conf
```

Cherry-pick is for **small, self-contained** fixes. If you find yourself cherry-picking ten commits, you probably want a merge instead.

## Pushing rewritten history: force-with-lease

After a rebase, your branch and the copy on the server have different histories, so a normal `git push` is rejected. Plain `git push --force` overwrites the server with your version, **including any commits a colleague pushed in the meantime**: their work silently disappears from the branch.

`git push --force-with-lease` overwrites only if the server still has the commit you last fetched. If someone pushed since, it refuses, so you fetch, look, and integrate their work first.

```run
cd ~/lab && rm -rf lease-remote.git lease-me lease-colleague
git init -q --bare lease-remote.git
git clone -q lease-remote.git lease-me 2>/dev/null && cd lease-me
echo one > notes.txt && git add . && git commit -qm "one" && git push -q origin HEAD:main 2>/dev/null
git switch -q -c feature && echo two >> notes.txt && git commit -qam "two" && git push -q -u origin feature 2>/dev/null
cd ~/lab && git clone -q -b feature lease-remote.git lease-colleague 2>/dev/null && cd lease-colleague
echo "colleague's line" >> notes.txt && git commit -qam "Colleague adds a line" && git push -q 2>/dev/null
cd ~/lab/lease-me
git commit -q --amend -m "two (reworded)"
echo "--- with lease:"
git push --force-with-lease 2>&1 | grep -E 'rejected|stale' | sed 's/ *->.*//'
echo "--- what plain --force would have done:"
git push -q --force 2>/dev/null
git log --format='%s' origin/feature
```

The lease refused because the server had a commit we had never seen. Plain `--force` then threw away "Colleague adds a line" from the branch. (It still exists in the colleague's clone, which is the only reason it could be recovered.)

:::note Make the safe one the easy one
Set an alias so you never type the dangerous form: `git config --global alias.pushf "push --force-with-lease"`. Most hosts also let you **protect** `main` so force pushes are refused there entirely (lesson 6).
:::

<!-- deeper -->
## A worked solution and common mistakes

Task: on a branch with commits "a", "fix a", "b", "wip" (a scratch file), squash "fix a" into "a", drop "wip", and keep "b".

```run
git config --global user.name "Rohan Student"; git config --global user.email "student@example.com"; git config --global init.defaultBranch main
rm -rf ~/lab/rw2 && mkdir ~/lab/rw2 && cd ~/lab/rw2 && git init -q
echo base > f.txt && git add . && git commit -qm "base"
git switch -q -c work
echo a >> f.txt && git commit -qam "a"
echo "a!" >> f.txt && git commit -qam "fix a"
echo b >> f.txt && git commit -qam "b"
echo scratch > scratch.txt && git add scratch.txt && git commit -qm "wip"
GIT_SEQUENCE_EDITOR="sed -i -e 's/^pick \(.*\) fix a/fixup \1 fix a/' -e 's/^pick \(.*\) wip/drop \1 wip/'" git rebase -q -i main
git log --format='%s' main..HEAD
cat f.txt
echo "--- the old branch tip is still in the reflog:"
git reflog --format='%gs' | grep -m1 "rebase (start)"
```

If you got the rebase wrong, `git reset --hard ORIG_HEAD` (or the reflog entry before "rebase (start)") puts the branch back exactly as it was.

:::warn Common mistakes
- **Rebasing a branch others use.** Their next pull produces duplicate commits and confusing conflicts. Rebase only your own work.
- **`git push --force` out of habit.** Use `--force-with-lease`, and never force-push to `main`.
- **Squashing everything into one giant commit.** The goal is one commit per logical change, not one commit per branch.
- **Forgetting a rebase is in progress.** If `git status` says "interactive rebase in progress", finish it with `--continue` or leave it with `--abort` before doing anything else.
- **Cherry-picking without `-x`.** Nobody can later tell that the release fix and the main fix are the same change.
:::
<!-- /deeper -->

:::recap
- Rewrite history only on branches nobody else builds on. Rewriting makes new commits; the old ones stay in the reflog.
- `rebase -i`: `pick`, `reword`, `squash`, `fixup`, `drop`, `edit`, and reorder by moving lines.
- `commit --fixup` plus `rebase -i --autosquash` makes cleanup automatic.
- A paused rebase: fix, `add`, `--continue`; or `--abort` to undo the whole thing.
- `cherry-pick -x` copies one commit and records its origin.
- Push rewritten history with `--force-with-lease`, never plain `--force`.
:::

:::try Your turn
Make five commits on a branch, including a typo fix and a debug commit. Use one interactive rebase to end with two clean commits. Then make a `--fixup` commit for the first one and fold it in with `--autosquash`. Finally, cherry-pick the second commit onto a new branch made from `main` and check the `-x` line.
:::

:::quiz
? Which to-do word merges a commit into the one above and keeps only the message above?
- `squash`
+ `fixup`
- `reword`
- `drop`
! `squash` also merges, but it combines both messages.
? A rebase stopped with a conflict and you want everything back as it was before you started. Which command?
- `git rebase --continue`
- `git rebase --skip`
+ `git rebase --abort`
- `git reset --soft HEAD~1`
! `--abort` returns the branch to exactly where it was before the rebase.
? Why is `--force-with-lease` safer than `--force`?
+ It refuses to overwrite the remote branch if someone pushed commits you have not fetched
- It never rewrites history
- It encrypts the push
- It creates a backup branch on the server
! The lease checks that the remote still points where you last saw it.
? What does `git cherry-pick -x` add?
- It copies all commits from the other branch
+ A line in the new commit's message naming the original commit
- It deletes the original commit
- It signs the commit
! "(cherry picked from commit ...)" lets anyone trace the copy back to its source.
:::
