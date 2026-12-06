"""SQLite database: real persistent actions, separated by sender/user."""
import os
import sqlite3
from pathlib import Path

DB = Path(os.getenv('TASKPILOT_DB', 'taskpilot.db'))


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            due_text TEXT NOT NULL DEFAULT '',
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS processed_messages (
            message_id TEXT PRIMARY KEY
        )''')


def add_task(user_id, title, due_text=''):
    title = title.strip()
    if not (1 <= len(title) <= 200):
        return {'error': 'Task title must contain 1 to 200 characters.'}
    with connect() as db:
        cur = db.execute('INSERT INTO tasks(user_id,title,due_text) VALUES (?,?,?)',
                         (user_id, title, due_text[:100]))
        return {'id': cur.lastrowid, 'title': title, 'due': due_text[:100], 'saved': True}


def list_tasks(user_id, status='pending'):
    if status not in ('pending', 'completed', 'all'):
        return {'error': 'Status must be pending, completed, or all.'}
    where = {'pending': 'AND done=0', 'completed': 'AND done=1', 'all': ''}[status]
    with connect() as db:
        rows = db.execute(
            f'SELECT id,title,due_text,done FROM tasks WHERE user_id=? {where} ORDER BY id',
            (user_id,)
        ).fetchall()
        return [dict(row) for row in rows]


def complete_task(user_id, task_id):
    with connect() as db:
        cur = db.execute('UPDATE tasks SET done=1 WHERE id=? AND user_id=?',
                         (task_id, user_id))
        return {'task_id': task_id, 'updated': bool(cur.rowcount)}


def load_history(user_id, limit=12):
    with connect() as db:
        rows = db.execute('''SELECT role,content FROM history WHERE user_id=?
                             ORDER BY id DESC LIMIT ?''', (user_id, limit)).fetchall()
        return [{'role': row['role'], 'content': row['content']} for row in reversed(rows)]


def save_turn(user_id, user_text, assistant_text):
    with connect() as db:
        db.executemany('INSERT INTO history(user_id,role,content) VALUES (?,?,?)',
                       [(user_id, 'user', user_text),
                        (user_id, 'assistant', assistant_text)])


def clear_history(user_id):
    with connect() as db:
        db.execute('DELETE FROM history WHERE user_id=?', (user_id,))


def claim_message(message_id):
    """Simple duplicate prevention; use a durable queue for production retries."""
    with connect() as db:
        cur = db.execute('INSERT OR IGNORE INTO processed_messages(message_id) VALUES (?)',
                         (message_id,))
        return bool(cur.rowcount)
