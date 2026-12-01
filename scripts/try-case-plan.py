"""Rewrite the case plan and the site data in the working tree, to see how the page holds another set of cases.

Usage: python3 scripts/try-case-plan.py "<slug,slug,...>:<number of large cards>[:no-lead]"
The corporate workflow runs this on the runner when its input case_plan is given: nothing is committed
or deployed. Only cases of the committed site data can be named. A case that is a row in the committed
data has no second sentence, so it is shown without one when it is tried as a large card.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
slugs, featured, *options = sys.argv[1].split(':')
order = [slug.strip() for slug in slugs.split(',') if slug.strip()]
featured = int(featured)
data_path, plan_path = root / 'src/lib/corp/cases.json', root / 'src/lib/corp/cases-plan.json'
cases = {case['slug']: case for case in json.loads(data_path.read_text(encoding='utf-8'))}
plan = json.loads(plan_path.read_text(encoding='utf-8'))
if not order or len(set(order)) != len(order) or [slug for slug in order if slug not in cases] or not 1 <= featured <= len(order) or [o for o in options if o != 'no-lead']:
    raise SystemExit(f'Cannot try this plan: {sys.argv[1]} (known cases: {sorted(cases)})')
site = [{**cases[slug], 'featured': position < featured} for position, slug in enumerate(order)]
plan.update(order=order, featured=featured, lead='' if 'no-lead' in options else plan['lead'])
data_path.write_text(json.dumps(site, ensure_ascii=False, indent='\t') + '\n', encoding='utf-8')
plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent='\t') + '\n', encoding='utf-8')
print(f"trying {len(order)} cases, {featured} large: {' > '.join(order)}; lead: {plan['lead'] or '(none)'}")
