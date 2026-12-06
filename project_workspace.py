"""OMNIACT — Unified AI Project Workspace Engine.

Extends knowledge_projects.py into a complete project-oriented autonomous workspace:
- Project creation, selection, and scoping
- Associated documents & local vector RAG index
- Linked tasks, automations, and background workflows
- Linked conversations and project-specific durable memory
- Connected GitHub repositories
- Activity audit trail and scoped contextual retrieval

Strict Isolation: Never injects all project documents into every prompt;
dynamically queries project-scoped RAG context with semantic relevance.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

import storage
import knowledge_projects
from rag_engine import answer_with_grounded_rag

logger = logging.getLogger("omniact.project_workspace")


def init_workspace_db():
    """Ensure project associations table exists in taskpilot.db."""
    knowledge_projects.init_rag_db()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS project_workspace_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            item_type TEXT NOT NULL, -- 'task', 'conversation', 'automation', 'repository', 'memory'
            item_id TEXT NOT NULL,
            metadata TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(project_id, item_type, item_id)
        )""")
        db.commit()


def link_item_to_project(
    user_id: str,
    project_id: str,
    item_type: str,
    item_id: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Associate a task, conversation, automation, or repository with a project."""
    init_workspace_db()
    # Verify project exists
    with storage.connect() as db:
        p = db.execute("SELECT id FROM knowledge_projects WHERE id = ? AND user_id = ?", (project_id, user_id)).fetchone()
        if not p:
            raise ValueError(f"Project '{project_id}' not found.")

        meta_json = json.dumps(metadata or {})
        db.execute(
            """INSERT INTO project_workspace_items (project_id, user_id, item_type, item_id, metadata)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(project_id, item_type, item_id) DO UPDATE SET metadata=excluded.metadata""",
            (project_id, user_id, item_type, item_id, meta_json),
        )
        db.commit()

    return {"ok": True, "project_id": project_id, "item_type": item_type, "item_id": item_id}


def unlink_item_from_project(user_id: str, project_id: str, item_type: str, item_id: str) -> bool:
    """Disassociate an item from a project."""
    init_workspace_db()
    with storage.connect() as db:
        cur = db.execute(
            "DELETE FROM project_workspace_items WHERE project_id = ? AND user_id = ? AND item_type = ? AND item_id = ?",
            (project_id, user_id, item_type, item_id),
        )
        db.commit()
        return bool(cur.rowcount)


def set_project_memory(user_id: str, project_id: str, key: str, value: Any) -> Dict[str, Any]:
    """Store project-scoped preference or durable decision."""
    return link_item_to_project(user_id, project_id, "memory", key, {"value": value})


def get_project_memory(user_id: str, project_id: str) -> Dict[str, Any]:
    """Retrieve all project-scoped memories."""
    init_workspace_db()
    with storage.connect() as db:
        rows = db.execute(
            "SELECT item_id, metadata FROM project_workspace_items WHERE project_id = ? AND user_id = ? AND item_type = 'memory'",
            (project_id, user_id),
        ).fetchall()

    mem = {}
    for r in rows:
        try:
            m = json.loads(r[1])
            mem[r[0]] = m.get("value")
        except Exception:
            pass
    return mem


def get_unified_project_workspace(user_id: str, project_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve comprehensive unified workspace state for a project."""
    init_workspace_db()
    base_proj = knowledge_projects.get_project_details(user_id, project_id)
    if not base_proj:
        return None

    with storage.connect() as db:
        items = db.execute(
            "SELECT item_type, item_id, metadata, created_at FROM project_workspace_items WHERE project_id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchall()

    tasks = []
    conversations = []
    automations = []
    repositories = []
    memories = {}

    for itype, iid, imeta_str, icreated in items:
        try:
            meta = json.loads(imeta_str)
        except Exception:
            meta = {}

        if itype == "task":
            tasks.append({"task_id": iid, **meta, "linked_at": icreated})
        elif itype == "conversation":
            conversations.append({"conversation_id": iid, **meta, "linked_at": icreated})
        elif itype == "automation":
            automations.append({"job_id": iid, **meta, "linked_at": icreated})
        elif itype == "repository":
            repositories.append({"repo_name": iid, **meta, "linked_at": icreated})
        elif itype == "memory":
            memories[iid] = meta.get("value")

    base_proj["tasks"] = tasks
    base_proj["conversations"] = conversations
    base_proj["automations"] = automations
    base_proj["repositories"] = repositories
    base_proj["project_memory"] = memories

    return base_proj


def query_project_context(user_id: str, project_id: str, query: str, top_k: int = 4) -> Dict[str, Any]:
    """Retrieve grounded knowledge and context strictly scoped to this project."""
    rag_res = knowledge_projects.query_project_knowledge(user_id, project_id, query, top_k=top_k)
    proj_mem = get_project_memory(user_id, project_id)

    return {
        "ok": True,
        "project_id": project_id,
        "query": query,
        "answer": rag_res.get("answer", ""),
        "sources": rag_res.get("sources", []),
        "project_memory": proj_mem,
    }

