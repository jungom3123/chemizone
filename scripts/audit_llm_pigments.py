"""Item 6: can an AI answer "케미존 안료 제품은?" from llms.txt and structured data alone?

Facts come from the sources (products.json, categories.json, business/page.json). Each fact missing from the
pigment section near the top of llms.txt, or from the structured data, counts as one problem.
verify_llm_resources.py (run by verify_site.py) is the other half of this item's judgement.
"""
import json
import re
import sys
from collections import Counter
from bs4 import BeautifulSoup
from quality_common import ROOT, WEB, write_report

PIGMENTS = ('inorganic', 'organic')


def facts():
    products = json.loads((ROOT / 'content/catalog/products.json').read_text(encoding='utf-8'))
    categories = json.loads((ROOT / 'content/catalog/categories.json').read_text(encoding='utf-8'))
    categories = categories['categories'] if isinstance(categories, dict) else categories
    business = json.loads((ROOT / 'content/business/page.json').read_text(encoding='utf-8'))
    wanted = []
    for category in (c for c in categories if c['id'] in PIGMENTS):
        items = [p for p in products if p['category'] == category['id']]
        wanted.append((f"{category['label']} {len(items)}개", category['id']))
        wanted.append((f"catalog/{category['id']}.md", category['id']))
        series = next((f for f in category.get('filters', []) if f['field'] == 'series'), None)
        counts = Counter(s for p in items for s in p.get('series', []))
        for option in series['options'] if series else []:
            wanted.append((f"{option['label']} {counts[option['id']]}개", category['id']))
    division = next(d for d in business['divisions'] if d['id'] == 'pigment') if 'divisions' in business else None
    rows = division['lineup']['rows'] if division else []
    for row in rows:
        if '안료' in row[0]:
            wanted.append((row[1], 'lineup'))
    return wanted, products


def main():
    wanted, products = facts()
    text = (WEB / 'llms.txt').read_text(encoding='utf-8')
    blog = text.find('## 기술 블로그')
    match = re.search(r'^## [^\n]*안료[^\n]*\n(.*?)(?=^## )', text, re.M | re.S)
    section = match.group(0) if match else ''
    problems = []
    if not match:
        problems.append('llms.txt has no pigment section')
    elif blog != -1 and match.start() > blog:
        problems.append('pigment section comes after the blog list')
    for fact, where in wanted:
        if fact not in section:
            problems.append(f'llms.txt pigment section lacks "{fact}" ({where})')
    home = BeautifulSoup((WEB / 'index.html').read_text(encoding='utf-8'), 'html.parser')
    blocks = [json.loads(tag.string) for tag in home.select('script[type="application/ld+json"]')]
    organisation = next((b for b in blocks if b.get('@type') == 'Organization'), {})
    catalog = organisation.get('hasOfferCatalog') or {}
    names = json.dumps(catalog, ensure_ascii=False)
    for label in ('무기안료', '유기안료'):
        if label not in names:
            problems.append(f'Organization.hasOfferCatalog lacks {label}')
    for category in PIGMENTS:
        md = (WEB / f'catalog/{category}.md').read_text(encoding='utf-8')
        listed = set(re.findall(r'^제품 ID: (.+)$', md, re.M))
        missing = [p['id'] for p in products if p['category'] == category and p['id'] not in listed]
        problems += [f'catalog/{category}.md lacks {pid}' for pid in missing]
    write_report('llm_pigments', {'facts': len(wanted), 'problems': len(problems), 'items': problems})
    for item in problems:
        print(' ', item)
    print(f'AI pigment answer: {len(problems)} problems ({len(wanted)} facts checked)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
