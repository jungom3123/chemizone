"""One static, crawlable page per catalog product.

The catalog dialog on products.html stays as it is. These pages give each product
its own address, title, description and share image so search engines and AI
assistants can find a single product. They read the same products.json.
"""
from pathlib import Path
from collections import defaultdict
from html import escape
from urllib.parse import quote
from bs4 import BeautifulSoup
import hashlib
import re
from build_product_catalog import cas_no, ci_name, packaging
from catalog_categories import LEAVES, LABELS, category_url

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'product-'
OG_FOLDER = 'assets/og/products'
FONTS = ROOT/'node_modules/pretendard/dist/web/static/woff2'
# Bump when the share image layout changes so every image is drawn again.
OG_LAYOUT = '2'
BRAND_RED = (196, 49, 45)
# Categories the site itself names by the company's own product line.
OWN_LINES = {'cleaner': 'Biocle', 'coating': 'Biocoat'}


def product_slug(pid):
    slug = re.sub(r'[^a-z0-9-]', '', pid.lower())
    return re.sub(r'-+', '-', slug).strip('-')


def page_name(product):
    return PREFIX+product_slug(product['id'])+'.html'


def plain(html):
    return ' '.join(BeautifulSoup(html or '', 'html.parser').get_text(' ', strip=True).split())


def option_label(product, field):
    for flt in LEAVES[product['category']].get('filters', []):
        if flt['field'] == field:
            labels = {o['id']: o['label'] for o in flt['options']}
            return ', '.join(labels[v] for v in product.get(field, []) if v in labels)
    return ''


def qualifiers(products):
    """A short extra name for grades that more than one product shares (505R from Japan and China)."""
    groups = defaultdict(list)
    for product in products:
        groups[product['grade']].append(product)
    result = {p['id']: '' for p in products}
    for group in groups.values():
        if len(group) < 2:
            continue
        candidates = [lambda p: option_label(p, 'series'), lambda p: p['name'] if len(p['name']) <= 40 else '', ci_name, lambda p: p['id']]
        for pick in candidates:
            names = [pick(p) for p in group]
            if all(names) and len(set(names)) == len(names):
                for product, name in zip(group, names):
                    result[product['id']] = name
                break
    return result


def page_title(product, qualifier):
    grade = product['grade'] + (f' ({qualifier})' if qualifier else '')
    return f'{grade} - {LABELS[product["category"]]} | 주식회사 케미존'


def summary(product):
    return plain(product['description']) or product['name']


def meta_description(product, qualifier):
    label = LABELS[product['category']]
    grade = product['grade'] + (f' ({qualifier})' if qualifier else '')
    lead = f'{label} {grade}: '
    text = lead + summary(product)
    if len(text) > 155:
        cut = text[:154]
        text = (cut.rsplit(' ', 1)[0] if ' ' in cut[len(lead):] else cut).rstrip(' ,.·') + '…'
    if len(text) < 50:
        text = text.rstrip('.') + '. 주식회사 케미존이 공개한 제품 사양과 견적·샘플 문의 방법을 안내합니다.'
    return text


def clean_description(html):
    """The dialog's description, without legacy inline styles and with heading levels under the page's h2."""
    soup = BeautifulSoup(html or '', 'html.parser')
    for node in soup.select('[style]'):
        del node['style']
    for heading in soup.find_all(['h2', 'h3', 'h4', 'h5', 'h6']):
        heading.name = 'h3'
    for table in soup.find_all('table'):
        table['class'] = table.get('class', []) + ['modal-table']
        wrapper = soup.new_tag('div', attrs={'class': 'table-scroll', 'tabindex': '0', 'role': 'region',
                                             'aria-label': '제품 상세 표 (좌우로 스크롤)'})
        table.wrap(wrapper)
    return str(soup)


def structure_image(product, web):
    if not product.get('hasStructure'):
        return ''
    name = product.get('image') or product['id']+'.png'
    return 'assets/catalog_image/'+name if (web/'assets/catalog_image'/name).is_file() else ''


def rows(pairs):
    return ''.join(f'<tr><th scope="row">{escape(str(key))}</th><td>{escape(str(value))}</td></tr>' for key, value in pairs)


def spec_pairs(product):
    return [(key, value) for key, value in product['specs'].items() if str(value).strip() not in ['', '-', '\\-']]


def chemistry_pairs(product):
    pairs = [('Chemical Name', product.get('chemicalName')), ('CAS No.', product.get('casNo')),
             ('분자식', product.get('formula')), ('분자량', product.get('molWeight'))]
    return [(key, value) for key, value in pairs if value]


def section(title, body):
    return f'<section class="modal-section"><h2 class="modal-section-title">{title}</h2>{body}</section>'


def page_html(product, qualifier, web, image, image_alt):
    label = LABELS[product['category']]
    title = page_title(product, qualifier)
    description = meta_description(product, qualifier)
    detail = clean_description(product['description'])
    text = plain(product['description'])
    subtitle = qualifier or (product['name'] if product['name'] and not text.startswith(product['name'].strip()) else '')
    tags = ''.join(f'<a class="content-tag" href="products.html?tag={quote(t)}">#{escape(t)}</a>' for t in product.get('tags', []))
    swatches = ''.join(f'<li><span class="swatch" style="background-color:{s["hex"]}"></span>{escape(s["label"])} {s["hex"]}</li>'
                       for s in product.get('swatches', []) if re.fullmatch(r'#[0-9A-F]{6}', s['hex']))
    parts = []
    if spec_pairs(product):
        parts.append(section('제품 사양', f'<table class="modal-table">{rows(spec_pairs(product))}</table>'))
    if swatches:
        parts.append(section('색상 견본', f'<ul class="modal-swatches swatch-list">{swatches}</ul>'))
    if chemistry_pairs(product):
        parts.append(section('화학 정보', f'<table class="modal-table">{rows(chemistry_pairs(product))}</table>'))
    if text:
        parts.append(section('제품 설명', f'<div class="modal-description">{detail}</div>'))
    picture = structure_image(product, web)
    if picture:
        heading = '색상 견본 이미지' if product['category'] == 'dye' else '화학 구조식'
        parts.append(section(heading, f'<img src="{escape(picture)}" alt="{escape(product["grade"])} {heading}" class="modal-structure-img" loading="lazy" decoding="async">'))
    facts = [('제품 ID', product['id']), ('제품군', label)]
    for field, name in [('series', '계열'), ('color', '색상'), ('process', '적용 공정')]:
        value = option_label(product, field)
        if value:
            facts.append((name, value))
    for name, value in [('용도', product.get('application')), ('CAS No.', cas_no(product) if not product.get('casNo') else ''),
                        ('C.I. Name', ci_name(product) if 'C.I. Name' not in product['specs'] else ''),
                        ('포장 단위', packaging(product) if '포장 단위' not in product['specs'] and 'Package' not in product['specs'] else '')]:
        if value:
            facts.append((name, value))
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>{escape(title)}</title>
<meta content="{escape(description)}" name="description"/>
<meta content="{escape(image)}" property="og:image"/>
<meta content="{escape(image_alt)}" property="og:image:alt"/>
<link href="css/style.css" rel="stylesheet"/>
</head>
<body class="page-product">
<main data-product-id="{escape(product['id'])}" id="main-content" tabindex="-1">
<section class="section">
<div class="container product-page">
<article class="post-article">
<a class="post-back-link" href="{escape(category_url(product['category']))}"><span aria-hidden="true" class="icon icon-back"></span>{escape(label)} 목록으로</a>
<header class="post-header">
<span class="modal-category-tag">{escape(label)}</span>
<h1>{escape(product['grade'])}</h1>
{f'<p class="post-summary">{escape(subtitle)}</p>' if subtitle else ''}
{f'<div aria-label="제품 태그" class="content-tags">{tags}</div>' if tags else ''}
</header>
{section('한눈에 보기', f'<table class="modal-table">{rows(facts)}</table>')}
{''.join(parts)}
<div class="product-page-actions">
<a class="btn btn-primary" href="contact.html?product={quote(product['grade'])}">이 제품 문의하기</a>
<a class="text-link" href="products.html?product={quote(product['id'])}">제품 목록에서 비교하기</a>
</div>
</article>
</div>
</section>
</main>
<script src="js/app.js"></script>
</body>
</html>
'''


def fit(draw, text, font_path, sizes, width):
    from PIL import ImageFont
    for size in sizes:
        font = ImageFont.truetype(str(font_path), size)
        if draw.textlength(text, font=font) <= width:
            return font, [text]
    font = ImageFont.truetype(str(font_path), sizes[-1])
    words, lines = text.split(' '), ['']
    for word in words:
        trial = (lines[-1]+' '+word).strip()
        if draw.textlength(trial, font=font) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return font, lines[:3]


def draw_share_image(product, qualifier, path):
    """1200x630 link preview: brand red rule, category, grade, ID and swatches from the catalog."""
    from PIL import Image, ImageDraw, ImageFont
    bold, medium = FONTS/'Pretendard-Bold.woff2', FONTS/'Pretendard-Medium.woff2'
    if not bold.is_file():
        raise RuntimeError('Pretendard is missing: run npm ci before building product share images')
    image = Image.new('RGB', (1200, 630), 'white')
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 1200, 16], fill=BRAND_RED)
    small = ImageFont.truetype(str(medium), 30)
    draw.text((80, 72), '주식회사 케미존', font=small, fill=BRAND_RED)
    category = LABELS[product['category']]
    series = option_label(product, 'series')
    draw.text((80, 150), category + (f' · {series}' if series else ''), font=small, fill=(90, 90, 90))
    swatches = [s['hex'] for s in product.get('swatches', [])][:4]
    width = 1040 - (150 if swatches else 0)
    font, lines = fit(draw, product['grade'], bold, [96, 84, 72, 60, 52], width)
    y = 210
    for line in lines:
        draw.text((80, y), line, font=font, fill=(17, 17, 17))
        y += int(font.size*1.2)
    extra = qualifier or ''
    if extra:
        draw.text((80, y+8), extra, font=small, fill=(90, 90, 90))
    for index, colour in enumerate(swatches):
        top = 150 + index*96
        draw.rectangle([1040, top, 1120, top+80], fill=colour, outline=(200, 200, 200))
    draw.line([80, 520, 1120, 520], fill=(225, 225, 225), width=2)
    label = '제품 ID  '+product['id']
    tail = 'www.chemizone.co.kr'
    draw.text((80, 548), label, font=small, fill=(90, 90, 90))
    # Long IDs take the whole line; the address is only decoration.
    if draw.textlength(label+'    '+tail, font=small) <= 1040:
        draw.text((1120-draw.textlength(tail, font=small), 548), tail, font=small, fill=(90, 90, 90))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.quantize(colors=64, dither=Image.Dither.NONE).save(path, optimize=True)


def share_image(product, qualifier, web, keep):
    key = '|'.join([OG_LAYOUT, product['id'], product['grade'], qualifier, LABELS[product['category']],
                    option_label(product, 'series'), *[s['hex'] for s in product.get('swatches', [])][:4]])
    name = f'{OG_FOLDER}/{product_slug(product["id"])}-{hashlib.sha256(key.encode()).hexdigest()[:8]}.png'
    keep.add(name)
    if not (web/name).is_file():
        draw_share_image(product, qualifier, web/name)
    return name


def render(root, web, products):
    """Write product-*.html and their share images; remove pages of products that no longer exist."""
    names = {}
    for product in products:
        name = page_name(product)
        if name in names.values():
            raise ValueError(f'Two products map to the same page: {name}')
        names[product['id']] = name
    extra = qualifiers(products)
    keep = set()
    for product in products:
        image = share_image(product, extra[product['id']], web, keep)
        alt = f'{product["grade"]} {LABELS[product["category"]]} 제품 소개 이미지'
        (web/names[product['id']]).write_text(page_html(product, extra[product['id']], web, image, alt), encoding='utf-8', newline='\n')
    for path in web.glob(PREFIX+'*.html'):
        if path.name not in names.values():
            path.unlink()
            for stale in web.glob(path.name+'.md'):
                stale.unlink()
    for path in (web/OG_FOLDER).glob('*.png'):
        if f'{OG_FOLDER}/{path.name}' not in keep:
            path.unlink()
    return names


def structured_data(product, canonical, image, description):
    """schema.org Product for one page; brand only where the site names the product line."""
    data = {'@context': 'https://schema.org', '@type': 'Product', 'name': product['grade'], 'sku': product['id'],
            'description': description, 'image': [image], 'url': canonical, 'category': LABELS[product['category']]}
    if product['category'] in OWN_LINES:
        data['brand'] = {'@type': 'Brand', 'name': OWN_LINES[product['category']]}
    properties = chemistry_pairs(product) + spec_pairs(product)
    if properties:
        data['additionalProperty'] = [{'@type': 'PropertyValue', 'name': plain(str(k)), 'value': plain(str(v))} for k, v in properties]
    return data
