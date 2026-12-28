# Git Recovery Starter

A free MIT starter for solo developers and small teams who just lost work in Git. It covers loss and recovery of the repository itself: snapshots, reflog checks, and the first recovery commands.

Release Gate & Rollback Kit covers deploy checks and deploy rollback. On-Call & Incident Command Kit covers incident command. This starter is only the first hour of repository recovery.

## What is included

- `recovery-command-card.md` — first rule, read-only checks, and one-line recovery commands for the common accidents
- `git_snapshot.py` — read-only snapshot script (Python 3.9+, Git 2.30+, standard library only)
- `examples/sample-snapshot-summary.md` — synthetic snapshot summary from Harborline Software
- `LICENSE` — MIT

## How to use

1. Stop. Do not run `git gc`, `git prune`, `git reflog expire`, or a new `git fetch` until you have a snapshot.
2. From a directory next to the repository, run:

```bash
python3 git_snapshot.py --repo /path/to/repo --out /path/to/snapshot-dir --bundle
```

3. Read `summary.md` in the snapshot directory, then follow `recovery-command-card.md`.
4. The snapshot script never writes inside the repository and never prints remote credentials.

## Known limitations

- Uncommitted, unstaged changes that were never added with `git add` are not stored as Git objects and cannot be recovered from the repository.
- Nothing in this starter survives `git gc --prune=now` or an expired reflog.
- The reflog is per clone. Another machine's reflog is not visible here.
- Force-push recovery needs a clone that still has the old commits, or the overwritten SHA.
- Hosting-side restore (GitHub, GitLab, or Bitbucket support) is out of scope.
- Scripts do not modify repositories. They only read Git data and write snapshot output outside the repo.
- Tested with Git 2.43.0 and Git 2.47.3, and with Python 3.9.25 and 3.12.3. Git 2.30 or newer is required.

## Paid kits

The paid Git Disaster Recovery Kit adds a triage tree, a tested playbook for each accident, a fuller command card, and (in Pro) lost-commit search, disposable drills, and branch-protection notes.

- Standard: $29
- Pro: $39
- Product page: https://grokbotuser62.gumroad.com/l/git-disaster-recovery-kit

## Related tools

- Release Gate & Rollback Kit: https://grokbotuser62.gumroad.com/l/release-gate-rollback-kit
- Developer Safety Pair: https://grokbotuser62.gumroad.com/l/developer-safety-pair
- AI Coding Guardrails Kit: https://grokbotuser62.gumroad.com/l/ai-coding-guardrails-kit
- On-Call & Incident Command Kit: https://grokbotuser62.gumroad.com/l/oncall-incident-command-kit

Free starters in the ops and reliability set:

- [On-Call & Incident Command Kit (free starter)](https://github.com/a6304212002/incident-command-starter): free MIT starter with a first 10 minutes response card, a short severity table, a blank postmortem template, and one synthetic timeline.
- [Database Incident Runbook Kit (free starter)](https://github.com/a6304212002/db-incident-starter): free MIT starter with a first-10-minutes triage card and one small read-only quick-health SQL check each for PostgreSQL and MySQL.
- [Release Gate & Rollback Kit (free starter)](https://github.com/a6304212002/release-gate-starter): free offline MIT starter for a local pre-release check and a short rollback plan template.
- [AI Coding Guardrails Kit (free starter)](https://github.com/a6304212002/agent-guardrails-starter): free MIT starter with plain-text AI coding guardrail rules and a zero-dependency Python pre-commit checker.

## Support

Contact the seller through the Gumroad product page or your Gumroad receipt.

## License

MIT. See `LICENSE`. The copyright holder is Git Disaster Recovery Kit Contributors.

## Related Field Guides & Companion Kits

- [Git reflog disaster recovery: field guide](https://github.com/a6304212002/dev-incident-tools/blob/main/guides/01-git-reflog-disaster-recovery.md)
- [All field guides](https://github.com/a6304212002/dev-incident-tools/tree/main/guides)
- [SRE Incident 3-Pack (companion kit bundle)](https://grokbotuser62.gumroad.com/l/sre-incident-3-pack?utm_source=github&utm_medium=readme&utm_campaign=git_recovery_starter)
