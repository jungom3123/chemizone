"""Build the business page and the home business cards from editable content."""
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup
import json
import re

from catalog_categories import TREE, category_url

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'content/business/page.json'
IMAGE = re.compile(r'assets/business/[a-z0-9-]+\.(svg|webp|jpg|png)')
# Ids already used by the page shell; a division id must not collide with them.
RESERVED = {'main-content', 'business-heading', 'business-contact-heading', 'nav-menu-list',
            'menu-toggle-btn', 'nav-logo-link', 'nav-home', 'nav-about', 'nav-business',
            'nav-products', 'nav-rnd', 'nav-blog', 'nav-contact'}


def checked_text(data, key, limit, required=True):
    value = data.get(key, '')
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f'{key}: 내용을 {limit}자 이내로 입력해 주세요.')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]', value):
        raise ValueError(f'{key}: 지원하지 않는 문자가 포함되어 있습니다.')
    return value.strip()


def checked_image(data, key='image'):
    image = data.get(key)
    if not isinstance(image, dict) or not isinstance(image.get('src'), str) or not IMAGE.fullmatch(image['src']):
        raise ValueError(f'{key}: 이미지 경로를 확인해 주세요.')
    return {'src': image['src'], 'alt': checked_text(image, 'alt', 200, False)}


def checked_list(data, key, limit, required=True):
    items = data.get(key)
    if not isinstance(items, list) or len(items) > limit or (required and not items):
        raise ValueError(f'{key}: 항목은 최대 {limit}개까지 등록할 수 있습니다.')
    return items


def validate(data):
    if not isinstance(data, dict) or data.get('id') != 'business':
        raise ValueError('비즈니스 페이지의 입력 형식을 확인해 주세요.')
    known = {item['id'] for item in TREE} | {child['id'] for item in TREE for child in item.get('children', [])}
    result = {'id': 'business', 'title': checked_text(data, 'title', 40),
              'description': checked_text(data, 'description', 300),
              'intro': checked_text(data, 'intro', 300), 'divisions': [], 'strengths': []}
    ids = set(RESERVED)
    for item in checked_list(data, 'divisions', 8):
        if not isinstance(item, dict) or not isinstance(item.get('visible'), bool):
            raise ValueError('사업 분야의 입력 형식을 확인해 주세요.')
        key = item.get('id', '')
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', key) or ids & {key, key+'-heading', key+'-tab'}:
            raise ValueError('사업 분야 ID가 올바르지 않거나 중복되었습니다.')
        ids |= {key, key+'-heading', key+'-tab'}
        division = {'id': key, 'visible': item['visible'],
                    'tab': checked_text(item, 'tab', 20), 'title': checked_text(item, 'title', 40),
                    'englishTitle': checked_text(item, 'englishTitle', 60),
                    'intro': checked_text(item, 'intro', 1200), 'image': checked_image(item)}
        home = item.get('home')
        if not isinstance(home, dict):
            raise ValueError(f'{key}: 홈 카드 내용을 확인해 주세요.')
        division['home'] = {'eyebrow': checked_text(home, 'eyebrow', 40), 'headline': checked_text(home, 'headline', 40),
                            'description': checked_text(home, 'description', 80), 'image': checked_image(home)}
        explainer = item.get('explainer')
        if explainer is not None:
            if not isinstance(explainer, dict):
                raise ValueError(f'{key}: 설명 블록을 확인해 주세요.')
            division['explainer'] = {'label': checked_text(explainer, 'label', 30), 'title': checked_text(explainer, 'title', 80),
                                     'steps': [checked_text({'step': s}, 'step', 30) for s in checked_list(explainer, 'steps', 6)],
                                     'body': checked_text(explainer, 'body', 1200)}
        division['areas'] = []
        for area in checked_list(item, 'areas', 6):
            if not isinstance(area, dict):
                raise ValueError(f'{key}: 사업 영역 형식을 확인해 주세요.')
            division['areas'].append({'title': checked_text(area, 'title', 40),
                                      'englishTitle': checked_text(area, 'englishTitle', 60, False),
                                      'description': checked_text(area, 'description', 300), 'image': checked_image(area)})
        lineup = item.get('lineup')
        if not isinstance(lineup, dict):
            raise ValueError(f'{key}: 라인업 표를 확인해 주세요.')
        columns = [checked_text({'c': c}, 'c', 30) for c in checked_list(lineup, 'columns', 6)]
        rows = []
        for row in checked_list(lineup, 'rows', 20):
            if not isinstance(row, list) or len(row) != len(columns):
                raise ValueError(f'{key}: 라인업 표의 칸 수가 맞지 않습니다.')
            rows.append([checked_text({'v': v}, 'v', 300) for v in row])
        # Listing a column name in hiddenColumns drops that column from the page, e.g. a brand column.
        hidden = lineup.get('hiddenColumns', [])
        if not isinstance(hidden, list) or any(name not in columns[1:] for name in hidden):
            raise ValueError(f'{key}: 숨길 열 이름을 확인해 주세요.')
        keep = [i for i, name in enumerate(columns) if name not in hidden]
        division['lineup'] = {'title': checked_text(lineup, 'title', 60), 'columns': [columns[i] for i in keep],
                              'rows': [[row[i] for i in keep] for row in rows]}
        division['products'] = []
        for link in checked_list(item, 'products', 6, False):
            if not isinstance(link, dict) or link.get('category') not in known:
                raise ValueError(f'{key}: 제품 링크의 분류를 확인해 주세요.')
            division['products'].append({'label': checked_text(link, 'label', 40), 'category': link['category']})
        result['divisions'].append(division)
    if not any(d['visible'] for d in result['divisions']):
        raise ValueError('공개할 사업 분야가 한 개 이상 필요합니다.')
    for item in checked_list(data, 'strengths', 4):
        if not isinstance(item, dict):
            raise ValueError('강점 항목의 형식을 확인해 주세요.')
        result['strengths'].append({'title': checked_text(item, 'title', 30), 'description': checked_text(item, 'description', 120)})
    return result


def load(source=None):
    return validate(json.loads((source or SOURCE).read_text(encoding='utf-8')))


def lines(value):
    return '<br/>'.join(escape(line) for line in value.splitlines())


def image(item, cls, width, height, loading='lazy'):
    alt = escape(item['alt'])
    return (f'<img class="{cls}" src="{item["src"]}" alt="{alt}" width="{width}" height="{height}" '
            f'loading="{loading}" decoding="async"/>')


def division_markup(d):
    key = d['id']
    parts = [f'<section class="business-panel" id="{key}" aria-labelledby="{key}-heading">',
             '<div class="business-panel-head">',
             '<div class="business-panel-copy">',
             f'<span class="section-subtitle">{escape(d["englishTitle"])}</span>',
             f'<h2 id="{key}-heading">{escape(d["title"])}</h2>',
             f'<p>{lines(d["intro"])}</p></div>',
             f'<figure class="business-panel-visual">{image(d["image"], "", 1200, 750)}</figure></div>']
    if 'explainer' in d:
        e = d['explainer']
        steps = ''.join(f'<li><span class="process-step-number">{n:02d}</span>{escape(s)}</li>' for n, s in enumerate(e['steps'], 1))
        parts.append(f'<div class="business-block business-explainer"><h3>{escape(e["label"])}</h3>'
                     f'<p class="business-explainer-title">{escape(e["title"])}</p>'
                     f'<ol class="process-steps">{steps}</ol><p>{lines(e["body"])}</p></div>')
    cards = ''
    for area in d['areas']:
        english = f'<span class="business-area-eyebrow">{escape(area["englishTitle"])}</span>' if area['englishTitle'] else ''
        cards += (f'<li class="business-area"><figure>{image(area["image"], "", 800, 600)}</figure>'
                  f'<div class="business-area-body">{english}<h4>{escape(area["title"])}</h4>'
                  f'<p>{lines(area["description"])}</p></div></li>')
    parts.append(f'<div class="business-block"><h3>사업 영역</h3><ul class="business-area-grid">{cards}</ul></div>')
    lineup = d['lineup']
    head = ''.join(f'<th scope="col">{escape(c)}</th>' for c in lineup['columns'])
    body = ''.join('<tr><th scope="row">' + escape(row[0]) + '</th>' + ''.join(f'<td>{escape(v)}</td>' for v in row[1:]) + '</tr>'
                   for row in lineup['rows'])
    parts.append(f'<div class="business-block"><h3>{escape(lineup["title"])}</h3>'
                 f'<div class="business-table-wrap" tabindex="0" role="region" aria-label="{escape(lineup["title"])}">'
                 f'<table class="business-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></div>')
    if d['products']:
        links = ''.join(f'<li><a class="text-link" href="{escape(category_url(p["category"]))}">{escape(p["label"])} '
                        '<span class="icon icon-arrow" aria-hidden="true"></span></a></li>' for p in d['products'])
        parts.append(f'<ul class="business-product-links">{links}</ul>')
    parts.append('</section>')
    return ''.join(parts)


def home_card(d):
    # The heading link stretches over the card, so the whole card is clickable but reads as one link.
    headline = ' '.join(f'<span class="home-business-line">{escape(line)}</span>' for line in d['home']['headline'].splitlines())
    return (f'<li class="home-business-card"><figure>{image(d["home"]["image"], "", 1000, 1250)}</figure>'
            f'<div class="home-business-body"><span class="home-business-eyebrow">{escape(d["home"]["eyebrow"])}</span>'
            f'<h3><a href="business.html#{d["id"]}">{headline}</a></h3><p>{escape(d["home"]["description"])}</p>'
            '<span class="home-business-more" aria-hidden="true">자세히 보기 <span class="icon icon-arrow"></span></span>'
            '</div></li>')


def render(root, web):
    data = load(root/'content/business/page.json')
    shown = [d for d in data['divisions'] if d['visible']]
    path = web/'business.html'
    soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    soup.title.string = data['title'] + ' - 주식회사 케미존 (Chemizone)'
    soup.select_one('meta[name="description"]')['content'] = data['description']
    soup.h1.string = data['title']
    soup.select_one('.about-hero p').string = data['intro']
    tabs = soup.select_one('.business-tabs')
    tabs.clear()
    tabs.append(BeautifulSoup(''.join(f'<li><a class="business-tab" id="{d["id"]}-tab" href="#{d["id"]}">{escape(d["tab"])}</a></li>'
                                      for d in shown), 'html.parser'))
    panels = soup.select_one('.business-panels')
    panels.clear()
    panels.append(BeautifulSoup(''.join(division_markup(d) for d in shown), 'html.parser'))
    path.write_text(str(soup).strip()+'\n', encoding='utf-8', newline='\n')

    path = web/'index.html'
    soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    grid = soup.select_one('.home-business-grid')
    grid.clear()
    grid.append(BeautifulSoup(''.join(home_card(d) for d in shown), 'html.parser'))
    strip = soup.select_one('.home-strengths-list')
    strip.clear()
    strip.append(BeautifulSoup(''.join(f'<li><strong class="home-strength-title">{escape(s["title"])}</strong><p>{escape(s["description"])}</p></li>'
                                       for s in data['strengths']), 'html.parser'))
    path.write_text(str(soup).strip()+'\n', encoding='utf-8', newline='\n')
    return data


def build():
    from build_site import build_site
    return build_site(ROOT)


if __name__ == '__main__':
    build()
