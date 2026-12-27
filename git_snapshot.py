#!/usr/bin/env python3
"""Read-only Git snapshot for disaster recovery.

Collects HEAD, status, refs, reflogs, stashes, remotes, unreachable commits,
and recent history. Writes output outside the repository. Never fetches,
pushes, or modifies the repository.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit, urlunsplit

EXIT_OK = 0
EXIT_NOT_REPO = 2
EXIT_INVALID = 3

USERINFO_RE = re.compile(r"(://)([^/@\s]+)@")
TOKEN_QUERY_RE = re.compile(
    r"([?&](?:access_token|token|auth|password|passwd|secret|key)=)([^&\s]+)",
    re.IGNORECASE,
)


class SnapshotError(Exception):
    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code


def redact_text(text: str) -> str:
    redacted = USERINFO_RE.sub(r"\1***@", text)
    redacted = TOKEN_QUERY_RE.sub(r"\1***", redacted)
    return redacted


def git_env() -> dict:
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_PAGER"] = "cat"
    env["LC_ALL"] = "C"
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    return env


def run_git(repo: Path, args: Sequence[str], check: bool = False) -> subprocess.CompletedProcess:
    cmd = ["git", "--no-optional-locks", "-C", str(repo), *args]
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=git_env(),
        check=check,
    )


def is_git_repo(path: Path) -> bool:
    if not path.exists():
        return False
    result = run_git(path, ["rev-parse", "--git-dir"])
    return result.returncode == 0


def resolve_repo(path: Path) -> Path:
    path = path.expanduser().resolve()
    if not is_git_repo(path):
        raise SnapshotError(f"not a git repository: {path}", EXIT_NOT_REPO)
    top = run_git(path, ["rev-parse", "--show-toplevel"])
    if top.returncode == 0 and top.stdout.strip():
        return Path(top.stdout.strip()).resolve()
    git_dir = run_git(path, ["rev-parse", "--absolute-git-dir"])
    if git_dir.returncode == 0 and git_dir.stdout.strip():
        return Path(git_dir.stdout.strip()).resolve()
    return path


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def default_out_dir(repo: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate = repo.parent / f"git-snapshot-{stamp}"
    if not candidate.exists():
        return candidate
    for index in range(1, 1000):
        alt = repo.parent / f"git-snapshot-{stamp}-{index}"
        if not alt.exists():
            return alt
    raise SnapshotError("could not allocate a snapshot output directory", EXIT_INVALID)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def git_stdout(repo: Path, args: Sequence[str]) -> str:
    result = run_git(repo, args)
    text = result.stdout
    if result.returncode != 0 and not text:
        text = result.stderr
    return redact_text(text)


def collect_branches(repo: Path) -> List[str]:
    result = run_git(repo, ["for-each-ref", "--format=%(refname:short)", "refs/heads"])
    names = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return names


def safe_branch_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return cleaned or "branch"


def build_summary(repo: Path, out_dir: Path, bundled: bool) -> str:
    lines = [
        "# Git snapshot summary",
        "",
        "This snapshot is read-only evidence. Do not run `git gc`, `git prune`,",
        "`git reflog expire`, or `git fetch` until you have recovered the lost work",
        "or copied this directory to a safe place.",
        "",
        "## Look at these files first",
        "",
        "1. `HEAD.txt` — current commit and whether HEAD is attached to a branch.",
        "2. `status-porcelain-v2.txt` — uncommitted changes still in the working tree.",
        "3. `reflog-all.txt` — recent ref movements, including resets, rebases, and checkouts.",
        "4. `fsck-unreachable.txt` — commits that are no longer referenced, including dropped stashes.",
        "5. `stash-list.txt` — stashes that still exist.",
        "6. `refs.txt` — every branch, tag, and remote-tracking ref with its SHA.",
        "7. `remotes.txt` — remote URLs with credentials redacted.",
        "8. `commits/` — last 50 commits on each local branch.",
        "",
        "## Recovery reminders",
        "",
        "- Lost commits after `git reset --hard`, a finished rebase, or `git commit --amend`",
        "  are usually still named in `reflog-all.txt`.",
        "- A deleted branch tip is often still in the HEAD reflog even after the branch ref is gone.",
        "- A dropped stash is usually listed in `fsck-unreachable.txt` as an unreachable commit",
        "  whose subject starts with `On ` or `WIP on`.",
        "- Unstaged changes that were never added are not in Git and will not appear here.",
        "",
        f"Repository: `{repo}`",
        f"Snapshot directory: `{out_dir}`",
        f"Bundle written: `{'yes' if bundled else 'no'}`",
        "",
        "The snapshot script does not modify the repository.",
        "",
    ]
    return "\n".join(lines)


def repo_has_commits(repo: Path) -> bool:
    return run_git(repo, ["rev-parse", "--verify", "HEAD"]).returncode == 0


def build_empty_summary(repo: Path, out_dir: Path) -> str:
    return "\n".join(
        [
            "# Git snapshot summary",
            "",
            "This repository has no commits. There is no history, reflog, or bundle to recover.",
            "The snapshot script skipped `all-refs.bundle` because Git refuses to create an empty bundle.",
            "",
            f"Repository: `{repo}`",
            f"Snapshot directory: `{out_dir}`",
            "Bundle written: `no`",
            "",
            "The snapshot script does not modify the repository.",
            "",
        ]
    )


def snapshot(repo: Path, out_dir: Path, bundle: bool) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    if not repo_has_commits(repo):
        symbolic = run_git(repo, ["symbolic-ref", "-q", "HEAD"])
        symbolic_ref = symbolic.stdout.strip() if symbolic.returncode == 0 else "(unborn HEAD)"
        write_text(out_dir / "HEAD.txt", f"HEAD=(no commits)\nsymbolic-ref={symbolic_ref}\n")
        write_text(out_dir / "summary.md", build_empty_summary(repo, out_dir))
        return

    head = git_stdout(repo, ["rev-parse", "HEAD"]).strip()
    symbolic = run_git(repo, ["symbolic-ref", "-q", "HEAD"])
    symbolic_ref = symbolic.stdout.strip() if symbolic.returncode == 0 else "(detached HEAD)"
    write_text(
        out_dir / "HEAD.txt",
        f"HEAD={head}\nsymbolic-ref={symbolic_ref}\n",
    )

    bare = run_git(repo, ["rev-parse", "--is-bare-repository"]).stdout.strip() == "true"
    if bare:
        write_text(out_dir / "status-porcelain-v2.txt", "bare repository: working tree status is not available\n")
    else:
        write_text(
            out_dir / "status-porcelain-v2.txt",
            git_stdout(repo, ["status", "--porcelain=v2", "--branch"]),
        )

    write_text(
        out_dir / "refs.txt",
        git_stdout(
            repo,
            [
                "for-each-ref",
                "--format=%(objectname) %(objecttype) %(refname)",
            ],
        ),
    )
    write_text(
        out_dir / "reflog-all.txt",
        git_stdout(repo, ["reflog", "--all", "--date=iso-strict"]),
    )
    write_text(
        out_dir / "stash-list.txt",
        git_stdout(repo, ["stash", "list", "--date=iso-strict"]),
    )

    remotes = git_stdout(repo, ["remote", "-v"])
    write_text(out_dir / "remotes.txt", remotes)

    fsck = run_git(repo, ["fsck", "--unreachable", "--no-reflogs"])
    fsck_text = fsck.stdout
    if fsck.stderr:
        fsck_text = fsck_text + fsck.stderr
    write_text(out_dir / "fsck-unreachable.txt", redact_text(fsck_text))

    commits_dir = out_dir / "commits"
    commits_dir.mkdir(exist_ok=True)
    branches = collect_branches(repo)
    if not branches:
        write_text(commits_dir / "HEAD.txt", git_stdout(repo, ["log", "-n", "50", "--date=iso-strict", "--format=%H %cI %s"]))
    for branch in branches:
        write_text(
            commits_dir / f"{safe_branch_filename(branch)}.txt",
            git_stdout(
                repo,
                ["log", "-n", "50", "--date=iso-strict", "--format=%H %cI %s", branch],
            ),
        )

    if bundle:
        bundle_path = out_dir / "all-refs.bundle"
        result = run_git(repo, ["bundle", "create", str(bundle_path), "--all"])
        if result.returncode != 0:
            raise SnapshotError(
                "git bundle create failed: " + redact_text(result.stderr.strip()),
                EXIT_INVALID,
            )

    write_text(out_dir / "summary.md", build_summary(repo, out_dir, bundle))


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Write a read-only Git recovery snapshot outside the repository.",
        add_help=True,
    )
    parser.add_argument("--repo", default=".", help="Path to the Git repository (default: current directory)")
    parser.add_argument("--out", default=None, help="Output directory (must be outside the repository)")
    parser.add_argument("--bundle", action="store_true", help="Also write all-refs.bundle")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else EXIT_INVALID
        if code == 0:
            raise
        raise SnapshotError("invalid arguments", EXIT_INVALID) from exc
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    try:
        args = parse_args(argv)
        repo_arg = Path(args.repo)
        if not repo_arg.exists():
            raise SnapshotError(f"not a git repository: {repo_arg}", EXIT_NOT_REPO)
        repo = resolve_repo(repo_arg)
        if args.out:
            out_dir = Path(args.out).expanduser()
            if not out_dir.is_absolute():
                out_dir = Path.cwd() / out_dir
            out_dir = out_dir.resolve()
        else:
            out_dir = default_out_dir(repo)
        if is_inside(out_dir, repo):
            raise SnapshotError(
                "refusing to write snapshot output inside the repository",
                EXIT_INVALID,
            )
        if out_dir.exists() and not out_dir.is_dir():
            raise SnapshotError("output path exists and is not a directory", EXIT_INVALID)
        snapshot(repo, out_dir, args.bundle)
        print(f"snapshot written to {out_dir}")
        return EXIT_OK
    except SnapshotError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
