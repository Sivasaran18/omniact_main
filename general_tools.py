"""Reusable, capability-based tools. No per-question phrase matching.

Tools are scoped to one user. Local files stay inside taskpilot_workspace/<user-hash>.
No shell execution, external account actions, or privileged device control.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import operator
import os
from datetime import datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from langchain.tools import tool
import storage


ALLOWED_EXTENSIONS = {
    '.txt', '.md', '.py', '.json', '.csv', '.tsv', '.html', '.css',
    '.js', '.jsx', '.ts', '.tsx', '.yaml', '.yml', '.toml', '.xml',
    '.sql', '.sh', '.log'
}
_MAX_FILE_SIZE = 100_000
_MAX_WRITE_SIZE = 40_000
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str) -> str:
    """Evaluate arithmetic AST only (no names, calls, strings, or attributes)."""
    if len(expression) > 160:
        return 'Expression too long.'
    try:
        tree = ast.parse(expression, mode='eval')

        def eval_node(node, depth=0):
            if depth > 15:
                raise ValueError('Expression is too complex.')
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                value = node.value
            elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
                value = _OPERATORS[type(node.op)](eval_node(node.operand, depth + 1))
            elif isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
                left = eval_node(node.left, depth + 1)
                right = eval_node(node.right, depth + 1)
                if isinstance(node.op, ast.Pow) and (abs(right) > 10 or abs(left) > 10**6):
                    raise ValueError('Power too large.')
                value = _OPERATORS[type(node.op)](left, right)
            else:
                raise ValueError('Only arithmetic numbers and operators are supported.')
            if not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 10**15:
                raise ValueError('Result too large or invalid.')
            return value

        return str(eval_node(tree.body))
    except (SyntaxError, ZeroDivisionError, ValueError, OverflowError, TypeError) as exc:
        return f'Calculation failed: {exc}'


def user_workspace(user_id: str) -> Path:
    root = Path(os.getenv('TASKPILOT_WORKSPACE', 'taskpilot_workspace')).expanduser().resolve()
    safe_id = hashlib.sha256(user_id.encode('utf-8')).hexdigest()[:16]
    directory = root / safe_id
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def safe_path(workspace: Path, relative_path: str, *, require_file: bool = False) -> Path:
    rel = Path(relative_path)
    if rel.is_absolute() or any(part.startswith('.') and part != '.' for part in rel.parts):
        raise ValueError('Use a non-hidden relative path inside your workspace.')
    resolved = (workspace / rel).resolve()
    if not resolved.is_relative_to(workspace.resolve()):
        raise ValueError('Path outside workspace is blocked.')
    if require_file or (resolved.exists() and resolved.is_file()):
        if resolved.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValueError('Only supported text/code file types can be accessed.')
    return resolved


def build_tools(user_id: str):
    """Provide one stable set of general capabilities; the agent chooses tools dynamically."""
    workspace = user_workspace(user_id)

    @tool
    def current_datetime() -> str:
        """Return the actual current India date, weekday and time for date-dependent tasks."""
        return datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(timespec='seconds')

    @tool
    def calculator(expression: str) -> str:
        """Calculate an arithmetic expression exactly via Python arithmetic, e.g. (18000-7500)/3."""
        return safe_calculate(expression)

    @tool
    def web_search(query: str) -> str:
        """Search the live public web for recent facts, news, products, documentation and sources. Internet needed."""
        try:
            import universal_web_researcher as uwr
            report = uwr.execute_universal_web_research(query, user_id=user_id, max_results=5)
            if report.state == uwr.ResearchState.FAILED:
                return json.dumps({
                    "ok": False,
                    "state": "FAILED",
                    "query": query,
                    "error": report.error_reason or "Live web search unavailable.",
                    "message": "Live web research could not verify current information. Search providers are currently unreachable or restricted. No unverified facts or synthetic citations were generated."
                })
            
            items = []
            for s in report.sources:
                items.append({
                    'title': s.title[:170],
                    'url': s.url[:500],
                    'summary': s.snippet[:650],
                    'source_type': s.source_type,
                    'verified': s.is_verified,
                })
            return json.dumps(items, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({
                "ok": False,
                "state": "FAILED",
                "query": query,
                "error": f"{type(exc).__name__}: {str(exc)[:100]}",
                "message": "Live web research could not verify current information. No unverified facts or synthetic citations were generated."
            })

    @tool
    def save_task(title: str, due: str = '') -> str:
        """Really save one task with optional due-date text in the existing SQLite database."""
        result = storage.add_task(user_id, title, due)
        if not result.get('saved'):
            return json.dumps(result)
        saved = storage.list_tasks(user_id, 'all')
        verified = any(x['id'] == result['id'] for x in saved)
        return json.dumps({**result, 'database_verified': verified})

    @tool
    def save_many_tasks(titles: list[str], due_dates: list[str] | None = None) -> str:
        """Save several tasks at once. Use for schedules, study plans, project plans, checklists; titles and optional matching due_dates."""
        if not titles or len(titles) > 30:
            return 'Provide between 1 and 30 tasks.'
        if due_dates and len(due_dates) != len(titles):
            return 'If using due_dates, provide exactly one date per title.'
        saved = []
        for index, title in enumerate(titles):
            due = due_dates[index] if due_dates else ''
            result = storage.add_task(user_id, title, due)
            saved.append(result)
        real_ids = {x['id'] for x in storage.list_tasks(user_id, 'all')}
        return json.dumps({'items': saved,
                           'verified_count': sum(bool(t.get('saved') and t.get('id') in real_ids) for t in saved)},
                          ensure_ascii=False)

    @tool
    def list_tasks(status: Literal['pending', 'completed', 'all'] = 'all') -> str:
        """Retrieve saved tasks from the real database, not the model's imagination."""
        return json.dumps(storage.list_tasks(user_id, status), ensure_ascii=False)

    @tool
    def complete_task(task_id: int) -> str:
        """Mark an existing task complete by its numeric ID, then confirm database state."""
        result = storage.complete_task(user_id, task_id)
        items = storage.list_tasks(user_id, 'all')
        row = next((x for x in items if x['id'] == task_id), None)
        return json.dumps({**result, 'task': row, 'database_verified': bool(row and row['done'] == 1)})

    @tool
    def list_files(subdirectory: str = '.') -> str:
        """List files in this user's restricted local workspace (not the whole Mac)."""
        try:
            folder = safe_path(workspace, subdirectory)
            if not folder.is_dir():
                return 'Not a directory.'
            files = sorted(x.relative_to(workspace).as_posix() for x in folder.rglob('*')
                           if x.is_file() and x.suffix.lower() in ALLOWED_EXTENSIONS
                           and x.resolve().is_relative_to(workspace) and not x.is_symlink()
                           and not any(part.startswith('.') for part in x.relative_to(workspace).parts))[:150]
            return json.dumps(files)
        except Exception as exc:
            return f'Cannot list files: {exc}'

    @tool
    def read_file(path: str) -> str:
        """Read a text/code/markdown file from this user's local workspace."""
        try:
            target = safe_path(workspace, path, require_file=True)
            if not target.is_file():
                return f'File not found: {path}'
            if target.stat().st_size > _MAX_FILE_SIZE:
                return 'File too large; maximum is 100 KB.'
            return target.read_text(encoding='utf-8')[:_MAX_FILE_SIZE]
        except Exception as exc:
            return f'Cannot read file: {exc}'

    @tool
    def write_file(path: str, content: str, overwrite: bool = False) -> str:
        """Create a text/code document inside this user's workspace. Set overwrite=True to intentionally replace an existing workspace file."""
        try:
            target = safe_path(workspace, path, require_file=True)
            if len(content.encode('utf-8')) > _MAX_WRITE_SIZE:
                return 'Content too large (40 KB limit).'
            if target.exists() and not overwrite:
                return 'File exists. Ask whether to replace it or choose a new filename.'
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.is_symlink():
                return 'Refusing to overwrite a symlink.'
            target.write_text(content, encoding='utf-8')
            verified = target.read_text(encoding='utf-8') == content
            return json.dumps({'saved': True, 'path': target.relative_to(workspace).as_posix(),
                               'verified': verified, 'bytes': target.stat().st_size})
        except Exception as exc:
            return f'Cannot write file: {exc}'

    @tool
    def append_file(path: str, content: str) -> str:
        """Append notes or additional content to an existing or new text file in this user's workspace."""
        try:
            target = safe_path(workspace, path, require_file=True)
            if len(content.encode('utf-8')) > _MAX_WRITE_SIZE:
                return 'Content too large (40 KB limit).'
            if target.exists() and target.stat().st_size + len(content.encode('utf-8')) > _MAX_FILE_SIZE:
                return 'Resulting file would be too large.'
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('a', encoding='utf-8') as out:
                out.write(content)
            return json.dumps({'appended': True, 'path': target.relative_to(workspace).as_posix(),
                               'bytes': target.stat().st_size})
        except Exception as exc:
            return f'Cannot append to file: {exc}'

    return [current_datetime, calculator, web_search, save_task, save_many_tasks,
            list_tasks, complete_task, list_files, read_file, write_file, append_file]
