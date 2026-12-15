"""Publish only reviewed individual products; never import catalog headings as products."""
from pathlib import Path
from bs4 import BeautifulSoup
import json
import re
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
        check_classification(p)
    load_aliases(SOURCE.parent/'product-aliases.json',ids)
    return products


def check_classification(p):
    pid=p['id']
    for flt in LEAVES[p['category']].get('filters',[]):
        field=flt['field']
        value=p.get(field)
        allowed={option['id'] for option in flt['options']}
        if not isinstance(value,list) or not value or not all(isinstance(v,str) and v in allowed for v in value) or len(set(value))!=len(value):
            raise ValueError(f'{pid}: invalid {field}')
        if field in ('color','series') and len(value)!=1:raise ValueError(f'{pid}: {field} must have exactly one value')
    if 'application' in p and not (isinstance(p['application'],str) and 1<=len(p['application'])<=200):raise ValueError(f'{pid}: invalid application')
    if 'swatches' in p:
        swatches=p['swatches']
        if not isinstance(swatches,list) or not 1<=len(swatches)<=4:raise ValueError(f'{pid}: invalid swatches')
        for item in swatches:
            if (not isinstance(item,dict) or set(item)!={'label','hex'} or not isinstance(item['label'],str) or not 1<=len(item['label'])<=40
                    or not isinstance(item['hex'],str) or not re.fullmatch(r'#[0-9A-F]{6}',item['hex'])):
                raise ValueError(f'{pid}: invalid swatches')
    if 'formerGrades' in p:
        former=p['formerGrades']
        if (not isinstance(former,list) or not former or not all(isinstance(g,str) and g.strip() for g in former)
                or len(set(former))!=len(former)):
            raise ValueError(f'{pid}: invalid formerGrades')


def load_aliases(path,ids):
    if not path.exists():return {}
    aliases=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(aliases,dict):raise ValueError('Product aliases must be an object')
    for key,value in aliases.items():
        if not isinstance(key,str) or not isinstance(value,str) or key in ids or value not in ids:
            raise ValueError(f'Invalid product alias: {key}')
    return aliases


def load_search_aliases(path, ids):
    """Extra names visitors search by (abbreviations, Korean names), keyed by product ID."""
    if not path.exists():return {}
    aliases=json.loads(path.read_text(encoding='utf-8'))
    for key,value in aliases.items():
        if key not in ids:raise ValueError(f'Search alias for unknown product: {key}')
        if not isinstance(value,list) or not all(isinstance(v,str) and v.strip() for v in value):raise ValueError(f'Search aliases must be a list of names: {key}')
    return aliases


def ci_name(p):
    return p['specs'].get('C.I. Name') or p['specs'].get('C.I. No.') or p['specs'].get('Color Index No.') or ''


def cas_no(p):
    return p.get('casNo') or p['specs'].get('CAS No.') or ''


def packaging(p):
    return p['specs'].get('포장 단위') or p['specs'].get('Package') or ''


def render(root, web):
    import hashlib
    products = load_products(root/'content/catalog/products.json')
    details = json.dumps({p['id']:p for p in products}, ensure_ascii=False, separators=(',',':'))
    (web/'js/products-details.json').write_text(details, encoding='utf-8', newline='\n')
    digest = hashlib.sha256(details.encode('utf-8')).hexdigest()[:12]
    index = []
    search_aliases = load_search_aliases(root/'content/catalog/search-aliases.json',{p['id'] for p in products})
    for product in products:
        plain = ' '.join(BeautifulSoup(product['description'],'html.parser').get_text(' ',strip=True).split())
        item = {key:product.get(key,'') for key in ['id','grade','name','category','chemicalName']}
        item.update(ciName=ci_name(product), aliases=search_aliases.get(product['id'],[]))
        item.update(casNo=cas_no(product), formula=product.get('formula') or '', packaging=packaging(product),
                    application=product.get('application',''))
        defined={f['field'] for f in LEAVES[product['category']].get('filters',[])}
        for field in ['color','series','process']:
            item[field]=product[field] if field in defined else []
        item.update(swatches=product.get('swatches',[]), summary=plain[:120]+('…' if len(plain)>120 else ''),
                    searchText=' '.join([plain,*product.get('formerGrades',[])]).strip(), tags=product.get('tags',[]))
        index.append(item)
    output = '// Generated catalog index; detailed specifications load on demand.\n'
    output += 'globalThis.PRODUCT_CATEGORIES = '+json.dumps(TREE,ensure_ascii=False,separators=(',',':'))+';\n\n'
    output += 'globalThis.PRODUCT_ALIASES = '+json.dumps(load_aliases(root/'content/catalog/product-aliases.json',{p['id'] for p in products}),ensure_ascii=False,separators=(',',':'))+';\n\n'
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
