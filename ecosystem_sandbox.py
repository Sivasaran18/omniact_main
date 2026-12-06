"""Isolated, approved Python via Docker. No host mounts, no network, tight limits."""
import subprocess
import uuid


def run_python(code: str):
    if len(code.encode('utf8')) > 9000:
        raise ValueError('Code too long (9 KB).')
    name='taskpilot-sandbox-'+uuid.uuid4().hex[:12]
    command = [
        'docker','run','--rm','-i','--pull','never',
        '--name',name,'--network','none','--read-only',
        '--pids-limit','48','--memory','256m','--cpus','0.5',
        '--cap-drop','ALL','--security-opt','no-new-privileges',
        '--user','65534:65534','--tmpfs','/tmp:rw,nosuid,nodev,size=16m',
        '--entrypoint','python','python:3.12-slim','-I','-'
    ]
    try:
        result = subprocess.run(command,input=code,text=True,capture_output=True,timeout=12,check=False)
        return {'ok':result.returncode==0,'exit_code':result.returncode,
                'stdout':result.stdout[:4000],'stderr':result.stderr[:2000],
                'network':'disabled','host_mounts':'none'}
    except subprocess.TimeoutExpired:
        # Python's timeout kills the CLI, so explicitly clean up the Docker container.
        try:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=5,check=False)
        except Exception:
            pass
        return {'ok':False,'error':'Code exceeded 12-second timeout; container cleanup attempted.'}
    except FileNotFoundError:
        return {'ok':False,'error':'Docker not installed. Install Docker Desktop and pull python:3.12-slim.'}
