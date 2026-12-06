"""TaskPilot v3 tool ecosystem: real read tools + approval-only sensitive actions.

Use existing agent_core.py from Universal v2. No special phrase matching.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
from langchain.tools import tool
from ecosystem_core import (remember,recall,forget,queue_action,list_pending,json_result)
from ecosystem_documents import create_doc,read_doc


def get_extra_tools(user_id: str):
    @tool
    def remember_preference(key: str, value: str) -> str:
        """Store user-provided lasting preference/fact when explicitly asked to remember. Never store secrets or credentials."""
        return json_result(remember(user_id,key,value))

    @tool
    def recall_preferences(query: str = '') -> str:
        """Search stable facts/preferences previously saved in per-user SQLite memory; not a live API."""
        return json_result(recall(user_id,query))

    @tool
    def forget_preference(key: str) -> str:
        """Remove an explicitly named stored preference/fact from durable user memory."""
        return json_result(forget(user_id,key))

    @tool
    def list_approvals() -> str:
        """Show pending user approvals. These actions have NOT been performed."""
        return json_result(list_pending(user_id))

    @tool
    def create_document(path: str, content: str, overwrite: bool = False) -> str:
        """Really create/verify DOCX or PDF document in restricted workspace; path must end .docx or .pdf. Never claim success if failed."""
        try:
            return json_result(create_doc(user_id,path,content,overwrite))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:200]})

    @tool
    def read_document(path: str) -> str:
        """Extract text from previously created PDF/DOCX workspace document; not arbitrary files on Mac."""
        try:
            return json_result(read_doc(user_id,path))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:200]})

    @tool
    def list_documents() -> str:
        """List actual DOCX/PDF files in restricted workspace with their relative paths."""
        try:
            from ecosystem_documents import user_workspace
            root=user_workspace(user_id)
            return json_result({'ok':True,'files':sorted(
                x.relative_to(root).as_posix() for x in root.rglob('*')
                if x.is_file() and x.suffix.lower() in ('.docx','.pdf')
                and not x.is_symlink() and x.resolve().is_relative_to(root))[:100]})
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def browser_read(url: str) -> str:
        """Open and read a public HTTPS webpage in Playwright browser. Host must be in TASKPILOT_BROWSER_HOSTS. Never submit forms."""
        try:
            from ecosystem_browser import browser_session
            return json_result(browser_session(url))
        except Exception as exc:
            return json_result({'ok':False,'error':f'{type(exc).__name__}: {str(exc)[:250]}'})

    @tool
    def propose_browser_action(url: str, action: str, selector: str, value: str = '') -> str:
        """Propose a Playwright browser click or form fill; ONLY QUEUES approval, never executes. Exact HTTPS host allowlist required."""
        try:
            from ecosystem_browser import validate_url
            validate_url(url)
            if action not in ('click','fill') or not (1<=len(selector)<=250):
                raise ValueError('Action must be click/fill with CSS selector.')
            return json_result(queue_action(user_id,'browser_action',
                {'url':url,'action':action,'selector':selector,'value':value[:2000]},
                f'Browser {action}: {url}, selector={selector}, value={value[:100]}'))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def gmail_search(query: str = '', limit: int = 5) -> str:
        """Search *connected* Gmail with Google OAuth. Read-only; requires python ecosystem_setup.py google first."""
        try:
            from ecosystem_google import gmail_find
            return json_result(gmail_find(query[:300],limit))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def gmail_draft(to: str, subject: str, body: str) -> str:
        """Create a real Gmail draft in authorized account (does NOT send). Requires Google OAuth connection."""
        try:
            from ecosystem_google import gmail_create_draft
            return json_result(gmail_create_draft(to,subject,body))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def propose_send_email(to: str, subject: str, body: str) -> str:
        """Queue an email-send approval. THIS DOES NOT SEND. User must review and /approve ID in CLI before email actually sends."""
        try:
            from ecosystem_google import email_message
            email_message(to,subject,body)  # validate
            return json_result(queue_action(user_id,'gmail_send',{'to':to,'subject':subject,'body':body},
                              f'Gmail SEND to {to}; Subject: {subject}; Body preview: {body[:450]}'))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def calendar_upcoming(limit: int = 10) -> str:
        """List next calendar events from authorized Google Calendar. Read-only. Requires Google OAuth connection."""
        try:
            from ecosystem_google import calendar_list
            return json_result(calendar_list(limit))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def propose_calendar_event(title: str, start_iso: str, end_iso: str, description: str = '') -> str:
        """Queue approval to create Google Calendar event; does NOT create it yet. Dates MUST be ISO offset aware, e.g. +05:30."""
        try:
            from ecosystem_google import check_dates
            check_dates(start_iso,end_iso)
            return json_result(queue_action(user_id,'calendar_create',
                {'title':title,'start_iso':start_iso,'end_iso':end_iso,'description':description[:3000]},
                f'Calendar CREATE {title}; {start_iso} to {end_iso}; description: {description[:300]}'))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def propose_run_python(code: str) -> str:
        """Queue approval to run Python *in isolated Docker* (no network or host files). Nothing executes before explicit /approve ID."""
        try:
            if not code.strip() or len(code.encode('utf8'))>9000:
                raise ValueError('Code must be 1-9000 bytes')
            return json_result(queue_action(user_id,'sandbox_python',{'code':code},
                              f'Docker Python execution, no network or host mounts. Code:\n{code[:1000]}'))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def connector_servers() -> str:
        """List externally configured MCP app-connector server names (not connected automatically)."""
        try:
            from ecosystem_mcp import configured_servers
            return json_result({'servers':list(configured_servers())})
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def connector_tools(server_name: str) -> str:
        """List tool descriptions from an explicitly configured remote MCP connector. Does not perform remote tool actions."""
        try:
            from ecosystem_mcp import list_tools
            return json_result(list_tools(server_name))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def propose_connector_action(server_name: str, tool_name: str, arguments_json: str = '{}') -> str:
        """Queue a user approval for an MCP remote app action; NO remote tool is executed before /approve ID."""
        try:
            from ecosystem_mcp import configured_servers
            cfg=configured_servers().get(server_name)
            if not cfg or tool_name not in cfg.get('allowed_tools',[]):
                raise ValueError('MCP server/tool not configured or not allowlisted.')
            arguments=json.loads(arguments_json)
            if not isinstance(arguments,dict):
                raise ValueError('Arguments must be JSON object')
            if len(arguments_json)>6000:
                raise ValueError('Arguments too long')
            return json_result(queue_action(user_id,'mcp_call',
                 {'name':server_name,'tool_name':tool_name,'arguments':arguments},
                 f'MCP REMOTE ACTION: {server_name}.{tool_name} args={arguments_json[:800]}'))
        except Exception as exc:
            return json_result({'ok':False,'error':str(exc)[:250]})

    @tool
    def list_automations(status: str = 'all') -> str:
        """List active or paused persistent background scheduled automations and reminders."""
        try:
            import scheduler_core
            return json_result({'ok': True, 'jobs': scheduler_core.list_jobs(user_id, status)})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def pause_automation(job_id: str) -> str:
        """Pause a scheduled background automation by its job ID (e.g. 'job_4b1acd010a')."""
        try:
            import scheduler_core
            ok = scheduler_core.pause_job(user_id, job_id)
            return json_result({'ok': ok, 'job_id': job_id, 'action': 'paused'})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def resume_automation(job_id: str) -> str:
        """Resume a paused scheduled background automation by its job ID."""
        try:
            import scheduler_core
            ok = scheduler_core.resume_job(user_id, job_id)
            return json_result({'ok': ok, 'job_id': job_id, 'action': 'resumed'})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def cancel_automation(job_id: str) -> str:
        """Permanently cancel and delete a scheduled background automation by its job ID."""
        try:
            import scheduler_core
            ok = scheduler_core.delete_job(user_id, job_id)
            return json_result({'ok': ok, 'job_id': job_id, 'action': 'cancelled'})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def inspect_automation_history(job_id: str = '', limit: int = 15) -> str:
        """View recent autonomous execution logs, timestamps, durations, and verified outcomes."""
        try:
            import scheduler_core
            return json_result({'ok': True, 'executions': scheduler_core.list_executions(user_id, job_id=job_id or None, limit=limit)})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def read_presentation_pptx(path: str) -> str:
        """Extract slide titles, bullet points, presenter notes, and table structures from a PowerPoint (.pptx) file in the workspace."""
        try:
            from ecosystem_documents import user_workspace
            import document_engine
            ws = user_workspace(user_id).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                return json_result({'ok': False, 'error': f"File '{path}' not found in workspace."})
            data = document_engine.read_pptx_content(str(target))
            return json_result({'ok': True, 'file': path, **data})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def create_presentation_pptx(title: str, subtitle: str = '', slides_json: str = '[]', output_filename: str = 'presentation.pptx') -> str:
        """Build a professional widescreen PowerPoint (.pptx) presentation. slides_json is a JSON list of slide objects with layout ('title_content', 'two_column', 'table', 'chart', 'roadmap') and content fields."""
        try:
            from ecosystem_documents import user_workspace
            import office_powerpoint
            ws = user_workspace(user_id).resolve()
            slides = json.loads(slides_json) if isinstance(slides_json, str) else slides_json
            if not isinstance(slides, list):
                slides = []
            out_name = Path(output_filename).name
            if not out_name.endswith('.pptx'):
                out_name += '.pptx'
            target_path = ws / 'generated' / out_name
            res = office_powerpoint.create_presentation(
                output_path=str(target_path),
                title=title,
                subtitle=subtitle,
                slides=slides
            )
            return json_result({'ok': True, 'file': f'generated/{out_name}', 'full_path': str(target_path), **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def read_spreadsheet_xlsx(path: str) -> str:
        """Extract sheet names, headers, sample rows, and dimensions from an Excel (.xlsx, .xls) or CSV file in the workspace."""
        try:
            from ecosystem_documents import user_workspace
            import document_engine
            ws = user_workspace(user_id).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                return json_result({'ok': False, 'error': f"File '{path}' not found in workspace."})
            if target.suffix.lower() in ('.csv', '.tsv'):
                data = document_engine.read_csv_content(str(target))
            else:
                data = document_engine.read_xlsx_content(str(target))
            return json_result({'ok': True, 'file': path, **data})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def create_spreadsheet_xlsx(title: str, sheets_json: str = '[]', output_filename: str = 'report.xlsx') -> str:
        """Generate a multi-worksheet Excel (.xlsx) workbook with real formulas (SUM, AVERAGE, etc.), auto-fit columns, zebra styling, and native charts. sheets_json is a JSON list of sheet definitions."""
        try:
            from ecosystem_documents import user_workspace
            import office_excel
            ws = user_workspace(user_id).resolve()
            sheets = json.loads(sheets_json) if isinstance(sheets_json, str) else sheets_json
            if not isinstance(sheets, list):
                sheets = []
            out_name = Path(output_filename).name
            if not out_name.endswith('.xlsx'):
                out_name += '.xlsx'
            target_path = ws / 'generated' / out_name
            res = office_excel.create_spreadsheet(
                output_path=str(target_path),
                title=title,
                sheets=sheets
            )
            return json_result({'ok': True, 'file': f'generated/{out_name}', 'full_path': str(target_path), **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def analyze_csv_dataset(csv_path: str, output_filename: str = 'dashboard.xlsx') -> str:
        """Analyze a raw CSV file and generate a professional Excel (.xlsx) dashboard with KPI cards, summary statistics, auto-filtering, and charts."""
        try:
            from ecosystem_documents import user_workspace
            import office_excel
            ws = user_workspace(user_id).resolve()
            target_csv = (ws / csv_path).resolve()
            if not target_csv.is_relative_to(ws) or not target_csv.is_file():
                return json_result({'ok': False, 'error': f"CSV file '{csv_path}' not found."})
            out_name = Path(output_filename).name
            if not out_name.endswith('.xlsx'):
                out_name += '.xlsx'
            target_xlsx = ws / 'generated' / out_name
            res = office_excel.csv_to_excel_dashboard(
                csv_path=str(target_csv),
                output_xlsx_path=str(target_xlsx),
                title=f"Dashboard: {target_csv.stem.replace('_', ' ').title()}"
            )
            return json_result({'ok': True, 'file': f'generated/{out_name}', 'full_path': str(target_xlsx), **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def search_knowledge_rag(query: str, project_id: str = '') -> str:
        """Perform semantic dense-vector RAG search over ingested documents (PDF, DOCX, PPTX, XLSX, TXT) with precise citations (page/slide/sheet number)."""
        try:
            import rag_engine
            res = rag_engine.answer_with_grounded_rag(user_id, query, project_id=project_id or None, top_k=4)
            return json_result({'ok': True, **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def list_knowledge_projects() -> str:
        """List all isolated project knowledge workspaces and count of indexed documents."""
        try:
            import knowledge_projects
            projects = knowledge_projects.list_projects(user_id)
            return json_result({'ok': True, 'projects': projects})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def query_project_knowledge(project_id: str, query: str) -> str:
        """Query a specific project knowledge collection using dense semantic retrieval and grounded citations."""
        try:
            import rag_engine
            res = rag_engine.answer_with_grounded_rag(user_id, query, project_id=project_id, top_k=4)
            return json_result({'ok': True, 'project_id': project_id, **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def compare_workspace_documents(path_a: str, path_b: str) -> str:
        """Compare two workspace documents (PDF, DOCX, PPTX, XLSX, TXT) and return side-by-side differences, additions, and deletions."""
        try:
            from ecosystem_documents import user_workspace
            import document_engine
            ws = user_workspace(user_id).resolve()
            file_a = (ws / path_a).resolve()
            file_b = (ws / path_b).resolve()
            if not file_a.is_relative_to(ws) or not file_a.is_file():
                return json_result({'ok': False, 'error': f"Document A '{path_a}' not found."})
            if not file_b.is_relative_to(ws) or not file_b.is_file():
                return json_result({'ok': False, 'error': f"Document B '{path_b}' not found."})
            diff_res = document_engine.compare_documents(str(file_a), str(file_b))
            return json_result({'ok': True, 'path_a': path_a, 'path_b': path_b, **diff_res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def analyze_image_visuals(path: str, prompt: str = '') -> str:
        """Inspect an image or screenshot (.png, .jpg, .jpeg, .webp) in the workspace to understand UI elements, terminal logs, charts, diagrams, or errors. Content is guarded as untrusted data."""
        try:
            from ecosystem_documents import user_workspace
            import vision_engine
            ws = user_workspace(user_id).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                return json_result({'ok': False, 'error': f"Image file '{path}' not found in workspace."})
            res = vision_engine.analyze_image(str(target), prompt=prompt or None)
            return json_result({'ok': True, 'file': path, **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def ocr_scanned_document(path: str) -> str:
        """Extract text and tabular numbers from a scanned PDF or document photo in the workspace using local OCR, providing grounded page citations."""
        try:
            from ecosystem_documents import user_workspace
            import ocr_engine
            ws = user_workspace(user_id).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                return json_result({'ok': False, 'error': f"Document '{path}' not found in workspace."})
            res = ocr_engine.ocr_document_or_image(str(target))
            return json_result({'ok': True, 'file': path, **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def transcribe_speech_audio(path: str, language: str = '') -> str:
        """Transcribe an audio recording (.wav, .mp3, .m4a, .webm, .aiff) into text using local faster-whisper. Supports English, Tamil, and Tanglish."""
        try:
            from ecosystem_documents import user_workspace
            import voice_engine
            ws = user_workspace(user_id).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                return json_result({'ok': False, 'error': f"Audio file '{path}' not found in workspace."})
            res = voice_engine.transcribe_audio(str(target), language=language or None)
            return json_result({'ok': True, 'file': path, **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    @tool
    def synthesize_speech_audio(text: str, voice: str = 'Samantha', output_filename: str = 'speech.wav') -> str:
        """Synthesize text into a spoken audio file (.wav) in workspace generated/ directory using macOS native voices (Samantha, Rishi, Vani)."""
        try:
            from ecosystem_documents import user_workspace
            import voice_engine
            ws = user_workspace(user_id).resolve()
            out_name = Path(output_filename).name
            if not out_name.endswith('.wav'):
                out_name += '.wav'
            target_path = ws / 'generated' / out_name
            target_path.parent.mkdir(parents=True, exist_ok=True)
            res = voice_engine.synthesize_speech(text, voice=voice, output_path=str(target_path))
            res.pop('audio_bytes', None)
            return json_result({'ok': True, 'file': f'generated/{out_name}', 'full_path': str(target_path), **res})
        except Exception as exc:
            return json_result({'ok': False, 'error': str(exc)[:250]})

    base = [remember_preference,recall_preferences,forget_preference,
            create_document,read_document,list_documents,
            read_presentation_pptx,create_presentation_pptx,
            read_spreadsheet_xlsx,create_spreadsheet_xlsx,analyze_csv_dataset,
            search_knowledge_rag,list_knowledge_projects,query_project_knowledge,
            compare_workspace_documents,
            analyze_image_visuals,ocr_scanned_document,
            transcribe_speech_audio,synthesize_speech_audio,
            list_automations,pause_automation,resume_automation,
            cancel_automation,inspect_automation_history]
    # WhatsApp/webhook callers must NEVER inherit the CLI owner's Gmail/OAuth,
    # external connector or sandbox privileges. This is a local single-user demo.
    if user_id != os.getenv('TASKPILOT_PRIVILEGED_USER', 'local-demo'):
        return base
    try:
        from connectors.registry import registry
        connector_tools_list = registry.get_active_connector_tools(user_id)
    except Exception:
        connector_tools_list = []

    return base + [list_approvals,browser_read,propose_browser_action,
            gmail_search,gmail_draft,propose_send_email,calendar_upcoming,
            propose_calendar_event,propose_run_python,connector_servers,
            connector_tools,propose_connector_action] + connector_tools_list
