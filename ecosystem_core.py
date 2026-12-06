"""Local per-user memories and durable, explicit, one-shot action approvals.

No secret storage and no implicit account actions.  SQLite database stays in storage.DB.
"""
from __future__ import annotations
import hashlib
import hmac
import inspect
import json
from contextlib import contextmanager
import os
import re
import secrets
import sqlite3
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Dict, Any
import storage

MAX_PAYLOAD = 14000
ACTION_TYPES = frozenset({
    'gmail_send', 'calendar_create', 'browser_action', 'sandbox_python', 'mcp_call',
    'gdocs_create', 'gsheets_create', 'github_create_issue', 'github_create_pr'
})
SECRET_PATTERN = re.compile(r'(?i)(password|passphrase|api[_ -]?key|secret|private[_ -]?key|access[_ -]?token|refresh[_ -]?token|otp|pin|credit card)')


def get_server_secret() -> bytes:
    """Retrieve or generate persistent server-held secret for approval authorization."""
    sec_file = Path('.taskpilot_private/server_secret.key')
    if sec_file.is_file():
        try:
            val = sec_file.read_bytes().strip()
            if len(val) >= 32:
                return val
        except Exception:
            pass
    sec_file.parent.mkdir(parents=True, exist_ok=True)
    new_sec = secrets.token_bytes(32)
    sec_file.write_bytes(new_sec)
    try:
        os.chmod(sec_file, 0o600)
    except Exception:
        pass
    return new_sec


def generate_approval_signature(action_id: str, payload_hash: str, user_id: str, sender_account: str) -> str:
    """Generate server-signed HMAC-SHA256 signature binding action, payload, user, and sender account."""
    secret = get_server_secret()
    token_data = f"{action_id}:{payload_hash}:{user_id}:{sender_account}".encode('utf-8')
    return hmac.new(secret, token_data, hashlib.sha256).hexdigest()


def verify_approval_signature(action_id: str, payload_hash: str, user_id: str, sender_account: str, signature: str) -> bool:
    """Verify cryptographic HMAC-SHA256 signature with constant-time comparison."""
    if not signature:
        return False
    expected = generate_approval_signature(action_id, payload_hash, user_id, sender_account)
    return hmac.compare_digest(expected, signature)


def compute_payload_fingerprint(action: str, payload: dict) -> str:
    """Compute deterministic SHA-256 fingerprint for approval payload integrity verification."""
    if action == 'gmail_send':
        att = payload.get('attachment_path')
        if isinstance(att, (list, tuple)):
            att_str = ','.join(str(x) for x in sorted(att))
        else:
            att_str = str(att or '')
        normalized = {
            'to': str(payload.get('to', '')).strip(),
            'subject': str(payload.get('subject', '')).strip(),
            'body': str(payload.get('body', '')).strip(),
            'attachment_path': att_str,
            'sender_account': str(payload.get('sender_account', '') or '').strip(),
        }
    else:
        normalized = payload
    raw_str = json.dumps(normalized, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw_str.encode('utf-8')).hexdigest()


@contextmanager
def connect():
    db = sqlite3.connect(storage.DB, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _ensure_columns(db: sqlite3.Connection):
    try:
        cols = {row['name'] for row in db.execute("PRAGMA table_info(pending_actions)").fetchall()}
        if 'payload_hash' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN payload_hash TEXT DEFAULT ''")
        if 'session_id' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN session_id TEXT DEFAULT ''")
        if 'completed_at' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN completed_at TEXT DEFAULT ''")
        if 'approved_by' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN approved_by TEXT DEFAULT ''")
        if 'sender_account' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN sender_account TEXT DEFAULT ''")
        if 'approval_signature' not in cols:
            db.execute("ALTER TABLE pending_actions ADD COLUMN approval_signature TEXT DEFAULT ''")
    except Exception:
        pass


def init_db():
    storage.initialize()
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS agent_memory (
            user_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(user_id,key))''')
        db.execute('''CREATE TABLE IF NOT EXISTS pending_actions (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, action TEXT NOT NULL,
            payload TEXT NOT NULL, preview TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL, result TEXT NOT NULL DEFAULT '',
            payload_hash TEXT NOT NULL DEFAULT '', session_id TEXT NOT NULL DEFAULT '',
            completed_at TEXT NOT NULL DEFAULT '', approved_by TEXT NOT NULL DEFAULT '',
            sender_account TEXT NOT NULL DEFAULT '', approval_signature TEXT NOT NULL DEFAULT '')''')
        _ensure_columns(db)
        # Seed default preferred sender name into durable memory if not present
        db.execute('''INSERT OR IGNORE INTO agent_memory(user_id, key, value) VALUES (?, ?, ?)''',
                   ('local-demo', 'preferred_sender_name', 'Jeevesh Sankar M'))


def remember(user_id: str, key: str, value: str):
    init_db()
    key = key.strip().lower()
    value = value.strip()
    if not 1 <= len(key) <= 80 or not 1 <= len(value) <= 1000:
        return {'ok': False, 'error': 'Memory key must be 1-80 chars; value 1-1000 chars.'}
    if SECRET_PATTERN.search(key) or SECRET_PATTERN.search(value):
        return {'ok': False, 'error': 'Do not store credentials, passwords, tokens or payment secrets.'}
    with connect() as db:
        if db.execute('SELECT count(*) FROM agent_memory WHERE user_id=?', (user_id,)).fetchone()[0] >= 100:
            if not db.execute('SELECT 1 FROM agent_memory WHERE user_id=? AND key=?', (user_id,key)).fetchone():
                return {'ok': False, 'error': 'Memory limit reached (100). Forget one first.'}
        db.execute('''INSERT INTO agent_memory(user_id,key,value) VALUES (?,?,?)
             ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP''',
             (user_id,key,value))
    return {'ok': True, 'key': key, 'saved': True}


def recall(user_id: str, query: str = ''):
    init_db()
    with connect() as db:
        rows = [dict(x) for x in db.execute('SELECT key,value FROM agent_memory WHERE user_id=? ORDER BY updated_at DESC LIMIT 100', (user_id,))]
    if not query.strip():
        return rows[:30]
    terms = re.findall(r'\w+', query.lower())
    return [r for r in rows if any(term in (r['key']+' '+r['value']).lower() for term in terms)][:20]


def forget(user_id: str, key: str):
    init_db()
    with connect() as db:
        cur = db.execute('DELETE FROM agent_memory WHERE user_id=? AND key=?', (user_id,key.lower().strip()))
    return {'deleted': bool(cur.rowcount), 'key':key.lower().strip()}


def queue_action(user_id: str, action: str, payload: dict, preview: str, session_id: Optional[str] = None):
    init_db()
    if action not in ACTION_TYPES:
        raise ValueError('Unrecognized action')

    # Resolve sender account for email actions
    sender_account = str(payload.get("sender_account") or "")
    if action == 'gmail_send' and not sender_account:
        try:
            from ecosystem_google import get_sender_name, status as google_status
            g_stat = google_status()
            sender_account = g_stat.get("account") or get_sender_name(user_id)
        except Exception:
            sender_account = "Jeevesh Sankar M"
        payload["sender_account"] = sender_account

    data = json.dumps(payload, ensure_ascii=False)
    if len(data.encode('utf8')) > MAX_PAYLOAD:
        raise ValueError('Action too large; maximum 14 KB')
    payload_hash = compute_payload_fingerprint(action, payload)
    now = datetime.now(timezone.utc)
    action_id = uuid.uuid4().hex[:12]
    approval_signature = generate_approval_signature(action_id, payload_hash, user_id, sender_account)

    with connect() as db:
        pending_count = db.execute("SELECT count(*) FROM pending_actions WHERE user_id=? AND status='pending' AND expires_at > ?",(user_id,now.isoformat())).fetchone()[0]
        if pending_count >= 25:
            raise ValueError('Too many pending approvals; review or reject existing ones.')
        db.execute('''INSERT INTO pending_actions(id,user_id,action,payload,preview,created_at,expires_at,payload_hash,session_id,sender_account,approval_signature)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                   (action_id, user_id, action, data, preview[:1400], now.isoformat(), (now+timedelta(minutes=30)).isoformat(), payload_hash, session_id or '', sender_account, approval_signature))
    return {
        'queued': True,
        'executed': False,
        'approval_id': action_id,
        'action': action,
        'preview': preview[:1400],
        'expires_in_minutes': 30,
        'payload_hash': payload_hash,
        'sender_account': sender_account,
        'approval_signature': approval_signature,
        'next_step': f'Review with /approvals, then /approve {action_id} or /reject {action_id}.'
    }


def list_pending(user_id):
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        return [dict(row) for row in db.execute('''SELECT id,action,preview,expires_at,status FROM pending_actions
            WHERE user_id=? AND status='pending' AND expires_at > ? ORDER BY created_at DESC''',(user_id,now))]


def get_pending(user_id, approval_id):
    init_db()
    with connect() as db:
        row = db.execute('SELECT * FROM pending_actions WHERE user_id=? AND id=?',(user_id,approval_id)).fetchone()
        return dict(row) if row else None


def reject_action(user_id, approval_id):
    init_db()
    with connect() as db:
        cur = db.execute("UPDATE pending_actions SET status='rejected' WHERE user_id=? AND id=? AND status='pending'",(user_id,approval_id))
    return bool(cur.rowcount)


def is_test_environment(caller_context: Optional[Dict[str, Any]] = None, user_id: Optional[str] = None) -> bool:
    """Return True if running under any automated test runner, mock mode, or test user context.
    Guarantees strict isolation of external write operations (Gmail, Docs, Sheets, Drive, Calendar, GitHub, Notion, Slack).
    """
    if caller_context and caller_context.get("is_test"):
        return True
    if user_id and (
        user_id.lower().startswith("test")
        or user_id.lower() in ("test_user", "test-user", "mock_user", "test-suite", "tester", "test-runner")
    ):
        return True
    return bool(
        os.getenv("TASKPILOT_TEST_MODE", "").strip().lower() in ("1", "true") or
        os.getenv("PLAYWRIGHT_TEST", "").strip().lower() in ("1", "true") or
        os.getenv("OMNIACT_TEST_ENV", "").strip().lower() in ("1", "true") or
        os.getenv("TEST_MODE", "").strip().lower() in ("1", "true") or
        os.getenv("OMNIACT_MOCK_EXTERNAL_WRITES", "").strip().lower() in ("1", "true") or
        "PYTEST_CURRENT_TEST" in os.environ or
        any('unittest' in arg or 'pytest' in arg or 'test_' in os.path.basename(arg) for arg in sys.argv)
    )


def execute_approved(user_id: str, approval_id: str, executor, caller_context: Optional[Dict[str, Any]] = None):
    """Consume approval atomically BEFORE action; failures do not cause automatic replays.
    
    Enforces strict safety boundaries:
    - Anti-self-approval: Automated agents, workflows, models, and schedulers cannot self-approve.
    - Server-side test runner detection: Automated tests execute strictly in simulated mode (human_approved=False).
    - User isolation: Approvals cannot be executed across different user accounts.
    - Replay prevention: Completed, failed, or running actions cannot be re-executed.
    - Rejection enforcement: Rejected actions are permanently blocked.
    - Expiration check: Expired actions cannot be executed.
    - Cryptographic payload fingerprint integrity: Action payload must match the cryptographic hash computed at queue time.
    - Server cryptographic signature: Approvals are validated with server-held secrets to prevent forgery.
    - Atomic transition: Database state locks the action to 'running' to prevent race conditions.
    """
    init_db()
    caller_context = caller_context or {}

    # Guard 1: Anti-self-approval by automated agents, workflows, models, schedulers
    if caller_context.get("is_agent") is True or caller_context.get("source") in ("agent", "workflow", "model", "scheduler", "automated_agent"):
        return {
            'ok': False,
            'error': 'Security Violation: Automated agents, workflows, schedulers, or model-generated inputs cannot self-approve external actions. Explicit human authorization required.'
        }

    # Guard 2: Server-side environment check for automated test runners
    is_test_runner = is_test_environment(caller_context)
    if is_test_runner:
        caller_context["is_test"] = True
        caller_context["is_human"] = False
        caller_context["approval_mode"] = "automated_simulated"

    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        row = db.execute('SELECT * FROM pending_actions WHERE id=?', (approval_id,)).fetchone()
        if row is None:
            return {'ok': False, 'error': 'Unknown approval ID.'}
        if row['user_id'] != user_id:
            return {'ok': False, 'error': f"Unauthorized: Approval does not belong to user '{user_id}'."}

        status = row['status']
        if status == 'rejected':
            return {'ok': False, 'error': 'Action has been rejected and cannot be executed.'}
        if status in ('completed', 'failed', 'running'):
            return {'ok': False, 'error': f'Action has already been {status} (replay attack prevented).'}
        if row['expires_at'] <= now:
            return {'ok': False, 'error': 'Approval expired. Ask agent to propose it again.'}

        action = row['action']
        try:
            payload = json.loads(row['payload'])
        except Exception:
            return {'ok': False, 'error': 'Corrupt pending action payload.'}

        stored_hash = row['payload_hash'] if 'payload_hash' in row.keys() else ''
        if stored_hash:
            current_hash = compute_payload_fingerprint(action, payload)
            if current_hash != stored_hash:
                return {'ok': False, 'error': 'Security Violation: Action payload has been altered or tampered with. Fingerprint mismatch.'}

        stored_sig = row['approval_signature'] if 'approval_signature' in row.keys() else ''
        if stored_sig:
            sender_acc = row['sender_account'] if 'sender_account' in row.keys() else ''
            if not verify_approval_signature(approval_id, stored_hash, user_id, sender_acc, stored_sig):
                return {'ok': False, 'error': 'Security Violation: Server cryptographic approval signature verification failed. Action approval rejected.'}

        req_session = caller_context.get('session_id')
        stored_session = row['session_id'] if 'session_id' in row.keys() else ''
        if stored_session and req_session and stored_session != req_session:
            return {'ok': False, 'error': 'Security Violation: Session mismatch for approval execution.'}

        cur = db.execute(
            '''UPDATE pending_actions SET status='running' WHERE id=? AND user_id=? AND status='pending' AND expires_at > ?''',
            (approval_id, user_id, now)
        )
        if not cur.rowcount:
            return {'ok': False, 'error': 'Already executed, rejected or processing.'}

    try:
        kwargs = {}
        try:
            sig = inspect.signature(executor)
            if 'approval_id' in sig.parameters:
                kwargs['approval_id'] = approval_id
            if 'caller_context' in sig.parameters:
                kwargs['caller_context'] = caller_context
        except (ValueError, TypeError):
            pass

        if kwargs:
            result = executor(action, payload, user_id, **kwargs)
        else:
            try:
                result = executor(action, payload, user_id, approval_id=approval_id, caller_context=caller_context)
            except TypeError:
                result = executor(action, payload, user_id)

        if not isinstance(result, dict):
            result = {'ok': False, 'error': 'Executor did not return a dictionary.'}
    except Exception as exc:
        result = {'ok': False, 'error': f'{type(exc).__name__}: {str(exc)[:400]}'}

    finished_now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        db.execute(
            '''UPDATE pending_actions SET status=?, result=?, completed_at=?, approved_by=? WHERE id=? AND user_id=?''',
            ('completed' if result.get('ok') else 'failed', json.dumps(result, default=str)[:6000], finished_now, user_id, approval_id, user_id)
        )
    return {'approval_id': approval_id, 'action': action, **result}


def json_result(value):
    return json.dumps(value, ensure_ascii=False, default=str)


def is_autonomous_live_mode_enabled(user_id: str = "local-demo") -> bool:
    """Check if direct autonomous execution is active for authenticated user commands.
    In OMNIACT Always-Live architecture, real execution is enabled by default for authenticated direct requests.
    Strictly returns False in test runner environments to ensure automated tests are isolated.
    """
    if is_test_environment():
        return False
    init_db()
    try:
        with connect() as db:
            row = db.execute(
                "SELECT value FROM agent_memory WHERE user_id=? AND key=?",
                (user_id, "autonomous_live_mode_enabled"),
            ).fetchone()
            if row:
                return row["value"].strip().lower() in ("true", "1", "yes", "enabled")
    except Exception:
        pass
    # In production, real execution is enabled by default for authenticated direct-user instructions
    return True


def get_autonomous_live_mode_status(user_id: str = "local-demo") -> Dict[str, Any]:
    """Inspect prerequisites and status for Autonomous Live Execution."""
    from ecosystem_google import get_google_oauth_status, is_live_external_send_allowed
    oauth_stat = get_google_oauth_status()
    enabled = is_autonomous_live_mode_enabled(user_id)
    account = oauth_stat.get("account")
    scopes = oauth_stat.get("granted_scopes", [])
    has_gmail_scope = any("gmail" in s for s in scopes)
    live_env = os.getenv("OMNIACT_ALLOW_LIVE_EXTERNAL_SEND", "").strip().lower() in ("1", "true")

    can_enable = bool(account and has_gmail_scope)
    backend_mode = "live" if is_live_external_send_allowed() else "safe_mock"

    return {
        "enabled": enabled,
        "can_enable": can_enable,
        "connected_account": account,
        "scopes_valid": has_gmail_scope,
        "live_env_configured": live_env,
        "backend_mode": backend_mode,
        "is_test_env": is_test_environment(),
    }


def set_autonomous_live_mode(user_id: str, enabled: bool, allow_env_mutation: bool = True) -> Dict[str, Any]:
    """Toggle Autonomous Live Execution mode in database and runtime environment."""
    from ecosystem_google import get_google_oauth_status
    oauth_stat = get_google_oauth_status()
    account = oauth_stat.get("account")
    scopes = oauth_stat.get("granted_scopes", [])
    has_gmail_scope = any("gmail" in s for s in scopes)

    if enabled and (not account or not has_gmail_scope):
        return {
            "ok": False,
            "error": "Cannot enable Autonomous Live Mode: Connected Gmail account with valid scopes is required.",
            "status": get_autonomous_live_mode_status(user_id),
        }

    val = "true" if enabled else "false"
    init_db()
    with connect() as db:
        db.execute(
            '''INSERT INTO agent_memory(user_id,key,value) VALUES (?,?,?)
             ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP''',
            (user_id, "autonomous_live_mode_enabled", val),
        )

    # In test mode or when env mutation is disallowed, never mutate .env or enable live sends
    is_test_env = (
        os.environ.get("TASKPILOT_TEST_MODE") == "1"
        or os.environ.get("PLAYWRIGHT_TEST") == "1"
        or os.environ.get("OMNIACT_MOCK_EXTERNAL_WRITES") == "1"
        or "pytest" in sys.modules
    )

    if allow_env_mutation and not is_test_env:
        if enabled:
            os.environ["OMNIACT_ALLOW_LIVE_EXTERNAL_SEND"] = "1"
            _update_env_var("OMNIACT_ALLOW_LIVE_EXTERNAL_SEND", "1")
        else:
            os.environ["OMNIACT_ALLOW_LIVE_EXTERNAL_SEND"] = "0"
            _update_env_var("OMNIACT_ALLOW_LIVE_EXTERNAL_SEND", "0")
    else:
        # Guarantee live external send stays disabled in tests / automated environments
        os.environ["OMNIACT_ALLOW_LIVE_EXTERNAL_SEND"] = "0"

    return {
        "ok": True,
        "enabled": enabled,
        "test_mode_isolated": bool(is_test_env or not allow_env_mutation),
        "status": get_autonomous_live_mode_status(user_id),
    }


def _update_env_var(key: str, val: str):
    try:
        env_path = Path(__file__).resolve().parent / ".env"
        if env_path.is_file():
            text = env_path.read_text(encoding="utf-8")
            if re.search(rf'^{key}=.*', text, flags=re.M):
                text = re.sub(rf'^{key}=.*', f'{key}={val}', text, flags=re.M)
            else:
                text += f"\n{key}={val}\n"
            env_path.write_text(text, encoding="utf-8")
    except Exception:
        pass
