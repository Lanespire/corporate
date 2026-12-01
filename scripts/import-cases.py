"""Take the company-level facts of each case into src/lib/corp/cases.json.

Usage: python3 -I scripts/import-cases.py <cases.md> [<cases-site-copy.md>] [--check] [--plan=<plan.json>]

The manuscript (cases.md) is written as the representative's own work history. The corporate site
shows only what kind of project it was and which technology it used (owner, 2026-11-30: no feel of
individually contracted work; personal detail belongs in a personal portfolio). Per case the site
data holds: title, industry, technology, one sentence that says what the system is, and for the
large cards one optional second sentence (a point of the build or an outcome). Team size, role,
form of engagement, working hours, the period and the "what I did" narrative are never written.

The sentences come from the reviewed site copy (cases-site-copy.md, written in the company's
voice) when it is given; without it, only the opening sentence of the manuscript is taken, verbatim.
--check runs every check and prints the result without writing the file.

Which cases are shown, in which order, how many of them are large cards, and the lead sentence of
the section are data: src/lib/corp/cases-plan.json. A case of the manuscript that the plan does not
name is not written. --plan=<file> tries another plan and is accepted only together with --check.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
paths = [arg for arg in sys.argv[1:] if not arg.startswith('--')]
CHECK_ONLY = '--check' in sys.argv
raw = Path(paths[0]).read_bytes()
copy_raw = Path(paths[1]).read_bytes() if len(paths) > 1 else None
source = raw.decode('utf-8')
# How a title of the manuscript names a case. The order on the site and the number of large cards are in the plan.
SLUGS = [
    ('AI対話', 'real-estate-ai'),
    ('研修', 'ai-training'),
    ('媒体更新', 'media-ops'),
    ('顧客管理', 'sales-crm'),
    ('日報', 'daily-report'),
    ('シングルサインオン', 'sso'),
]
plan_argument = next((arg.split('=', 1)[1] for arg in sys.argv[1:] if arg.startswith('--plan=')), None)
if plan_argument and not CHECK_ONLY:
    raise SystemExit('--plan tries another plan and needs --check. To apply a plan, edit src/lib/corp/cases-plan.json.')
PLAN = json.loads(Path(plan_argument or root / 'src/lib/corp/cases-plan.json').read_text(encoding='utf-8'))
order, FEATURED, LEAD = PLAN['order'], PLAN['featured'], PLAN['lead']
known = [slug for _, slug in SLUGS]
if not order or len(set(order)) != len(order) or [slug for slug in order if slug not in known] or not 1 <= FEATURED <= len(order):
    raise SystemExit(f'The plan must name known cases once each, with at least one large card: {order}, featured {FEATURED}')
# The agreed form of a case (DESIGN.md section 13): characters per sentence, and for both together.
SUMMARY_LENGTH = (40, 70)
POINT_LENGTH = (30, 50)
# Both sentences at their longest (the reviewed copy is held to the two ranges above; 2026-12-01).
TOTAL_LENGTH = SUMMARY_LENGTH[1] + POINT_LENGTH[1]
TITLE_LENGTH = (8, 26)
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
manuscript_order = [c['slug'] for c in cases]
if len(set(manuscript_order)) != len(manuscript_order) or [slug for slug in order if slug not in manuscript_order]:
    raise SystemExit(f'The manuscript must hold every planned case once: {order}, found: {manuscript_order}')
left_out = [slug for slug in manuscript_order if slug not in order]

# Self-check: every text unit of the manuscript, read a second way, must equal what was written.
# Lines above the first heading are a note about the file itself (for example that it is an internal record), not case text.
expected, skipping = [], False
for line in (line.strip() for line in source[re.search(r'^#', source, flags=re.M).start():].split('\n')):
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


def site_copy(text):
    """Read title, 説明 (what the system is) and 要点 (optional second sentence) per case from the site copy."""
    found = {}
    for block in re.split(r'^### ', text, flags=re.M)[1:]:
        heading, _, body = block.partition('\n')
        # A heading may end with a note in full-width brackets (for example how the title was changed); the note is not part of the title.
        title = re.sub(r'（[^）]*）$', '', re.sub(r'^\d+\. *', '', heading.strip())).strip()
        match = next((s for s in SLUGS if s[0] in title), None)
        if match is None:
            raise SystemExit(f'Unknown case in the site copy: {title}')
        body = body.split('\n## ')[0]
        lines = [line.strip() for line in body.split('\n')]
        fields = {}
        for index, line in enumerate(lines):
            label = re.fullmatch(r'(説明|要点) (\d+)字(?:（[^）]*）)?', line)
            if not label:
                continue
            sentence = next((later for later in lines[index + 1:] if later), '')
            if sentence.startswith('- ') or len(sentence) != int(label.group(2)):
                raise SystemExit(f'{title}: the {label.group(1)} line does not have the stated {label.group(2)} characters: {sentence}')
            if label.group(1) in fields:
                raise SystemExit(f'{title}: two {label.group(1)} lines')
            fields[label.group(1)] = sentence
        if '説明' not in fields:
            raise SystemExit(f'{title}: the site copy has no 説明 line')
        found[match[1]] = {'title': title, 'summary': fields['説明'], 'point': fields.get('要点')}
    if [slug for slug in order if slug not in found]:
        raise SystemExit(f'The site copy must hold every planned case: {order}, found: {sorted(found)}')
    return found


def within(text, limits):
    return limits[0] <= len(text) <= limits[1]


copy = site_copy(copy_raw.decode('utf-8')) if copy_raw else None
# The lead of the section is one of the reviewed sentences of the site copy, taken whole.
if copy_raw and LEAD and LEAD not in [line.strip() for line in copy_raw.decode('utf-8').split('\n')]:
    raise SystemExit(f'The lead of the plan is not a line of the site copy: {LEAD}')
cases = sorted((case for case in cases if case['slug'] in order), key=lambda case: order.index(case['slug']))
site, withheld = [], []
for position, case in enumerate(cases):
    meta = {row['k']: row['v'] for row in case['meta']}
    featured = position < FEATURED
    title, point = case['title'], None
    if copy:
        entry = copy[case['slug']]
        title, summary = entry['title'], entry['summary']
        point = entry['point'] if featured else None
        if entry['point'] and not featured:
            withheld.append(f"{case['slug']}: second sentence not shown on a row")
        if not within(summary, SUMMARY_LENGTH) or (point and not within(point, POINT_LENGTH)) or len(summary) + len(point or '') > TOTAL_LENGTH:
            raise SystemExit(f"{case['slug']}: sentence length outside the agreed form ({len(summary)} + {len(point or '')} characters)")
        if not within(title, TITLE_LENGTH):
            raise SystemExit(f"{case['slug']}: title length outside the agreed form ({len(title)} characters): {title}")
    else:
        first = sentences(case['sections'][0]['blocks'])
        summary = first[0] if first and company_level(first[0]) else None
        if summary is None:
            withheld.append(f"{case['slug']}: no opening sentence shown")
    site.append(
        {
            'slug': case['slug'],
            'title': title,
            'featured': featured,
            'industry': meta.get('業種'),
            'tech': case['tech'],
            'summary': summary,
            'point': point,
        }
    )

text = json.dumps(site, ensure_ascii=False, indent='\t') + '\n'
for word in PERSONAL + FORBIDDEN:
    if word in text + LEAD:
        raise SystemExit(f'The site data would contain "{word}". Nothing was written.')
if re.search(r'(19|20)\d\d年', text + LEAD):
    raise SystemExit('The site data would contain a year (the period of an engagement). Nothing was written.')
if CHECK_ONLY:
    print('--check: nothing written. The site data would be:')
    for case in site:
        print(f"  {case['slug']}: {'card' if case['featured'] else 'row'} | {case['title']} | {case['industry']} | {len(case['summary'] or '')} + {len(case['point'] or '')} characters")
else:
    (root / 'src/lib/corp/cases.json').write_text(text, encoding='utf-8')
print(f'{len(site)} cases read ({len(written)} text units parsed and checked against the manuscript).')
print('written to the site per case: title, industry, technology, one sentence about the system, one optional second sentence on the large cards.')
print('not written: team size, role, form of engagement, working hours, period, the narrative sections, separate result lines.', withheld)
print('manuscript sha256:', hashlib.sha256(raw).hexdigest()[:16])
print('sentences from:', f'the site copy, sha256 {hashlib.sha256(copy_raw).hexdigest()[:16]}' if copy_raw else 'the manuscript (opening sentence, verbatim)')
print('order on the site:', ' > '.join(order), f'(the manuscript has: {" > ".join(manuscript_order)})')
print(f'large cards: {FEATURED} of {len(order)}; in the manuscript but not shown: {left_out or "none"}')
print('lead of the section:', LEAD or '(none: the heading stands alone)', ('(a line of the site copy)' if copy_raw else '(not compared: no site copy given)') if LEAD else '')
print(f'site-side edits applied: {len(applied)}', applied or '(none left: empty scripts/case-site-edits.json)')
