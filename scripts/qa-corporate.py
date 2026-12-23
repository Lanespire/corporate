"""Browser regression checks for the corporate site. Contact POSTs are intercepted; no messages are sent."""
import argparse
import atexit
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qs
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8765')
args = parser.parse_args()
base = args.url.rstrip('/')
root = Path(__file__).resolve().parent.parent
out = Path(os.environ.get('QA_OUTPUT', 'qa-results'))
out.mkdir(exist_ok=True, parents=True)
cases = json.loads((root / 'src/lib/corp/cases.json').read_text(encoding='utf-8'))
plan = json.loads((root / 'src/lib/corp/cases-plan.json').read_text(encoding='utf-8'))
charset = set(json.loads((root / 'src/lib/corp/display-charset.json').read_text(encoding='utf-8')))
featured = [c for c in cases if c['featured']]
results = []


@atexit.register
def write_report():
    (out / 'report.json').write_text(json.dumps({'checks': results, 'contact_requests': 'intercepted locally; no real messages sent'}, ensure_ascii=False, indent=2))


def check(name, value):
    results.append({'name': name, 'passed': bool(value)})
    assert value, name


def texts(locator):
    return [text.strip() for text in locator.all_text_contents()]


# The page clips sideways overflow, so scrollWidth alone cannot see a card that grew wider than the screen.
BEYOND = '''() => {
  document.documentElement.classList.add('cv-off');
  const clipped = '.viewport, .scope-window, .media, .art, .menu, dialog, .skip, .glow, .sr-only';
  const bad = [];
  for (const node of document.querySelectorAll('header *, main *, footer *')) {
    if (node.closest(clipped)) continue;
    const rect = node.getBoundingClientRect();
    if (!rect.width || !rect.height) continue;
    if (rect.right > innerWidth + 1 || rect.left < -1) {
      bad.push(node.tagName.toLowerCase() + '.' + String(node.className).split(' ')[0] + ' ' + Math.round(rect.left) + '..' + Math.round(rect.right));
    }
  }
  return bad.slice(0, 6);
}'''


def beyond(page):
    return page.evaluate(BEYOND)


# Personal detail from the manuscript (owner, 2026-11-30) must not reach the page, its scripts or the static files.
PERSONAL = ['参画', '個人事業主', '請負', '副業', 'チームリーダー', '採用面談', 'フルリモート', '習得', '時間ほど', '本人は', '私は', '開発1名', '全体4名', '全体6名', '全体8名']
sitemap = (root / 'static/sitemap.xml').read_text(encoding='utf-8')
llms = (root / 'static/llms.txt').read_text(encoding='utf-8')
check('sitemap lists the three tops and the guide', sitemap.count('<loc>') == 4 and '<loc>https://lanespire.com/guides/mvp-development-cost</loc>' in sitemap and '/cases/' not in sitemap)
check('llms.txt has no case pages or personal detail', '/cases/' not in llms and not [w for w in PERSONAL if w in llms])
site_data = (root / 'src/lib/corp/cases.json').read_text(encoding='utf-8')
check('site data holds company-level facts only', sorted(cases[0]) == ['featured', 'industry', 'point', 'slug', 'summary', 'tech', 'title'] and not re.search(r'(19|20)\d\d年', site_data) and not [w for w in PERSONAL + ['業務委託'] if w in site_data])
check('site data follows the plan (cases, order, large cards)', [c['slug'] for c in cases] == plan['order'] and [c['featured'] for c in cases] == [i < plan['featured'] for i in range(len(cases))] and featured)

with sync_playwright() as p:
    executable = os.environ.get('CHROMIUM_PATH')
    browser = p.chromium.launch(headless=True, **({'executable_path': executable} if executable else {}))

    context = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='ja-JP')
    page = context.new_page()
    errors = []
    media = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: media.append(r.url) if '/corporate/hero/loop' in r.url else None)
    page.goto(base + '/', wait_until='networkidle')
    page.evaluate('document.fonts.ready')
    check('approved hero copy', page.locator('h1').inner_text().replace('\n', '') == 'AIとシステム開発で、企業の変革を支える。')
    check('hero buttons', [t.strip() for t in page.locator('.hero .actions a').all_inner_texts()] == ['開発事例を見る', '開発を相談する'])
    check('hero scope list has four items', page.locator('.hero .scope-list').first.locator('li').count() == 4)
    page.wait_for_function('document.querySelector(".hero video").readyState >= 2', timeout=20000)
    check('hero video requested after load', bool(media))
    check('hero video is muted and loops', page.locator('.hero video').evaluate('(v) => v.muted && v.loop && !v.paused'))
    check('no play or pause control on the hero', page.locator('.hero button').count() == 0)
    check('cases heading', texts(page.locator('#cases-title')) == ['開発事例'])
    check('old cases heading is gone', '代表が担当した' not in page.locator('main').text_content())
    page.screenshot(path=str(out / 'desktop-hero.png'))
    page.evaluate('scrollTo(0, document.documentElement.scrollHeight)')
    page.wait_for_function('document.querySelector(".hero video").paused', timeout=8000)
    check('hero loop pauses once the hero is scrolled away', page.locator('.hero video').evaluate('(v) => v.paused'))
    page.evaluate('scrollTo(0, 0)')
    page.wait_for_function('!document.querySelector(".hero video").paused', timeout=8000)
    check('hero loop resumes at the top', page.locator('.hero video').evaluate('(v) => !v.paused'))

    check('featured case cards', page.locator('.stack .case').count() == len(featured))
    check('case titles follow the manuscript', [t.strip() for t in page.locator('.stack .case h3').all_text_contents()] == [c['title'] for c in featured])
    check('cases do not link to detail pages: the only link is the consult link', [a.get_attribute('href') for a in page.locator('#cases a').all()] == ['/#contact'])
    check('cases: the consult link has its own click name and a tap-size box', page.locator('#cases a[data-cta="top-cases-consult"]').count() == 1 and page.locator('#cases a[data-cta="top-cases-consult"]').evaluate('(a) => a.getBoundingClientRect().height >= 44'))
    for width in [320, 390, 1440]:
        page.set_viewport_size({'width': width, 'height': 900})
        page.wait_for_timeout(200)
        one_line = page.locator('#cases .next .ph').evaluate_all('(els) => els.map((e) => e.getBoundingClientRect().height < 40)')
        if width >= 390:  # at 320px the first phrase is wider than the column and may wrap inside
            check(f'cases {width}: the consult sentence breaks only between its two phrases, never inside one', one_line == [True, True])
        check(f'cases {width}: the consult sentence and link stay inside the page', page.locator('#cases .next').evaluate('(n) => n.scrollWidth <= n.clientWidth + 1'))
    check('top: the guide is linked from the footer and the services, with their own click names', [a.get_attribute('data-cta') for a in page.locator('a[href="/guides/mvp-development-cost"]').all()] == ['top-services-guide-mvp-cost', 'top-footer-guide-mvp-cost'])
    for i, case in enumerate(featured):
        card = page.locator('.stack .case').nth(i)
        check(f'card {i + 1}: what the system is, as in the site data', texts(card.locator('.summary')) == ([case['summary']] if case['summary'] else []))
        check(f'card {i + 1}: optional second sentence, as in the site data', texts(card.locator('.point')) == ([case['point']] if case['summary'] and case['point'] else []))
        check(f'card {i + 1}: at most 120 characters of description', len(case['summary'] or '') + len(case['point'] or '') <= 120)
        check(f'card {i + 1}: industry tag', texts(card.locator('.tag')) == ([case['industry']] if case['industry'] else []))
        check(f'card {i + 1}: five technology chips at most', texts(card.locator('.tech .chip')) == case['tech'][:5] + ([f"+{len(case['tech']) - 5}"] if len(case['tech']) > 5 else []))
        check(f'card {i + 1}: no separate result lines', card.locator('.results, .body li:not(.chip)').count() == 0)
        check(f'card {i + 1}: no team, role or engagement rows', card.locator('dl, dt, dd').count() == 0)
    check('other cases listed', page.locator('.others .row').count() == len(cases) - len(featured))
    check('other case titles equal the manuscript', texts(page.locator('.others .row-title')) == [c['title'] for c in cases if not c['featured']])
    check('other cases show the summary', texts(page.locator('.others .row-sub')) == [c['summary'] for c in cases if not c['featured'] and c['summary']])
    check('other cases show the industry where there is one', texts(page.locator('.others .tag')) == [c['industry'] for c in cases if not c['featured'] and c['industry']])
    for i, case in enumerate(c for c in cases if not c['featured']):
        check(f'other case {i + 1}: three technology chips at most', texts(page.locator('.others .row').nth(i).locator('.chip')) == case['tech'][:3] + ([f"+{len(case['tech']) - 3}"] if len(case['tech']) > 3 else []))
    check('no engagement period on the cases', not re.search(r'(19|20)\d\d年', page.locator('#cases').text_content()))
    found = [w for w in PERSONAL if w in page.locator('main').text_content()]
    check(f'no personal detail on the page: {found}', not found)
    check('cases lead is the one planned sentence, or absent', texts(page.locator('#cases .lead span')) == ([plan['lead']] if plan['lead'] else []))
    whole = [w for w in ['ドル', 'ゼロから', '一貫して設計', '新規開発からリリースまで'] if w in page.locator('#cases').text_content()]
    check(f'cases do not read as whole projects contracted directly: {whole}', not whole)
    check('no engagement labels on cases', not [w for w in ['業務委託', '受託', '請負'] if w in page.locator('#cases').text_content()])
    check('six own services', page.locator('.products .track').first.locator('a').count() == 6)
    check('own services link out', page.locator('.products .track').first.locator('a').first.get_attribute('href') == 'https://night-table.com/')
    check('legacy anchors retained', all(page.locator(s).count() == 1 for s in ['#works', '#products', '#approach', '#services', '#company', '#faq', '#contact']))
    # Sections below the first screen are skipped by content-visibility until scrolled to, so read textContent.
    body_text = page.locator('main').text_content()
    check('no placeholder words', '不明' not in body_text)
    check('partner note stays off the top page', '広告代理店' not in body_text)
    check('受託 appears only in the company table', body_text.count('受託') == page.locator('#company').text_content().count('受託') == 1)
    displays = ''.join(page.locator('.display').all_text_contents())
    missing = sorted({c for c in displays if ord(c) > 0x2000 and not c.isspace() and c not in charset})
    check('heading font covers every heading glyph: ' + ''.join(missing), not missing)

    ld = json.loads(page.locator('script[type="application/ld+json"]').first.inner_text())
    types = [g['@type'] for g in ld['@graph']]
    check('structured data types', types == ['Organization', 'WebSite', 'FAQPage'])
    faq_ld = [(q['name'], q['acceptedAnswer']['text']) for q in ld['@graph'][2]['mainEntity']]
    faq_dom = list(zip([t.strip() for t in page.locator('#faq summary .question').all_text_contents()], [t.strip() for t in page.locator('#faq details p').all_text_contents()]))
    check('FAQ markup equals visible FAQ', faq_ld == faq_dom)
    check('canonical kept', page.locator('link[rel=canonical]').get_attribute('href') == 'https://lanespire.com/')
    check('analytics loader kept', page.locator('script[src="/analytics.js"]').count() == 1)

    for width in [320, 390, 768, 1024, 1280, 1440, 1920]:
        page.set_viewport_size({'width': width, 'height': 900})
        page.wait_for_timeout(250)
        check(f'no page overflow {width}', page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
        outside = beyond(page)
        check(f'nothing reaches past the screen edge at {width}: {outside}', not outside)
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.locator('#cases').scroll_into_view_if_needed()
    page.wait_for_timeout(900)
    page.screenshot(path=str(out / 'desktop-cases.png'))
    check('case cards stack on desktop', page.locator('.stack').evaluate('(e) => e.classList.contains("stacked")'))
    check('case artwork loads', page.locator('.stack .case img').first.evaluate('(i) => i.complete && i.naturalWidth > 0'))
    check('technology is listed once per card, not on the picture', page.locator('.stack .art li, .stack .art .num').count() == 0)
    check('case order: recent work first', texts(page.locator('.stack .case h3, .others .row-title')) == [c['title'] for c in cases])
    check('card numbers follow the order', texts(page.locator('.stack .case .no')) == [f'CASE {i + 1:02d}' for i in range(len(featured))])
    page.locator('#process .lane').scroll_into_view_if_needed()
    page.wait_for_function('document.querySelector("#process .film").readyState >= 2', timeout=20000)
    check('process loop plays when in view', page.locator('#process .film').evaluate('(v) => v.muted && v.loop && !v.paused'))
    page.wait_for_function('document.querySelectorAll("#process ol li.on").length >= 2', timeout=15000)
    check('process labels follow the loop', page.locator('#process ol li.on').count() >= 2)
    page.locator('#process .phases').screenshot(path=str(out / 'desktop-process.png'))
    for name in ['others', 'products', 'services', 'company', 'faq']:
        target = page.locator('.' + name if name in ('others', 'products') else '#' + name)
        target.scroll_into_view_if_needed()
        page.wait_for_timeout(1100)
        page.screenshot(path=str(out / f'desktop-{name}.png'))
    page.locator('#contact').scroll_into_view_if_needed()
    page.wait_for_timeout(1200)
    page.screenshot(path=str(out / 'desktop-contact.png'))
    page.locator('.footer').scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    page.screenshot(path=str(out / 'desktop-footer.png'))

    posts = []

    def post_route(route):
        if route.request.method == 'POST':
            posts.append(parse_qs(route.request.post_data or '', keep_blank_values=True))
            route.fulfill(status=500 if len(posts) == 1 else 200, content_type='text/html', body='test response')
        else:
            route.continue_()

    page.route(base + '/', post_route)
    page.evaluate("window.__leads = []; window.__traps = []; window.addEventListener('lanespire:lead', (e) => { window.__leads.push(e.detail && e.detail.form); window.__traps.push(e.detail && e.detail.trap); })")
    page.locator('#services .link').first.click()
    form = page.locator('#contact-form')
    check('service link preselects the subject', form.locator('[name="subject"]').input_value() == 'AI導入・活用支援')
    form.locator('[name="name"]').fill('動作確認担当')
    form.locator('[name="email"]').fill('qa@example.com')
    form.locator('[name="company"]').fill('テスト用（外部送信しません）')
    form.locator('[name="subject"]').select_option('Web・SaaS開発')
    form.locator('[name="message"]').fill('<script>window.unwanted = true</script>\nテスト用のお問い合わせ')
    form.locator('[type="submit"]').click()
    check('confirmation opens', page.locator('#contact-dialog').evaluate('(e) => e.open'))
    check('copy button is not shown before a failure', page.locator('#copy-contact').count() == 0)
    page.wait_for_timeout(700)
    page.screenshot(path=str(out / 'desktop-confirm.png'))
    check('confirmation sends nothing', not posts)
    check('form text safely rendered', page.evaluate('window.unwanted !== true'))
    page.locator('#send-contact').click()
    page.wait_for_function('document.querySelector("#send-status").dataset.state === "error"')
    check('failed request keeps entered message', 'テスト用のお問い合わせ' in form.locator('[name="message"]').input_value())
    check('copy button appears after a failed send', page.locator('#copy-contact').is_visible())
    page.screenshot(path=str(out / 'desktop-confirm-failed.png'))
    check('failed request never claims success', not page.locator('#form-status').inner_text())
    check('failed request fires no lead event', page.evaluate('window.__leads.length') == 0)
    page.locator('#send-contact').evaluate('(e) => { e.click(); e.click(); }')
    page.wait_for_function('!document.querySelector("#contact-dialog").open')
    check('duplicate sends guarded', len(posts) == 2)
    check('Form identifier preserved', posts[-1].get('form-name') == ['contact'])
    check('all form fields posted', all(k in posts[-1] for k in ['bot-field', 'company', 'name', 'email', 'subject', 'message']))
    check('successful submission clears form', form.locator('[name="message"]').input_value() == '')
    check('success feedback shown', '受け付けました' in page.locator('#form-status').inner_text())
    check('successful submission fires one lead event for GA4', page.evaluate('window.__leads') == ['contact'])
    check('a normal submission is not marked as a honeypot hit', page.evaluate('window.__traps') == [False])
    # The Worker rejects a submission whose honeypot is filled, so the page marks it and GA4 keeps it out of generate_lead.
    form.locator('[name="bot-field"]').evaluate('(e) => { e.value = "filled by a bot"; }')
    form.locator('[name="name"]').fill('動作確認担当')
    form.locator('[name="email"]').fill('qa@example.com')
    form.locator('[name="subject"]').select_option('Web・SaaS開発')
    form.locator('[name="message"]').fill('テスト用（外部送信しません）')
    form.locator('[type="submit"]').click()
    page.locator('#send-contact').click()
    page.wait_for_function('!document.querySelector("#contact-dialog").open')
    check('a submission with the honeypot filled is still posted and is marked for GA4', len(posts) == 3 and posts[-1].get('bot-field') == ['filled by a bot'] and page.evaluate('window.__traps') == [False, True])
    form.locator('[name="bot-field"]').evaluate('(e) => { e.value = ""; }')
    page.locator('.footer button').click()
    check('privacy dialog opens', page.locator('#privacy-dialog').evaluate('(e) => e.open'))
    privacy = page.locator('#privacy-dialog').inner_text()
    check('privacy text mentions analytics', 'Google アナリティクス' in privacy)
    check('privacy text keeps purpose, Cloudflare Email Service and the contact address', all(part in privacy for part in ['お問い合わせへの回答およびご相談対応のために利用します。', 'Cloudflare Email Service', 'info@lanespire.com']))
    check('privacy text has no implementation notes', '永続ストレージ' not in privacy and '本サイトから配信' not in privacy)
    page.wait_for_timeout(700)
    page.screenshot(path=str(out / 'desktop-privacy.png'))
    page.keyboard.press('Escape')

    for slug in [c['slug'] for c in cases]:
        response = page.goto(base + '/cases/' + slug)
        check(f'no detail page for {slug}', response.status == 404)
    scripts = ''
    for name in sorted((root / 'build' / '_app' / 'immutable').rglob('*.js')):
        scripts += name.read_text(encoding='utf-8', errors='ignore')
    leaked = [w for w in PERSONAL if w in scripts]
    check(f'no personal detail in the page scripts: {leaked}', (root / 'build').is_dir() and scripts and not leaked)
    check('zero uncaught JavaScript errors', not errors)
    context.close()

    mobile = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP', device_scale_factor=2)
    page = mobile.new_page()
    mobile_errors = []
    page.on('pageerror', lambda e: mobile_errors.append(str(e)))
    page.goto(base + '/', wait_until='networkidle')
    check('mobile: no page overflow', page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    check('mobile: body text is 16px', page.evaluate('parseFloat(getComputedStyle(document.body).fontSize) >= 16'))
    copy_bottom = page.locator('.hero .copy').evaluate('(e) => e.getBoundingClientRect().bottom')
    media_top = page.locator('.hero .media').evaluate('(e) => e.getBoundingClientRect().top')
    check('mobile: hero copy sits above the picture', copy_bottom <= media_top + 1)
    page.screenshot(path=str(out / 'mobile-hero.png'))
    page.locator('.header .toggle').click()
    check('mobile menu opens', page.locator('.header .toggle').get_attribute('aria-expanded') == 'true')
    page.keyboard.press('Escape')
    check('mobile menu Escape closes', page.locator('.header .toggle').get_attribute('aria-expanded') == 'false')
    page.locator('#cases').scroll_into_view_if_needed()
    page.wait_for_timeout(900)
    page.screenshot(path=str(out / 'mobile-cases.png'))
    page.add_style_tag(content='.header, .skip { visibility: hidden !important; }')
    for width in [320, 390]:
        page.set_viewport_size({'width': width, 'height': 844})
        page.wait_for_timeout(250)
        check(f'mobile {width}: case cards keep their text inside', page.locator('.stack .case-in').evaluate_all('(cards) => cards.every((card) => [card, ...card.querySelectorAll("h3, p, dd, li")].every((node) => node.scrollWidth <= node.clientWidth + 1))'))
        longest = max(range(len(featured)), key=lambda i: len(featured[i]['summary'] or '') + len(featured[i]['point'] or ''))
        page.locator('.stack .case').nth(longest).scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.locator('.stack .case').nth(longest).screenshot(path=str(out / f'mobile-{width}-card-longest.png'))
    for width in [320, 360, 390]:
        page.set_viewport_size({'width': width, 'height': 844})
        page.wait_for_timeout(200)
        outside = beyond(page)
        check(f'mobile {width}: nothing reaches past the screen edge: {outside}', not outside)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.locator('.others').scroll_into_view_if_needed()
    page.wait_for_timeout(900)
    page.screenshot(path=str(out / 'mobile-others.png'))
    check('mobile: zero uncaught JavaScript errors', not mobile_errors)
    mobile.close()

    calm = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='ja-JP', reduced_motion='reduce')
    page = calm.new_page()
    calm_media = []
    page.on('request', lambda r: calm_media.append(r.url) if '/corporate/hero/loop' in r.url else None)
    page.goto(base + '/', wait_until='networkidle')
    page.wait_for_timeout(1500)
    check('reduced motion: no video request', not calm_media)
    check('reduced motion: hero video has no source', not page.locator('.hero video').get_attribute('src'))
    check('reduced motion: headings visible', page.locator('#cases-title .ln-i').first.evaluate('(e) => getComputedStyle(e).transform === "none"'))
    check('reduced motion: cards do not stack', not page.locator('.stack').evaluate('(e) => e.classList.contains("stacked")'))
    page.locator('#process .lane').scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    check('reduced motion: all process steps shown lit', page.locator('#process ol li.on').count() == 5)
    check('reduced motion: no process loop request', not page.locator('#process .film').get_attribute('src'))
    calm.close()

    nojs = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    plain = nojs.new_page()
    plain.goto(base + '/')
    check('no-JS has the case cards', plain.locator('.stack .case').count() == len(featured))
    check('no-JS has company information', plain.locator('#company').count() == 1)
    check('no-JS has the contact form', plain.locator('form[name="contact"][method="POST" i]').count() == 1)
    check('no-JS content is not hidden', plain.locator('#cases-title .ln-i').first.evaluate('(e) => getComputedStyle(e).transform === "none"'))
    nojs.close()

    # mvp LP: three figures without a source became plain wording (owner's choice, 2026-12-01, D-143).
    lp = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP')
    mvp = lp.new_page()
    mvp.goto(base + '/mvp.html', wait_until='networkidle')  # /mvp is a folder of static files in the build
    check('mvp: the LP itself is loaded', mvp.title().endswith('Lanespire MVP') and mvp.locator('form[name="mvp-contact"]').count() == 1)
    mvp_text = mvp.evaluate('() => { const c = document.body.cloneNode(true); c.querySelectorAll("script, style, noscript").forEach((n) => n.remove()); return c.textContent; }')
    check('mvp: the three unsourced figures are gone', all(mvp_text.count(old) == 0 for old in ['平均返信スピード', '当日中', '相談からキックオフまで', '中央値5営業日', '開発速度2〜3倍']))
    check('mvp: the three replacements appear once each', all(mvp_text.count(new) == 1 for new in ['オンライン相談はGoogle Meet対応', '要件が固まっていなくても相談可', 'AI活用で検証に予算を集中']))
    check('mvp: the NDA line and the card body stay', mvp_text.count('NDA締結も初回相談時に対応可') == 1 and mvp_text.count('同じ予算を検証に必要な部分へ集中させます') == 1)
    check('mvp 390: no page overflow', mvp.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    menu = mvp.evaluate('() => [...document.querySelectorAll(".mvp-header__nav a, .footer nav a")].map((a) => [a.textContent.trim(), (a.getAttribute("href").match(/#.*$/) || [""])[0]])')
    lost = [item for item in menu if item[1] and mvp.locator(item[1]).count() != 1]
    check(f'mvp: no menu item is called FAQ and each one lands on a section of the page: {lost}', len(menu) >= 8 and not lost and all('FAQ' not in label for label, _ in menu) and menu.count(['早さの理由', '#start-small']) == 1 and '早く始められる' in mvp.locator('#start-small h2').inner_text())
    check(f'mvp: the three header items go to three different sections: {menu[:3]}', menu[:3] == [['特徴', '#reasons'], ['パッケージ内容', '#services'], ['開発の進め方', '#process']] and mvp.locator('.mvp-header__nav a').count() == 3)
    check('mvp: the footer links to the guide once', [a.text_content().strip() for a in mvp.locator('a[href="https://lanespire.com/guides/mvp-development-cost"]').all()] == ['MVP開発の費用と期間'])
    # Owner, 2026-12-02 (D-173): every price is before tax and the 7 days count from the kickoff. The payment step 契約時 is a payment term and stays.
    check('mvp: each plan and add-on price says before tax', mvp.locator('.plan-tier .plan-tier__tax').count() == 3 and mvp.locator('.addon-card .addon-card__tax').count() == 9 and set(texts(mvp.locator('.plan-tier__tax, .addon-card__tax'))) == {'（税抜）'})
    check('mvp: the 7 days count from the kickoff, not from the contract', '契約から' not in mvp_text and mvp_text.count('キックオフから最短1週間で、初回デモまで。') == 1 and mvp_text.count('条件が合えば、キックオフから最短7日で初回デモ。') == 1)
    check('mvp 390: each plan and add-on price stays inside its card', mvp.evaluate('() => [...document.querySelectorAll(".plan-tier__price, .addon-card__price")].every((p) => { const c = p.closest("li").getBoundingClientRect(); const r = p.getBoundingClientRect(); return r.right <= c.right + 1 && r.left >= c.left - 1; })'))

    # Titles and descriptions name the service the way buyers ask for it, using only figures the page itself shows.
    body_text = '() => { const c = document.body.cloneNode(true); c.querySelectorAll("script, style, noscript").forEach((n) => n.remove()); return c.textContent; }'
    head = lambda page, selector: page.locator(f'head meta[{selector}]').get_attribute('content')
    mvp_flat = re.sub(r'\s+', '', mvp_text)
    mvp_title = 'MVP開発｜最短7日で初回デモ・¥500,000〜（税抜）｜Lanespire MVP'
    check('mvp: title names MVP開発 with the page price and its tax wording', mvp.title() == head(mvp, 'property="og:title"') == head(mvp, 'name="twitter:title"') == mvp_title and '最短7日で初回デモ' in mvp_flat and '¥500,000〜（税抜）' in mvp_flat)
    mvp_desc = head(mvp, 'name="description"')
    check('mvp: description keeps the kickoff condition', 'MVP開発' in mvp_desc and '条件が合えばキックオフから最短7日で初回デモ' in mvp_desc and '契約から' not in mvp_desc)
    untaxed_head = [m.get_attribute('content') for m in mvp.locator('head meta[content*="¥"]').all() if '税抜' not in m.get_attribute('content')]
    check(f'mvp: every price in the head says before tax: {untaxed_head}', not untaxed_head)
    launch = lp.new_page()
    launch.goto(base + '/launch-lp.html', wait_until='networkidle')
    # GA4 wiring, run with the production host name and the Google hosts blocked: nothing leaves this page.
    wired = lp.new_page()
    wired.route(re.compile(r'googletagmanager\.com|google-analytics\.com'), lambda route: route.abort())
    wired.goto(base + '/launch-lp.html', wait_until='networkidle')
    sent = wired.evaluate('''async () => {
        const source = await (await fetch('/analytics.js')).text();
        new Function('location', source)({ hostname: 'launch-lp.lanespire.com' });
        const clock = (seconds) => { performance.now = () => seconds * 1000; };
        const fire = (detail) => window.dispatchEvent(new CustomEvent('lanespire:lead', { detail }));
        clock(12); fire({ form: 'contact', trap: false });
        clock(45); fire({ form: 'contact', trap: true });
        clock(90); fire({ form: 'mvp-contact' });
        clock(200); fire({ form: 'launch-lp-contact', trap: false });
        fire({ form: 'launch-lp-contact', trap: true });
        return [...window.dataLayer].map((a) => [...a]).filter((a) => a[0] === 'event').map((a) => [a[1], a[2].form_name, a[2].lead_time, Object.keys(a[2]).sort().join()]);
    }''')
    keys = 'form_name,lead_time,transport_type'
    check(f'GA4: a filled honeypot is sent as lead_honeypot, not generate_lead, and each carries only the form name and the time since load: {sent}', sent == [['generate_lead', 'contact', 'under_30s', keys], ['lead_honeypot', 'contact', '30_59s', keys], ['generate_lead', 'mvp-contact', '60_179s', keys], ['generate_lead', 'launch-lp-contact', '180s_plus', keys], ['lead_honeypot', 'launch-lp-contact', '180s_plus', keys]])
    wired.close()

    # launch-lp form: every POST is answered here, so nothing is sent.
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
            check(f'{label}: the message has focus and is on screen', tab.evaluate('(() => { const e = document.querySelector(".form-error"), r = e.getBoundingClientRect(); return document.activeElement === e && r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth; })()'))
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
        check(f'launch-lp form {width}: acceptance shows in the page with focus', tab.url == base + '/launch-lp.html' and '受け付けました' in tab.locator('.form-success').inner_text() and tab.evaluate('document.activeElement.classList.contains("form-success")'))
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
    launch_flat = re.sub(r'\s+', '', launch.evaluate(body_text))
    launch_title = 'LP制作 19,800円〜（税抜）・最短5営業日で納品｜Launch LP'
    check('launch-lp: the LP itself is loaded', launch.locator('h1').count() == 1 and launch.locator('form[name="launch-lp-contact"]').count() == 1)
    check('launch-lp: title carries the page price and days', launch.title() == head(launch, 'property="og:title"') == head(launch, 'name="twitter:title"') == launch_title)
    launch_figures = re.findall(r'[\d,]+(?:円|営業日|プラン)', launch_title + head(launch, 'name="description"') + head(launch, 'property="og:description"') + head(launch, 'name="twitter:description"'))
    missing = [f for f in launch_figures if f not in launch_flat]
    check(f'launch-lp: every figure in the title and descriptions is on the page: {missing}', len(launch_figures) >= 14 and not missing)
    check('launch-lp: the days keep their condition in the description', '揃っていれば最短5営業日' in head(launch, 'name="description"') and '掲載内容と画像素材が揃っている場合の目安です。' in launch.content())
    # Owner, 2026-12-03 (D-184): the four Launch LP prices are before tax, written the way the mvp prices are.
    check('launch-lp: each plan price and the support price say before tax', texts(launch.locator('.plan-card .price .price-tax')) == ['（税抜）'] * 3 and texts(launch.locator('.support-price > p .price-tax')) == ['（税抜）'])
    untaxed_yen = [m.group(0) for m in re.finditer(r'[\d,]+円(?:/月)?', launch_flat) if not launch_flat[m.end():].startswith(('（税抜）', '・税抜'))]
    check(f'launch-lp: every price on the page says before tax: {untaxed_yen}', len(re.findall(r'[\d,]+円', launch_flat)) == 8 and not untaxed_yen)
    untaxed_launch_head = [m.get_attribute('content') for m in launch.locator('head meta[content*="円"]').all() if '税抜' not in m.get_attribute('content')]
    check(f'launch-lp: every price in the head says before tax: {untaxed_launch_head}', not untaxed_launch_head and head(launch, 'name="description"').count('税抜') == 2)
    check('launch-lp: the plan choices in the form say before tax and keep their values', [(o.get_attribute('value'), o.text_content().strip()) for o in launch.locator('form[name="launch-lp-contact"] #plan option').all()] == [('', '選択してください'), ('Light', 'Light（19,800円・税抜）'), ('Standard', 'Standard（49,800円・税抜）'), ('Pro', 'Pro（98,000円・税抜）'), ('未定', '未定 / 相談したい')])
    launch_ld = json.loads(launch.locator('script[type="application/ld+json"]').first.text_content())['@graph']
    check('launch-lp: the four offers are marked before tax', [(o['price'], o['priceSpecification']['price'], o['priceSpecification']['valueAddedTaxIncluded']) for o in launch_ld[0]['offers']] == [('19800', '19800', False), ('49800', '49800', False), ('98000', '98000', False), ('9800', '9800', False)])
    check('launch-lp: the support answer says before tax on the page and in the FAQ data', '月額9,800円（税抜）で公開作業' in launch_flat and [q['acceptedAnswer']['text'] for q in launch_ld[1]['mainEntity'] if '9,800円' in q['acceptedAnswer']['text']] == ['月額9,800円（税抜）で公開作業、運用相談、表示確認、月1回までの軽微な修正に対応します。'])
    launch_line = [line for line in llms.splitlines() if 'https://launch-lp.lanespire.com/' in line]
    check('llms.txt: the Launch LP line says before tax for the plans and the support', len(launch_line) == 1 and '98,000円の3プラン（いずれも税抜）' in launch_line[0] and '月額9,800円（税抜）' in launch_line[0])
    mvp_offer = json.loads(mvp.locator('script[type="application/ld+json"]').first.text_content())['offers']
    check('mvp: the offer is marked before tax', mvp_offer['price'] == mvp_offer['priceSpecification']['price'] == '500000' and mvp_offer['priceSpecification']['valueAddedTaxIncluded'] is False)
    # Owner, 2026-12-03 (D-192): no startup has ordered an MVP, so the heading no longer says startups choose it. The six reasons stay as they were.
    check('mvp: the reasons heading makes no claim about who chose it', texts(mvp.locator('#reasons h2')) == ['新規事業の検証に向いている6つの理由'] and '選ばれ' not in mvp_text)
    check('mvp: the six reasons are unchanged', texts(mvp.locator('#reasons .card h3')) == ['最短7日で方向性が見える', '直接契約・再委託なし', '最初の範囲が明確', 'スクラムで毎週前進', 'AI活用で検証に予算を集中', 'そのまま自走できる引き継ぎ'])
    # Owner, 2026-12-03 (D-195): the templates page names the section テンプレートの価値 in both menus. Nothing else on that page is changed here.
    templates_html = (root / 'static/templates/index.html').read_text(encoding='utf-8')
    check('templates: neither menu says it was chosen', '選ばれ' not in templates_html and templates_html.count('<a href="#value">テンプレートの価値</a') == 2)
    # Owner, 2026-12-03 (D-193): the Launch LP consultation is free. Its length, count and format are not confirmed, so the page does not state them.
    check('launch-lp: the consult buttons and the form heading say it is free', [launch.locator(s).text_content().strip() for s in ['.header-cta', '.hero .line-button', '#contact h2', '#contact .submit-btn']] == ['無料で導入相談', '無料で導入相談する', 'まずは無料で導入相談してみませんか？', '導入相談を送信（無料）'])
    check('launch-lp: the consultation has no unconfirmed length or format', not [w for w in ['30分', 'Google Meet', 'オンライン相談', '何度でも'] if w in launch_flat])
    # Owner, 2026-12-03 (D-191): the examples are four own services and the company site's large cases, word for word. No customer voices, no Fanstok.
    projects = {p['id']: p for p in json.loads((root / 'src/lib/corporate/projects.json').read_text(encoding='utf-8'))}
    owned = [projects[i] for i in ['nighttable', 'lashmie', 'marubatsu', 'hojin-info']]
    check('examples: the four services are the company\'s own, each with a public site', all(p['kind'] == 'owned' and p['url'] for p in owned))
    cards = lambda page, card, parts: [tuple([a.get_attribute('href')] + [a.locator(part).text_content().strip() for part in parts]) for a in page.locator(card).all()]
    check('launch-lp: the examples heading says whose LPs they are', texts(launch.locator('#examples .section-heading > *')) == ['制作例', '自社サービスのために制作したLP'])
    check('launch-lp: four examples with the company site\'s names and tags', cards(launch, '#examples a.example-card', ['.example-tag', 'strong']) == [(p['url'], p['tag'], p['name']) for p in owned])
    check('mvp: own services first, then cases', texts(mvp.locator('#examples h2')) == ['自社サービス', '開発事例'])
    # Boss, 2026-12-03: one plain line under the Launch LP examples, because the plans sit right below. It states no new fact about what a plan includes.
    example_note = 'いずれも料金プランで制作したものではありません。プランごとの内容は、下の料金プランをご覧ください。'
    check('launch-lp: the examples say they were not made on a plan, in one readable line above the plans', texts(launch.locator('#examples .example-note')) == [example_note] and launch.locator('#examples .example-note').evaluate('(e) => parseFloat(getComputedStyle(e).fontSize) >= 14 && e.getBoundingClientRect().top > document.querySelector("#examples .example-grid").getBoundingClientRect().bottom && e.getBoundingClientRect().bottom < document.querySelector("#price").getBoundingClientRect().top + 1'))
    # The section sits right under the first view (it was at 56% of the page), and stays apart from the reasons.
    mvp_order = mvp.evaluate('() => [...document.querySelectorAll("main > section")].map((s) => s.id)')
    check(f'mvp: the examples come right after the first view and apart from the reasons: {mvp_order}', mvp_order[:3] == ['top', 'examples', 'services'] and mvp_order.index('reasons') - mvp_order.index('examples') >= 2)
    # Clicks on the examples are counted by name, so a day with no enquiry can be read as no visit or no click.
    check('examples: each public-site link has its own click name', [a.get_attribute('data-cta') for a in launch.locator('#examples a').all()] == ['launch-lp-example-' + p['id'] for p in owned] and [a.get_attribute('data-cta') for a in mvp.locator('#examples a').all()] == ['mvp-example-' + p['id'] for p in owned])
    check('mvp: four own services with the company site\'s names, tags and descriptions', cards(mvp, '#examples a.owned-card', ['.tag', '.name', '.desc']) == [(p['url'], p['tag'], p['name'], p['description']) for p in owned])
    shown_cases = [(c.locator('.tag').text_content().strip() if c.locator('.tag').count() else None, c.locator('h3').text_content().strip(), c.locator('p').text_content().strip(), c.evaluate('(e) => e.children.length')) for c in mvp.locator('#examples .case-card').all()]
    check('mvp: the cases are the company site\'s large cards, word for word, with nothing added', shown_cases == [(c['industry'], c['title'], c['summary'], 3 if c['industry'] else 2) for c in featured])
    case_note = '企業名は非公開で掲載しています。'
    check('mvp: the cases note is the company site\'s sentence', texts(mvp.locator('#examples .note')) == [case_note] and f"note: '{case_note}'" in (root / 'src/lib/corp/content.ts').read_text(encoding='utf-8'))
    inside = '(sel) => [...document.querySelectorAll(sel)].flatMap((card) => { const c = card.getBoundingClientRect(); return [card, ...card.querySelectorAll("*")].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > Math.min(c.right, innerWidth) + 1 || r.left < Math.max(c.left, 0) - 1 || r.bottom > c.bottom + 1 || e.scrollWidth > e.clientWidth + 1); }).map((e) => e.tagName + ":" + e.textContent.trim().slice(0, 10)); }).slice(0, 5)'
    rows = '(sel) => new Set([...document.querySelectorAll(sel)].map((e) => Math.round(e.getBoundingClientRect().top))).size'
    columns_of = '(sel) => new Set([...document.querySelectorAll(sel)].map((e) => Math.round(e.getBoundingClientRect().left))).size'
    for name, lp_page in [('launch-lp', launch), ('mvp', mvp)]:
        example_text = lp_page.locator('#examples').text_content()
        found = [w for w in PERSONAL + ['Fanstok', '業務委託', '体制', '担当範囲', '稼働', 'お客様の声', 'お客さまの声', '選ばれ', '導入実績', 'ゼロから', '一貫して', '新規開発', '開発しました', '構築しました', 'ドル'] if w in example_text]
        check(f'{name}: the examples carry no personal, team or customer-voice wording: {found}', not found)
        links = lp_page.locator('#examples a').all()
        check(f'{name}: each example opens the public site in a new tab', len(links) == 4 and all(a.get_attribute('target') == '_blank' and set((a.get_attribute('rel') or '').split()) == {'noopener', 'external'} for a in links))
        for shot in lp_page.locator('#examples img').all():
            shot.scroll_into_view_if_needed()
        lp_page.wait_for_function('[...document.querySelectorAll("#examples img")].every((i) => i.complete && i.naturalWidth > 0)', timeout=15000)
        check(f'{name}: four example pictures load and each has its own alt', len(set(i.get_attribute('alt') for i in lp_page.locator('#examples img').all())) == 4 and all(i.get_attribute('alt') for i in lp_page.locator('#examples img').all()))
    for width in [320, 360, 390]:
        launch.set_viewport_size({'width': width, 'height': 844})
        mvp.set_viewport_size({'width': width, 'height': 844})
        launch.wait_for_timeout(200)
        spilled = launch.evaluate(inside, '#examples .example-card')
        check(f'launch-lp {width}: four examples sit two by two with their text inside: {spilled}', not spilled and launch.evaluate(columns_of, '#examples .example-grid > li') == 2 and launch.evaluate(rows, '#examples .example-grid > li') == 2)
        check(f'launch-lp {width}: the examples heading breaks only between its two phrases', launch.locator('#examples h2 span').evaluate_all('(parts) => parts.length === 2 && parts.every((p) => { const r = document.createRange(); r.selectNodeContents(p); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size === 1; })'))
        check(f'launch-lp {width}: the examples note breaks only between its phrases', launch.locator('#examples .example-note span').evaluate_all('(parts) => parts.length === 4 && parts.every((p) => { const r = document.createRange(); r.selectNodeContents(p); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size === 1; })'))
        spilled = mvp.evaluate(inside, '#examples .owned-card, #examples .case-card')
        check(f'mvp {width}: the examples keep their text inside and the page does not scroll sideways: {spilled}', not spilled and mvp.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    mvp.set_viewport_size({'width': 390, 'height': 844})
    mvp.screenshot(path=str(out / 'mvp-mobile.png'), full_page=True)
    small_text = '() => [...document.querySelectorAll("body *")].filter((e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(cs.fontSize) < 12; }).map((e) => e.tagName + "." + e.className.toString().split(" ")[0] + ":" + e.textContent.trim().slice(0, 10)).slice(0, 5)'
    for width in [320, 360, 390]:
        launch.set_viewport_size({'width': width, 'height': 844})
        launch.wait_for_timeout(200)
        small = launch.evaluate(small_text)
        check(f'launch-lp {width}: no text under 12px: {small}', not small)
        wide = launch.evaluate('() => [...document.querySelectorAll("main h1, main h2, main h3, main p, main li, main article, main .hero-badges span")].filter((n) => { const r = n.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1); }).map((n) => n.tagName + "." + n.className.toString().split(" ")[0] + ":" + n.textContent.trim().slice(0, 10)).slice(0, 5)')
        check(f'launch-lp {width}: nothing runs past the screen: {wide}', not wide and launch.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    launch.set_viewport_size({'width': 390, 'height': 844})
    # A jump to a section must not leave its heading under the floating header (found on #examples, 2026-12-03).
    under_header = "(ids) => ids.filter((id) => { const target = document.getElementById(id); target.scrollIntoView({ behavior: 'instant', block: 'start' }); const head = target.querySelector('.section-heading, h2') || target; return head.getBoundingClientRect().top < document.querySelector('.lp-header').getBoundingClientRect().bottom - 1; })"
    jump_ids = ['examples', 'price', 'flow', 'faq', 'contact']
    hidden = launch.evaluate(under_header, jump_ids)
    check(f'launch-lp 390: a jump to a section stops below the header: {hidden}', not hidden)
    launch.evaluate('window.scrollTo(0, 0)')
    launch.screenshot(path=str(out / 'launch-lp-mobile.png'), full_page=True)

    # Guide: prices and scope are quoted from the mvp page, so a change there must fail here until the guide follows.
    guide_facts = json.loads((root / 'src/lib/corp/guides/mvp-cost-facts.json').read_text(encoding='utf-8'))
    guide_copy = json.loads((root / 'src/lib/corp/guides/mvp-cost-copy.json').read_text(encoding='utf-8'))
    tables = ['plans', 'days', 'included', 'addons']
    flat = re.sub(r'\s+', '', mvp_text)
    stale = [v for k in tables + ['milestones'] for row in guide_facts[k] for v in row.values() if re.sub(r'\s+', '', v) not in flat]
    check(f'guide: every quoted fact is still on the mvp page: {stale}', not stale)
    check('guide: llms.txt lists the guide', 'https://lanespire.com/guides/mvp-development-cost' in llms)
    guide = lp.new_page()
    guide_errors = []
    guide.on('pageerror', lambda e: guide_errors.append(str(e)))
    guide.goto(base + '/guides/mvp-development-cost', wait_until='networkidle')
    check('guide: title and description come from the copy', guide.title() == guide_copy['title'] and guide.locator('meta[name="description"]').get_attribute('content') == guide_copy['description'])
    check('guide: canonical and no noindex', guide.locator('link[rel="canonical"]').get_attribute('href') == 'https://lanespire.com/guides/mvp-development-cost' and guide.locator('meta[name="robots"]').count() == 0)
    check('guide: one h1', texts(guide.locator('h1')) == ['MVP開発の費用と期間'])
    check('guide: sections follow the copy', texts(guide.locator('main h2')) == [s['heading'] for s in guide_copy['sections']] + ['よくある質問'])
    check('guide: conclusions follow the copy', texts(guide.locator('main .conclusion')) == [s['lead'] for s in guide_copy['sections']])
    check('guide: table rows follow the facts', [guide.locator(f'table.{name} tbody tr').count() for name in tables] == [len(guide_facts[name]) for name in tables])
    # Owner, 2026-12-02 (D-173): every price is before tax and the 7 days count from the kickoff. The mvp page marks only Lite until it follows.
    tax = guide_facts['confirmed']['tax']
    check('guide: prices as on the service page, each plan marked before tax', texts(guide.locator('table.plans .price')) == [p['price'] if tax in p['price'] else p['price'] + tax for p in guide_facts['plans']] and texts(guide.locator('table.addons .price')) == [a['price'] for a in guide_facts['addons']])
    check('guide: the add-on price column is marked before tax', texts(guide.locator('table.addons thead th')) == ['足したいこと', '料金' + tax])
    graph = json.loads(guide.locator('script[type="application/ld+json"]').first.text_content())['@graph']
    marked = [(q['name'], q['acceptedAnswer']['text']) for n in graph if n['@type'] == 'FAQPage' for q in n['mainEntity']]
    check('guide: FAQ markup equals the visible FAQ', marked == list(zip(texts(guide.locator('#faq h3')), texts(guide.locator('#faq .qa p')))) == [(i['q'], i['a']) for i in guide_copy['faq']])
    check('guide: both consult buttons lead to the mvp form', [a.get_attribute('href') for a in guide.locator('a[data-cta]').all()] == ['https://mvp.lanespire.com/#cta'] * 2)
    guide_text = guide.locator('main').text_content()
    found = [w for w in PERSONAL + ['業務委託', '体制', '再委託', '直接契約', '同じチーム'] if w in guide_text]
    check(f'guide: no personal or team wording: {found}', not found)
    check('guide: the 7 days start at the kickoff, not at the contract', texts(guide.locator('.flow .when'))[0] == guide_facts['confirmed']['start'] and '契約時' not in guide_text and '契約から' not in guide_text)
    untaxed = [t for t in texts(guide.locator('main .answer, main .summary li, main .conclusion, main section p, #faq .qa p')) if '¥' in t and '税抜' not in t]
    check(f'guide: every sentence with a price says before tax: {untaxed}', not untaxed)
    for width in [320, 360, 390]:
        guide.set_viewport_size({'width': width, 'height': 844})
        guide.wait_for_timeout(200)
        wide_nodes = guide.evaluate('() => [...document.querySelectorAll("main table, main .box, main figure, main h1, main h2, main h3, main p, main li, main td, main th")].filter((n) => { const r = n.getBoundingClientRect(); const head = n.closest("thead"); if (head && head.getBoundingClientRect().height <= 1) return false; return r.right > innerWidth + 1 || r.left < -1 || n.scrollWidth > n.clientWidth + 1; }).map((n) => n.tagName + "." + n.className + ":" + n.textContent.trim().slice(0, 12)).slice(0, 5)')
        check(f'guide {width}: nothing needs sideways scrolling: {wide_nodes}', not wide_nodes)
    guide.set_viewport_size({'width': 390, 'height': 844})
    check('guide 390: body text is at least 16px', guide.locator('main section p').evaluate_all('(ps) => ps.every((p) => parseFloat(getComputedStyle(p).fontSize) >= 16)'))
    guide.screenshot(path=str(out / 'guide-mobile.png'), full_page=True)
    screens = guide.evaluate('document.documentElement.scrollHeight / innerHeight')
    check(f'guide 390: at most 13 screens long ({screens:.1f})', screens <= 13)
    split_names = guide.evaluate('() => { const out = []; const walk = document.createTreeWalker(document.querySelector("main"), NodeFilter.SHOW_TEXT); for (let n = walk.nextNode(); n; n = walk.nextNode()) for (const name of ["MVP検証 Lite", "Google Meet", "最短7日"]) for (let i = n.data.indexOf(name); i >= 0; i = n.data.indexOf(name, i + 1)) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + name.length); if (r.getClientRects().length > 1) out.push(n.data.slice(Math.max(0, i - 6), i + name.length)); } return out; }')
    check(f'guide 390: product names stay on one line: {split_names}', not split_names)
    check('guide: zero uncaught JavaScript errors', not guide_errors)
    lp.close()
    desk = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='ja-JP')
    guide = desk.new_page()
    guide.goto(base + '/guides/mvp-development-cost', wait_until='networkidle')
    check('guide 1440: readable column width', 600 <= guide.locator('main .wrap').evaluate('(e) => e.getBoundingClientRect().width') <= 760)
    check('guide 1440: the three plans sit in one table', guide.locator('table.plans thead').evaluate('(e) => e.getBoundingClientRect().height > 20'))
    check('guide 1440: each plan name and price stays on one line', guide.locator('table.plans tbody th, table.plans .price').evaluate_all('(cells) => cells.every((c) => { const r = document.createRange(); r.selectNodeContents(c); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size === 1; })'))
    guide.screenshot(path=str(out / 'guide-desktop.png'), full_page=True)
    wide_mvp = desk.new_page()
    wide_mvp.goto(base + '/mvp.html', wait_until='networkidle')
    check('mvp 1440: the consult checks break only between phrases', wide_mvp.locator('.checks .check-part').evaluate_all('(parts) => parts.length === 7 && parts.every((p) => { const r = document.createRange(); r.selectNodeContents(p); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size === 1; })'))
    check('mvp 1440: four services and four cases each sit in one row', [wide_mvp.evaluate(rows, s) for s in ['#examples .owned > li', '#examples .cases > li']] == [1, 1] and not wide_mvp.evaluate(inside, '#examples .owned-card, #examples .case-card'))
    for width in [1041, 1280, 1440]:
        wide_mvp.set_viewport_size({'width': width, 'height': 900})
        wide_mvp.wait_for_timeout(200)
        wrapped = wide_mvp.evaluate('() => { const one = (e) => { const r = document.createRange(); r.selectNodeContents(e); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size <= 1; }; const inner = document.querySelector(".mvp-header__inner").getBoundingClientRect(); return [...document.querySelectorAll(".mvp-header__name, .mvp-header__service, .mvp-header__nav a, .mvp-header__contact span")].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (!one(e) || r.right > inner.right + 1 || r.left < inner.left - 1); }).map((e) => e.textContent.trim()); }')
        check(f'mvp {width}: the header menu stays on one line inside the header: {wrapped}', not wrapped and wide_mvp.locator('.mvp-header__nav a').count() == 3 and wide_mvp.evaluate(rows, '.mvp-header__nav a') == 1 and wide_mvp.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
    covered = wide_mvp.evaluate("(ids) => ids.filter((id) => { const target = document.getElementById(id); target.scrollIntoView({ behavior: 'instant', block: 'start' }); return target.querySelector('h2').getBoundingClientRect().top < document.querySelector('.mvp-header').getBoundingClientRect().bottom - 1; })", ['reasons', 'services', 'process', 'start-small'])
    check(f'mvp 1440: a jump from the menu stops with the heading below the header: {covered}', not covered)
    wide_mvp.evaluate('window.scrollTo(0, 0)')
    wide_mvp.screenshot(path=str(out / 'mvp-desktop.png'), full_page=True)
    wide_launch = desk.new_page()
    wide_launch.goto(base + '/launch-lp.html', wait_until='networkidle')
    for width in [821, 1024, 1440]:
        wide_launch.set_viewport_size({'width': width, 'height': 900})
        wide_launch.wait_for_timeout(200)
        small = wide_launch.evaluate(small_text)
        check(f'launch-lp {width}: no text under 12px: {small}', not small)
        columns = wide_launch.evaluate('() => [".benefit-card", ".plan-card", ".flow-grid article"].map((s) => new Set([...document.querySelectorAll(s)].map((e) => Math.round(e.getBoundingClientRect().left))).size)')
        check(f'launch-lp {width}: three points, three plans and five steps each stay side by side: {columns}', columns == [3, 3, 5])
        spilled = wide_launch.evaluate('() => [...document.querySelectorAll(".benefit-card p, .plan-card li, .flow-grid h3, .flow-grid p, .support-option h3, .support-price > p, .support-price li")].filter((e) => { const r = e.getBoundingClientRect(); if (!r.width) return false; const c = e.closest("article, .support-option").getBoundingClientRect(); return r.right > c.right + 1 || r.left < c.left - 1 || r.bottom > c.bottom + 1 || e.scrollWidth > e.clientWidth + 1; }).map((e) => e.textContent.trim().slice(0, 10)).slice(0, 5)')
        check(f'launch-lp {width}: card text stays inside its card: {spilled}', not spilled and wide_launch.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'))
        spilled = wide_launch.evaluate(inside, '#examples .example-card')
        check(f'launch-lp {width}: four examples sit two by two with their text inside: {spilled}', not spilled and wide_launch.evaluate(columns_of, '#examples .example-grid > li') == 2 and wide_launch.evaluate(rows, '#examples .example-grid > li') == 2)
    hidden = wide_launch.evaluate(under_header, jump_ids)
    check(f'launch-lp 1440: a jump to a section stops below the header: {hidden}', not hidden)
    wide_launch.evaluate('window.scrollTo(0, 0)')
    wide_launch.screenshot(path=str(out / 'launch-lp-desktop.png'), full_page=True)
    desk.close()
    check('guide: the copy is the reviewed manuscript, not the interim draft', not guide_copy.get('draft'))
    browser.close()
print(f'PASS: {len(results)} checks. No actual contact submissions.')
