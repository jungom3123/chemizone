"""Build the research page from editable content."""
from pathlib import Path
from html import escape
from datetime import date
from bs4 import BeautifulSoup
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'content/research/page.json'
WEB = ROOT / 'web_build'
LIMITS = {'title': 80, 'eyebrow': 120, 'intro': 1000, 'description': 1000,
          'projectsEyebrow': 120, 'projectsTitle': 200,
          'projectsIntro': 1000, 'contactTitle': 160, 'contactDescription': 1000,
          'contactButton': 40}


def checked_text(data, key, limit, required=True):
    value = data.get(key, '')
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f'{key}: 내용을 {limit}자 이내로 입력해 주세요.')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]', value):
        raise ValueError(f'{key}: 지원하지 않는 문자가 포함되어 있습니다.')
    return value.strip()


def validate(data):
    if not isinstance(data, dict) or data.get('id') != 'research':
        raise ValueError('연구개발 페이지의 입력 형식을 확인해 주세요.')
    result = {'id': 'research'}
    for key, limit in LIMITS.items():
        result[key] = checked_text(data, key, limit, key not in {'eyebrow', 'projectsEyebrow', 'intro', 'projectsTitle', 'projectsIntro'})
    projects = data.get('projects')
    if not isinstance(projects, list) or len(projects) > 12:
        raise ValueError('개발 부문은 최대 12개까지 등록할 수 있습니다.')
    result['projects'] = []
    ids = {'main-content', 'projects-heading', 'rnd-contact-heading',
           'nav-menu-list', 'menu-toggle-btn', 'nav-logo-link', 'nav-home', 'nav-about', 'nav-business',
           'nav-products', 'nav-rnd', 'nav-blog', 'nav-contact'}
    for item in projects:
        if not isinstance(item, dict):
            raise ValueError('개발 부문의 입력 형식을 확인해 주세요.')
        identifier = item.get('id', '')
        if not isinstance(identifier, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', identifier) or identifier in ids or identifier+'-heading' in ids:
            raise ValueError('개발 부문 ID가 올바르지 않거나 중복되었습니다.')
        ids.update({identifier, identifier+'-heading'})
        result['projects'].append({'id': identifier,
            'name': ' '.join(checked_text(item, 'name', 80).split()),
            'description': checked_text(item, 'description', 6000)})
    return result


def load(source=None):
    return validate(json.loads((source or SOURCE).read_text(encoding='utf-8')))


def multiline(value):
    return '<br/>'.join(escape(line) for line in value.splitlines())


def render(root, web):
    WEB = web
    data = load(root/'content/research/page.json')
    path = WEB / 'rnd.html'
    original = path.read_text(encoding='utf-8')
    soup = BeautifulSoup(original, 'html.parser')
    old_description = soup.select_one('meta[name="description"]')['content']
    selectors = {'title': 'h1', 'eyebrow': '.about-hero .section-subtitle', 'intro': '.about-hero p',
        'projectsEyebrow': '.rnd-projects .section-subtitle',
        'projectsTitle': '#projects-heading', 'projectsIntro': '.rnd-projects .section-title-wrap p',
        'contactTitle': '#rnd-contact-heading', 'contactDescription': '.cta-section p'}
    for key, selector in selectors.items():
        node = soup.select_one(selector)
        node.clear()
        node.append(BeautifulSoup(multiline(data[key]), 'html.parser'))
    # Optional headings: an empty one is removed rather than left as an empty element.
    for key in ['intro', 'projectsTitle', 'projectsIntro']:
        if not data[key]:
            node = soup.select_one(selectors[key])
            if key.endswith('Title'):
                del node.find_parent('section')['aria-labelledby']
            node.decompose()
    for wrapper in ['.rnd-projects .section-title-wrap']:
        if not soup.select_one(wrapper).get_text(strip=True):
            soup.select_one(wrapper).decompose()
    soup.title.string = data['title'] + ' - 주식회사 케미존 (Chemizone)'
    soup.select_one('meta[name="description"]')['content'] = data['description']
    button = soup.select_one('.cta-section a')
    button.clear()
    button.append(data['contactButton'] + ' ')
    button.append(BeautifulSoup('<span class="icon icon-arrow" aria-hidden="true"></span>', 'html.parser'))
    # Fixed destinations and navigation are not editable content.
    button['href'] = 'contact.html?type=development'
    container = soup.select_one('.rnd-projects .container')
    for item in container.select('.rnd-project, .rnd-empty'):
        item.decompose()
    for project in data['projects']:
        key = project['id']
        paragraphs = ''.join('<p>'+multiline(p.strip())+'</p>' for p in re.split(r'\n\s*\n', project['description']) if p.strip())
        markup = (f'<article class="rnd-project" id="{key}" aria-labelledby="{key}-heading"><div class="rnd-project-copy">'
                  f'<div class="rnd-project-heading"><h3 id="{key}-heading">{escape(project["name"])}</h3></div>'
                  + paragraphs + '</div></article>')
        container.append(BeautifulSoup(markup, 'html.parser'))
    if not data['projects']:
        container.append(BeautifulSoup('<p class="rnd-empty">등록된 개발 부문이 없습니다.</p>', 'html.parser'))
    html = str(BeautifulSoup(str(soup), 'html.parser')).strip() + '\n'
    # Ignore formatting-only differences when determining content freshness.
    changed = BeautifulSoup(original, 'html.parser').get_text(' ', strip=True) != soup.get_text(' ', strip=True)
    changed = changed or old_description != data['description']
    path.write_text(html, encoding='utf-8', newline='\n')
    if changed:
        ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
        ET.register_namespace('', ns)
        tree = ET.parse(WEB / 'sitemap.xml')
        for entry in tree.getroot():
            if entry.find('{'+ns+'}loc').text.endswith('/rnd.html'):
                entry.find('{'+ns+'}lastmod').text = date.today().isoformat()
        ET.indent(tree, space='  ')
        tree.write(WEB / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    return data


def build():
    from build_site import build_site
    return build_site(ROOT)


if __name__ == '__main__':
    build()
