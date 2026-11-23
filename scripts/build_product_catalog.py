"""Publish only reviewed individual products; never import catalog headings as products."""
from pathlib import Path
from bs4 import BeautifulSoup
import json
from catalog_categories import TREE, LEAVES
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'content/catalog/products.json'
OUTPUT=ROOT/'web_build/js/products_data.js'
CATEGORIES=set(LEAVES)


def load_products(source=None):
    SOURCE = source or globals()['SOURCE']
    products=json.loads(SOURCE.read_text(encoding='utf-8'))
    excluded=set(json.loads((SOURCE.parent/'non-product-titles.json').read_text(encoding='utf-8')))
    ids=set()
    for p in products:
        if p.get('recordType')!='product':raise ValueError('Catalog entries must be individual products')
        if not p.get('id') or p['id'] in ids:raise ValueError('Product IDs must be present and unique')
        ids.add(p['id'])
        if p.get('category') not in CATEGORIES:raise ValueError('Invalid product category')
        if not isinstance(p.get('specs'),dict):raise ValueError('Specifications must be an object')
        for key in ['grade','name','description']:
            if not isinstance(p.get(key),str):raise ValueError(f'Missing text field: {key}')
        if not p['grade'].strip() or p['grade'] in excluded:raise ValueError('A category, property label or manufacturer directory is not a product')
        specs=[str(value).strip() for key,value in p['specs'].items() if key not in ['제품군','제품 계통','제조원/구분','제조원','구분']]
        description=BeautifulSoup(p['description'],'html.parser').get_text(' ',strip=True)
        if not description and not any(value not in ['','-','\\-'] for value in specs):raise ValueError('Empty product record')
    return products


def render(root, web):
    import hashlib
    products = load_products(root/'content/catalog/products.json')
    details = json.dumps({p['id']:p for p in products}, ensure_ascii=False, separators=(',',':'))
    (web/'js/products-details.json').write_text(details, encoding='utf-8', newline='\n')
    digest = hashlib.sha256(details.encode('utf-8')).hexdigest()[:12]
    index = []
    for product in products:
        plain = ' '.join(BeautifulSoup(product['description'],'html.parser').get_text(' ',strip=True).split())
        item = {key:product.get(key,'') for key in ['id','grade','name','category','chemicalName','casNo']}
        item.update(summary=plain[:120]+('…' if len(plain)>120 else ''), searchText=plain, tags=product.get('tags',[]))
        index.append(item)
    output = '// Generated catalog index; detailed specifications load on demand.\n'
    output += 'globalThis.PRODUCT_CATEGORIES = '+json.dumps(TREE,ensure_ascii=False,separators=(',',':'))+';\n\n'
    output += 'globalThis.PRODUCTS_DATA = '+json.dumps(index,ensure_ascii=False,separators=(',',':'))+';\n\n'
    output += 'globalThis.PRODUCT_DETAILS_URL = '+json.dumps('js/products-details.json?v='+digest)+';\n'
    (web/'js/products_data.js').write_text(output,encoding='utf-8',newline='\n')
    return products


def build():
    from build_site import build_site
    build_site(ROOT)
    return load_products()


if __name__=='__main__':
    print(f'Published {len(build())} individual product records.')
