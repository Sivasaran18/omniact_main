"""OMNIACT — Local Vector RAG & Semantic Document Intelligence Engine.

Provides private, zero-cloud semantic search and retrieval over workspace documents:
- Local 384-dimensional dense embeddings via fastembed (BAAI/bge-small-en-v1.5)
- Document chunking preserving page, slide, and worksheet metadata
- SQLite vector indexing with SHA-256 checksum deduplication
- Hybrid keyword + cosine similarity ranking
- Strict grounded citations: [Source: <filename>, Page/Slide/Sheet <ref>]
- Project-scoped knowledge collections and incremental re-indexing
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from fastembed import TextEmbedding

import storage
from document_engine import parse_document, resolve_workspace_file
from ecosystem_documents import user_workspace

logger = logging.getLogger("omniact.rag")

_EMBEDDING_MODEL: Optional[TextEmbedding] = None


def get_embedding_model() -> TextEmbedding:
    """Lazy-load the lightweight, fast local ONNX embedding model."""
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        _EMBEDDING_MODEL = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    return _EMBEDDING_MODEL


def init_rag_db():
    """Initialize RAG tables in SQLite (taskpilot.db)."""
    storage.initialize()
    with storage.connect() as db:
        # Knowledge Projects / Collections
        db.execute("""CREATE TABLE IF NOT EXISTS knowledge_projects (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

        # Indexed Documents
        db.execute("""CREATE TABLE IF NOT EXISTS knowledge_documents (
            id TEXT PRIMARY KEY,
            project_id TEXT,
            user_id TEXT NOT NULL,
            relative_path TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_type TEXT NOT NULL,
            chunk_count INTEGER NOT NULL DEFAULT 0,
            size_bytes INTEGER NOT NULL DEFAULT 0,
            checksum TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES knowledge_projects(id) ON DELETE SET NULL
        )""")

        # Document Chunks & Vector Store
        db.execute("""CREATE TABLE IF NOT EXISTS document_chunks (
            id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            project_id TEXT,
            user_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            content TEXT NOT NULL,
            reference_label TEXT NOT NULL,  -- e.g. 'Page 3', 'Slide 2', 'Sheet: Metrics'
            vector_blob BLOB NOT NULL,     -- Float32 binary bytes
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doc_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE
        )""")
        db.commit()


# ---------------------------------------------------------------------------
# 1. Chunking Logic
# ---------------------------------------------------------------------------

def chunk_text_content(
    text: str,
    reference_label: str = "General",
    chunk_size: int = 700,
    chunk_overlap: int = 120
) -> List[Dict[str, str]]:
    """Split text into overlapping semantic passages."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[Dict[str, str]] = []
    current_chunk: List[str] = []
    current_len = 0

    for para in paragraphs:
        if current_len + len(para) > chunk_size and current_chunk:
            chunk_text = "\n\n".join(current_chunk).strip()
            if len(chunk_text) >= 50:
                chunks.append({"content": chunk_text, "ref": reference_label})
            # Overlap: keep last paragraph if it fits
            if len(current_chunk[-1]) < chunk_overlap:
                current_chunk = [current_chunk[-1], para]
                current_len = len(current_chunk[0]) + len(para)
            else:
                current_chunk = [para]
                current_len = len(para)
        else:
            current_chunk.append(para)
            current_len += len(para) + 2

    if current_chunk:
        chunk_text = "\n\n".join(current_chunk).strip()
        if len(chunk_text) >= 40:
            chunks.append({"content": chunk_text, "ref": reference_label})

    return chunks


def extract_chunks_from_parsed_doc(doc_data: Dict[str, Any]) -> List[Dict[str, str]]:
    """Produce metadata-grounded chunks according to the document type."""
    fmt = doc_data.get("format")
    chunks: List[Dict[str, str]] = []

    if fmt == "pdf":
        for page in doc_data.get("pages", []):
            p_num = page.get("page_number", 1)
            p_text = page.get("text", "")
            is_ocr = page.get("is_ocr", False)
            ref_label = f"Page {p_num} (OCR Excerpt)" if is_ocr else f"Page {p_num}"
            if p_text:
                chunks.extend(chunk_text_content(p_text, reference_label=ref_label))

    elif fmt == "pptx":
        for slide in doc_data.get("slides", []):
            s_num = slide.get("slide_number", 1)
            title = slide.get("title", f"Slide {s_num}")
            body = "\n".join(slide.get("content", []))
            notes = slide.get("notes", "")
            combined = f"Slide Title: {title}\n{body}"
            if notes:
                combined += f"\nSpeaker Notes: {notes}"
            chunks.extend(chunk_text_content(combined, reference_label=f"Slide {s_num} ('{title[:30]}')"))

    elif fmt == "xlsx":
        for sheet in doc_data.get("sheets", []):
            name = sheet.get("sheet_name", "Sheet")
            headers = ", ".join(sheet.get("headers", []))
            sample = "\n".join(" | ".join(r) for r in sheet.get("sample_rows", [])[:10])
            sheet_text = f"Worksheet: {name}\nColumns: {headers}\nData Sample:\n{sample}"
            chunks.append({"content": sheet_text, "ref": f"Sheet: {name}"})

    elif fmt == "docx":
        for sec in doc_data.get("sections", []):
            heading = sec.get("heading", "Section")
            sec_text = sec.get("text", "")
            combined = f"Section: {heading}\n{sec_text}"
            chunks.extend(chunk_text_content(combined, reference_label=f"Section '{heading[:25]}'"))

    elif fmt == "image":
        full_text = doc_data.get("full_text", "")
        if full_text:
            chunks.extend(chunk_text_content(full_text, reference_label=f"Image: {doc_data.get('file_name', 'visual')} (Visual Analysis)"))

    else:
        full_text = doc_data.get("full_text", "")
        if full_text:
            chunks.extend(chunk_text_content(full_text, reference_label="Document Excerpt"))

    return chunks


# ---------------------------------------------------------------------------
# 2. Ingestion & Embedding Generation
# ---------------------------------------------------------------------------

def calculate_checksum(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def ingest_document(
    user_id: str,
    relative_path: str,
    project_id: Optional[str] = None,
    force_reindex: bool = False
) -> Dict[str, Any]:
    """Parse, chunk, embed, and store document vectors in SQLite."""
    init_rag_db()
    file_path = resolve_workspace_file(user_id, relative_path)
    checksum = calculate_checksum(file_path)
    file_size = file_path.stat().st_size
    ext = file_path.suffix.lower()

    # Check for existing index
    with storage.connect() as db:
        existing = db.execute(
            """SELECT id, checksum, chunk_count FROM knowledge_documents
               WHERE user_id = ? AND relative_path = ?""",
            (user_id, relative_path),
        ).fetchone()

        if existing and not force_reindex:
            if existing["checksum"] == checksum:
                if project_id:
                    db.execute("UPDATE knowledge_documents SET project_id = ? WHERE id = ?", (project_id, existing["id"]))
                    db.execute("UPDATE document_chunks SET project_id = ? WHERE doc_id = ?", (project_id, existing["id"]))
                    db.commit()
                return {
                    "ok": True,
                    "status": "cached",
                    "doc_id": existing["id"],
                    "project_id": project_id,
                    "relative_path": relative_path,
                    "chunks": existing["chunk_count"],
                    "chunk_count": existing["chunk_count"],
                    "chunks_count": existing["chunk_count"],
                    "message": "Document is up to date (checksum match).",
                }
            else:
                # Remove stale chunks before re-indexing
                db.execute("DELETE FROM document_chunks WHERE doc_id = ?", (existing["id"],))
                db.execute("DELETE FROM knowledge_documents WHERE id = ?", (existing["id"],))
                db.commit()

    # Parse and extract structured text
    parsed = parse_document(user_id, relative_path)
    chunks_meta = extract_chunks_from_parsed_doc(parsed)
    if not chunks_meta:
        return {"ok": False, "error": "No indexable text extracted from document."}

    texts = [c["content"] for c in chunks_meta]
    model = get_embedding_model()
    embeddings = list(model.embed(texts))

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    with storage.connect() as db:
        db.execute(
            """INSERT INTO knowledge_documents (
                id, project_id, user_id, relative_path, file_name, file_type, chunk_count, size_bytes, checksum
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (doc_id, project_id, user_id, relative_path, file_path.name, ext, len(chunks_meta), file_size, checksum),
        )

        for idx, (c_meta, emb) in enumerate(zip(chunks_meta, embeddings)):
            chunk_id = f"chk_{uuid.uuid4().hex[:12]}"
            # Convert float32 embedding to raw bytes for compact storage
            vec_bytes = np.array(emb, dtype=np.float32).tobytes()
            db.execute(
                """INSERT INTO document_chunks (
                    id, doc_id, project_id, user_id, chunk_index, content, reference_label, vector_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (chunk_id, doc_id, project_id, user_id, idx, c_meta["content"], c_meta["ref"], vec_bytes),
            )
        db.commit()

    return {
        "ok": True,
        "status": "indexed",
        "doc_id": doc_id,
        "relative_path": relative_path,
        "file_name": file_path.name,
        "chunks": len(chunks_meta),
        "chunk_count": len(chunks_meta),
        "chunks_count": len(chunks_meta),
        "size_bytes": file_size,
    }


# ---------------------------------------------------------------------------
# 3. Semantic Vector Search & Hybrid Retrieval
# ---------------------------------------------------------------------------

def search_knowledge_base(
    user_id: str,
    query: str,
    project_id: Optional[str] = None,
    top_k: int = 4,
    min_similarity: float = 0.45
) -> List[Dict[str, Any]]:
    """Perform cosine-similarity vector retrieval over indexed chunks with metadata citations."""
    init_rag_db()
    clean_q = query.strip()
    if not clean_q:
        return []

    # Generate query embedding
    model = get_embedding_model()
    q_emb = list(model.embed([clean_q]))[0]
    q_vec = np.array(q_emb, dtype=np.float32)
    q_norm = np.linalg.norm(q_vec)
    if q_norm > 0:
        q_vec /= q_norm

    # Fetch stored chunks from SQLite
    with storage.connect() as db:
        sql = """
            SELECT c.id, c.doc_id, c.content, c.reference_label, c.vector_blob, d.file_name, d.relative_path
            FROM document_chunks c
            JOIN knowledge_documents d ON c.doc_id = d.id
            WHERE c.user_id = ?
        """
        params: List[Any] = [user_id]
        if project_id:
            sql += " AND c.project_id = ?"
            params.append(project_id)

        rows = db.execute(sql, params).fetchall()

    if not rows:
        return []

    results = []
    q_words = set(clean_q.lower().split())

    for r in rows:
        stored_bytes = r["vector_blob"]
        stored_vec = np.frombuffer(stored_bytes, dtype=np.float32)
        s_norm = np.linalg.norm(stored_vec)
        if s_norm > 0:
            stored_vec = stored_vec / s_norm

        # Cosine similarity
        cos_sim = float(np.dot(q_vec, stored_vec))

        # Keyword boost: exact token presence increases relevance
        content_lower = r["content"].lower()
        keyword_hits = sum(1 for w in q_words if w in content_lower and len(w) > 3)
        hybrid_score = cos_sim + (min(0.2, keyword_hits * 0.05))

        if cos_sim >= min_similarity:
            results.append({
                "chunk_id": r["id"],
                "doc_id": r["doc_id"],
                "file_name": r["file_name"],
                "relative_path": r["relative_path"],
                "reference": r["reference_label"],
                "content": r["content"],
                "similarity": round(cos_sim, 3),
                "hybrid_score": round(hybrid_score, 3),
            })

    results.sort(key=lambda x: x["hybrid_score"], reverse=True)
    return results[:top_k]


def answer_with_grounded_rag(
    user_id: str,
    query: str,
    project_id: Optional[str] = None,
    top_k: int = 4
) -> Dict[str, Any]:
    """Retrieve relevant chunks and synthesize grounded answers with explicit citations."""
    excerpts = search_knowledge_base(user_id, query, project_id=project_id, top_k=top_k)
    if not excerpts:
        return {
            "ok": True,
            "answer": "No relevant documents or passages were found in your local knowledge base matching this query.",
            "citations": [],
            "retrieved_count": 0,
        }

    # Format grounded context for the AI reasoning engine
    context_blocks = []
    citations = []
    for idx, ex in enumerate(excerpts, 1):
        citation_label = f"[{idx}] {ex['file_name']}, {ex['reference']}"
        citations.append({
            "index": idx,
            "citation": citation_label,
            "source_file": ex["file_name"],
            "file_name": ex["file_name"],
            "relative_path": ex["relative_path"],
            "reference": ex["reference"],
            "section_label": ex["reference"],
            "text": ex["content"],
            "similarity": ex["similarity"],
        })
        context_blocks.append(f"Source {citation_label}:\n\"\"\"\n{ex['content']}\n\"\"\"")

    grounded_context = "\n\n".join(context_blocks)
    return {
        "ok": True,
        "grounded": True,
        "answer": f"Based on your documents:\n\n{grounded_context}",
        "grounded_context": grounded_context,
        "citations": citations,
        "retrieved_count": len(excerpts),
        "excerpts": excerpts,
        "project_id": project_id,
    }


def list_indexed_documents(user_id: str, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all indexed documents and their chunk counts."""
    init_rag_db()
    with storage.connect() as db:
        sql = "SELECT * FROM knowledge_documents WHERE user_id = ?"
        params: List[Any] = [user_id]
        if project_id:
            sql += " AND project_id = ?"
            params.append(project_id)
        sql += " ORDER BY updated_at DESC"
        rows = db.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def delete_document_index(user_id: str, doc_id: str) -> bool:
    """Remove a document from the RAG vector index."""
    init_rag_db()
    with storage.connect() as db:
        db.execute("DELETE FROM document_chunks WHERE doc_id = ? AND user_id = ?", (doc_id, user_id))
        cur = db.execute("DELETE FROM knowledge_documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
        db.commit()
        return bool(cur.rowcount)
