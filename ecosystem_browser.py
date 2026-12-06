"""Playwright: read approved public hosts, or perform approved single browser action.

Not a logged-in universal browser and not a substitute for a full browser security sandbox.
"""
import ipaddress
import os
import socket
from urllib.parse import urlparse


def allowed_hosts():
    return {h.strip().lower() for h in os.getenv('TASKPILOT_BROWSER_HOSTS','').split(',') if h.strip()}


def validate_url(url: str):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443):
        raise ValueError('Only HTTPS URLs with no credentials or custom port are allowed.')
    host = parsed.hostname.lower().rstrip('.')
    if host not in allowed_hosts():
        raise ValueError(f'Host not in TASKPILOT_BROWSER_HOSTS allowlist: {host}')
    if host in {'localhost'} or host.endswith('.local'):
        raise ValueError('Local hosts are blocked.')
    # DNS check as a defense in depth; browser DNS rebind remains a residual risk.
    addresses = socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(x[4][0]).is_global for x in addresses):
        raise ValueError('Private, loopback or unroutable destination blocked.')
    return url


def browser_session(url: str, action=None, selector='', value=''):
    validate_url(url)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            context = browser.new_context(accept_downloads=False, service_workers='block')
            # Never allow other origins, including behind redirects or page scripts.
            def check_route(route):
                try:
                    validate_url(route.request.url)
                    route.continue_()
                except Exception:
                    route.abort()
            context.route('**/*', check_route)
            page = context.new_page()
            page.set_default_timeout(8000)
            page.goto(url,wait_until='domcontentloaded',timeout=15000)
            if action:
                if len(selector)>250:
                    raise ValueError('Selector too long')
                loc = page.locator(selector).first
                if action == 'click':
                    loc.click(timeout=7000,no_wait_after=True)
                elif action == 'fill':
                    loc.fill(value[:2000])
                    if loc.input_value() != value[:2000]:
                        raise RuntimeError('Fill could not be verified')
                else:
                    raise ValueError('Only click/fill allowed')
            text = page.locator('body').inner_text(timeout=7000)[:4500]
            current = page.url
            validate_url(current)
            return {'ok':True,'url':current,'title':page.title()[:160],'text':text,'action':action or 'read'}
        finally:
            browser.close()
