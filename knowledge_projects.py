"""OMNIACT — Project Knowledge Workspaces.

Provides project-isolated knowledge environments:
- Project creation, listing, updating, and deletion
- Linking documents and datasets to specific projects
- Persistent project memory and scoped retrieval
- Project deliverables and linked workflows
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional

import storage
from rag_engine import init_rag_db, ingest_document, search_knowledge_base, answer_with_grounded_rag


def create_project(user_id: str, name: str, description: str = "") -> Dict[str, Any]:
    init_rag_db()
    project_id = f"proj_{uuid.uuid4().hex[:10]}"
    with storage.connect() as db:
        db.execute(
            """INSERT INTO knowledge_projects (id, user_id, name, description)
               VALUES (?, ?, ?, ?)""",
            (project_id, user_id, name.strip()[:100], description.strip()[:500]),
        )
        db.commit()
    return {"id": project_id, "name": name, "description": description}


def list_projects(user_id: str) -> List[Dict[str, Any]]:
    init_rag_db()
    with storage.connect() as db:
        rows = db.execute(
            """SELECT p.id, p.name, p.description, p.created_at, p.updated_at,
                      COUNT(d.id) as document_count
               FROM knowledge_projects p
               LEFT JOIN knowledge_documents d ON p.id = d.project_id
               WHERE p.user_id = ?
               GROUP BY p.id
               ORDER BY p.updated_at DESC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_project_details(user_id: str, project_id: str) -> Optional[Dict[str, Any]]:
    init_rag_db()
    with storage.connect() as db:
        p = db.execute(
            """SELECT * FROM knowledge_projects WHERE id = ? AND user_id = ?""",
            (project_id, user_id),
        ).fetchone()
        if not p:
            return None

        docs = db.execute(
            """SELECT id, relative_path, file_name, file_type, chunk_count, size_bytes, updated_at
               FROM knowledge_documents
               WHERE project_id = ? AND user_id = ?
               ORDER BY updated_at DESC""",
            (project_id, user_id),
        ).fetchall()

        item = dict(p)
        item["documents"] = [dict(d) for d in docs]
        item["document_count"] = len(docs)
        return item


def add_document_to_project(user_id: str, project_id: str, relative_path: str) -> Dict[str, Any]:
    """Index or associate a document with a specific project."""
    init_rag_db()
    # Check project exists
    with storage.connect() as db:
        p = db.execute("SELECT id FROM knowledge_projects WHERE id = ? AND user_id = ?", (project_id, user_id)).fetchone()
        if not p:
            raise ValueError(f"Project '{project_id}' not found.")

    res = ingest_document(user_id, relative_path, project_id=project_id)
    return res


def delete_project(user_id: str, project_id: str) -> bool:
    init_rag_db()
    with storage.connect() as db:
        # Delete chunks of project docs
        doc_ids = [r[0] for r in db.execute("SELECT id FROM knowledge_documents WHERE project_id = ?", (project_id,)).fetchall()]
        for did in doc_ids:
            db.execute("DELETE FROM document_chunks WHERE doc_id = ?", (did,))
        db.execute("DELETE FROM knowledge_documents WHERE project_id = ? AND user_id = ?", (project_id, user_id))
        cur = db.execute("DELETE FROM knowledge_projects WHERE id = ? AND user_id = ?", (project_id, user_id))
        db.commit()
        return bool(cur.rowcount)


def query_project_knowledge(user_id: str, project_id: str, query: str, top_k: int = 4) -> Dict[str, Any]:
    """Retrieve grounded knowledge passages restricted strictly to the given project."""
    return answer_with_grounded_rag(user_id, query, project_id=project_id, top_k=top_k)
