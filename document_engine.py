"""OMNIACT — Universal Document Reader, Parser & Analyzer.

Supports robust extraction, analysis, and comparison across all supported file formats:
- PDF (.pdf) via pypdf
- Microsoft Word (.docx) via python-docx
- Microsoft PowerPoint (.pptx) via python-pptx
- Microsoft Excel (.xlsx) via openpyxl
- Comma/Tab-Separated Data (.csv, .tsv) via standard library csv
- Text & Markdown (.txt, .md, .markdown)
- Images (.png, .jpg, .jpeg, .webp) via PIL
Extracts text, slide titles, tables, sheet metrics, and structures with exact page/slide/sheet grounding.
"""
from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import pypdf
import docx
from pptx import Presentation
import openpyxl
from PIL import Image

from ecosystem_documents import user_workspace

SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".tsv",
    ".txt", ".md", ".markdown", ".json", ".py",
    ".png", ".jpg", ".jpeg", ".webp"
}


def resolve_workspace_file(user_id: str, relative_path: str) -> Path:
    ws = user_workspace(user_id).resolve()
    target = (ws / relative_path).resolve()
    if not target.is_relative_to(ws):
        raise ValueError(f"Path traversal detected: {relative_path} is outside workspace.")
    if not target.is_file():
        raise FileNotFoundError(f"File not found in workspace: {relative_path}")
    return target


# ---------------------------------------------------------------------------
# 1. Individual Format Parsers
# ---------------------------------------------------------------------------

def read_pdf_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract pages, text, and metadata from PDF."""
    file_path = Path(file_path)
    reader = pypdf.PdfReader(str(file_path))
    pages_data: List[Dict[str, Any]] = []
    full_text_parts: List[str] = []

    for idx, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        pages_data.append({
            "page_number": idx + 1,
            "text": page_text.strip(),
            "char_count": len(page_text),
        })
        if page_text.strip():
            full_text_parts.append(f"--- Page {idx + 1} ---\n{page_text.strip()}")

    meta: Dict[str, Any] = dict(reader.metadata or {})
    total_chars = sum(p.get("char_count", 0) for p in pages_data)
    if total_chars < 50 and len(reader.pages) > 0:
        try:
            import ocr_engine
            scanned_res = ocr_engine.process_scanned_pdf(file_path)
            if scanned_res.get("full_text"):
                return scanned_res
        except Exception:
            pass

    return {
        "format": "pdf",
        "file_name": file_path.name,
        "page_count": len(reader.pages),
        "title": meta.get("/Title") or file_path.stem,
        "author": meta.get("/Author") or "Unknown",
        "pages": pages_data,
        "full_text": "\n\n".join(full_text_parts),
    }


def read_docx_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract headings, paragraphs, and tables from Word DOCX."""
    file_path = Path(file_path)
    doc = docx.Document(str(file_path))
    paragraphs: List[str] = []
    sections: List[Dict[str, Any]] = []
    current_heading = "Introduction"
    current_body: List[str] = []

    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        if p.style and p.style.name.startswith("Heading"):
            if current_body:
                sections.append({"heading": current_heading, "text": "\n".join(current_body)})
                current_body = []
            current_heading = txt
        else:
            current_body.append(txt)
            paragraphs.append(txt)

    if current_body:
        sections.append({"heading": current_heading, "text": "\n".join(current_body)})

    # Extract tables
    tables_data: List[List[List[str]]] = []
    table_text_parts: List[str] = []
    for table in doc.tables:
        t_rows: List[List[str]] = []
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells]
            t_rows.append(row_cells)
            table_text_parts.append(" | ".join(row_cells))
        if t_rows:
            tables_data.append(t_rows)

    combined_full_text = "\n\n".join(paragraphs)
    if table_text_parts:
        combined_full_text += "\n\n" + "\n".join(table_text_parts)

    return {
        "format": "docx",
        "file_name": file_path.name,
        "paragraph_count": len(paragraphs),
        "table_count": len(tables_data),
        "sections": sections,
        "tables": tables_data,
        "full_text": combined_full_text,
    }


def read_pptx_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract slides, titles, bullet content, and speaker notes from PowerPoint PPTX."""
    file_path = Path(file_path)
    prs = Presentation(str(file_path))
    slides_data: List[Dict[str, Any]] = []
    full_text_parts: List[str] = []

    for idx, slide in enumerate(prs.slides):
        title = ""
        body_points: List[str] = []
        notes = ""

        # Slide title and text shapes
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text.strip()
                if not text:
                    continue
                if shape == slide.shapes.title or (not title and len(text) < 100 and "\n" not in text):
                    title = text
                else:
                    body_points.append(text)
            elif shape.has_table:
                for row in shape.table.rows:
                    row_vals = [c.text.strip() for c in row.cells if c.text.strip()]
                    if row_vals:
                        body_points.append(" | ".join(row_vals))

        # Slide notes
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()

        slide_summary = f"--- Slide {idx + 1}: {title or 'Untitled'} ---\n" + "\n".join(body_points)
        if notes:
            slide_summary += f"\n[Notes]: {notes}"

        slides_data.append({
            "slide_number": idx + 1,
            "title": title or f"Slide {idx + 1}",
            "content": body_points,
            "bullet_points": body_points,
            "notes": notes,
        })
        full_text_parts.append(slide_summary)

    return {
        "format": "pptx",
        "file_name": file_path.name,
        "slide_count": len(prs.slides),
        "slides": slides_data,
        "full_text": "\n\n".join(full_text_parts),
    }


def read_xlsx_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract sheets, dimensions, headers, data tables, and metrics from Excel XLSX."""
    file_path = Path(file_path)
    wb = openpyxl.load_workbook(str(file_path), data_only=True)
    sheets_data: List[Dict[str, Any]] = []
    text_summaries: List[str] = []

    for name in wb.sheetnames:
        sheet = wb[name]
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            continue

        # Filter out trailing empty rows
        non_empty_rows = [r for r in rows if any(cell is not None for cell in r)]
        headers = [str(c or "") for c in non_empty_rows[0]] if non_empty_rows else []
        data_rows = non_empty_rows[1:] if len(non_empty_rows) > 1 else []

        sheet_info = {
            "sheet_name": name,
            "total_rows": len(non_empty_rows),
            "total_cols": len(headers),
            "headers": headers,
            "sample_rows": [[str(c if c is not None else "") for c in r[:10]] for r in data_rows[:15]],
        }
        sheets_data.append(sheet_info)

        summary = f"--- Sheet: {name} ({len(non_empty_rows)} rows x {len(headers)} columns) ---\n"
        summary += f"Headers: {', '.join(headers[:15])}\n"
        if data_rows:
            sample_preview = "\n".join(
                " | ".join(str(c if c is not None else "") for c in r[:6])
                for r in data_rows[:5]
            )
            summary += f"Sample Data:\n{sample_preview}"
        text_summaries.append(summary)

    return {
        "format": "xlsx",
        "file_name": file_path.name,
        "sheet_count": len(wb.sheetnames),
        "sheet_names": wb.sheetnames,
        "sheets": sheets_data,
        "full_text": "\n\n".join(text_summaries),
    }


def read_csv_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Parse CSV/TSV datasets, headers, and statistical summary."""
    file_path = Path(file_path)
    delim = "\t" if file_path.suffix.lower() == ".tsv" else ","
    with file_path.open("r", encoding="utf-8", errors="ignore") as f:
        reader = csv.reader(f, delimiter=delim)
        rows = list(reader)

    if not rows:
        return {"format": "csv", "file_name": file_path.name, "rows": 0, "full_text": "Empty dataset"}

    headers = rows[0]
    data_rows = rows[1:]

    summary = f"Dataset: {file_path.name}\nTotal Records: {len(data_rows)}\nColumns ({len(headers)}): {', '.join(headers)}\n\nSample Preview:\n"
    for r in data_rows[:8]:
        summary += " | ".join(r[:8]) + "\n"

    return {
        "format": "csv",
        "file_name": file_path.name,
        "headers": headers,
        "row_count": len(data_rows),
        "total_rows": len(data_rows),
        "total_columns": len(headers),
        "sample_rows": data_rows[:15],
        "full_text": summary,
    }


def read_text_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Read plain text or Markdown file."""
    file_path = Path(file_path)
    text = file_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    return {
        "format": "text",
        "file_name": file_path.name,
        "line_count": len(lines),
        "full_text": text,
    }


def read_image_metadata(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract format, dimensions, size, and visual/OCR content for image files."""
    file_path = Path(file_path)
    with Image.open(str(file_path)) as img:
        width, height = img.size
        fmt = img.format or file_path.suffix.lstrip(".").upper()

    visual_desc = ""
    try:
        import vision_engine
        if vision_engine.is_vision_available():
            v_res = vision_engine.analyze_image(file_path, mode="general")
            if v_res.get("ok"):
                visual_desc = v_res.get("raw_analysis", "").strip()
    except Exception:
        pass

    full_text = f"Image file '{file_path.name}' ({fmt}, {width}x{height} pixels)."
    if visual_desc:
        full_text += f"\nVisual Content & Analysis:\n{visual_desc}"

    return {
        "format": "image",
        "file_name": file_path.name,
        "image_format": fmt,
        "width": width,
        "height": height,
        "visual_analysis": visual_desc,
        "full_text": full_text,
    }


# ---------------------------------------------------------------------------
# 2. Universal Reader Dispatcher
# ---------------------------------------------------------------------------

def read_document_content(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Parse any file path directly into structured format dictionary."""
    path = Path(file_path).resolve()
    ext = path.suffix.lower()

    if ext == ".pdf":
        return read_pdf_content(path)
    elif ext == ".docx":
        return read_docx_content(path)
    elif ext == ".pptx":
        return read_pptx_content(path)
    elif ext in (".xlsx", ".xlsm"):
        return read_xlsx_content(path)
    elif ext in (".csv", ".tsv"):
        return read_csv_content(path)
    elif ext in (".txt", ".md", ".markdown", ".json", ".py", ".yaml", ".yml"):
        return read_text_content(path)
    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
        return read_image_metadata(path)
    else:
        raise ValueError(f"Unsupported file format '{ext}' for file {path.name}")


def parse_document(user_id: str, relative_path: str) -> Dict[str, Any]:
    """Parse any supported workspace file into a structured dictionary with full text."""
    path = resolve_workspace_file(user_id, relative_path)
    return read_document_content(path)


class SummaryResult(dict):
    def __str__(self):
        return self.get("summary", "")


def summarize_document(
    arg1: Union[str, Path],
    arg2: Optional[Union[str, int]] = None,
    max_chars: int = 3500,
    max_summary_chars: Optional[int] = None,
    **kwargs
) -> SummaryResult:
    """Produce an executive structured summary of any document."""
    limit = max_summary_chars or max_chars
    if isinstance(arg2, str):
        data = parse_document(str(arg1), arg2)
    else:
        if isinstance(arg2, int):
            limit = arg2
        data = read_document_content(arg1)

    fmt = data.get("format", "document")
    name = data.get("file_name", Path(str(arg1)).name)
    full_text = data.get("full_text", "")

    header = f"### Document Summary: {name} (Format: {fmt.upper()})\n"
    if fmt == "pdf":
        header += f"**Pages:** {data.get('page_count')} | **Title:** {data.get('title')}\n\n"
    elif fmt == "pptx":
        header += f"**Slides:** {data.get('slide_count')}\n\n"
    elif fmt == "xlsx":
        header += f"**Worksheets:** {', '.join(data.get('sheet_names', []))}\n\n"
    elif fmt == "csv":
        header += f"**Records:** {data.get('total_rows')} | **Columns:** {data.get('total_columns')}\n\n"

    body = full_text[:limit]
    if len(full_text) > limit:
        body += "\n\n... [Content truncated for summary length]"

    summary_text = header + body
    return SummaryResult({
        "type": fmt,
        "format": fmt,
        "name": name,
        "summary": summary_text,
        "full_text": full_text,
    })


class CompareResult(dict):
    def __str__(self):
        return self.get("comparison_text", "")


def compare_documents(
    arg1: Union[str, Path],
    arg2: Union[str, Path],
    arg3: Optional[Union[str, Path]] = None,
    **kwargs
) -> CompareResult:
    """Compare content and key structures of two workspace documents."""
    if arg3 is not None:
        doc_a = parse_document(str(arg1), str(arg2))
        doc_b = parse_document(str(arg1), str(arg3))
    else:
        doc_a = read_document_content(arg1)
        doc_b = read_document_content(arg2)

    has_diff = doc_a.get("full_text", "").strip() != doc_b.get("full_text", "").strip()

    out = [
        f"### Document Comparison: {doc_a['file_name']} vs {doc_b['file_name']}\n",
        f"- **File A:** {doc_a['file_name']} ({doc_a['format'].upper()}, ~{len(doc_a.get('full_text',''))} chars)",
        f"- **File B:** {doc_b['file_name']} ({doc_b['format'].upper()}, ~{len(doc_b.get('full_text',''))} chars)\n",
        "#### Key Content Excerpt (Document A):",
        doc_a.get("full_text", "")[:1200],
        "\n#### Key Content Excerpt (Document B):",
        doc_b.get("full_text", "")[:1200],
    ]
    comp_text = "\n".join(out)
    return CompareResult({
        "has_differences": has_diff,
        "total_differences": 1 if has_diff else 0,
        "comparison_text": comp_text,
        "doc_a": doc_a,
        "doc_b": doc_b,
    })
