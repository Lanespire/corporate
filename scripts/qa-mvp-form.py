"""Checks for the mvp consultation form. Every POST is answered here; nothing is sent."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs
from playwright.sync_api import TimeoutError as NotShown, sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8765')
parser.add_argument('--width', type=int, choices=[390, 1440], help='check one width only, so both can run at once')
args = parser.parse_args()
base = args.url.rstrip('/')
widths = [args.width] if args.width else [390, 1440]
out = Path(os.environ.get('QA_OUTPUT', 'qa-results'))
out.mkdir(exist_ok=True, parents=True)
results = []


def check(name, value):
    """Record and go on, so one run lists every failing case."""
    results.append({'name': name, 'passed': bool(value)})
    (out / f'mvp-form-report-{widths[0]}.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
    if not value:
        print(f'FAIL: {name}', flush=True)


def shown(tab, selector, timeout=5000):
    try:
        tab.wait_for_selector(selector, timeout=timeout)
        return True
    except NotShown:
        return False


def text(tab, selector):
    found = tab.locator(selector)
    return found.inner_text().strip() if found.count() else ''


# The page scrolls smoothly, so positions are read once the scroll has stopped.
SETTLED = '''async (selector) => {
  let last = -1, still = 0;
  for (let i = 0; i < 100 && still < 5; i++) {
    await new Promise((r) => setTimeout(r, 50));
    still = scrollY === last ? still + 1 : 0;
    last = scrollY;
  }
  const e = document.querySelector(selector);
  if (!e) return null;
  const r = e.getBoundingClientRect(), header = document.querySelector('.mvp-header').getBoundingClientRect();
  return { focused: document.activeElement === e, top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), header: Math.round(header.bottom), width: innerWidth, height: innerHeight };
}'''


def in_view(box, focused=True):
    return bool(box) and (box['focused'] or not focused) and box['top'] >= max(box['header'], 0) and box['bottom'] <= box['height'] and box['left'] >= 0 and box['right'] <= box['width']


typed = {'name': '動作確認担当', 'email': 'qa@example.com', 'company': '確認用の会社', 'message': '初回デモの範囲を相談したい'}
posted = {'form-name': ['mvp-contact'], 'bot-field': [''], **{k: [v] for k, v in typed.items()}}
PAGE = base + '/mvp.html'

with sync_playwright() as p:
    browser = p.chromium.launch()

    def mvp_form(width, answers, javascript=True):
        ctx = browser.new_context(viewport={'width': width, 'height': 844}, locale='ja-JP', java_script_enabled=javascript)
        ctx.route(re.compile(r'googletagmanager\.com|google-analytics\.com'), lambda route: route.abort())
        tab, seen = ctx.new_page(), []

        def answer(route):
            if route.request.method != 'POST':
                return route.continue_()
            seen.append(parse_qs(route.request.post_data or '', keep_blank_values=True))
            status = answers[min(len(seen), len(answers)) - 1]
            if status == 'offline':
                return route.abort('connectionfailed')
            if status == 'hang':
                return None
            route.fulfill(status=status, content_type='text/plain; charset=utf-8', body='test response')

        ctx.route(re.compile('^' + re.escape(base) + '/'), answer)
        if javascript:
            tab.add_init_script("window.__leads = []; window.addEventListener('lanespire:lead', (e) => window.__leads.push(e.detail.form));")
        tab.goto(PAGE, wait_until='networkidle')
        for key, value in typed.items():
            tab.locator(f'.cta-form [name="{key}"]').fill(value)
        return ctx, tab, seen

    def kept(tab):
        return all(tab.locator(f'.cta-form [name="{k}"]').count() == 1 and tab.locator(f'.cta-form [name="{k}"]').input_value() == v for k, v in typed.items())

    def leads(tab):
        return tab.evaluate('window.__leads')

    for width in widths:
        for status, words in [('hang', '受け付け済みの可能性があります'), ('offline', '受け付け済みの可能性があります'), (400, 'ご確認のうえ'), (429, '1分ほど待って'), (502, '時間をおいて')]:
            label = f'mvp form {width} {status}'
            ctx, tab, seen = mvp_form(width, [status, 200])
            tab.locator('.form-submit').click()
            if status == 'hang':
                check(f'{label}: the button is off while sending', tab.locator('.form-submit').is_disabled() and text(tab, '.form-submit') == '送信中…')
            answered = shown(tab, '.form-error', 20000 if status == 'hang' else 5000)
            check(f'{label}: the visitor is told and can press the button again', answered and tab.locator('.form-submit').is_enabled())
            check(f'{label}: the page and every entry stay', tab.url == PAGE and kept(tab))
            message = text(tab, '.form-error')
            check(f'{label}: the message fits the cause: {message}', words in message and ('送信結果を確認できませんでした' in message) == (status in ('hang', 'offline')))
            mail = tab.locator('.form-error a')
            check(f'{label}: resend comes first and mail second', text(tab, '.form-submit') == 'もう一度送る' and mail.count() == 1 and mail.get_attribute('href') == 'mailto:info@lanespire.com')
            box = tab.evaluate(SETTLED, '.form-error')
            check(f'{label}: the message has focus and is on screen: {box}', in_view(box))
            check(f'{label}: no lead is counted', leads(tab) == [] and len(seen) == 1)
            tab.screenshot(path=str(out / f'mvp-form-{status}-{width}.png'))
            if answered:
                tab.locator('.form-submit').click()
                check(f'{label}: a resend that is accepted is one lead with the same entries', shown(tab, '.form-success') and leads(tab) == ['mvp-contact'] and seen == [posted, posted])
            ctx.close()

        for opener in ('card', 'details'):
            label = f'mvp package button {width} {opener}'
            ctx, tab, seen = mvp_form(width, [200])
            button = tab.locator('.hero-card__cta')
            if opener == 'details':
                tab.locator('.hero-card__detail-link').click()
                button = tab.locator('.pkg-modal__cta')
            button.scroll_into_view_if_needed()
            check(f'{label}: the form is off screen before the click', not in_view(tab.evaluate(SETTLED, '.cta-form [name="name"]'), focused=False))
            button.click()
            box = tab.evaluate(SETTLED, '.cta-form [name="name"]')
            check(f'{label}: the click brings the first field on screen: {box}', in_view(box, focused=False))
            tab.wait_for_timeout(300)
            check(f'{label}: the details window is closed, every entry stays and nothing is sent', tab.locator('.pkg-modal').count() == 0 and kept(tab) and seen == [])
            tab.screenshot(path=str(out / f'mvp-package-button-{opener}-{width}.png'))
            ctx.close()

        ctx, tab, seen = mvp_form(width, [200])
        small = tab.locator('.cta-form em, .badge-label').evaluate_all('(all) => all.map((e) => [e.textContent, parseFloat(getComputedStyle(e).fontSize)])')
        check(f'mvp form {width}: the small labels are at least 12px: {small}', len(small) == 4 and all(size >= 12 for _, size in small))
        check(f'mvp form {width}: no sideways scroll', tab.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
        tab.locator('#cta').screenshot(path=str(out / f'mvp-form-idle-{width}.png'))
        tab.locator('.cta-form').evaluate('(f) => { f.requestSubmit(); f.requestSubmit(); f.requestSubmit(); }')
        check(f'mvp form {width}: acceptance shows in the page', shown(tab, '.form-success') and tab.url == PAGE and '受け付けました' in text(tab, '.form-success'))
        check(f'mvp form {width}: repeated submits post once, with every field, and count one lead', seen == [posted] and leads(tab) == ['mvp-contact'])
        box = tab.evaluate(SETTLED, '.form-success')
        check(f'mvp form {width}: the acceptance has focus and is on screen: {box}', in_view(box))
        tab.screenshot(path=str(out / f'mvp-form-200-{width}.png'))
        ctx.close()

    if 390 in widths:
        ctx, tab, seen = mvp_form(390, [400])
        tab.locator('.cta-form [name="bot-field"]').evaluate('(e) => { e.value = "filled by a bot"; }')
        tab.locator('.form-submit').click()
        check('mvp form: a filled honeypot is posted, refused and not a lead', shown(tab, '.form-error') and [s['bot-field'] for s in seen] == [['filled by a bot']] and leads(tab) == [])
        ctx.close()

        ctx, tab, seen = mvp_form(390, [200], javascript=False)
        tab.locator('.form-submit').click()
        tab.wait_for_load_state()
        check('mvp form: without JavaScript the plain POST still carries every field', seen == [posted] and 'test response' in tab.locator('body').inner_text())
        ctx.close()
    browser.close()

failed = [r['name'] for r in results if not r['passed']]
print(f'{len(results) - len(failed)} of {len(results)} mvp form checks passed. No actual contact submissions.')
sys.exit(1 if failed else 0)
