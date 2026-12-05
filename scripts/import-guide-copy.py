"""Turn the reviewed manuscript of the MVP cost guide into site data. Stops when a number or a claim is not backed by the facts file."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

root = Path(__file__).resolve().parent.parent
facts_path = root / 'src/lib/corp/guides/mvp-cost-facts.json'
target = root / 'src/lib/corp/guides/mvp-cost-copy.json'
args = [a for a in sys.argv[1:] if not a.startswith('--')]
check_only = '--check' in sys.argv
if len(args) != 1:
    sys.exit('usage: import-guide-copy.py <guide-mvp-cost-copy.md> [--check] [--draft]')
raw = Path(args[0]).read_bytes()
# The service page writes the range with a hyphen; the guide shows it the way Japanese prose does.
text = raw.decode('utf-8').replace('2-4週間', '2〜4週間')
draft = '--draft' in sys.argv

blocks = {}
key = None
for line in text.splitlines():
    if line.startswith('## '):
        key = re.sub(r'[（(].*$', '', line[3:]).strip()
        blocks[key] = []
    elif key is not None:
        blocks[key].append(line)


def clean(value):
    return re.sub(r'\*\*|^[-・]\s*', '', value).strip()


def paragraphs(name):
    body = '\n'.join(blocks.get(name, []))
    return [clean(' '.join(part.split())) for part in re.split(r'\n\s*\n', body) if part.strip()]


def lines(name):
    return [clean(line) for line in blocks.get(name, []) if line.strip()]


def one(name):
    found = lines(name)
    if len(found) != 1:
        sys.exit(f'{name}: 1行で書く（いま {len(found)} 行）')
    return found[0]


faq = []
for line in blocks.get('FAQ', []):
    line = line.strip()
    if line.startswith('### '):
        faq.append({'q': re.sub(r'^Q[.．]\s*', '', line[4:].strip()), 'a': ''})
    elif line and faq:
        faq[-1]['a'] = (faq[-1]['a'] + ' ' + re.sub(r'^A[.．]\s*', '', line)).strip()
faq = [{'q': clean(item['q']), 'a': clean(item['a'])} for item in faq]

copy = {
    'manuscript': hashlib.sha256(raw).hexdigest()[:16],
    'title': one('title'),
    'description': one('description'),
    'answer': paragraphs('冒頭の答え'),
    'summary': lines('3行まとめ'),
    'sections': [],
    'fit': lines('S1 表：向いている段階'),
    'points': lines('S5 箇条書き'),
    'faq': faq,
    'closing': paragraphs('結び'),
    'button': one('ボタンの文言'),
}
for n in range(1, 6):
    copy['sections'].append({'id': f's{n}', 'heading': one(f'S{n} 見出し'), 'lead': one(f'S{n} 結論'), 'body': [] if n == 5 else paragraphs(f'S{n} 本文')})

problems = []
long = []


def limit(name, value, most):
    if not value:
        problems.append(f'{name}: 空')
    elif len(value) > most:
        long.append(f'{name}: {len(value)}字（1〜{most}字）: {value[:30]}')


limit('title', copy['title'], 40)
limit('description', copy['description'], 120)
limit('ボタンの文言', copy['button'], 16)
if len(copy['summary']) != 3:
    problems.append(f"3行まとめ: {len(copy['summary'])} 行（3行）")
if len(copy['fit']) != 3:
    problems.append(f"S1 表：向いている段階: {len(copy['fit'])} 行（3行）")
if len(copy['points']) != 3:
    problems.append(f"S5 箇条書き: {len(copy['points'])} 個（3個）")
if not 5 <= len(faq) <= 6 or any(not item['q'] or not item['a'] for item in faq):
    problems.append(f'FAQ: {len(faq)} 個（5〜6個、質問と答えの両方）')
for i, value in enumerate(copy['summary']):
    limit(f'3行まとめ {i + 1}', value, 30)
for i, value in enumerate(copy['fit']):
    limit(f'向いている段階 {i + 1}', value, 24)
for i, value in enumerate(copy['points']):
    limit(f'S5 箇条書き {i + 1}', value, 48)
if not 1 <= len(copy['answer']) <= 2 or not 1 <= len(copy['closing']) <= 2:
    problems.append('冒頭の答え・結び: 1〜2段落')
for section in copy['sections']:
    limit(f"{section['id']} 見出し", section['heading'], 28)
    limit(f"{section['id']} 結論", section['lead'], 70)
    if section['id'] != 's5' and not 1 <= len(section['body']) <= 3:
        problems.append(f"{section['id']} 本文: {len(section['body'])} 段落（1〜3）")
prose = copy['answer'] + copy['closing'] + [p for s in copy['sections'] for p in s['body']]
for value in prose:
    limit('段落', value, 100)
for item in faq:
    limit('FAQ の答え', item['a'], 120)
every = [copy['title'], copy['description'], copy['button'], *copy['summary'], *copy['fit'], *copy['points'], *prose]
every += [s[k] for s in copy['sections'] for k in ('heading', 'lead')] + [v for item in faq for v in item.values()]
body_size = sum(len(v) for v in prose + copy['summary'] + copy['points'] + [s['lead'] for s in copy['sections']])
if body_size > 1500:
    problems.append(f'本文（表と FAQ を除く）: {body_size}字（1,500字まで）')

# Every figure in the copy must already be on the service page; 50 is the same price written as 50万円.
facts = facts_path.read_text(encoding='utf-8')
data = json.loads(facts)
allowed = {n.rstrip(',') for n in re.findall(r'\d[\d,]*', unicodedata.normalize('NFKC', facts))} | {'50'}
allowed |= {str(len(data[k])) for k in ('plans', 'days', 'included', 'addons')}
for value in every:
    for number in re.findall(r'\d[\d,]*', unicodedata.normalize('NFKC', value)):
        number = number.rstrip(',')
        if number not in allowed:
            problems.append(f'事実の一覧に無い数字 {number}: {value[:40]}')
BANNED = ['参画', '個人事業主', '請負', '業務委託', '稼働', '体制', '人数', '再委託', '直接契約', '同じチーム', '倍', '満足度', '実績多数', 'No.1', 'ナンバーワン', '業界最', '相場は']
for value in every:
    for word in BANNED:
        if word in value:
            problems.append(f'使わない言い方「{word}」: {value[:40]}')
# A draft import keeps over-long lines so the preview can show them; the QA run refuses a draft.
if long and draft:
    print('長い行（仮の取り込みなので通す）：\n' + '\n'.join(long))
else:
    problems += long
if problems:
    sys.exit('止めました：\n' + '\n'.join(problems))
print(f"OK: 原稿 {copy['manuscript']}、本文 {body_size}字、FAQ {len(faq)} 個")
if draft:
    copy['draft'] = True
if not check_only:
    target.write_text(json.dumps(copy, ensure_ascii=False, indent='\t') + '\n', encoding='utf-8')
    print(f'書き出し: {target.relative_to(root)}')
