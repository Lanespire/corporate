"""Take the company-level facts of each case from the reviewed manuscript into src/lib/corp/cases.json.

The manuscript is written as the representative's own work history. The corporate site shows only
what describes the system and its outcome (owner, 2026-11-30: personal detail belongs in a personal
portfolio, not on the company page): title, industry, technology, one sentence about the system
and up to two result sentences, all copied verbatim. Team size, role, form of engagement, working
hours, the period of the engagement and the "what I did" narrative are never written to the site
data, so they cannot reach the page or its scripts.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
raw = Path(sys.argv[1]).read_bytes()
source = raw.decode('utf-8')
# Display order on the site (Boss, 2026-11-28): recent work first. The first FEATURED are the large cards.
SLUGS = [
    ('AI対話', 'real-estate-ai'),
    ('研修', 'ai-training'),
    ('媒体更新', 'media-ops'),
    ('顧客管理', 'sales-crm'),
    ('日報', 'daily-report'),
    ('シングルサインオン', 'sso'),
]
FEATURED = 4
EDITS = json.loads((root / 'scripts/case-site-edits.json').read_text(encoding='utf-8'))
applied = []


def edited(kind, text):
    if text in EDITS[kind]:
        applied.append(text)
        return EDITS[kind][text]
    return text

TABLE = '項目表'
SKIPPED = {'相談'}
FORBIDDEN = ['受託', '不明', '職務経歴書', '契約の形', 'ボリューム']
# A sentence with one of these is about the person's engagement, not about the system; it is not shown.
PERSONAL = ['参画', '個人事業主', '業務委託', '請負', '副業', 'チームリーダー', '採用', 'フルリモート', '習得', '私', '稼働', '時間ほど', '名、', '名です', '名で']
BULLET = re.compile(r'^- +(.+)$')
NUMBER = re.compile(r'^\d+\. +(.+)$')
ROW = re.compile(r'^\| *([^|]+?) *\| *([^|]+?) *\|$')

for word in FORBIDDEN:
    if word in source:
        raise SystemExit(f'The manuscript contains "{word}", which must not be published. Nothing was written.')


def blocks_of(text):
    blocks = []
    for line in (line.strip() for line in text.split('\n')):
        if not line:
            continue
        bullet, number = BULLET.match(line), NUMBER.match(line)
        kind = 'ul' if bullet else 'ol' if number else 'p'
        if kind == 'p':
            blocks.append({'t': 'p', 'text': line})
        elif blocks and blocks[-1]['t'] == kind:
            blocks[-1]['items'].append((bullet or number).group(1))
        else:
            blocks.append({'t': kind, 'items': [(bullet or number).group(1)]})
    return blocks


def sentences(blocks):
    text = ''.join(block['text'] for block in blocks if block['t'] == 'p')
    return [part + '。' for part in text.split('。') if part.strip()]


cases = []
for block in re.split(r'^## ', source, flags=re.M)[1:]:
    title, _, body = block.partition('\n')
    title = title.strip()
    match = next((s for s in SLUGS if s[0] in title), None)
    if match is None:
        raise SystemExit(f'Unknown case in the manuscript: {title}')
    meta, tech, sections = [], [], []
    for part in re.split(r'^### ', body, flags=re.M)[1:]:
        heading, _, text = part.partition('\n')
        heading = heading.strip()
        if heading == TABLE:
            for key, value in (row.groups() for row in map(ROW.match, text.split('\n')) if row):
                if key == '項目' or set(key) <= {'-', ' '}:
                    continue
                if key == '技術':
                    tech = [item.strip() for item in value.split('、')]
                else:
                    meta.append({'k': key, 'v': edited('meta', value)})
        elif heading not in SKIPPED:
            sections.append({'h': edited('heading', heading), 'blocks': blocks_of(text)})
    if not sections or not tech or not meta:
        raise SystemExit(f'Incomplete case: {title}')
    cases.append(
        {
            'slug': match[1],
            'title': title,
            'featured': False,
            'meta': meta,
            'tech': tech,
            'summary': sentences(sections[0]['blocks'])[0],
            'results': sentences(sections[-1]['blocks'])[:2],
            'sections': sections,
        }
    )
order = [s[1] for s in SLUGS]
if sorted(c['slug'] for c in cases) != sorted(order):
    raise SystemExit(f'Expected exactly these cases: {order}, found: {[c["slug"] for c in cases]}')
manuscript_order = [c['slug'] for c in cases]

# Self-check: every text unit of the manuscript, read a second way, must equal what was written.
expected, skipping = [], False
for line in (line.strip() for line in source.split('\n')):
    if not line or line.startswith('# '):
        continue
    if line.startswith('## '):
        expected.append(line[3:].strip())
        skipping = False
    elif line.startswith('### '):
        heading = line[4:].strip()
        skipping = heading in SKIPPED
        if heading != TABLE and not skipping:
            expected.append(heading)
    elif skipping:
        continue
    elif line.startswith('|'):
        row = ROW.match(line)
        if row and row.group(1) != '項目' and not set(row.group(1)) <= {'-', ' '}:
            expected.append(row.group(2))
    else:
        expected.append(re.sub(r'^(- +|\d+\. +)', '', line))
site_edits = {**EDITS['meta'], **EDITS['heading']}
expected = [site_edits.get(unit, unit) for unit in expected]
written = []
for case in cases:
    written.append(case['title'])
    written.extend(row['v'] for row in case['meta'])
    written.append('、'.join(case['tech']))
    for section in case['sections']:
        written.append(section['h'])
        for item in section['blocks']:
            written.extend([item['text']] if item['t'] == 'p' else item['items'])
if expected != written:
    missing = [unit for unit in expected if unit not in written]
    extra = [unit for unit in written if unit not in expected]
    raise SystemExit(f'Self-check failed. Missing: {missing[:3]} Extra: {extra[:3]}')
for case in cases:
    body = ''.join(''.join([b['text']] if b['t'] == 'p' else b['items']) for s in case['sections'] for b in s['blocks'])
    for sentence in [case['summary'], *case['results']]:
        if sentence not in body:
            raise SystemExit(f'Card sentence is not in the manuscript: {sentence}')

def company_level(sentence):
    return not any(word in sentence for word in PERSONAL)


cases.sort(key=lambda case: order.index(case['slug']))
site, withheld = [], []
for position, case in enumerate(cases):
    meta = {row['k']: row['v'] for row in case['meta']}
    first = sentences(case['sections'][0]['blocks'])
    outcome = sentences(case['sections'][-1]['blocks'])
    summary = first[0] if first and company_level(first[0]) else None
    results = [sentence for sentence in outcome if company_level(sentence)][:2]
    if summary is None:
        withheld.append(f"{case['slug']}: no opening sentence shown")
    site.append(
        {
            'slug': case['slug'],
            'title': case['title'],
            'featured': position < FEATURED,
            'industry': meta.get('業種'),
            'tech': case['tech'],
            'summary': summary,
            'results': results,
        }
    )

text = json.dumps(site, ensure_ascii=False, indent='\t') + '\n'
for word in PERSONAL + FORBIDDEN:
    if word in text:
        raise SystemExit(f'The site data would contain "{word}". Nothing was written.')
if re.search(r'(19|20)\d\d年', text):
    raise SystemExit('The site data would contain a year (the period of an engagement). Nothing was written.')
(root / 'src/lib/corp/cases.json').write_text(text, encoding='utf-8')
print(f'{len(site)} cases read ({len(written)} text units parsed and checked against the manuscript).')
print('written to the site per case: title, industry, technology, one opening sentence, up to two result sentences.')
print('not written: team size, role, form of engagement, working hours, period, the narrative sections.', withheld)
print('manuscript sha256:', hashlib.sha256(raw).hexdigest()[:16])
print('order on the site:', ' > '.join(order), f'(the manuscript has: {" > ".join(manuscript_order)})')
print(f'site-side edits applied: {len(applied)}', applied or '(none left: empty scripts/case-site-edits.json)')
