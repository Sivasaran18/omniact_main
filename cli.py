"""TaskPilot v3 CLI with explicit, one-shot approvals and no autonomous unsafe shell."""
import os
import json
import storage
from agent_core import ask, available_tools
from general_tools import user_workspace
from ecosystem_core import init_db,list_pending,get_pending,reject_action,execute_approved,recall
from ecosystem_actions import execute
from taskpilot_natural_language import process_request

USER='local-demo'
init_db()
print('TaskPilot AI — Tool Ecosystem v3')
print('Model:',os.getenv('OLLAMA_MODEL','qwen3:8b'))
print('Routing: TaskPilot Workflow v8 — create work first, then deliver after validation.')
print('Documents: TaskPilot PDF Workflow v9 — create and verify real PDF files.')
print('Use English, Tamil or Tanglish. Actions are bounded by connected tools.')
print('Commands: /tools /tasks /workspace /memory /approvals /approve ID /reject ID /reset /exit')

while True:
    try:
        msg=input('\nYou: ').strip()
    except (KeyboardInterrupt,EOFError):
        print('\nBye!'); break
    if not msg:
        continue
    if msg=='/exit': break
    if msg=='/tools':
        for item in available_tools(USER): print(f'- {item.name}: {item.description}')
        continue
    if msg=='/tasks':
        print(storage.list_tasks(USER,'all')); continue
    if msg=='/workspace':
        print('Workspace:',user_workspace(USER)); continue
    if msg=='/memory':
        print(json.dumps(recall(USER),ensure_ascii=False,indent=2)); continue
    if msg=='/approvals':
        items=list_pending(USER)
        if not items: print('No pending approvals.')
        else:
            for x in items:
                print(f"{x['id']} [{x['action']}], expires {x['expires_at']}:\n{x['preview']}\n")
        continue
    if msg.startswith('/reject '):
        print('Rejected.' if reject_action(USER,msg.split(maxsplit=1)[1].strip()) else 'Not found or no longer pending.')
        continue
    if msg.startswith('/approve '):
        action_id=msg.split(maxsplit=1)[1].strip()
        pending=get_pending(USER,action_id)
        if not pending or pending['status']!='pending':
            print('No pending action with that ID.'); continue
        print(f"REVIEW action {pending['action']} (expires {pending['expires_at']}):")
        print(pending['preview'])
        print('EXACT ACTION ARGUMENTS (review all fields):')
        print(json.dumps(json.loads(pending['payload']),ensure_ascii=False,indent=2))
        try: confirmation=input('Type APPROVE to execute exactly this action, anything else cancels: ').strip()
        except (KeyboardInterrupt,EOFError): confirmation=''
        if confirmation!='APPROVE':
            print('Not executed. Pending approval remains.'); continue
        print('Execution result:',json.dumps(execute_approved(USER,action_id,execute),ensure_ascii=False,indent=2))
        continue
    if msg=='/reset':
        storage.clear_history(USER)
        print('Chat history cleared; tasks, memory and files preserved.'); continue
    try:
        routed_reply = process_request(USER, msg)
        if routed_reply is not None:
            print('\nTaskPilot:', routed_reply)
            storage.save_turn(USER, msg, routed_reply)
            continue
        print('\nTaskPilot:', ask(USER, msg))
    except Exception as exc:
        print('Agent failed:',type(exc).__name__,str(exc)[:320])
