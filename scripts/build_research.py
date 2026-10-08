"""Build the research page and both pipeline diagrams from editable content."""
from pathlib import Path
from html import escape
from datetime import date
from bs4 import BeautifulSoup
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'content/research/page.json'
WEB = ROOT / 'web_build'
STAGES = ['요구사항', '배합개발', 'Lab평가', 'Pilot', '고객평가', '양산']
GROUPS = ['DEVELOPMENT', 'VALIDATION', 'INDUSTRIALIZATION']
FILLS = ['#edf6f0', '#eef4fc', '#f4f0fa']
INKS = ['#526e63', '#42628a', '#70558c']
LIMITS = {'title': 80, 'eyebrow': 120, 'intro': 1000, 'description': 1000,
          'pipelineTitle': 120, 'projectsEyebrow': 120, 'projectsTitle': 200,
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
        result[key] = checked_text(data, key, limit, key not in {'eyebrow', 'projectsEyebrow'})
    projects = data.get('projects')
    if not isinstance(projects, list) or len(projects) > 12:
        raise ValueError('개발 부문은 최대 12개까지 등록할 수 있습니다.')
    result['projects'] = []
    ids = {'main-content', 'pipeline-heading', 'projects-heading', 'rnd-contact-heading',
           'nav-menu-list', 'menu-toggle-btn', 'nav-logo-link', 'nav-home', 'nav-about',
           'nav-products', 'nav-rnd', 'nav-blog', 'nav-contact'}
    for item in projects:
        if not isinstance(item, dict):
            raise ValueError('개발 부문의 입력 형식을 확인해 주세요.')
        identifier = item.get('id', '')
        if not isinstance(identifier, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', identifier) or identifier in ids or identifier+'-heading' in ids:
            raise ValueError('개발 부문 ID가 올바르지 않거나 중복되었습니다.')
        ids.update({identifier, identifier+'-heading'})
        stage = item.get('stage')
        if type(stage) is not int or not 1 <= stage <= 6:
            raise ValueError('개발 단계는 01 요구사항부터 06 양산 중에서 선택해 주세요.')
        result['projects'].append({'id': identifier,
            'name': ' '.join(checked_text(item, 'name', 80).split()),
            'description': checked_text(item, 'description', 6000), 'stage': stage})
    return result


def load(source=None):
    return validate(json.loads((source or SOURCE).read_text(encoding='utf-8')))


def wrap_name(value, limit):
    lines, line, width = [], '', 0
    for char in value:
        size = 1 if unicodedata.east_asian_width(char) in {'W', 'F'} else (.35 if char.isspace() else (1 if char in 'WM@#%&' else .75))
        if line and width + size > limit:
            lines.append(line.rstrip()); line, width = '', 0
        if not line and char.isspace():
            continue
        line += char; width += size
    if line:
        lines.append(line.rstrip())
    return lines


def product_lines(projects, stage, limit):
    lines = []
    for project in projects:
        if project['stage'] == stage:
            if lines:
                lines.append('')
            lines.extend(wrap_name(project['name'], limit))
    return lines


def pipeline_description(projects):
    process = '. '.join(f'{i+1:02d} {label}' for i, label in enumerate(STAGES))
    positions = ' '.join(f'{p["name"]}: {p["stage"]:02d} {STAGES[p["stage"]-1]}.' for p in projects)
    return f'제품 개발 파이프라인. {process}. {positions}'.strip()


def svg_text(x, y, value, size=16, anchor='start', weight=600):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(value)}</text>'


def svg_document(width, height, body, projects):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">\n'
            '<title id="title">PRODUCT DEVELOPMENT PIPELINE</title>\n'
            f'<desc id="desc">{escape(pipeline_description(projects))}</desc>\n'
            '<style>text{font-family:Pretendard,"Noto Sans KR","Malgun Gothic",sans-serif;fill:#253331}</style>\n'
            + '\n'.join(body) + '\n</svg>\n')


def diagram(projects, mobile=False):
    body = [svg_text(0, 22 if mobile else 24, 'PRODUCT DEVELOPMENT PIPELINE', 14)]
    grouped = {stage: product_lines(projects, stage, 9.0 if mobile else 9.5) for stage in range(1, 7)}
    heights = {stage: len(lines) * 22 + 20 if lines else 0 for stage, lines in grouped.items()}
    if mobile:
        top = 44
        for group in range(3):
            first, second = group * 2 + 1, group * 2 + 2
            y1 = top + max(74, heights[first] / 2 + 50)
            y2 = y1 + max(66, heights[first] / 2 + heights[second] / 2 + 28)
            bottom = y2 + max(46, heights[second] / 2 + 20)
            body += [f'<rect x="0" y="{top}" width="320" height="{bottom-top}" rx="12" fill="{FILLS[group]}"/>',
                     svg_text(24, top + 33, GROUPS[group], 15),
                     f'<path d="M26 {y1}V{y2-36}" fill="none" stroke="{INKS[group]}" stroke-width="1.5"/>']
            for stage, y in [(first, y1), (second, y2)]:
                lines = grouped[stage]
                body += [f'<circle cx="26" cy="{y}" r="{11 if lines else 7}" fill="{FILLS[group]}" stroke="{INKS[group]}" stroke-width="2"/>',
                         svg_text(26, y-18, f'{stage:02d}', 14, 'middle'),
                         svg_text(52, y+7, STAGES[stage-1], 18)]
                if lines:
                    body += [f'<circle cx="26" cy="{y}" r="5" fill="{INKS[group]}"/>',
                             f'<path d="M{108 if stage==4 else 132} {y}H149" stroke="{INKS[group]}" stroke-width="1.5"/>',
                             f'<rect x="149" y="{y-heights[stage]/2}" width="159" height="{heights[stage]}" rx="6" fill="#fff" stroke="{INKS[group]}" stroke-opacity=".4"/>']
                    for j, line in enumerate(lines):
                        body.append(svg_text(228.5, y-heights[stage]/2+25+j*22, line, 15.5, 'middle'))
            top = bottom + 16
        return svg_document(320, int(top), body, projects), int(top)
    for group in range(3):
        x = group * 384
        body += [f'<rect x="{x}" y="52" width="368" height="174" rx="12" fill="{FILLS[group]}"/>',
                 svg_text(x+184, 86, GROUPS[group], 15, 'middle'),
                 f'<path d="M{x+24} 112v-10h320v10" fill="none" stroke="#879c95" stroke-width="1.5"/>']
    body.append('<path d="M94 158H1034" stroke="#879c95" stroke-width="2"/>')
    for stage in range(1, 7):
        x, group, lines = 94+(stage-1)*188, (stage-1)//2, grouped[stage]
        body += [svg_text(x, 139, f'{stage:02d}', 15, 'middle'),
                 f'<circle cx="{x}" cy="158" r="{13 if lines else 7}" fill="{FILLS[group]}" stroke="{INKS[group]}" stroke-width="2"/>',
                 svg_text(x, 196, STAGES[stage-1], 19, 'middle')]
        if lines:
            body += [f'<circle cx="{x}" cy="158" r="6" fill="{INKS[group]}"/>',
                     f'<path d="M{x} 214v31" stroke="{INKS[group]}" stroke-width="1.5"/>',
                     f'<rect x="{x-88}" y="245" width="176" height="{heights[stage]}" rx="8" fill="{FILLS[group]}" stroke="{INKS[group]}" stroke-opacity=".4"/>']
            for j, line in enumerate(lines):
                body.append(svg_text(x, 270+j*22, line, 15.5, 'middle'))
    height = max(245 + max(heights.values(), default=0) + 17, 260)
    return svg_document(1136, height, body, projects), height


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
        'pipelineTitle': '#pipeline-heading', 'projectsEyebrow': '.rnd-projects .section-subtitle',
        'projectsTitle': '#projects-heading', 'projectsIntro': '.rnd-projects .section-title-wrap p',
        'contactTitle': '#rnd-contact-heading', 'contactDescription': '.cta-section p'}
    for key, selector in selectors.items():
        node = soup.select_one(selector)
        node.clear()
        node.append(BeautifulSoup(multiline(data[key]), 'html.parser'))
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
        key, stage = project['id'], project['stage']
        paragraphs = ''.join('<p>'+multiline(p.strip())+'</p>' for p in re.split(r'\n\s*\n', project['description']) if p.strip())
        stage_class = ' rnd-stage-customer' if stage >= 5 else ''
        markup = (f'<article class="rnd-project" id="{key}" aria-labelledby="{key}-heading"><div class="rnd-project-copy">'
                  f'<div class="rnd-project-heading"><h3 id="{key}-heading">{escape(project["name"])}</h3>'
                  f'<div class="rnd-project-status"><span class="rnd-stage{stage_class}"><span>{stage:02d}</span> {STAGES[stage-1]}</span></div></div>'
                  + paragraphs + '</div></article>')
        container.append(BeautifulSoup(markup, 'html.parser'))
    if not data['projects']:
        container.append(BeautifulSoup('<p class="rnd-empty">등록된 개발 부문이 없습니다.</p>', 'html.parser'))
    assets = []
    for mobile in [False, True]:
        name = 'rnd-pipeline-' + ('mobile' if mobile else 'desktop') + '.svg'
        svg, height = diagram(data['projects'], mobile)
        digest = hashlib.sha256(svg.encode('utf-8')).hexdigest()[:12]
        node = soup.select_one('.rnd-pipeline source' if mobile else '.rnd-pipeline img')
        node['srcset' if mobile else 'src'] = 'assets/' + name + '?v=' + digest
        node['height'] = str(height)
        assets.append((WEB / 'assets' / name, svg))
    soup.select_one('.rnd-pipeline img')['alt'] = pipeline_description(data['projects'])
    html = str(BeautifulSoup(str(soup), 'html.parser')).strip() + '\n'
    # Ignore formatting-only differences when determining content freshness.
    changed = BeautifulSoup(original, 'html.parser').get_text(' ', strip=True) != soup.get_text(' ', strip=True)
    changed = changed or old_description != data['description']
    changed = changed or any(not p.exists() or p.read_text(encoding='utf-8') != svg for p, svg in assets)
    for asset, svg in assets:
        asset.write_text(svg, encoding='utf-8')
    path.write_text(html, encoding='utf-8')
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
