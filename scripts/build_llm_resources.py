"""Generate public crawler resources from the same pages and catalog used by the UI.
Run from any directory: python scripts/build_llm_resources.py
Requires Python and beautifulsoup4. Output belongs in the deployed web root.
"""
from pathlib import Path
from urllib.parse import urljoin, urlsplit, quote
from bs4 import BeautifulSoup, NavigableString, Comment
import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from html import escape
from build_product_catalog import cas_no, packaging
from build_product_pages import page_name, structured_data, PREFIX as PRODUCT_PREFIX
from catalog_categories import TREE, LEAVES, LABELS, matches, category_url

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web_build'
APPLICATIONS = ROOT / 'content/catalog/applications.json'
CATEGORIES = LABELS


def filter_button(category, label, products, description=''):
    return (f'<button type="button" class="filter-btn" id="filter-{category}" '
            f'data-category="{category}" aria-pressed="false">'
            f'<span class="filter-label">{escape(label)}'
            + (f'<small>{escape(description)}</small>' if description else '')
            + '</span><span class="filter-count">'
            + str(sum(matches(p, category) for p in products))
            + '</span></button>')


def render_category_navigation(soup, products):
    navigation = soup.select_one('.filter-list')
    navigation.clear()
    markup = ''
    for category in TREE:
        description = category['description'] if category.get('slug') else ''
        markup += '<li>' + filter_button(category['id'], category['label'], products, description) + '</li>'
    navigation.append(BeautifulSoup(markup, 'html.parser'))


# Mixtures (Biocle, Biocoat) have no single CAS No. or formula; catalog.js hides those columns for them.
MIXTURE_CATEGORIES={'cleaner','coating'}


def render_first_filters(soup, products):
    """Mark the first category chosen and write its first filter group, as catalog.js does on arrival."""
    category=TREE[0]
    for button in soup.select('.filter-list .filter-btn'):
        active=button['data-category']==category['id']
        button['aria-pressed']=str(active).lower()
        if active:
            button['class']=button.get('class',[])+['active']
    filters=category.get('filters',[])
    box=soup.select_one('#catalog-filters')
    box.clear()
    if not filters:
        return
    flt=filters[0]
    scope=[product for product in products if matches(product, category['id'])]
    counts={option['id']:sum(option['id'] in product.get(flt['field'],[]) for product in scope) for option in flt['options']}
    multi=len(filters)>1 and filters[1]['field']==flt['field']
    options=''.join(f'<li><button type="button" class="filter-option" data-filter="{flt["field"]}" data-value="{escape(option["id"])}" '
                    f'aria-pressed="false"><span class="filter-label">{escape(option["label"])}</span>'
                    f'<span class="filter-count">{counts[option["id"]]}</span></button></li>'
                    for option in flt['options'] if counts[option['id']])
    box.append(BeautifulSoup(f'<div class="filter-group{" is-multi" if multi else ""}" data-filter="{flt["field"]}" '
                             f'data-key="{escape(category["id"])}:{flt["field"]}:"><h3 class="filter-group-title" id="filter-title-{flt["field"]}">'
                             f'{escape(flt["label"])}</h3><ul class="filter-options" aria-labelledby="filter-title-{flt["field"]}">{options}</ul></div>',
                             'html.parser'))


def product_row(product):
    def cell(value, cls=''):
        return (f'<td class="{cls}">' if cls else '<td>') + (escape(value) if value else '-') + '</td>'
    tags = ''.join(f'<a class="content-tag" href="products.html?tag={quote(t)}">#{escape(t)}</a>' for t in product.get('tags', []))
    swatches = ''.join(f'<span class="swatch" style="background-color:{s["hex"]}" title="{escape(s["label"])} {s["hex"]}">'
                       f'<span class="sr-only">{escape(s["label"])} {s["hex"]}</span></span>' for s in product.get('swatches', []))
    return (f'<tr class="product-row" data-id="{escape(product["id"])}"><th class="product-grade" scope="row">'
            f'<a class="product-detail-btn" href="{page_name(product)}">{escape(product["grade"])}</a>'
            + (f'<div class="content-tags">{tags}</div>' if tags else '') + '</th>'
            + cell(product.get('application', '')) + cell(cas_no(product), 'chemistry-cell') + cell(product.get('formula', ''), 'chemistry-cell') + cell(packaging(product))
            + '<td class="swatch-cell">' + (f'<div class="swatch-list">{swatches}</div>' if swatches else '') + '</td></tr>')


def render_home_categories(soup):
    businesses = soup.select_one('.home-products .categories-grid')
    businesses.clear()
    for item in json.loads(APPLICATIONS.read_text(encoding='utf-8')):
        if item['category'] not in LEAVES:
            raise ValueError('Unknown home application category: ' + item['category'])
        href = category_url(item['category'])
        businesses.append(BeautifulSoup('<article class="category-card"><div class="category-body">'
                          f'<h3 class="category-title"><a href="{href}">{escape(item["title"])}</a></h3>'
                          f'<p class="category-desc">{escape(item["description"])}</p>'
                          f'<a class="category-link" href="{href}" aria-label="{escape(item["title"])} 제품 보기">'
                          '제품 보기 <span class="icon icon-arrow" aria-hidden="true"></span></a></div></article>', 'html.parser'))
def public_pages(web=None):
    WEB = web or globals()['WEB']
    return ['index.html','about.html','business.html','products.html','rnd.html','blog.html',
            *sorted(path.name for path in WEB.glob('blog-*.html')),'contact.html','privacy.html',
            *sorted(path.name for path in WEB.glob(PRODUCT_PREFIX+'*.html'))]


def plain(html):
    return BeautifulSoup(html or '', 'html.parser').get_text(' ', strip=True)


def markdown(node, base):
    if isinstance(node, Comment):
        return ''
    if isinstance(node, NavigableString):
        return re.sub(r'\s+', ' ', str(node))
    if node.name in ['script','style','form','iframe','button','noscript']:
        return ''
    if node.name == 'table':
        rows = []
        for row in node.select('tr'):
            cells = [plain(str(cell)).replace('|', '\\|') for cell in row.find_all(['th','td'], recursive=False)]
            if cells:
                rows.append(cells)
        if not rows:
            return ''
        width = max(map(len, rows))
        rows = [row + [''] * (width-len(row)) for row in rows]
        lines = ['| '+' | '.join(row)+' |' for row in rows]
        lines.insert(1, '| '+' | '.join(['---']*width)+' |')
        return '\n\n'+'\n'.join(lines)+'\n\n'
    text = ''.join(markdown(child,base) for child in node.children).strip()
    if re.fullmatch(r'h[1-6]', node.name or ''):
        return '\n\n'+'#'*int(node.name[1])+' '+text+'\n\n'
    if node.name == 'a':
        href=node.get('href','')
        return '['+text+']('+urljoin(base,href)+')' if href and text else text
    if node.name == 'img':
        return '!['+node.get('alt','')+']('+urljoin(base,node.get('src',''))+')'
    if node.name == 'br': return '\n'
    if node.name == 'strong': return '**'+text+'**'
    if node.name in ['em','i']: return '*'+text+'*'
    if node.name == 'li': return '\n- '+text+'\n'
    if node.name == 'blockquote': return '\n\n> '+text.replace('\n','\n> ')+'\n\n'
    if node.name in ['p','div','section','article','header','footer','ul','ol','nav','aside','main','figure','figcaption']:
        return '\n\n'+text+'\n\n'
    return text+' '


def clean_markdown(html, base):
    soup=BeautifulSoup(html,'html.parser')
    result=markdown(soup,base)
    result=re.sub(r'\n[ \t]+','\n',result)
    result=re.sub(r'[ \t]+\n','\n',result)
    return re.sub(r'\n{3,}','\n\n',result).strip()


def configured_origin(web=None):
    WEB = web or globals()['WEB']
    location=ET.parse(WEB/'sitemap.xml').find('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc').text
    url=urlsplit(location)
    return url.scheme+'://'+url.netloc


PIGMENTS = ['inorganic', 'organic']
BUSINESS = ROOT / 'content/business/page.json'


def series_counts(products, category):
    """[(series label, count)] in the order the catalog filter lists them."""
    flt = next((f for f in LEAVES[category].get('filters', []) if f['field'] == 'series'), None)
    items = [p for p in products if p['category'] == category]
    return [(o['label'], sum(o['id'] in p.get('series', []) for p in items)) for o in (flt['options'] if flt else [])]


def pigment_lineup():
    divisions = json.loads(BUSINESS.read_text(encoding='utf-8')).get('divisions', [])
    division = next((d for d in divisions if d['id'] == 'pigment'), None)
    return [row for row in (division['lineup']['rows'] if division else []) if '안료' in row[0]]


def pigment_section(products, origin):
    """A direct answer to "케미존 안료 제품은?" for assistants that read llms.txt."""
    counts = {c: sum(p['category'] == c for p in products) for c in PIGMENTS}
    lines = ['## 안료 제품', '',
             f'케미존은 무기안료 {counts["inorganic"]}개와 유기안료 {counts["organic"]}개 품목의 사양을 공개 카탈로그에 게시합니다. '
             '플라스틱·도료·잉크 착색용이며, 가격·재고·납기는 회사에 문의해 주세요.', '']
    for category in PIGMENTS:
        group = [p for p in products if p['category'] == category]
        series = ', '.join(f'{label} {count}개' for label, count in series_counts(products, category))
        examples = ', '.join(p['grade'] for p in group[:4])
        lines.append(f'- [{LABELS[category]} {len(group)}개]({urljoin(origin, "catalog/"+category+".md")}): '
                     f'계열별 {series}. 예: {examples}.')
    for row in pigment_lineup():
        brand = f' 취급 브랜드: {row[2]}.' if row[2].strip() not in ('', '-') else ''
        lines.append(f'- {row[1]} ({row[0]}): {row[3]}. {row[4]}.{brand} '
                     f'[비즈니스 페이지]({urljoin(origin, "business.html.md")})')
    return lines + ['']


def offer_catalog(products, origin):
    """schema.org OfferCatalog of the public product groups, with series for groups that have them."""
    groups = []
    for category in TREE:
        group = [p for p in products if matches(p, category['id'])]
        entry = {'@type': 'OfferCatalog', 'name': category['label'], 'description': category.get('description', ''),
                 'numberOfItems': len(group), 'url': urljoin(origin, category_url(category['id']))}
        series = [(label, count) for label, count in series_counts(products, category['id']) if count] if category['id'] in LEAVES else []
        if series:
            entry['itemListElement'] = [{'@type': 'OfferCatalog', 'name': f'{category["label"]} {label}', 'numberOfItems': count}
                                        for label, count in series]
        groups.append(entry)
    return {'@type': 'OfferCatalog', 'name': '케미존 제품 카탈로그', 'numberOfItems': len(products),
            'url': urljoin(origin, 'products.html'), 'itemListElement': groups}


def render(root, web, origin, products):
    WEB = web
    PAGES=public_pages(web)
    previous_origin=configured_origin(web)
    origin=origin.rstrip('/')+'/'
    assert all(p['category'] in CATEGORIES for p in products)
    (WEB/'catalog').mkdir(exist_ok=True)
    titles={}
    by_page={page_name(p):p for p in products}

    for filename in PAGES+['404.html']:
        path=WEB/filename
        soup=BeautifulSoup(path.read_text(encoding='utf-8-sig'),'html.parser')
        # Version shared assets for returning visitors.
        asset_attributes = (
            [(tag, 'src') for tag in soup.select('script[src], img[src]')]
            + [(tag, 'href') for tag in soup.select('link[rel="stylesheet"]')]
            + [(tag, 'srcset') for tag in soup.select('picture source[srcset]')]
        )
        versioned_assets = {
            'js/app.js', 'js/catalog.js', 'js/catalog-search.js', 'js/products_data.js', 'css/style.css',
        }
        for tag,attr in asset_attributes:
            asset=urlsplit(tag[attr]).path
            if asset in versioned_assets:
                digest=hashlib.sha256((WEB/asset).read_bytes()).hexdigest()[:12]
                tag[attr]=asset+'?v='+digest
        if filename=='404.html':
            path.write_text(str(soup).strip()+'\n',encoding='utf-8',newline='\n')
            continue
        canonical=urljoin(origin,filename)
        titles[filename]=soup.h1.get_text(' ',strip=True)
        for attrs in [
            {'rel':'canonical','href':canonical},
            {'rel':'describedby','href':'/llms.txt','type':'text/markdown'},
            {'rel':'alternate','type':'text/markdown','href':'/'+filename+'.md','title':'Markdown'},
        ]:
            existing=soup.head.find('link',rel=attrs['rel'])
            if existing is None:
                existing=soup.new_tag('link')
                soup.head.append(existing)
            existing.attrs.update(attrs)
        robots=soup.head.find('meta',attrs={'name':'robots'})
        if robots is None:
            robots=soup.new_tag('meta',attrs={'name':'robots'})
            soup.head.append(robots)
        robots['content']='index, follow, max-image-preview:large'

        for attrs in [
            {'rel':'icon','href':'favicon.ico','sizes':'32x32'},
            {'rel':'icon','href':'assets/favicon.svg','type':'image/svg+xml'},
            {'rel':'apple-touch-icon','href':'assets/apple-touch-icon.png'},
        ]:
            existing=soup.head.find('link',href=attrs['href'])
            if existing is None:
                existing=soup.new_tag('link')
                soup.head.append(existing)
            existing.attrs.update(attrs)

        # Link previews: page-specific title and description, one shared 1200x630 image.
        # Product pages bring their own image as a site-relative path. All public URLs derive from one origin.
        description=soup.head.find('meta',attrs={'name':'description'})
        own_image=soup.head.find('meta',attrs={'property':'og:image'})
        own_alt=soup.head.find('meta',attrs={'property':'og:image:alt'})
        own=own_image and not urlsplit(own_image['content']).scheme and own_image['content']
        previews={
            'og:type':'article' if filename.startswith('blog-') else 'website',
            'og:site_name':'주식회사 케미존',
            'og:locale':'ko_KR',
            'og:title':soup.title.get_text(strip=True),
            'og:description':description['content'] if description else '',
            'og:url':canonical,
            'og:image':urljoin(origin,own or 'assets/og-image.jpg'),
            'og:image:width':'1200',
            'og:image:height':'630',
            'og:image:alt':own_alt['content'] if own and own_alt else '케미존 로고가 부착된 건물 외관',
        }
        for key,value in previews.items():
            tag=soup.head.find('meta',attrs={'property':key})
            if tag is None:
                tag=soup.new_tag('meta',attrs={'property':key,'content':value})
                soup.head.append(tag)
            elif key not in ('og:title','og:description'):
                tag['content']=value
        card=soup.head.find('meta',attrs={'name':'twitter:card'})
        if card is None:
            card=soup.new_tag('meta',attrs={'name':'twitter:card'})
            soup.head.append(card)
        card['content']='summary_large_image'
        def replace_origin(value):
            if isinstance(value, dict): return {k:replace_origin(v) for k,v in value.items()}
            if isinstance(value, list): return [replace_origin(v) for v in value]
            if isinstance(value, str):
                for old_origin in [previous_origin,'http://www.chemizone.co.kr','https://www.chemizone.co.kr']:
                    if value==old_origin or value.startswith(old_origin+'/'):
                        return origin.rstrip('/')+value[len(old_origin):]
            return value
        structured=[]
        crumbs=soup.select('main > .breadcrumb li')
        if crumbs:
            structured.append({'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[
                {'@type':'ListItem','position':index+1,'name':li.get_text(strip=True),
                 'item':urljoin(origin,li.a['href']) if li.a else canonical} for index,li in enumerate(crumbs)]})
        if filename in by_page and not soup.select_one('script[type="application/ld+json"]'):
            structured.append(structured_data(by_page[filename],canonical,urljoin(origin,own),description['content']))
        questions=soup.select('.faq-list details')
        if questions:
            structured.append({'@context':'https://schema.org','@type':'FAQPage','mainEntity':[
                {'@type':'Question','name':item.summary.get_text(strip=True),
                 'acceptedAnswer':{'@type':'Answer','text':item.p.get_text(' ',strip=True)}} for item in questions]})
        for data in structured:
            tag=soup.new_tag('script',type='application/ld+json')
            tag.string=json.dumps(data,ensure_ascii=False)
            soup.head.append(tag)
        if filename=='index.html':
            for tag in soup.select('script[type="application/ld+json"]'):
                data=json.loads(tag.string)
                if data.get('@type')=='Organization':
                    data['hasOfferCatalog']=offer_catalog(products,origin)
                    tag.string=json.dumps(data,ensure_ascii=False)
        for tag in soup.select('script[type="application/ld+json"]'):
            tag.string='\n'+json.dumps(replace_origin(json.loads(tag.string)),ensure_ascii=False,indent=2).replace('<','\\u003c')+'\n'

        if filename=='index.html':
            render_home_categories(soup)
        if filename=='products.html':
            render_category_navigation(soup, products)
            grid=soup.select_one('#products-grid')
            scroll=soup.select_one('.table-scroll')
            grid.clear()
            head=str(scroll.select_one('thead'))
            # The first page is what catalog.js shows on arrival (the first category), so the script keeps these rows
            # instead of drawing new ones and the page neither moves nor repaints. Every other product follows for readers
            # without JavaScript.
            first=[product for product in products if matches(product, TREE[0]['id'])][:24]
            shown={product['id'] for product in first}
            grid.append(BeautifulSoup(''.join(product_row(product) for product in first),'html.parser'))
            table=scroll.select_one('table.catalog-table')
            categories={product['category'] for product in first}
            if not any(product.get('swatches') and product['category'] in categories for product in products):
                table['class']=table.get('class',[])+['no-swatches']
            if categories and categories<=MIXTURE_CATEGORIES:
                table['class']=table.get('class',[])+['no-chemistry']
            rest=[product_row(product) for product in products if product['id'] not in shown]
            if rest:
                scroll.insert_after(BeautifulSoup('<noscript class="catalog-fallback"><div class="table-scroll"><table class="catalog-table">'
                    +head+'<tbody>'+''.join(rest)+'</tbody></table></div></noscript>','html.parser'))
            render_first_filters(soup, products)
            if len(first)<=24 and sum(matches(product, TREE[0]['id']) for product in products)<=24:
                soup.select_one('#catalog-pagination')['hidden']=''
            soup.select_one('#catalog-result-count').string=f'제품 {len(products)}개'
            for button in soup.select('.filter-btn'):
                category=button['data-category']
                button.select_one('.filter-count').string=str(sum(matches(p, category) for p in products))
            if not soup.select_one('#catalog-noscript'):
                notice=soup.new_tag('noscript',id='catalog-noscript')
                notice.append(BeautifulSoup('<p>검색·필터·상세창은 JavaScript를 사용합니다. 전체 사양은 <a href="products.html.md">텍스트 카탈로그</a>에서 확인할 수 있습니다.</p>','html.parser'))
                scroll.insert_before(notice)
        path.write_text(str(BeautifulSoup(str(soup),'html.parser')).strip()+'\n',encoding='utf-8',newline='\n')

        if filename!='products.html':
            content=BeautifulSoup(str(soup.select_one('main')),'html.parser')
            for node in content.select('.contact-form-card, .post-back-link, .breadcrumb'):
                node.decompose()
            text=clean_markdown(str(content),canonical)
            # Home's eyebrow precedes H1 visually; put the document title first for agents.
            title=titles[filename]
            text=re.sub(r'^# '+re.escape(title)+r'\s*$', '', text, count=1, flags=re.M).strip()
            preamble=f'# {title}\n\n원문: [{title}]({canonical})\n\n'
            (WEB/(filename+'.md')).write_text(preamble+text+'\n',encoding='utf-8',newline='\n')

    category_links=[]
    for category,label in CATEGORIES.items():
        group=[p for p in products if p['category']==category]
        human=urljoin(origin,category_url(category))
        lines=[f'# 케미존 {label}', '', f'> 케미존 공개 제품 카탈로그의 {label} {len(group)}개 품목.', '',
               f'원문: [제품 카탈로그]({human})', '',
               '아래 정보는 웹사이트에 게시된 제품 데이터입니다. 가격·재고·납기 및 최신 기술자료는 케미존에 문의해 주세요.', '']
        for product in group:
            lines += ['## '+product['grade'], '', '제품 ID: '+product['id'], '']
            if product.get('name'): lines += [product['name'], '']
            if product.get('tags'): lines += ['태그: '+', '.join(product['tags']), '']
            description=clean_markdown(product.get('description',''),urljoin(origin,'products.html'))
            if description: lines += [description,'']
            props=[(label,product[key]) for key,label in [('chemicalName','Chemical Name'),('casNo','CAS No.'),('formula','분자식'),('molWeight','분자량')] if product.get(key)]
            props += [(key,str(val)) for key,val in product.get('specs',{}).items() if str(val).strip()]
            if props:
                lines += ['### 제품 정보 및 사양','','| 항목 | 내용 |','| --- | --- |']
                for key,value in props:
                    lines.append('| '+plain(key).replace('|','\\|')+' | '+plain(value).replace('|','\\|')+' |')
                lines += ['']
            if product.get('hasStructure'):
                image=product.get('image') or product['id']+'.png'
                if (WEB/'assets/catalog_image'/image).is_file():
                    lines += ['[제품 참고 이미지]('+urljoin(origin,'assets/catalog_image/'+quote(image))+')','']
            lines += ['[제품 상세 페이지]('+urljoin(origin,page_name(product))+')','']
            lines += ['[이 제품 문의]('+urljoin(origin,'contact.html?product='+quote(product['grade']))+')','']
        (WEB/'catalog'/f'{category}.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
        category_links.append(f'- [{label}]({urljoin(origin,"catalog/"+category+".md")}): {len(group)}개 제품의 등급명, 설명 및 공개 사양.')

    index=['# 케미존 제품 카탈로그','',f'> {len(TREE)}개 상위 제품군, {len(products)}개 공개 제품의 사양 자료.','',
           f'원문: [제품 소개]({urljoin(origin,"products.html")})','',
           '## 제품군별 전체 자료','',*category_links,'',
           '## 문의','',f'- [고객 문의]({urljoin(origin,"contact.html.md")}): 본사·공장 연락처와 제품 문의 안내.','']
    (WEB/'products.html.md').write_text('\n'.join(index),encoding='utf-8',newline='\n')
    overview=['# 주식회사 케미존 (Chemizone)','',
        '> 케미존은 산업용 세척제·방청제, 열교환기 내식·친수 도료, 무기안료·유기안료, 염료, 제지약품, 이차전지 소재, 난연제·방염제를 취급하는 화학 제품 기업입니다.','',
        '주요 언어는 한국어입니다. 아래 문서는 공개 웹페이지와 제품 카탈로그의 텍스트 버전입니다. 제품별 가격·재고·납기 및 최신 기술자료는 회사에 문의해 주세요.','',
        '본사: 경기도 수원시 영통구 신원로 283번길 42 (매탄동). 전화: 031-211-8550. 이메일: cz@chemizone.co.kr.','',
        '## 회사 및 문의','',
        f'- [홈]({urljoin(origin,"index.html.md")}): 회사 개요와 주요 사업.',
        f'- [회사 소개]({urljoin(origin,"about.html.md")}): 회사 소개, 본사와 공장·연구소 위치.',
        f'- [비즈니스]({urljoin(origin,"business.html.md")}): 사업 분야별 소개, 사업 영역과 주요 제품군 라인업.',
        f'- [고객 문의]({urljoin(origin,"contact.html.md")}): 제품 견적·샘플·기술 문의 및 개발 협력 연락처.',
        f'- [개인정보 처리방침]({urljoin(origin,"privacy.html.md")}): 문의 회신에 처리하는 개인정보와 문의처.','',
        '## 제품 카탈로그','',
        f'- [전체 제품 안내]({urljoin(origin,"products.html.md")}): {len(TREE)}개 상위 제품군의 공개 자료 목록.',
        *category_links,'', *pigment_section(products, origin), '## 연구개발','',
        f'- [연구개발]({urljoin(origin,"rnd.html.md")}): 연구개발 소개와 개발 부문별 개발 방향.','',
        '## 기술 블로그','',
        f'- [기술 블로그 목록]({urljoin(origin,"blog.html.md")}): 게시된 기술 글 목록.',
    ]
    for name in PAGES:
        if name.startswith('blog-'):
            overview.append(f'- [{titles[name]}]({urljoin(origin,name+".md")}): 해당 기술 글의 본문과 비교표.')
    overview += ['', '## Optional','',f'- [사이트맵]({urljoin(origin,"sitemap.xml")}): 공개 HTML 페이지 목록.','']
    (WEB/'llms.txt').write_text('\n'.join(overview),encoding='utf-8',newline='\n')
    (WEB/'robots.txt').write_text(
        '# Public search crawling is allowed. This file does not guarantee indexing.\n'
        'User-agent: OAI-SearchBot\nAllow: /\n\nUser-agent: *\nAllow: /\n\n'
        'Sitemap: '+urljoin(origin,'sitemap.xml')+'\n',encoding='utf-8',newline='\n')

    # Preserve honest source modification dates; merely generating this file is not a content change.
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('',ns)
    sitemap=ET.parse(WEB/'sitemap.xml')
    listed={urlsplit(e.findtext('{'+ns+'}loc')).path.rsplit('/',1)[-1] for e in sitemap.getroot()}
    for name in PAGES:
        if name not in listed:
            ET.SubElement(ET.SubElement(sitemap.getroot(),'{'+ns+'}url'),'{'+ns+'}loc').text=name
    for entry in sitemap.getroot():
        loc=entry.find('{'+ns+'}loc')
        filename=urlsplit(loc.text).path.rsplit('/',1)[-1]
        loc.text=urljoin(origin,filename)
    ET.indent(sitemap,space='  ')
    # A binary stream makes ElementTree write LF on every platform.
    with (WEB/'sitemap.xml').open('wb') as stream:
        sitemap.write(stream,encoding='utf-8',xml_declaration=True)
    print(json.dumps({'origin':origin,'pages':len(PAGES),'products':len(products),'category_documents':len(CATEGORIES),'markdown_documents':len(PAGES)+len(CATEGORIES)},ensure_ascii=False))


def build(origin):
    from build_site import build_site
    return build_site(ROOT, origin)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-url',default=configured_origin(),help='Public origin; defaults to the existing sitemap origin so deployment settings persist.')
    args=parser.parse_args()
    url=urlsplit(args.site_url)
    if url.scheme not in ['http','https'] or not url.netloc or url.path not in ['', '/'] or url.query or url.fragment:
        parser.error('--site-url must be an HTTP(S) origin without a path, query or fragment')
    build(args.site_url)
