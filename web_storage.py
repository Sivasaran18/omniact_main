"""Web storage extensions for OMNIACT Agentic AI Workspace.

Adds multi-conversation support, artifact tracking, and rich message history
while preserving the existing SQLite database (taskpilot.db) and core storage.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import storage
import ecosystem_core


def get_db():
    db = sqlite3.connect(storage.DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def init_web_db():
    storage.initialize()
    ecosystem_core.init_db()
    with get_db() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            steps_json TEXT DEFAULT '[]',
            artifacts_json TEXT DEFAULT '[]',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        )''')
        db.commit()


def list_conversations(user_id: str) -> list[dict[str, Any]]:
    init_web_db()
    with get_db() as db:
        rows = db.execute('''
            SELECT c.id, c.user_id, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) as message_count,
                   (SELECT content FROM chat_messages WHERE conversation_id=c.id ORDER BY id DESC LIMIT 1) as last_message
            FROM conversations c
            LEFT JOIN chat_messages m ON c.id = m.conversation_id
            WHERE c.user_id = ?
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        ''', (user_id,)).fetchall()
        
        result = [dict(r) for r in rows]
        if not result:
            # Check if there is existing history from cli.py to migrate
            hist = storage.load_history(user_id, limit=50)
            conv_id = create_conversation(user_id, "Welcome to OMNIACT")
            if hist:
                for item in hist:
                    add_chat_message(user_id, conv_id, item['role'], item['content'])
            else:
                add_chat_message(
                    user_id,
                    conv_id,
                    "assistant",
                    "Hello! I am **OMNIACT**, your autonomous Agentic AI workspace. I understand natural-language instructions, plan multi-step workflows, execute tools, manage tasks, search Gmail, and deliver verified deliverables.\n\n*Intelligence Beyond Answers.*\n\nWhat can I accomplish for you today?"
                )
            return list_conversations(user_id)
        return result


def create_conversation(user_id: str, title: str = "New Conversation", conv_id: Optional[str] = None) -> str:
    init_web_db()
    cid = conv_id or uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        db.execute('''
            INSERT INTO conversations (id, user_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (cid, user_id, title[:100], now, now))
        db.commit()
    return cid


def rename_conversation(user_id: str, conv_id: str, title: str) -> bool:
    init_web_db()
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        cur = db.execute('''
            UPDATE conversations SET title = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
        ''', (title.strip()[:100] or "Conversation", now, conv_id, user_id))
        db.commit()
        return bool(cur.rowcount)


def delete_conversation(user_id: str, conv_id: str) -> bool:
    init_web_db()
    with get_db() as db:
        db.execute('DELETE FROM chat_messages WHERE conversation_id = ? AND user_id = ?', (conv_id, user_id))
        cur = db.execute('DELETE FROM conversations WHERE id = ? AND user_id = ?', (conv_id, user_id))
        db.commit()
        return bool(cur.rowcount)


def add_chat_message(user_id: str, conv_id: str, role: str, content: str,
                     steps: Optional[list[dict]] = None,
                     artifacts: Optional[list[dict]] = None) -> int:
    init_web_db()
    now = datetime.now(timezone.utc).isoformat()
    steps_str = json.dumps(steps or [], ensure_ascii=False)
    artifacts_str = json.dumps(artifacts or [], ensure_ascii=False)
    with get_db() as db:
        # Ensure conversation exists
        row = db.execute('SELECT id, title FROM conversations WHERE id=? AND user_id=?', (conv_id, user_id)).fetchone()
        if not row:
            title = content[:40].replace('\n', ' ').strip() or "New Conversation"
            db.execute('INSERT INTO conversations (id, user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)',
                       (conv_id, user_id, title, now, now))
        elif role == 'user' and row['title'] in ('New Conversation', 'Untitled'):
            new_title = content[:40].replace('\n', ' ').strip()
            if new_title:
                db.execute('UPDATE conversations SET title=? WHERE id=?', (new_title, conv_id))
        
        cur = db.execute('''
            INSERT INTO chat_messages (conversation_id, user_id, role, content, steps_json, artifacts_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (conv_id, user_id, role, content, steps_str, artifacts_str, now))
        
        db.execute('UPDATE conversations SET updated_at = ? WHERE id = ?', (now, conv_id))
        db.commit()
        return cur.lastrowid


def get_conversation_messages(user_id: str, conv_id: str) -> list[dict[str, Any]]:
    init_web_db()
    with get_db() as db:
        rows = db.execute('''
            SELECT id, conversation_id, role, content, steps_json, artifacts_json, created_at
            FROM chat_messages
            WHERE conversation_id = ? AND user_id = ?
            ORDER BY id ASC
        ''', (conv_id, user_id)).fetchall()
        
        result = []
        for r in rows:
            d = dict(r)
            try:
                d['steps'] = json.loads(d.pop('steps_json') or '[]')
            except Exception:
                d['steps'] = []
            try:
                d['artifacts'] = json.loads(d.pop('artifacts_json') or '[]')
            except Exception:
                d['artifacts'] = []
            result.append(d)
        return result


def delete_task_db(user_id: str, task_id: int) -> bool:
    with get_db() as db:
        cur = db.execute('DELETE FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id))
        db.commit()
        return bool(cur.rowcount)

