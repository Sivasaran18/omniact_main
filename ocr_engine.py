"""OMNIACT — Scanned Document Intelligence & OCR Engine.

Detects scanned documents (PDFs with little/no selectable text, scanned receipts,
invoices, photos of forms) and performs local OCR using the multimodal vision engine.
Produces structured page extractions with exact page grounding and citations:
`[1] document.pdf, Page 2 (OCR Excerpt)`.
"""
from __future__ import annotations

import io
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import pypdf
from PIL import Image

import vision_engine

logger = logging.getLogger("omniact.ocr")

SCANNED_TEXT_THRESHOLD_PER_PAGE = 50  # If characters per page is below this, consider scanned


def is_scanned_pdf(file_path: Union[str, Path]) -> Tuple[bool, int, int]:
    """Check if a PDF appears to be a scanned document lacking selectable text.

    Returns:
        (is_scanned, total_chars, page_count)
    """
    path = Path(file_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    try:
        reader = pypdf.PdfReader(str(path))
        page_count = len(reader.pages)
        if page_count == 0:
            return False, 0, 0

        total_chars = 0
        for page in reader.pages:
            txt = page.extract_text() or ""
            total_chars += len(txt.strip())

        avg_chars = total_chars / max(page_count, 1)
        is_scanned = avg_chars < SCANNED_TEXT_THRESHOLD_PER_PAGE
        return is_scanned, total_chars, page_count
    except Exception as exc:
        logger.error("Failed to inspect PDF for scanned text: %s", exc)
        return False, 0, 0


def extract_images_from_pdf_page(page: pypdf.PageObject) -> List[bytes]:
    """Extract all embedded image bytes from a pypdf page object."""
    images = []
    try:
        for img in page.images:
            images.append(img.data)
    except Exception as exc:
        logger.debug("pypdf page.images extraction notice: %s", exc)
    return images


def ocr_image(image_source: Union[str, Path, bytes, Image.Image], page_num: int = 1) -> Dict[str, Any]:
    """Run OCR on a single image or page using the multimodal vision engine."""
    res = vision_engine.analyze_image(image_source, mode="ocr")
    if not res.get("ok"):
        return {
            "page_number": page_num,
            "text": "",
            "is_ocr": True,
            "char_count": 0,
            "error": res.get("error", "OCR failed"),
        }

    extracted_text = res.get("raw_analysis", "").strip()
    return {
        "page_number": page_num,
        "text": extracted_text,
        "is_ocr": True,
        "char_count": len(extracted_text),
        "safe_text": res.get("safe_analysis", ""),
        "has_injection_risk": res.get("has_injection_risk", False),
    }


def process_scanned_pdf(file_path: Union[str, Path], max_pages: int = 10) -> Dict[str, Any]:
    """Extract page images from a scanned PDF and run local OCR across each page."""
    path = Path(file_path).resolve()
    reader = pypdf.PdfReader(str(path))
    pages_data: List[Dict[str, Any]] = []
    full_text_parts: List[str] = []

    for idx, page in enumerate(reader.pages[:max_pages]):
        p_num = idx + 1
        page_images = extract_images_from_pdf_page(page)

        if page_images:
            # OCR the primary image on the page
            ocr_res = ocr_image(page_images[0], page_num=p_num)
            page_text = ocr_res.get("text", "")
        else:
            # Fallback: check if text extract had anything
            page_text = (page.extract_text() or "").strip()
            ocr_res = {
                "page_number": p_num,
                "text": page_text,
                "is_ocr": False,
                "char_count": len(page_text),
            }

        pages_data.append(ocr_res)
        if page_text:
            full_text_parts.append(f"--- Page {p_num} (OCR Excerpt) ---\n{page_text}")

    meta: Dict[str, Any] = dict(reader.metadata or {})
    return {
        "ok": True,
        "format": "pdf",
        "is_scanned": True,
        "file_name": path.name,
        "page_count": len(reader.pages),
        "title": meta.get("/Title") or path.stem,
        "pages": pages_data,
        "full_text": "\n\n".join(full_text_parts),
    }


def ocr_document_or_image(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Universal OCR dispatcher for any file (PDF, PNG, JPG, JPEG, WEBP)."""
    path = Path(file_path).resolve()
    if not path.is_file():
        return {"ok": False, "error": f"File not found: {path}"}

    ext = path.suffix.lower()
    if ext == ".pdf":
        is_scanned, _, _ = is_scanned_pdf(path)
        if is_scanned:
            return process_scanned_pdf(path)
        else:
            # Has native text, read normally but flag
            import document_engine
            data = document_engine.read_pdf_content(path)
            return {"ok": True, "is_scanned": False, **data}
    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
        ocr_res = ocr_image(path, page_num=1)
        text = ocr_res.get("text", "")
        return {
            "ok": True,
            "format": "image",
            "is_scanned": True,
            "file_name": path.name,
            "page_count": 1,
            "pages": [ocr_res],
            "full_text": f"--- Page 1 (OCR Excerpt) ---\n{text}",
        }
    else:
        return {"ok": False, "error": f"Unsupported format for OCR: {ext}"}

