"""One-time local Google Workspace OAuth and Connected Apps diagnostics."""
import sys
from pathlib import Path
from ecosystem_core import init_db


def main():
    init_db()
    if len(sys.argv) < 2 or sys.argv[1] == 'status':
        print('OMNIACT Connected Ecosystem Status:')
        from ecosystem_google import client_file, token_file, get_google_oauth_status
        from ecosystem_browser import allowed_hosts
        print('Google OAuth Client present:', client_file().is_file())
        print('Google OAuth Token present:', token_file().is_file())
        
        status = get_google_oauth_status()
        print(f"Google Client Type: {status.get('client_type')}")
        print(f"Connected Account: {status.get('account') or 'None'}")
        print(f"Granted Scopes Count: {len(status.get('granted_scopes', []))}")
        if status.get('missing_by_service'):
            print("Services needing additional permissions:")
            for svc, missing in status['missing_by_service'].items():
                print(f"  - {svc}: {missing}")
        else:
            print("All Google Workspace services (Gmail, Calendar, Drive, Docs, Sheets) granted!")

        print('Browser allowed HTTPS hosts:', sorted(allowed_hosts()))
        try:
            import playwright
            print('Playwright Python installed: yes')
        except ImportError:
            print('Playwright Python installed: no')
        import shutil
        print('Docker CLI available:', bool(shutil.which('docker')))
        from ecosystem_mcp import configured_servers
        print('MCP servers configured:', list(configured_servers()))
        return

    if sys.argv[1] == 'google':
        from ecosystem_google import (
            client_file,
            token_file,
            get_google_oauth_status,
            reauthorize_google_workspace,
            FULL_WORKSPACE_SCOPES,
        )
        print('==================================================================')
        print('OMNIACT — Google Workspace Unified Desktop OAuth Authorization')
        print('==================================================================')
        print('Required Google Cloud Console Prerequisites:')
        print('1. Enable the following APIs in your Google Cloud Project:')
        print('   - Gmail API')
        print('   - Google Calendar API')
        print('   - Google Drive API')
        print('   - Google Docs API')
        print('   - Google Sheets API')
        print('2. Configure OAuth Consent Screen:')
        print('   - User Type: External')
        print('   - If in Testing status: Add your Google email under "Test Users"')
        print('3. OAuth Client:')
        print('   - Application Type: Desktop App (Installed)')
        print(f'   - Download JSON and place at: {client_file()}')
        print('==================================================================')

        if not client_file().is_file():
            print(f'ERROR: Client file missing at {client_file()}')
            print('Download your Desktop OAuth credentials from Google Cloud Console first.')
            return

        print('\nRequesting Combined Scope Set:')
        for s in FULL_WORKSPACE_SCOPES:
            print(f'  - {s}')

        print('\nStarting local loopback browser consent flow...')
        try:
            res = reauthorize_google_workspace(open_browser=True)
            print('\nAuthorization Succeeded!')
            print(f"Connected Account: {res.get('account')}")
            print(f"Granted Scopes ({res.get('total_granted')}):")
            for gs in res.get('granted_scopes', []):
                print(f"  ✓ {gs}")
        except Exception as exc:
            print(f'\nAuthorization Failed: {exc}')
            print('Working credentials were preserved from backup.')
        return

    print('Usage: python ecosystem_setup.py status | google')


if __name__ == '__main__':
    main()
