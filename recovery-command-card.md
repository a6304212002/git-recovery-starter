# Recovery command card (starter)

## First rule

Stop. Snapshot. Do not run `git gc`.

Do not run `git prune`, `git reflog expire`, or `git fetch` until the lost work is recovered or copied.

## Read-only checks

```bash
python3 git_snapshot.py --repo . --out ../git-snapshot --bundle
git status --porcelain=v2 --branch
git reflog --all --date=iso-strict
git fsck --unreachable --no-reflogs
git stash list
```

## One-line recovery commands

Capture the lost SHA before you stash. `git stash push` writes a new HEAD reflog entry, so `HEAD@{1}` and `ORIG_HEAD` after the stash are not reliable. `git reset --hard` discards uncommitted changes.

- S1 `git reset --hard`: capture `HEAD@{1}`, stash, then reset to the captured SHA
- S2 bad rebase: capture `ORIG_HEAD`, stash, then reset to the captured SHA
- S3 force push, clone that has not fetched: `git branch recover/pre-force-push origin/main` (use this before `git fetch`)
- S3 force push, clone that already fetched: `git branch recover/pre-force-push origin/main@{1}`
- S4 deleted branch: `git branch recovered-branch HEAD@{1}`
- S5 detached HEAD: `git branch recover/detached-head HEAD@{1}`

### S1 sequence

```bash
TARGET=$(git rev-parse HEAD@{1})
git stash push -u -m pre-recovery
git reset --hard "$TARGET"
```

### S2 sequence

```bash
TARGET=$(git rev-parse ORIG_HEAD)
git stash push -u -m pre-recovery
git reset --hard "$TARGET"
```

Confirm the SHA in the snapshot before you run a recovery command. S6 (amend or dropped stash) and S7 (what cannot be recovered) are covered in the paid playbooks.
