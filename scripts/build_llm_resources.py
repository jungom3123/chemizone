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
from catalog_categories import TREE, LEAVES, LABELS, matches, category_url

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web_build'
APPLICATIONS = ROOT / 'content/catalog/applications.json'
CATEGORIES = LABELS


def filter_button(category, label, products, description=''):
    selected = category == 'all'
    return (f'<button type="button" class="filter-btn{" active" if selected else ""}" id="filter-{category}" '
            f'data-category="{category}" aria-pressed="{str(selected).lower()}">'
            f'<span class="filter-label">{escape(label)}'
            + (f'<small>{escape(description)}</small>' if description else '')
            + '</span><span class="filter-count">'
            + str(sum(matches(p, category) for p in products))
            + '</span></button>')


def render_category_navigation(soup, products):
    navigation = soup.select_one('.filter-list')
    navigation.clear()
    markup = '<li>' + filter_button('all', '전체 제품', products) + '</li>'
    for parent in TREE:
        if parent.get('children'):
            markup += '<li class="filter-parent" id="surface-category"><div class="filter-parent-row">'
            markup += filter_button(parent['id'], parent['label'], products)
            markup += ('<button type="button" class="filter-toggle" id="surface-toggle" aria-expanded="false" '
                       'aria-controls="surface-subcategories" aria-label="표면처리제 하위 항목 펼치기">'
                       '<span aria-hidden="true" class="icon icon-chevron"></span></button></div>'
                       '<ul class="filter-children" id="surface-subcategories" hidden="">')
            for child in parent['children']:
                markup += '<li>' + filter_button(child['id'], child['label'], products, child['description']) + '</li>'
            markup += '</ul></li>'
        else:
            markup += '<li>' + filter_button(parent['id'], parent['label'], products) + '</li>'
    navigation.append(BeautifulSoup(markup, 'html.parser'))


def render_home_categories(soup):
    businesses = soup.select_one('.home-products .categories-grid')
    businesses.clear()
    shortcuts = soup.select_one('.hero-categories')
    shortcuts.clear()
    for item in json.loads(APPLICATIONS.read_text(encoding='utf-8')):
        if item['category'] not in LEAVES:
            raise ValueError('Unknown home application category: ' + item['category'])
        href = category_url(item['category'])
        businesses.append(BeautifulSoup('<article class="category-card"><div class="category-body">'
                          f'<h3 class="category-title"><a href="{href}">{escape(item["title"])}</a></h3>'
                          f'<p class="category-desc">{escape(item["description"])}</p>'
                          f'<a class="category-link" href="{href}" aria-label="{escape(item["title"])} 제품 보기">'
                          '제품 보기 <span class="icon icon-arrow" aria-hidden="true"></span></a></div></article>', 'html.parser'))
        shortcuts.append(BeautifulSoup(f'<li><a href="{href}">{escape(item["title"])}</a></li>', 'html.parser'))
def public_pages(web=None):
    WEB = web or globals()['WEB']
    return ['index.html','about.html','products.html','rnd.html','blog.html',
            *sorted(path.name for path in WEB.glob('blog-*.html')),'contact.html','privacy.html']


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


def render(root, web, origin, products):
    WEB = web
    PAGES=public_pages(web)
    previous_origin=configured_origin(web)
    origin=origin.rstrip('/')+'/'
    assert all(p['category'] in CATEGORIES for p in products)
    (WEB/'catalog').mkdir(exist_ok=True)
    titles={}

    for filename in PAGES+['404.html']:
        path=WEB/filename
        soup=BeautifulSoup(path.read_text(encoding='utf-8-sig'),'html.parser')
        # Version shared assets and pipeline images for returning visitors.
        asset_attributes = (
            [(tag, 'src') for tag in soup.select('script[src], img[src]')]
            + [(tag, 'href') for tag in soup.select('link[rel="stylesheet"]')]
            + [(tag, 'srcset') for tag in soup.select('picture source[srcset]')]
        )
        versioned_assets = {
            'js/app.js', 'js/catalog.js', 'js/catalog-search.js', 'js/products_data.js', 'css/style.css',
            'assets/rnd-pipeline-desktop.svg', 'assets/rnd-pipeline-mobile.svg',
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
        # All public URLs derive from a single deployment origin.
        description=soup.head.find('meta',attrs={'name':'description'})
        previews={
            'og:type':'article' if filename.startswith('blog-') else 'website',
            'og:site_name':'주식회사 케미존',
            'og:locale':'ko_KR',
            'og:title':soup.title.get_text(strip=True),
            'og:description':description['content'] if description else '',
            'og:url':canonical,
            'og:image':urljoin(origin,'assets/og-image.jpg'),
            'og:image:width':'1200',
            'og:image:height':'630',
            'og:image:alt':'케미존 로고가 부착된 건물 외관',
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
        questions=soup.select('.faq-list details')
        if questions:
            structured.append({'@context':'https://schema.org','@type':'FAQPage','mainEntity':[
                {'@type':'Question','name':item.summary.get_text(strip=True),
                 'acceptedAnswer':{'@type':'Answer','text':item.p.get_text(' ',strip=True)}} for item in questions]})
        for data in structured:
            tag=soup.new_tag('script',type='application/ld+json')
            tag.string=json.dumps(data,ensure_ascii=False)
            soup.head.append(tag)
        for tag in soup.select('script[type="application/ld+json"]'):
            tag.string='\n'+json.dumps(replace_origin(json.loads(tag.string)),ensure_ascii=False,indent=2).replace('<','\\u003c')+'\n'

        if filename=='index.html':
            render_home_categories(soup)
        if filename=='products.html':
            render_category_navigation(soup, products)
            grid=soup.select_one('#products-grid')
            grid.clear()
            fallback=soup.new_tag('noscript',attrs={'class':'catalog-fallback'})
            for product_index,product in enumerate(products):
                card=soup.new_tag('article',attrs={'class':'product-card','data-id':product['id']})
                header=soup.new_tag('div',attrs={'class':'product-header'})
                label=soup.new_tag('span',attrs={'class':'product-tag'})
                label.string=CATEGORIES[product['category']]
                header.append(label)
                card.append(header)
                tag=soup.new_tag('h3',attrs={'class':'product-grade'})
                tag.string=product['grade']
                card.append(tag)
                summary=plain(product.get('description',''))
                name=product.get('name','')
                if name and not summary.startswith(name):
                    tag=soup.new_tag('div',attrs={'class':'product-name'})
                    tag.string=name
                    card.append(tag)
                if summary:
                    tag=soup.new_tag('p',attrs={'class':'product-summary'})
                    tag.string=summary[:120]+('…' if len(summary)>120 else '')
                    card.append(tag)
                if product.get('casNo'):
                    tag=soup.new_tag('div',attrs={'class':'product-meta-row'})
                    label=soup.new_tag('strong')
                    label.string='CAS No: '
                    tag.append(label)
                    tag.append(product['casNo'])
                    card.append(tag)
                if product.get('tags'):
                    tag_list=soup.new_tag('div',attrs={'class':'content-tags'})
                    for label in product['tags']:
                        tag=soup.new_tag('a',href='products.html?tag='+quote(label),attrs={'class':'content-tag'})
                        tag.string='#'+label;tag_list.append(tag)
                    card.append(tag_list)
                # Without JS this contact link remains usable. JS enhances the same cards.
                link=soup.new_tag('a',href='contact.html?product='+quote(product['grade']),attrs={'class':'product-detail-btn'})
                link.append(BeautifulSoup('<span class="product-detail-label">이 제품 문의하기</span><span class="icon icon-arrow" aria-hidden="true"></span>','html.parser'))
                card.append(link)
                (grid if product_index < 24 else fallback).append(card)
            grid.append(fallback)
            soup.select_one('#catalog-result-count').string=f'제품 {len(products)}개'
            for button in soup.select('.filter-btn'):
                category=button['data-category']
                button.select_one('.filter-count').string=str(sum(matches(p, category) for p in products))
            if not soup.select_one('#catalog-noscript'):
                notice=soup.new_tag('noscript',id='catalog-noscript')
                notice.append(BeautifulSoup('<p>검색·필터·상세창은 JavaScript를 사용합니다. 전체 사양은 <a href="products.html.md">텍스트 카탈로그</a>에서 확인할 수 있습니다.</p>','html.parser'))
                grid.insert_before(notice)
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
            lines += ['[이 제품 문의]('+urljoin(origin,'contact.html?product='+quote(product['grade']))+')','']
        (WEB/'catalog'/f'{category}.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
        category_links.append(f'- [{label}]({urljoin(origin,"catalog/"+category+".md")}): {len(group)}개 제품의 등급명, 설명 및 공개 사양.')

    index=['# 케미존 제품 카탈로그','',f'> {len(TREE)}개 상위 제품군, {len(products)}개 공개 제품의 사양 자료. 표면처리제는 Biocle과 Biocoat로 구분합니다.','',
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
        f'- [고객 문의]({urljoin(origin,"contact.html.md")}): 제품 견적·샘플·기술 문의 및 개발 협력 연락처.',
        f'- [개인정보 처리방침]({urljoin(origin,"privacy.html.md")}): 문의 회신에 처리하는 개인정보와 문의처.','',
        '## 제품 카탈로그','',
        f'- [전체 제품 안내]({urljoin(origin,"products.html.md")}): {len(TREE)}개 상위 제품군의 공개 자료 목록. 표면처리제 아래 Biocle·Biocoat 포함.',
        *category_links,'', '## 연구개발','',
        f'- [연구개발]({urljoin(origin,"rnd.html.md")}): 연구개발 소개와 개발 부문별 진행 단계.','',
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
