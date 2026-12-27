# Git snapshot summary

This snapshot is read-only evidence. Do not run `git gc`, `git prune`,
`git reflog expire`, or `git fetch` until you have recovered the lost work
or copied this directory to a safe place.

## Look at these files first

1. `HEAD.txt` — current commit and whether HEAD is attached to a branch.
2. `status-porcelain-v2.txt` — uncommitted changes still in the working tree.
3. `reflog-all.txt` — recent ref movements, including resets, rebases, and checkouts.
4. `fsck-unreachable.txt` — commits that are no longer referenced, including dropped stashes.
5. `stash-list.txt` — stashes that still exist.
6. `refs.txt` — every branch, tag, and remote-tracking ref with its SHA.
7. `remotes.txt` — remote URLs with credentials redacted.
8. `commits/` — last 50 commits on each local branch.

## Recovery reminders

- Lost commits after `git reset --hard`, a finished rebase, or `git commit --amend`
  are usually still named in `reflog-all.txt`.
- A deleted branch tip is often still in the HEAD reflog even after the branch ref is gone.
- A dropped stash is usually listed in `fsck-unreachable.txt` as an unreachable commit
  whose subject starts with `On ` or `WIP on`.
- Unstaged changes that were never added are not in Git and will not appear here.

Repository: `/example/harborline-payroll`
Snapshot directory: `/example/sample-snapshot`
Bundle written: `yes`

The snapshot script does not modify the repository.
