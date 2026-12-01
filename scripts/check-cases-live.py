"""Compare a deployed top page with the reviewed case texts and make sure personal detail is not served.

Usage: python3 scripts/check-cases-live.py <cases.md> <base-url> [<cases-site-copy.md>]
Checks, on the rendered HTML, the page scripts and llms.txt: every case line shown is verbatim in
the manuscript or in the reviewed site copy; no team size, role, engagement or working-hours
wording is present; no per-case page exists; no separate result lines are shown.
"""
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent.parent
source = Path(sys.argv[1]).read_text(encoding='utf-8') + ''.join(Path(extra).read_text(encoding='utf-8') for extra in sys.argv[3:])
base = sys.argv[2].rstrip('/')
cases = json.loads((root / 'src/lib/corp/cases.json').read_text(encoding='utf-8'))
plan = json.loads((root / 'src/lib/corp/cases-plan.json').read_text(encoding='utf-8'))
PERSONAL = ['参画', '個人事業主', '請負', '副業', 'チームリーダー', '採用面談', 'フルリモート', '習得', '時間ほど', '本人は', '私は', '開発1名', '全体4名', '全体6名', '全体8名']
HEADERS = {'User-Agent': 'Mozilla/5.0 (case manuscript check)'}
# A link to a per-case page; the artwork lives under /corporate/cases/ and is not one.
CASE_LINK = re.compile(r'lanespire\.com/cases/|["\'(=]/cases/')


def fetch(path):
    return urllib.request.urlopen(urllib.request.Request(base + path, headers=HEADERS), timeout=30).read().decode('utf-8', errors='ignore')


def status(path):
    try:
        return urllib.request.urlopen(urllib.request.Request(base + path, headers=HEADERS), timeout=30).status
    except urllib.error.HTTPError as error:
        return error.code


failures = 0
markup = fetch('/')
visible = re.sub(r'<(script|style|svg|noscript)\b[\s\S]*?</\1>', '', markup)
lines = {line.strip() for line in html.unescape(re.sub(r'<[^>]+>', '\n', visible)).split('\n')}
manuscript = re.sub(r'\s+', '', source)
for case in cases:
    chips = case['tech'][:5 if case['featured'] else 3]
    shown = [case['title'], *([case['summary']] if case['summary'] else []), *([case['point']] if case['point'] else []), *([case['industry']] if case['industry'] else []), *chips]
    missing = [unit for unit in shown if unit not in lines]
    invented = [unit for unit in shown if re.sub(r'\s+', '', unit) not in manuscript]
    failures += len(missing) + len(invented)
    print(f"{case['slug']}: {len(shown)} lines shown, {len(missing)} missing on the page, {len(invented)} not in the manuscript")
scripts = ''.join(fetch('/' + path.lstrip('./')) for path in sorted(set(re.findall(r'(?:href|src)="\.?/?(_app/immutable/[^"]+\.js)"', markup))))
for name, text in [('page', '\n'.join(lines)), ('scripts', scripts), ('llms.txt', fetch('/llms.txt')), ('sitemap.xml', fetch('/sitemap.xml'))]:
    found = [word for word in PERSONAL if word in text] + CASE_LINK.findall(text)
    failures += len(found)
    print(f'personal detail or case-page links in {name}:', found or 'none')
for case in cases:
    code = status('/cases/' + case['slug'])
    failures += code != 404
    print(f"/cases/{case['slug']}: {code}")
section = re.search(r'id="cases"[\s\S]*?(?=<section\b)', visible)
years = re.findall(r'(?:19|20)\d\d年', html.unescape(re.sub(r'<[^>]+>', ' ', section.group(0))) if section else '?')
failures += len(years) + (section is None)
print('engagement periods in the cases section:', years or 'none')
section_text = html.unescape(re.sub(r'<[^>]+>', '\n', section.group(0))) if section else ''
section_lines = {line.strip() for line in section_text.split('\n')}
lead_problems = [] if not plan['lead'] else [problem for problem, bad in [('not on the page', plan['lead'] not in section_lines), ('not in the site copy', len(sys.argv) > 3 and re.sub(r'\s+', '', plan['lead']) not in manuscript)] if bad]
failures += len(lead_problems)
print('lead of the cases section:', plan['lead'] or '(none planned)', lead_problems or 'as planned')
whole = [word for word in ['ドル', 'ゼロから', '一貫して設計', '新規開発からリリースまで'] if word in section_text]
failures += len(whole)
print('wording that reads as a whole project contracted directly, in the cases section:', whole or 'none')
old_results = len(re.findall(r'class="results', section.group(0))) if section else 0
failures += old_results
print('separate result lists in the cases section:', old_results or 'none')
print('RESULT:', 'only company-level case facts are served' if not failures else f'{failures} problems')
sys.exit(1 if failures else 0)
