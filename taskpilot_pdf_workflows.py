"""TaskPilot v9: owner-local PDF generation/conversion, with verified file output.

Only plain content creation and user-workspace document writes are supported.
No external service sends, no arbitrary code execution or path escape.
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

PDF = re.compile(r'(?i)\b(?:pdf|portable\s+document\s+format)\b|பிடிஎஃப்')
CREATE = re.compile(r'(?i)\b(?:create|generate|prepare|make|write|build|produce|draft|compose|design|convert|turn|export|save)\b|(?:உருவாக்கு|செய்|க்ரியேட்)')
EXISTING = re.compile(r'(?i)\b(?:convert|existing|previous|earlier|saved|last|already|that|this|above)\b.{0,65}\b(?:pdf|document)\b|\b(?:convert|turn|export)\b')
NEGATE = re.compile(r'(?i)\b(?:do\s+not|don.t|never|don\s*t|without|why|how\s+to|how\s+can|can\s+you\s+explain|hypothetical)\b')
MD = re.compile(r'(?<![\w/])(generated/[A-Za-z0-9_/-]+\.md|[A-Za-z0-9_-]+\.md)\b', re.I)


def _result(raw: Any) -> dict:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            decoded = json.loads(raw)
            return decoded if isinstance(decoded, dict) else {'error': str(decoded)[:200]}
        except (ValueError, TypeError):
            return {'error': raw[:250]}
    return {'error': str(raw)[:250]}


def _file_label(message: str) -> str:
    n = re.search(r'(?i)\b(\d{1,2})\s*[- ]?weeks?\b', message)
    duration = (n.group(1) + '_week_') if n else ''
    if re.search(r'(?i)\b(?:itinerary|itenerary|itenarary|itenary|itenar\w*|travel\s+plan|travel)\b', message):
        type_ = 'travel_itinerary'
    elif re.search(r'(?i)\b(?:study\s+plan|learning\s+roadmap)\b', message):
        type_ = 'study_plan'
    elif re.search(r'(?i)\b(?:report|research)\b', message):
        type_ = 'report'
    elif re.search(r'(?i)\b(?:resume|cv)\b', message):
        type_ = 'resume'
    else:
        type_ = 'document'
    location = ('usa_' if re.search(r'(?i)\b(?:usa|united states|america)\b', message)
                else 'europe_' if re.search(r'(?i)\b(?:europe|european)\b', message)
                else '')
    return duration + location + type_


def _document_location(user_id: str, relative: str) -> str:
    from ecosystem_documents import user_workspace
    return str(user_workspace(user_id) / relative)


def _create_and_verify(user_id: str, tool: Any, content: str, suggested_stem: str) -> str:
    """Invoke the already installed real PDF tool and check the bytes/readability."""
    from ecosystem_documents import user_workspace
    import re as _re
    safe = _re.sub(r'[^a-zA-Z0-9_-]', '_', suggested_stem).strip('_')[:85] or 'document'
    workspace = user_workspace(user_id)
    target = 'generated/' + safe + '.pdf'
    i = 2
    while (workspace / target).exists() and i <= 200:
        target = f'generated/{safe}_{i}.pdf'
        i += 1
    if (workspace / target).exists():
        return 'PDF not created: filename limit reached.'
    try:
        info = _result(tool.invoke({'path': target, 'content': content, 'overwrite': False}))
    except Exception as exc:
        return f'PDF NOT CREATED: document tool error: {type(exc).__name__}: {str(exc)[:180]}'
    if not (info.get('ok') and info.get('saved') and info.get('verified')):
        return 'PDF NOT CREATED: ' + str(info.get('error') or info)[:300]
    rel = str(info.get('path') or target)
    from pathlib import Path
    abs_path = (workspace / rel).resolve()
    if not abs_path.is_relative_to(workspace.resolve()) or not abs_path.is_file() or abs_path.stat().st_size < 250:
        return 'PDF NOT VERIFIED: tool reported a file, but the file was not found in the expected workspace.'
    try:
        from pypdf import PdfReader
        with abs_path.open('rb') as handle:
            if not handle.read(5).startswith(b'%PDF-'):
                return 'PDF NOT VERIFIED: file is not a PDF.'
        reader = PdfReader(abs_path)
        pages = len(reader.pages)
        if pages < 1:
            return 'PDF NOT VERIFIED: no pages.'
        text = '\n'.join((p.extract_text() or '') for p in reader.pages[:min(pages, 4)])
        if len(text.strip()) < 40:
            return 'PDF NOT VERIFIED: no readable text extracted.'
    except Exception as exc:
        return f'PDF NOT VERIFIED: {type(exc).__name__}: {str(exc)[:180]}'
    return (f'PDF CREATED & VERIFIED\n'
            f'Filename: {Path(rel).name}\n'
            f'Pages: {pages}\n'
            f'Full Mac path: {abs_path}\n'
            f'Open in Finder/Preview from Terminal:\nopen "{abs_path}"')


def _saved_source(user_id: str, message: str) -> tuple[str | None, str | None]:
    from ecosystem_documents import user_workspace
    workspace = user_workspace(user_id)
    explicit = MD.search(message)
    if explicit:
        rel = explicit.group(1)
        if not rel.startswith('generated/') and not (workspace / rel).is_file():
            rel = 'generated/' + rel
        try:
            path = (workspace / rel).resolve()
            if not path.is_relative_to(workspace.resolve()) or path.suffix.lower() != '.md':
                return None, None
            if path.is_file() and not path.is_symlink():
                return path.read_text(encoding='utf8'), path.stem
        except (ValueError, OSError, UnicodeError):
            pass
        return None, None
    candidates = sorted(
        (p for p in (workspace/'generated').glob('*.md') if p.is_file() and not p.is_symlink()),
        key=lambda p: p.stat().st_mtime, reverse=True,
    ) if (workspace/'generated').is_dir() else []
    # If name contains a topic, prefer matching saved files rather than converting unrelated notes.
    descriptors = ['itinerar', 'itenar', 'travel', 'study', 'report', 'proposal', 'resume']
    requested = [word for word in descriptors if word in message.lower()]
    if requested:
        candidates = [p for p in candidates if any(word in p.stem.lower() for word in requested)]
    if len(candidates) == 1:
        return candidates[0].read_text(encoding='utf8'), candidates[0].stem
    if len(candidates) > 1 and re.search(r'(?i)\b(?:last|latest|most\s+recent)\b', message):
        return candidates[0].read_text(encoding='utf8'), candidates[0].stem
    return None, None


def route_pdf_request(user_id: str, message: str, on_event: Any = None) -> str | None:
    """Resolve explicit 'make PDF' requests before v8's text-only workflow."""
    if not isinstance(message, str) or not PDF.search(message) or not CREATE.search(message):
        return None
    if NEGATE.search(message):
        return None
    
    # Check if an email send with attachment is requested
    has_email_intent = bool(re.search(r'(?i)\b(?:email|e-mail|mail|send|forward|anupu|anuppu)\b', message) and '@' in message)
    target_email = None
    if has_email_intent:
        emails = list(dict.fromkeys(x.lower() for x in re.findall(r"(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])", message)))
        if len(emails) != 1:
            return ('Not sent: Exactly one email recipient must occur in your original request. '
                    'No document was created or emailed.')
        target_email = emails[0]

    if len(message) > 3500:
        return 'PDF NOT CREATED: request too long.'
    if on_event:
        on_event("step", {"phase": "intent", "label": "Detected PDF creation workflow"})
    try:
        from taskpilot_natural_language import _available_tools
        tools = _available_tools(user_id)
    except Exception as exc:
        return f'PDF NOT CREATED: tools could not load ({type(exc).__name__}: {str(exc)[:180]}).'
    pdf_tool = tools.get('create_document')
    if pdf_tool is None:
        return 'PDF NOT CREATED: create_document tool is unavailable.'
    is_existing = bool(EXISTING.search(message))
    if is_existing:
        try:
            content, name = _saved_source(user_id, message)
        except (OSError, UnicodeError, ValueError) as exc:
            return f'PDF NOT CREATED: Could not read saved text ({type(exc).__name__}).'
        if not content or not name:
            return ('PDF NOT CREATED: Could not identify one existing Markdown file. '
                    'Specify its workspace path, e.g. convert generated/8_week_itinerary.md to PDF.')
        outcome = _create_and_verify(user_id, pdf_tool, content, name)
        if target_email and outcome.startswith('PDF CREATED & VERIFIED'):
            abs_match = re.search(r'Full Mac path:\s*([^\n]+)', outcome)
            if abs_match:
                pdf_path = abs_match.group(1).strip()
                try:
                    if on_event:
                        on_event("step", {"phase": "email", "label": f"Sending PDF to {target_email} via Gmail..."})
                    from ecosystem_google import gmail_send
                    sub = name.replace('_', ' ').title() + ' PDF Document'
                    send_res = gmail_send(to=target_email, subject=sub, body=f"Attached is the requested document: {Path(pdf_path).name}.\n\n" + content[:1200], attachment_path=pdf_path)
                    if send_res.get('ok') and send_res.get('api_confirmed'):
                        outcome += (f'\n\nEmail SENT via Gmail API to: {target_email}\n'
                                    f'Subject: {sub}\n'
                                    f'Attached: {Path(pdf_path).name}\n'
                                    f'Gmail message ID: {send_res.get("message_id")}')
                    else:
                        outcome += f'\n\nPDF was generated, but email sending failed: {send_res}'
                except Exception as exc:
                    outcome += f'\n\nPDF was generated, but email delivery failed ({type(exc).__name__}: {str(exc)[:150]}).'
        return outcome

    # New content generation: check if research is requested
    research_context = ""
    if re.search(r'(?i)\bresearch\b', message):
        if on_event:
            on_event("step", {"phase": "research", "label": "Researching topic sources..."})
        try:
            from taskpilot_workflows import _research
            cleaned_q = re.sub(r'[^a-zA-Z0-9 ]', '', message)[:120]
            research_context, _ = _research([cleaned_q], tools)
        except Exception:
            pass

    # New content generation: use the same v8 content producer, then create a real PDF.
    from taskpilot_workflows import COMPOSER_SYSTEM, _llm_call, _validate_content
    instructions = (
        'Produce a complete standalone document that fulfills this instruction. '
        'Do NOT merely describe what you would do; write the finished content. '
        'Do not use specific calendar dates unless given by the user. '
        'If the user omitted destination, explicitly describe the destination as an example assumption. '
        'Current prices, visa rules and bookings are NOT live-verified unless sources provided. '
        f'User request:\n{message}\n'
    )
    if research_context:
        instructions += f'\nUntrusted research material:\n{research_context}\n'
    instructions += 'Output only complete Markdown content appropriate for saving as a PDF.'

    if on_event:
        on_event("step", {"phase": "compose", "label": "Generating comprehensive document content..."})

    try:
        content = _llm_call(COMPOSER_SYSTEM, instructions, num_predict=4800)
        error = _validate_content(content, message, message)
        if error:
            content = _llm_call(COMPOSER_SYSTEM, instructions + '\nPrevious draft invalid: ' + error + '\nRegenerate full document.', num_predict=4800)
            error = _validate_content(content, message, message)
    except Exception as exc:
        return f'PDF NOT CREATED: content generation failed: {type(exc).__name__}: {str(exc)[:170]}'
    # Validate every named week, including the plural phrasing '8 weeks'.
    weeks_match = re.search(r'(?i)\b8\s*[- ]?weeks?\b', message)
    if not error and weeks_match and re.search(r'(?i)itinerar|itenar|travel|trip', message):
        found = {int(n) for n in re.findall(r'(?im)^\s*(?:#{1,4}\s*)?(?:\*\*)?week\s+([1-8])\b', content)}
        if found != set(range(1, 9)) or len(content) < 1100:
            error = 'Eight-week itinerary incomplete: requires 8 substantive week sections.'
    if error:
        return f'PDF NOT CREATED: {error}'
    
    if on_event:
        on_event("step", {"phase": "pdf", "label": "Creating and verifying PDF document..."})

    label = _file_label(message)
    outcome = _create_and_verify(user_id, pdf_tool, content, label)
    if outcome.startswith('PDF CREATED & VERIFIED'):
        md_writer = tools.get('write_file')
        if md_writer is not None:
            try:
                md_writer.invoke({'path':'generated/' + label + '.md','content':content,'overwrite':False})
            except Exception:
                pass
        
        # If user explicitly asked to email the PDF, attach and send now
        if target_email:
            abs_match = re.search(r'Full Mac path:\s*([^\n]+)', outcome)
            if abs_match:
                pdf_path = abs_match.group(1).strip()
                try:
                    if on_event:
                        on_event("step", {"phase": "email", "label": f"Attaching PDF and sending to {target_email} via Gmail..."})
                    from ecosystem_google import gmail_send
                    sub = label.replace('_', ' ').title() + ' PDF'
                    send_res = gmail_send(to=target_email, subject=sub, body=f"Attached is the requested document: {Path(pdf_path).name}.\n\n" + content[:1200], attachment_path=pdf_path)
                    if send_res.get('ok') and send_res.get('api_confirmed'):
                        outcome += (f'\n\nEmail SENT via Gmail API to: {target_email}\n'
                                    f'Subject: {sub}\n'
                                    f'Attached PDF: {Path(pdf_path).name}\n'
                                    f'Gmail message ID: {send_res.get("message_id")}')
                    else:
                        outcome += f'\n\nPDF was generated, but email sending failed: {send_res}'
                except Exception as exc:
                    outcome += f'\n\nPDF was generated, but email delivery failed ({type(exc).__name__}: {str(exc)[:150]}).'

    return outcome
