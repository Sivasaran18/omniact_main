"""Produce and inspect DOCX/PDF within the per-user workspace only."""
from __future__ import annotations
import hashlib
import re
from xml.sax.saxutils import escape
from pathlib import Path
import os

def user_workspace(user_id: str) -> Path:
    root = Path(os.getenv('TASKPILOT_WORKSPACE', 'taskpilot_workspace')).expanduser().resolve()
    safe_id = hashlib.sha256(user_id.encode('utf-8')).hexdigest()[:16]
    directory = root / safe_id
    directory.mkdir(parents=True,exist_ok=True)
    return directory


def document_path(user_id, filename, extension):
    base = user_workspace(user_id)
    rel = Path(filename)
    if rel.is_absolute() or not rel.parts or any(part.startswith('.') or part == '..' for part in rel.parts):
        raise ValueError('Use a nonhidden workspace-relative path.')
    target = (base / rel).resolve()
    if not target.is_relative_to(base.resolve()):
        raise ValueError('Path traversal blocked.')
    if target.suffix.lower() != '.'+extension:
        raise ValueError(f'File needs .{extension} extension')
    if target.exists() and target.is_symlink():
        raise ValueError('Symlink blocked.')
    return target


def create_doc(user_id, path, content, overwrite=False):
    if len(content.encode('utf-8')) > 50000:
        return {'ok':False,'error':'Document content exceeds 50 KB.'}
    ext = Path(path).suffix.lower()
    if ext not in ('.docx','.pdf'):
        return {'ok':False,'error':'Only DOCX and PDF supported.'}
    target = document_path(user_id,path,ext[1:])
    if target.exists() and not overwrite:
        return {'ok':False,'error':'File exists. Choose another name or request overwrite.'}
    target.parent.mkdir(parents=True,exist_ok=True)
    if ext == '.docx':
        from docx import Document
        doc = Document()
        doc.styles['Normal'].font.name = 'Aptos'
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith('### '):
                doc.add_heading(line[4:],level=3)
            elif line.startswith('## '):
                doc.add_heading(line[3:],level=2)
            elif line.startswith('# '):
                doc.add_heading(line[2:],level=1)
            elif line.startswith(('- ','* ')):
                doc.add_paragraph(line[2:],style='List Bullet')
            else:
                doc.add_paragraph(line)
        doc.save(target)
        check = Document(target)
        verified = len(check.paragraphs)>0 and target.stat().st_size>200
    else:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from pypdf import PdfReader
        styles = getSampleStyleSheet()
        story=[]
        for line in content.splitlines():
            line=line.strip()
            if not line:
                story.append(Spacer(1,7)); continue
            if line.startswith('### '): style='Heading3'; line=line[4:]
            elif line.startswith('## '): style='Heading2'; line=line[3:]
            elif line.startswith('# '): style='Heading1'; line=line[2:]
            elif line.startswith(('- ','* ')): style='BodyText'; line='- '+line[2:]
            else: style='BodyText'
            # ReportLab's core font supports English/Latin; non-Latin PDFs need configured TTF.
            story.append(Paragraph(escape(line),styles[style])); story.append(Spacer(1,4))
        if not story:
            story=[Paragraph('Empty document',styles['BodyText'])]
        SimpleDocTemplate(str(target),pagesize=A4,leftMargin=46,rightMargin=46,topMargin=48,bottomMargin=48).build(story)
        verified=len(PdfReader(str(target)).pages)>=1
    digest=hashlib.sha256(target.read_bytes()).hexdigest()[:12]
    return {'ok':bool(verified),'saved':True,'verified':verified,
            'path':target.relative_to(user_workspace(user_id)).as_posix(),
            'bytes':target.stat().st_size,'sha256_prefix':digest}


def read_doc(user_id,path):
    suffix=Path(path).suffix.lower()
    if suffix not in ('.docx','.pdf'):
        return {'ok':False,'error':'Only PDF/DOCX'}
    target=document_path(user_id,path,suffix[1:])
    if not target.is_file():
        return {'ok':False,'error':'Not found'}
    if target.stat().st_size>8_000_000:
        return {'ok':False,'error':'Max document size 8 MB'}
    if suffix=='.docx':
        from docx import Document
        document=Document(target)
        text='\n'.join(p.text for p in document.paragraphs)
    else:
        from pypdf import PdfReader
        pdf=PdfReader(str(target))
        if len(pdf.pages)>35:
            return {'ok':False,'error':'Max 35 pages'}
        text='\n'.join((p.extract_text() or '') for p in pdf.pages)
    return {'ok':True,'path':path,'text':text[:11000],'truncated':len(text)>11000}
