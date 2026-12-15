"""Item 2: every product has its own page with a unique title, description, share image and Product structured data.

Also counts duplicate titles and descriptions across every public page.
"""
import json
import re
import sys
from collections import Counter
from bs4 import BeautifulSoup
from quality_common import ROOT, WEB, pages, write_report

# The catalog labels these categories by the company's own product line (Biocle, Biocoat).
OWN_LINES = {'cleaner', 'coating'}


def product_slug(product_id):
    """ASCII file name part for a product ID (Korean words in three flame-retardant IDs are dropped)."""
    return re.sub(r'-{2,}', '-', re.sub(r'[^a-z0-9-]', '', product_id.lower())).strip('-')


def main():
    products = json.loads((ROOT / 'content/catalog/products.json').read_text(encoding='utf-8'))
    problems, titles, descriptions, images = [], Counter(), Counter(), Counter()
    heads = {}
    for name in pages():
        if name == '404.html':
            continue
        soup = BeautifulSoup((WEB / name).read_text(encoding='utf-8'), 'html.parser')
        heads[name] = soup
        titles[soup.title.get_text(strip=True) if soup.title else ''] += 1
        meta = soup.select_one('meta[name=description]')
        descriptions[meta['content'].strip() if meta else ''] += 1
    for product in products:
        name = f'product-{product_slug(product["id"])}.html'
        soup = heads.get(name)
        if soup is None:
            problems.append({'product': product['id'], 'problem': 'no product page'})
            continue
        title = soup.title.get_text(strip=True) if soup.title else ''
        meta = soup.select_one('meta[name=description]')
        description = meta['content'].strip() if meta else ''
        image = soup.select_one('meta[property="og:image"]')
        image = image['content'] if image else ''
        local = WEB / image.split('/', 3)[-1] if image else None
        checks = {
            'title missing': not title,
            'title duplicated': titles[title] > 1,
            'grade not in title': product['grade'].split(' (')[0].lower() not in title.lower(),
            'description missing': not description,
            'description length outside 50-160': not 50 <= len(description) <= 160,
            'description duplicated': descriptions[description] > 1,
            'og:title missing': not soup.select_one('meta[property="og:title"][content]'),
            'og:description missing': not soup.select_one('meta[property="og:description"][content]'),
            'share image missing': not image or not local.is_file(),
            'twitter card missing': not soup.select_one('meta[name="twitter:card"]'),
            'canonical missing': not soup.select_one('link[rel=canonical]'),
        }
        images[image] += 1
        data = [json.loads(tag.string) for tag in soup.select('script[type="application/ld+json"]')]
        items = [d for block in data for d in (block.get('@graph', [block]) if isinstance(block, dict) else block)]
        found = [d for d in items if d.get('@type') == 'Product']
        if not found:
            checks['Product structured data missing'] = True
        else:
            record = found[0]
            # Brand only where the catalog names the product line; guessing a maker would be wrong data.
            required = ('name', 'sku', 'description', 'image', 'url', 'category') + (('brand',) if product['category'] in OWN_LINES else ())
            for field in required:
                if not record.get(field):
                    checks[f'Product.{field} missing'] = True
            checks['Product.sku differs from ID'] = record.get('sku') != product['id']
        problems += [{'product': product['id'], 'problem': key} for key, bad in checks.items() if bad]
    for product in products:
        soup = heads.get(f'product-{product_slug(product["id"])}.html')
        if soup:
            image = soup.select_one('meta[property="og:image"]')
            if image and images[image['content']] > 1:
                problems.append({'product': product['id'], 'problem': 'share image duplicated'})
    site = [{'page': '*', 'problem': f'{count} pages share the title {text!r}'} for text, count in titles.items() if count > 1]
    site += [{'page': '*', 'problem': f'{count} pages share a description'} for text, count in descriptions.items() if count > 1]
    summary = Counter(p['problem'] for p in problems)
    write_report('product_seo', {'products': len(products), 'problems': len(problems) + len(site),
                                 'by_problem': dict(summary), 'site': site, 'items': problems})
    for key, count in summary.most_common():
        print(f'  {key}: {count}')
    for item in site:
        print('  site:', item['problem'])
    print(f'product SEO: {len(problems) + len(site)} problems across {len(products)} products')
    sys.exit(1 if problems or site else 0)


if __name__ == '__main__':
    main()
