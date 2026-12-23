"""Checks for the launch-lp consultation form. Every POST is answered here; nothing is sent."""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qs
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8765')
base = parser.parse_args().url.rstrip('/')
out = Path(os.environ.get('QA_OUTPUT', 'qa-results'))
out.mkdir(exist_ok=True, parents=True)
results = []


def check(name, value):
    results.append({'name': name, 'passed': bool(value)})
    (out / 'launch-form-report.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
    assert value, name


# The page scrolls smoothly, so positions are read once the scroll has stopped.
SETTLED = '''async (selector) => {
  let last = -1, still = 0;
  for (let i = 0; i < 100 && still < 5; i++) {
    await new Promise((r) => setTimeout(r, 50));
    still = scrollY === last ? still + 1 : 0;
    last = scrollY;
  }
  const e = document.querySelector(selector), r = e.getBoundingClientRect();
  return { focused: document.activeElement === e, stopped: still >= 5, top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), width: innerWidth, height: innerHeight };
}'''


def settled(tab, selector):
    return tab.evaluate(SETTLED, selector)


with sync_playwright() as p:
    browser = p.chromium.launch()

    def launch_form(width, answers, javascript=True):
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
            tab.add_init_script("window.__leads = []; window.addEventListener('lanespire:lead', (e) => window.__leads.push([e.detail.form, e.detail.trap]));")
        tab.goto(base + '/launch-lp.html', wait_until='networkidle')
        return ctx, tab, seen

    typed = {'purpose': '資料請求の獲得', 'deadline': '2週間以内', 'target': '経営者', 'strengths': '早さ', 'references': 'https://example.com/', 'goals': '月20件', 'name': '動作確認担当', 'email': 'qa@example.com'}
    picked = {'plan': 'Standard', 'assets': 'ほぼ未準備'}
    everything = {**typed, **picked}

    def fill_launch(tab):
        for key, value in typed.items():
            tab.locator(f'.contact-form [name="{key}"]').fill(value)
        for key, value in picked.items():
            tab.locator(f'.contact-form [name="{key}"]').select_option(value)

    def kept(tab):
        return {key: tab.locator(f'.contact-form [name="{key}"]').input_value() for key in everything} == everything

    for width in [390, 1440]:
        for status, words in [(400, 'ご確認のうえ'), (429, '1分ほど待って'), (502, '時間をおいて'), ('offline', '送信結果を確認できませんでした')]:
            ctx, tab, seen = launch_form(width, [status, 200])
            fill_launch(tab)
            tab.locator('.submit-btn').click()
            tab.wait_for_selector('.form-error')
            label = f'launch-lp form {width} {status}'
            check(f'{label}: the page and every entry stay', tab.url == base + '/launch-lp.html' and kept(tab))
            check(f'{label}: the message fits, resend comes first and mail second', words in tab.locator('.form-error').inner_text() and tab.locator('.submit-btn').inner_text() == 'もう一度送信する' and tab.locator('.form-error a').get_attribute('href') == 'mailto:info@lanespire.com')
            box = settled(tab, '.form-error')
            check(f'{label}: the message has focus and is on screen: {box}', box['focused'] and box['top'] >= 0 and box['bottom'] <= box['height'] and box['left'] >= 0 and box['right'] <= box['width'])
            check(f'{label}: a failure is not a lead', tab.evaluate('window.__leads') == [] and len(seen) == 1)
            tab.screenshot(path=str(out / f'launch-lp-form-{status}-{width}.png'))
            tab.locator('.submit-btn').click()
            tab.wait_for_selector('.form-success')
            check(f'{label}: a resend that is accepted is one lead', tab.evaluate('window.__leads') == [['launch-lp-contact', False]] and len(seen) == 2 and seen[0] == seen[1])
            ctx.close()
        ctx, tab, seen = launch_form(width, [200])
        fill_launch(tab)
        tab.locator('.contact-form').evaluate('(f) => { f.requestSubmit(); f.requestSubmit(); f.requestSubmit(); }')
        tab.wait_for_selector('.form-success')
        check(f'launch-lp form {width}: repeated submits post once and count one lead', len(seen) == 1 and tab.evaluate('window.__leads') == [['launch-lp-contact', False]])
        check(f'launch-lp form {width}: every field name and value is posted', seen[0] == {'form-name': ['launch-lp-contact'], 'bot-field': [''], **{k: [v] for k, v in everything.items()}})
        check(f'launch-lp form {width}: acceptance shows in the page', tab.url == base + '/launch-lp.html' and '受け付けました' in tab.locator('.form-success').inner_text())
        box = settled(tab, '.form-success')
        check(f'launch-lp form {width}: the acceptance has focus and is on screen: {box}', box['focused'] and box['top'] >= 0 and box['bottom'] <= box['height'])
        tab.screenshot(path=str(out / f'launch-lp-form-200-{width}.png'))
        ctx.close()

    ctx, tab, seen = launch_form(390, ['hang'])
    fill_launch(tab)
    tab.locator('.submit-btn').click()
    check('launch-lp form: the button is off while sending', tab.locator('.submit-btn').is_disabled() and tab.locator('.submit-btn').inner_text() == '送信中…')
    tab.wait_for_selector('.form-error', timeout=20000)
    check('launch-lp form: no answer in 15 seconds is an unknown result and keeps the entries', '送信結果を確認できませんでした' in tab.locator('.form-error').inner_text() and kept(tab) and tab.evaluate('window.__leads') == [])
    ctx.close()

    ctx, tab, seen = launch_form(390, [400])
    fill_launch(tab)
    tab.locator('[name="bot-field"]').evaluate('(e) => { e.value = "filled by a bot"; }')
    tab.locator('.submit-btn').click()
    tab.wait_for_selector('.form-error')
    check('launch-lp form: a rejected honeypot is marked and never a normal lead', tab.evaluate('window.__leads') == [['launch-lp-contact', True]] and seen[0]['bot-field'] == ['filled by a bot'])
    ctx.close()

    ctx, tab, seen = launch_form(390, [200], javascript=False)
    fill_launch(tab)
    tab.locator('.submit-btn').click()
    tab.wait_for_load_state()
    check('launch-lp form: without JavaScript the plain POST still carries every field', len(seen) == 1 and seen[0] == {'form-name': ['launch-lp-contact'], 'bot-field': [''], **{k: [v] for k, v in everything.items()}} and 'test response' in tab.locator('body').inner_text())
    ctx.close()
    browser.close()
print(f'PASS: {len(results)} launch-lp form checks. No actual contact submissions.')
