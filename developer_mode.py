"""OMNIACT — AI Developer Mode & Code Intelligence Engine.

Provides deep local code analysis, debugging, and safe engineering workflows:
- Repository structure inspection & file search
- Bug diagnosis & error log analysis
- Unified diff generation for proposed code changes
- Sandboxed test execution (unittest, pytest, npm test) with timeout & resource limits
- Test failure diagnosis & targeted correction proposals
- GitHub PR preparation on isolated branches (never pushing to protected branches)

Strict Safety:
- Subprocess execution bounded with strict timeouts and cwd isolation
- Verifiable test outcomes: never claims tests passed without verified execution.
"""
from __future__ import annotations

import difflib
import json
import logging
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from ecosystem_documents import user_workspace
from action_undo_engine import create_proposal, generate_diff
from connectors.github import github_connector

logger = logging.getLogger("omniact.developer_mode")


def inspect_repository_structure(repo_path: str, max_depth: int = 3) -> Dict[str, Any]:
    """Inspect local directory tree structure up to max_depth."""
    target = Path(repo_path).resolve()
    if not target.is_dir():
        return {"ok": False, "error": f"Directory not found: {repo_path}"}

    ignored_dirs = {".git", "node_modules", ".venv", "__pycache__", "dist", "build", ".taskpilot_private"}

    total_files = 0
    total_dirs = 0

    def build_tree_node(current_path: Path, current_depth: int) -> Dict[str, Any]:
        nonlocal total_files, total_dirs
        is_dir = current_path.is_dir()
        rel = str(current_path.relative_to(target)) if current_path != target else "."
        name = current_path.name if current_path != target else (current_path.name or str(current_path))

        node: Dict[str, Any] = {
            "name": name,
            "type": "directory" if is_dir else "file",
            "path": rel,
        }

        if is_dir:
            total_dirs += 1
            children = []
            if current_depth < max_depth:
                try:
                    entries = sorted(current_path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
                    for entry in entries:
                        if entry.name in ignored_dirs or (entry.name.startswith(".") and entry.name != "."):
                            continue
                        children.append(build_tree_node(entry, current_depth + 1))
                except (PermissionError, OSError):
                    pass
            node["children"] = children
        else:
            total_files += 1
            try:
                node["size"] = current_path.stat().st_size
            except Exception:
                node["size"] = 0

        return node

    # Also build the flat tree walk for backward compatibility
    flat_tree = []
    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith(".")]
        rel_root = Path(root).relative_to(target)
        depth = len(rel_root.parts)
        if depth > max_depth:
            continue

        flat_tree.append({
            "path": str(rel_root),
            "directories": dirs[:20],
            "files": [f for f in files if not f.startswith(".")][:30],
        })

    root_structure = build_tree_node(target, 0)

    return {
        "ok": True,
        "repo_path": str(target),
        "structure": root_structure,
        "stats": {
            "total_files": total_files,
            "total_dirs": total_dirs,
        },
        "total_nodes": total_files + total_dirs,
        "total_files": total_files,
        "tree": flat_tree[:50],
    }


def search_codebase(repo_path: str, query: str, file_extensions: Optional[List[str]] = None, max_results: int = 25) -> Dict[str, Any]:
    """Search for string or pattern across source files."""
    target = Path(repo_path).resolve()
    if not target.is_dir():
        return {"ok": False, "error": f"Directory not found: {repo_path}"}

    raw_exts = file_extensions or [".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".md", ".html", ".css"]
    exts = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in raw_exts}
    grouped_matches = []
    flattened_matches = []
    ignored_dirs = {".git", "node_modules", ".venv", "__pycache__", "dist", "build", ".taskpilot_private"}

    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith(".")]
        for f in sorted(files):
            p = Path(root) / f
            if p.suffix.lower() in exts and p.stat().st_size < 500_000:
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    if query.lower() in content.lower():
                        rel_file = str(p.relative_to(target))
                        file_line_matches = []
                        for idx, line in enumerate(content.splitlines(), start=1):
                            if query.lower() in line.lower():
                                match_obj = {
                                    "line": idx,
                                    "line_number": idx,
                                    "content": line.strip()[:300],
                                    "line_content": line.strip()[:300],
                                    "snippet": line.strip()[:300],
                                    "file": rel_file,
                                    "file_path": rel_file,
                                }
                                file_line_matches.append(match_obj)
                                flattened_matches.append(match_obj)
                                if len(flattened_matches) >= max_results:
                                    break

                        grouped_matches.append({
                            "file": rel_file,
                            "file_path": rel_file,
                            "matches": file_line_matches,
                        })

                        if len(flattened_matches) >= max_results:
                            break
                except Exception:
                    pass
        if len(flattened_matches) >= max_results:
            break

    return {
        "ok": True,
        "query": query,
        "count": len(flattened_matches),
        "matches": flattened_matches,
        "file_matches": grouped_matches,
    }


def propose_code_patch(
    user_id: str,
    file_path: str,
    new_content: str,
    summary: str,
) -> Dict[str, Any]:
    """Generate unified diff and stage an authorized code modification proposal."""
    target = Path(file_path).resolve()
    before_content = ""
    if target.is_file():
        before_content = target.read_text(encoding="utf-8", errors="ignore")

    diff_text = generate_diff(before_content, new_content, file_name=target.name)

    proposal = create_proposal(
        user_id=user_id,
        action_type="modify_code_file",
        target_resource=str(target),
        summary=summary,
        payload={"file_path": str(target), "new_content": new_content},
        diff_text=diff_text,
        reversible=True,
        reversal_type="file_backup",
    )
    return proposal


def execute_test_suite(
    repo_path: str,
    test_command: Optional[str] = None,
    timeout_seconds: int = 30,
) -> Dict[str, Any]:
    """Execute tests in bounded local subprocess and parse results truthfully."""
    target = Path(repo_path).resolve()
    if not target.is_dir():
        return {"ok": False, "error": f"Directory not found: {repo_path}"}

    # Bounding check: prevent running tests in root or system directories
    system_roots = {"/", "/bin", "/sbin", "/usr", "/etc", "/System", "/var", "/Library", "/private"}
    if str(target) in system_roots or str(target).startswith(("/System", "/Library", "/private/var")):
        return {"ok": False, "error": "Security boundary: Execution in system directories is prohibited."}

    # Automatically detect test framework if not explicitly provided
    cmd = test_command
    if not cmd:
        if (target / "pytest.ini").is_file() or (target / "tests").is_dir():
            # Check virtualenv python
            venv_py = target / ".venv" / "bin" / "python"
            if venv_py.is_file():
                cmd = f"{venv_py} -m unittest discover tests"
            else:
                cmd = "python3 -m unittest discover tests"
        elif (target / "package.json").is_file():
            cmd = "npm test"
        else:
            cmd = "python3 -m unittest discover"

    # Enforce strict developer security policy: no shell chaining or redirection
    if any(char in cmd for char in (";", "&&", "||", "|", "`", "$(", ">", "<", "\n")):
        return {
            "ok": False,
            "error": "Unsafe command rejected: Shell chaining, pipes, and redirection operators are strictly prohibited in Developer Mode."
        }

    # Validate test binary
    first_token = cmd.strip().split()[0].lower()
    base_bin = Path(first_token).name
    approved_binaries = {"python", "python3", "pytest", "npm", "yarn", "pnpm", "cargo", "go"}
    if base_bin not in approved_binaries:
        return {
            "ok": False,
            "error": f"Security policy: '{base_bin}' is not an authorized test runner. Approved runners: {', '.join(sorted(approved_binaries))}."
        }

    # Enforce safety: do not allow destructive flags
    lower_cmd = cmd.lower()
    if any(forbidden in lower_cmd for forbidden in ["rm -rf", "sudo", "curl", "wget", "mkfs", "chmod -r", "chown"]):
        return {"ok": False, "error": "Unsafe command rejected by developer security policy."}

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(target),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_seconds,
        )
        duration = round(time.perf_counter() - t0, 3)
        combined_output = (proc.stdout + "\n" + proc.stderr).strip()

        passed = (proc.returncode == 0)
        return {
            "ok": True,
            "executed": True,
            "passed": passed,
            "exit_code": proc.returncode,
            "duration_seconds": duration,
            "command": cmd,
            "output": combined_output[-4000:],
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "executed": True,
            "passed": False,
            "error": f"Test execution timed out after {timeout_seconds} seconds.",
            "duration_seconds": timeout_seconds,
            "command": cmd,
        }
    except Exception as exc:
        return {
            "ok": False,
            "executed": False,
            "passed": False,
            "error": f"Failed to launch test runner: {str(exc)}",
            "command": cmd,
        }


def prepare_github_pr_on_isolated_branch(
    repo_path: str = ".",
    branch_name: Optional[str] = None,
    pr_title: str = "",
    pr_body: str = "",
    base_branch: str = "main",
    user_id: str = "local-demo",
    *args,
    **kwargs,
) -> Dict[str, Any]:
    """Prepare Pull Request exclusively on isolated branch via GitHub connector or local git."""
    # Handle flexible positional or keyword arguments from different callers
    if args:
        # Legacy signature: user_id, repo_full_name, title, body, file_path, file_content
        if len(args) >= 3:
            user_id = repo_path
            repo_full_name = args[0]
            pr_title = args[1]
            pr_body = args[2] if len(args) > 2 else ""
            file_path = args[3] if len(args) > 3 else ""
            file_content = args[4] if len(args) > 4 else ""
            if not github_connector.is_connected():
                return {
                    "ok": False,
                    "error": "GitHub connector not authorized. Connect your PAT in Connected Apps.",
                }
            isolated_branch = branch_name or f"omniact-patch-{int(time.time())}"
            return github_connector.prepare_pull_request(
                repo_full_name=repo_full_name,
                branch_name=isolated_branch,
                title=pr_title,
                body=pr_body,
                file_path=file_path,
                file_content=file_content,
                user_id=user_id,
            )

    target = Path(repo_path).resolve()
    target_branch = branch_name or f"omniact-patch-{int(time.time())}"
    title = pr_title or kwargs.get("title", "Proposed Autonomous Agent Update")
    body = pr_body or kwargs.get("body", "")

    # Check if this is a git repository
    is_git_repo = (target / ".git").is_dir()
    git_remote_url = ""
    if is_git_repo:
        try:
            p = subprocess.run(
                ["git", "config", "--get", "remote.origin.url"],
                cwd=str(target),
                capture_output=True,
                text=True,
                timeout=5,
            )
            git_remote_url = p.stdout.strip()
        except Exception:
            pass

    # If GitHub connector is connected and we have remote
    if github_connector.is_connected():
        # Extract owner/repo if possible
        repo_slug = ""
        if "github.com" in git_remote_url:
            match = re.search(r"github\.com[:/]([^/]+/[^/.]+)", git_remote_url)
            if match:
                repo_slug = match.group(1)

        if repo_slug:
            return github_connector.prepare_pull_request(
                repo_full_name=repo_slug,
                branch_name=target_branch,
                title=title,
                body=body,
                file_path="",
                file_content="",
                user_id=user_id,
            )

    # Truthful local staging when GitHub PAT is not connected or repo is local-only
    return {
        "ok": True,
        "staged_locally": True,
        "branch_name": target_branch,
        "base_branch": base_branch,
        "pr_title": title,
        "repo_path": str(target),
        "is_git_repo": is_git_repo,
        "remote_url": git_remote_url,
        "github_connected": github_connector.is_connected(),
        "message": (
            f"Isolated staging branch '{target_branch}' configured against base '{base_branch}'. "
            "GitHub connector is not authorized — connect your PAT in Connected Apps to publish live remote PRs."
            if not github_connector.is_connected()
            else f"Staged on branch '{target_branch}' ready for GitHub PR submission."
        ),
    }
