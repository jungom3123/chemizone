"""제품 438개의 필터 값·주요 용도·색상 견본·중복 후보를 계산해 검토 표로 낸다. 일회성 도구.

Pillow가 필요하다(`python -m pip install pillow`). 빌드와 검증은 Pillow를 쓰지 않으므로 requirements-dev.txt에는 없다.
입력: content/catalog/products.json, background_catalog/catalog_image/*.png,
      production_artifacts/catalog-review/sources/biocoat-lineup.png (없으면 Biocoat 견본을 건너뜀)
출력: production_artifacts/catalog-review/index.html, proposal.json. 원본(content, web_build)은 바꾸지 않는다.
실행: python scripts/classify_catalog.py            (검토 표만 만든다)
      python scripts/classify_catalog.py --apply    (원본 content/catalog 에 반영. 반영 전 원본에서 한 번만)
"""

import base64
import html
import io
import json
import re
import sys
from copy import deepcopy
from collections import Counter, OrderedDict
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS = ROOT / 'content' / 'catalog' / 'products.json'
CATEGORIES = ROOT / 'content' / 'catalog' / 'categories.json'
ALIASES = ROOT / 'content' / 'catalog' / 'product-aliases.json'
IMAGES = ROOT / 'background_catalog' / 'catalog_image'
OUT = ROOT / 'production_artifacts' / 'catalog-review'
BIOCOAT_IMAGE = OUT / 'sources' / 'biocoat-lineup.png'

# 사용자 답을 받아 적을 상수. 다음 작업이 여기를 고친다.
COLOR_OVERRIDES = {}  # 제품 ID -> 색상 id. 규칙보다 먼저 적용
APPLICATION_OVERRIDES = {}  # 제품 ID -> 주요 용도 문구('' 이면 비움)
REMOVE = {}  # 지울 제품 ID -> 남길 제품 ID
INCLUDE_BIOCOAT_SWATCHES = True

# 사용자 결정 2026-12-09: 복합 산화물 안료 18묶음을 사양 표 하나짜리 제품으로 합친다.
# 묶음마다 맨 앞이 남는 제품 ID이고, 적힌 순서가 합치는 순서다.
MERGE = [
    'yellow-5000 yellow-5000-2 yellow-5000-3',
    'co-blue-1199 co-blue-1199-2 co-blue-1199-3',
    'co-blue-1024 co-blue-1024-2 co-blue-1024-3',
    'co-blue-1201 co-blue-1201-2',
    'cobluegreen-1250 cobluegreen-1250-2',
    'green-2500 green-2500-2',
    'green-2024 green-2024-2 green-2024-3',
    'yellow-5970 yellow-5970-2',
    'brown-4128 brown-4128-2 brown-4128-3',
    'brown-4110 brown-4110-2',
    'brown-4130 brown-4130-2',
    'brown-4123 brown-4123-2 brown-4123-3',
    'black-6350 black-6350-2',
    'black-6301-irrcr-free black-6301-irr black-6301',
    'black-3300 black-3300-2',
    'violet-7000 violet-7000-2',
    'black-6302-irr black-6302',
    'black-6303-irr black-6303'
]
# 같은 사양 키의 값이 묶음 안에서 다를 때 쓸 값. 남는 제품 ID -> {키: 값}.
# green-2024: 사용자 결정 2026-12-09. Al이 들어간 표기(Co-Al-Ni-Ti)가 잘못이다.
SPEC_CONFLICT_RESOLUTIONS = {'green-2024': {'Composition': 'Co-Zn-Ni-Ti'}}
GRADE_SUFFIX = re.compile(r'\s*\((Cr Free|IRR|IRR/Cr Free)\)\s*$', re.I)
NEW_FIELDS = ['color', 'series', 'process', 'application', 'swatches', 'formerGrades']
FILTER_LABEL = {
    ('cleaner', 'process'): '세정 방식', ('coating', 'process'): '공정', ('inorganic', 'color'): '색상',
    ('organic', 'color'): '색상', ('dye', 'color'): '색상', ('inorganic', 'series'): '계열',
    ('organic', 'series'): '산지', ('dye', 'series'): '종류', ('flame', 'series'): '계열'
}  # fmt: skip
# 필터 값의 화면 순서(명세 3-2절)
OPTION_ORDER = {
    ('cleaner', 'process'): ['spray', 'ultrasonic', 'immersion'],
    ('coating', 'process'): ['1coat-rtr', '2coat-rtr', '1coat-dipping'],
    ('inorganic', 'series'): ['complex-oxide', 'iron-oxide', 'ultramarine', 'hybrid', 'chrome-oxide'],
    ('organic', 'series'): ['china', 'india'],
    ('dye', 'series'): ['solvent', 'disperse', 'vat', 'pigment', 'mixed'],
    ('flame', 'series'): ['brominated', 'non-brominated', 'inorganic']
}  # fmt: skip

CATEGORY_LABEL = {
    'cleaner': 'Biocle',
    'coating': 'Biocoat',
    'inorganic': '무기안료',
    'organic': '유기안료',
    'dye': '염료',
    'paper': '제지약품',
    'battery': '이차전지 소재',
    'flame': '난연제 / 방염제'
}
COLOR_LABEL = OrderedDict(
    yellow='노랑', orange='주황', red='빨강', violet='보라', blue='파랑', green='초록', brown='갈색', black='검정'
)
WORD_COLOR = {
    'yellow': 'yellow', 'orange': 'orange', 'red': 'red', 'violet': 'violet', 'purple': 'violet',
    'blue': 'blue', 'green': 'green', 'brown': 'brown', 'black': 'black'
}  # fmt: skip
ABBR_COLOR = {'y': 'yellow', 'o': 'orange', 'r': 'red', 'v': 'violet', 'br': 'brown', 'bk': 'black', 'b': 'blue', 'g': 'green'}
CI_KEYS = ['C.I. Name', 'Color Index No.', 'CIGN', 'C.I. No.', '계통/규격']
# 사용자 결정(Hybridized Pigment 7개)
HYBRID_COLOR = {
    'hycb-1030': 'yellow', 'hycb-0530': 'orange', 'hycb-0032': 'orange', 'hyb-0560': 'orange',
    'hyb-0054': 'orange', 'hyb-6410': 'yellow', 'hob-3730': 'red'
}  # fmt: skip
TODA_TYPE_COLOR = {
    'red type': 'red', 'easy dispersion type': 'red', 'normal type': 'red', 'universal type': 'red',
    'special type': 'red', 'yellow type': 'yellow', 'black type': 'black', 'tan pigment': 'brown',
    'tan pigments': 'brown'
}  # fmt: skip
NUBIOLA_VIOLET = {'v-2', 'v-5', 'v-8', 'nubix-v-5', 'nubix-v-8', 'nubix-v-10', 'nubix-v-60'}

BIOCOAT_PROCESS = {
    '2coat-rtr': 'biocoat-5608g biocoat-5800 biocoat-6000 biocoat-6100 biocoat-primer-1080 biocoat-primer-2080 '
    'biocoat-primer-3733 biocoat-top-3080 biocoat-top-3708',
    '1coat-rtr': 'biocoat-3308w',
    '1coat-dipping': 'biocoat-3308d biocoat-1300d'
}  # fmt: skip
BIOCOAT_USER_DECIDED = set('biocoat-primer-1080 biocoat-primer-2080 biocoat-primer-3733 biocoat-top-3080 biocoat-top-3708'.split())
BIOCLE_PROCESS = [
    ('spray', 'biocle-63sb biocle-340 biocle-878nr biocle-341 biocle-830ls biocle-87nr biocle-b52 biocle-7d biocle-lc350s'),
    ('ultrasonic', 'biocle-20ld biocle-221dc biocle-30ld biocle-g200'),
    ('immersion', 'biocle-860'),
    ('ultrasonic immersion', 'biocle-842ld biocle-42ld biocle-832ld'),
    ('spray ultrasonic immersion', 'biocle-44sb')
]  # fmt: skip
BIOCLE_USER_DECIDED = {'biocle-44sb'}
PROCESS_LABEL = {
    'spray': '스프레이', 'ultrasonic': '초음파', 'immersion': '침지',
    '1coat-rtr': '1-Coat RTR', '2coat-rtr': '2-Coat RTR', '1coat-dipping': '1-Coat Dipping'
}  # fmt: skip
FIELD_LABEL = {'color': '색상', 'series': '계열·산지·종류', 'process': '공정·세정 방식'}
FLAME_SERIES = {
    'brominated': 'bddp bps dbdpe dbdpo ebtbp tbba',
    'non-brominated': 'app-ammonium-polyphosphate gs-guanidine-sulphamate mca-melamine-cyanurate '
    'mpp-melamine-polyphosphate tpp-triphenyl-phosphate',
    'inorganic': '삼산화안티몬-antimony-trioxide 수산화마그네슘-magnesium-hydroxide 수산화알루미늄-aluminum-hydroxide zb-zinc-borate'
}  # fmt: skip
SERIES_LABEL = {
    'complex-oxide': '복합 산화물', 'iron-oxide': '산화철', 'ultramarine': '울트라마린', 'hybrid': '하이브리드',
    'chrome-oxide': '산화크롬', 'china': '중국산', 'india': '인도산', 'solvent': '용제 염료', 'disperse': '분산 염료',
    'vat': '배트 염료', 'pigment': '아조·다환 안료', 'mixed': '혼합·미표기', 'brominated': '브롬계',
    'non-brominated': '비브롬계', 'inorganic': '무기계'
}  # fmt: skip
VALUE_LABEL = {**COLOR_LABEL, **PROCESS_LABEL, **SERIES_LABEL}
SERIES_EXPECT = {
    'inorganic': {'complex-oxide': 52, 'iron-oxide': 51, 'ultramarine': 41, 'hybrid': 7, 'chrome-oxide': 2},
    'organic': {'china': 56, 'india': 46},
    'dye': {'solvent': 83, 'disperse': 20, 'vat': 7, 'pigment': 15, 'mixed': 3},
    'flame': {'brominated': 6, 'non-brominated': 5, 'inorganic': 4}
}  # fmt: skip
FILTERS = {  # 분류 -> 필터가 있는 필드
    'cleaner': ['process'], 'coating': ['process'], 'inorganic': ['color', 'series'],
    'organic': ['color', 'series'], 'dye': ['color', 'series'], 'flame': ['series']
}  # fmt: skip
SWATCH_EXPECT = {
    'Toda color (Japan).png': 23, 'Toda color (China).png': 21, 'grace color.png': 7, 'Chrome oxide green.png': 2,
    'Hybridized Pigment.png': 7, 'Complex Inorganic Color Pigment.png': 23, 'Cr-free pigment.png': 13,
    'Infrared reflective pigment.png': 16, 'India Organic Pigment.png': 46, 'Arimoto Chemical.png': 35
}  # fmt: skip

failures = []  # 명세 단언과 어긋난 것. 검토 표에 싣고 마지막에 0이 아닌 코드로 끝낸다.


def check(cond, msg):
    if not cond:
        failures.append(msg)


def ids(text):
    return text.split()


def color_in_words(text):
    """색 낱말이 나오는 자리를 모두 찾고 가장 뒤의 것(낱말 경계 없이)."""
    low = text.lower()
    best = None
    for word, color in WORD_COLOR.items():
        pos = low.rfind(word)
        if pos >= 0 and (best is None or pos > best[0]):
            best = (pos, color)
    return best[1] if best else None


def color_from_ci(text):
    c = color_in_words(text)
    if c:
        return c
    m = re.search(r'P\.(Br|Bk|Y|O|R|V|B|G)\.', text, re.I)
    return ABBR_COLOR[m.group(1).lower()] if m else None


def ci_basis(specs):
    for key in CI_KEYS:
        value = specs.get(key)
        if value:
            c = color_from_ci(str(value))
            if c:
                return key, str(value), c
    return None


def catalog_basis(p):
    """규칙 3번. (색, 근거 설명) 또는 None."""
    s = p['specs']
    family = str(s.get('제품군', ''))
    if family.startswith('Toda Color'):
        kind = str(s.get('분류', '')).strip()
        c = TODA_TYPE_COLOR.get(kind.lower())
        return (c, '분류: ' + kind) if c else None
    if 'TINTING STRENGTH' in s:
        return ('violet' if p['id'] in NUBIOLA_VIOLET else 'blue', 'Nubiola 울트라마린(TINTING STRENGTH 있음)')
    if family == 'Chrome Oxide Green':
        return 'green', '제품군: Chrome Oxide Green'
    return None


def process_from_specs(p):
    """사양(사용방법, 적용 공정, 코팅 시스템)에서 읽은 공정 집합과 출처 설명."""
    s = p['specs']
    if p['category'] == 'coating':
        v = s.get('코팅 시스템')
        if not v:
            return None, '사양에 없음'
        key = v.lower().replace('-', '').replace(' ', '')
        return ({'1coatrtr': '1coat-rtr', '2coatrtr': '2coat-rtr', '1coatdipping': '1coat-dipping'}.get(key),), '코팅 시스템: ' + v
    for k in ('사용방법', '적용 공정'):
        if s.get(k):
            text, src = str(s[k]), k + ': ' + str(s[k])
            break
    else:
        text, src = p['name'], 'name(사양에 없음)'
    low = text.lower()
    found = [n for n, cond in (('spray', 'spray' in low), ('ultrasonic', '초음파' in text), ('immersion', re.search('침지|침적|dip', low) is not None)) if cond]
    return tuple(found), src


def biocle_application(p):
    soup = BeautifulSoup(p['description'], 'html.parser')
    for h in soup.find_all('h5'):
        if h.get_text(strip=True) == '용도':
            lst = h.find_next_sibling(['ol', 'ul'])
            if lst is None:
                break
            items = [li.get_text(' ', strip=True) for li in lst.find_all('li')]
            out = ''
            for item in items:
                cand = item if not out else out + ' / ' + item
                if len(cand) > 200:
                    break
                out = cand
            return out, 'description의 용도 목록'
    return p['name'], 'name'


def application_for(p):
    c, s = p['category'], p['specs']
    if c == 'cleaner':
        return biocle_application(p)
    if c == 'coating':
        if '적용 부위' in s:
            return str(s['적용 부위']), '사양 적용 부위'
        return re.sub(r'^- ', '', p['name']), 'name(맨 앞 "- " 제거)'
    if c in ('flame', 'paper', 'battery'):
        return p['name'], 'name'
    return '', ''


def classify(products):
    """제품마다 color, series, process, application과 색상 규칙을 정한다(순수 함수)."""
    result = {}
    flame_of = {i: k for k, v in FLAME_SERIES.items() for i in ids(v)}
    biocoat_of = {i: k for k, v in BIOCOAT_PROCESS.items() for i in ids(v)}
    biocle_of = {}
    for proc, vv in BIOCLE_PROCESS:
        for i in ids(vv):
            biocle_of[i] = proc.split()
    for p in products:
        pid, cat, s = p['id'], p['category'], p['specs']
        r = {'color': [], 'colorRule': '', 'series': [], 'process': [], 'application': '', 'applicationSource': '',
             'colorByCi': '', 'ciKey': '', 'ciValue': '', 'colorBasis': ''}  # fmt: skip
        if cat in ('inorganic', 'organic', 'dye'):
            by_name = color_in_words(p['grade'])
            ci = ci_basis(s)
            if ci:
                r['colorByCi'], r['ciKey'], r['ciValue'] = ci[2], ci[0], ci[1]
            cat3 = catalog_basis(p)
            if pid in COLOR_OVERRIDES:
                color, rule = COLOR_OVERRIDES[pid], 'user'
            elif by_name:
                color, rule = by_name, 'name'
            elif ci:
                color, rule, r['colorBasis'] = ci[2], 'ci', ci[0] + ': ' + ci[1]
            elif cat3:
                color, rule, r['colorBasis'] = cat3[0], 'catalog', cat3[1]
            elif pid in HYBRID_COLOR:
                color, rule = HYBRID_COLOR[pid], 'user'
            else:
                color, rule = None, 'unresolved'
            r['color'] = [color] if color else []
            r['colorRule'] = rule
        if cat == 'inorganic':
            family = str(s.get('제품군', ''))
            if 'Composition' in s:
                ser = 'complex-oxide'
            elif 'TINTING STRENGTH' in s or pid == 'india-ultramarine-pigment':
                ser = 'ultramarine'
            elif family.startswith('Toda Color') or 'C.I. No.' in s:
                ser = 'iron-oxide'
            elif 'Hiding power' in s:
                ser = 'hybrid'
            elif family == 'Chrome Oxide Green':
                ser = 'chrome-oxide'
            else:
                ser = None
            r['series'] = [ser] if ser else []
        elif cat == 'organic':
            r['series'] = ['india' if str(s.get('제품군', '')) == 'India Organic Pigment' else 'china']
        elif cat == 'dye':
            first = str(s.get('C.I. Name', '')).strip().split(' ')[0].lower()
            r['series'] = [first if first in ('solvent', 'disperse', 'vat', 'pigment') else 'mixed']
        elif cat == 'flame':
            r['series'] = [flame_of[pid]] if pid in flame_of else []
        elif cat == 'cleaner':
            r['process'] = biocle_of.get(pid, [])
        elif cat == 'coating':
            r['process'] = [biocoat_of[pid]] if pid in biocoat_of else []
        text, src = application_for(p)
        if pid in APPLICATION_OVERRIDES:
            text, src = APPLICATION_OVERRIDES[pid], '사용자 답'
        r['application'], r['applicationSource'] = text, src
        result[pid] = r
    return result


def dup_key(p):
    return {k: v for k, v in p.items() if k != 'id' and v not in (None, '', [], {})}


def record_source(p):
    s = p['specs']
    return str(s['제품군']) if s.get('제품군') else '사양 키: ' + ', '.join(list(s)[:3])


def find_duplicates(products):
    exact = OrderedDict()
    for p in products:
        exact.setdefault(json.dumps(dup_key(p), sort_keys=True, ensure_ascii=False), []).append(p)
    exact_groups = [g for g in exact.values() if len(g) > 1]
    in_exact = {p['id'] for g in exact_groups for p in g}
    names = OrderedDict()
    for p in products:
        base = re.sub(r'\s*\((Cr Free|IRR|IRR/Cr Free)\)\s*$', '', p['grade'], flags=re.I).lower().replace(' ', '')
        names.setdefault((p['category'], base), []).append(p)
    same_name = []
    for (cat, base), group in names.items():
        # 완전 중복 묶음에 속한 제품은 통째로 뺀다
        group = [p for p in group if p['id'] not in in_exact]
        if len(group) < 2:
            continue
        keys = Counter(k for p in group for k in p['specs'])
        conflicts = [k for k, n in keys.items() if n >= 2 and len({json.dumps(p['specs'].get(k), ensure_ascii=False) for p in group if k in p['specs']}) > 1]
        only = {p['id']: [k for k in p['specs'] if keys[k] == 1] for p in group}
        same_name.append({'category': cat, 'ids': [p['id'] for p in group], 'sources': {p['id']: record_source(p) for p in group},
                          'conflicts': conflicts, 'onlyOne': only})  # fmt: skip
    return [[p['id'] for p in g] for g in exact_groups], same_name


# --- 색상 견본 ---------------------------------------------------------------------------------------
# 색 칸 좌표는 그림을 직접 열어 잰 값이다. 칸은 (x, y, 너비, 높이)
# Toda: 행마다 위쪽 줄에 이름이 있어 그림 조각은 칸 위 40px부터 자른다.
def swatch_sheets():
    jp1, jp2 = ('100ed 120ed 130ed 140ed 160ed 180ed 190ed 100rs 120rs 130rs 505r 580r'), ('130pp 130ap tsy-1 tsy-2 tsy-1h tan-10s tan-20s kn-320 kn-340 kn-370 hr-390h')
    cn1, cn2 = ('100cr 120cr 130cr 140cr 160cr 180cr 505r y-50 cb-502'), ('100-eds 120-eds 130-eds 140-eds 160-eds 180-eds tsy-1 tsy-2 tsy-1h tsy-2h tantop-100 cb-740')
    cmplx = ('co-blue-1199 co-blue-1024 co-blue-1024sa4 co-blue-1033 co-blue-1201 co-blue-1201bm cobluegreen-1250 green-2500 '
             'green-2024 yellow-5000 yellow-5150 yellow-5970 brown-4128 brown-4110 brown-4130 brown-4123 black-3702 black-3250lm '
             'black-3500 black-3835 black-6350 black-6301-irrcr-free black-3300')  # fmt: skip
    crfree = 'co-blue-1199-2 co-blue-1024-2 green-2024-2 yellow-5000-2 brown-4128-2 brown-4110-2 brown-4123-2 violet-7000 black-6301-irr black-6302-irr black-6303-irr black-3331 black-3300-2'
    ir_l = 'black-6350-2 black-6301 black-6302 black-6303 co-blue-1199-3 co-blue-1024-3 co-blue-1201-2 cobluegreen-1250-2'
    ir_r = 'green-2500-2 green-2024-3 yellow-5000-3 yellow-5970-2 brown-4128-3 brown-4130-2 brown-4123-3 violet-7000-2'
    sheets = []

    # Toda: 칸 두 개(Full shade, TiO2 Reduction 1:3). 조각은 칸 위 40px부터 칸 아래 3px까지
    def toda(prefix, t1, n1, y1, t2, n2, y2):
        out = []
        for text, n, y0, p in ((t1, n1, y1, 80.6), (t2, n2, y2, 80.65)):
            for k, i in enumerate(ids(text)):
                y = round(y0 + p * k)
                out.append((prefix + i, [(189, y, 162, 38), (479, y, 162, 38)], (0, y - 40, 710, y + 41)))
        return out

    sheets.append(('Toda color (Japan).png', 'Toda Color (Japan)', ['Full shade', 'TiO2 Reduction 1:3'],
                   toda('toda-japan-', jp1, 12, 222, jp2, 11, 1312)))  # fmt: skip
    sheets.append(('Toda color (China).png', 'Toda Color (China)', ['Full shade', 'TiO2 Reduction 1:3'],
                   toda('toda-china-', cn1, 9, 223, cn2, 12, 1071)))  # fmt: skip
    sheets.append(('grace color.png', 'Grace Color', ['Full Strength', 'Reduction 1:5'],
                   [('' + i, [(105, y, 69, 28), (175, y, 70, 28)], (0, y - 1, 710, y + 29))
                    for i, y in zip(ids('red-1100 red-1300 yellow-3130 black-7230 light-brown mid-brown dark-brown'),
                                    [168 + 29 * k for k in range(7)])]))  # fmt: skip
    sheets.append(('Chrome oxide green.png', 'Chrom Oxide Green', ['Full Strength', 'Reduction 1:5'],
                   [('chrome-oxide-nd-812-japan', [(8, 363, 348, 30), (357, 363, 348, 30)], (0, 50, 710, 395)),
                    ('chrome-oxide-green-hc-china', [(8, 730, 348, 30), (357, 730, 348, 30)], (0, 417, 710, 762))]))  # fmt: skip
    hy = []
    for k, i in enumerate(ids('hycb-1030 hycb-0530 hycb-0032 hyb-0560 hyb-0054 hyb-6410 hob-3730')):
        x = round(148 + 81.2 * k)
        hy.append((i, [(x, 112, 58, 30), (x, 143, 58, 30), (x, 174, 58, 30)], ('hybrid', x)))
    sheets.append(('Hybridized Pigment.png', 'Hybridized Pigment', ['Full shade', 'Tint 1/1', 'Tint 1/9'], hy))
    sheets.append(('Complex Inorganic Color Pigment.png', '복합 산화물 안료', ['Masstone', 'Tint'],
                   [(i, [(115, y, 66, 35), (182, y, 66, 35)], (0, y - 2, 710, y + 37))
                    for k, i in enumerate(ids(cmplx)) for y in [round(129 + 38.0 * k)]]))  # fmt: skip
    sheets.append(('Cr-free pigment.png', 'Cr-Free 안료', ['Masstone', 'Tint'],
                   [(i, [(102, y, 71, 36), (174, y, 70, 36)], (0, y - 2, 710, y + 38))
                    for k, i in enumerate(ids(crfree)) for y in [round(175 + 39.3 * k)]]))  # fmt: skip
    ir = []
    for side, text in ((0, ir_l), (1, ir_r)):
        for k, i in enumerate(ids(text)):
            y = round(113 + 86.3 * k)
            ir.append((i, [(74 if side == 0 else 428, y, 36, 82)],
                       (4, y - 1, 358, y + 84) if side == 0 else (358, y - 1, 708, y + 84)))
    sheets.append(('Infrared reflective pigment.png', '적외선 반사 안료', ['Color'], ir))
    return sheets


def swatch_sheets_rows(products):
    """India·Arimoto처럼 제품 ID를 products.json 순서로 대응하는 그림."""
    india = [p['id'] for p in products if p['id'].startswith('india-organic-')]
    oil = [p['id'] for p in products if p['id'].startswith('arimoto-chemical-oil-color-')]
    plast = [p['id'] for p in products if p['id'].startswith('arimoto-chemical-plast-color-')]
    out = [('India Organic Pigment.png', 'India Organic Pigment', ['Full Strength', 'Reduction 1:10'],
            [(i, [(403, y, 151, 31), (555, y, 151, 31)], (0, y - 1, 710, y + 32)) for k, i in enumerate(india) for y in [118 + 33 * k]])]  # fmt: skip
    ari = [(i, [(8, y, 198, 29)], (0, y - 1, 710, y + 30)) for k, i in enumerate(oil) for y in [149 + 31 * k]]
    ari += [(i, [(8, y, 198, 29)], (0, y - 1, 710, y + 30)) for k, i in enumerate(plast) for y in [423 + 31 * k]]
    out.append(('Arimoto Chemical.png', 'Arimoto Chemical', ['Color'], ari))
    return out


def sample(im, box, where):
    """칸 가운데 영역의 평균 색. 채널별 표준편차가 10을 넘으면 실패."""
    x, y, w, h = box
    reg = im.crop((x + w // 4, y + h // 4, x + w - w // 4, y + h - h // 4))
    n = reg.width * reg.height
    raw = reg.tobytes()
    px = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)]
    mean = [sum(p[c] for p in px) / n for c in range(3)]
    sd = [(sum((p[c] - mean[c]) ** 2 for p in px) / n) ** 0.5 for c in range(3)]
    if max(sd) > 10:
        sys.exit('색 칸 표준편차 %.1f > 10: %s (칸 좌표가 테두리나 글자를 밟았을 수 있음)' % (max(sd), where))
    return '#%02X%02X%02X' % tuple(int(m + 0.5) for m in mean)


def png_b64(img):
    buf = io.BytesIO()
    img.save(buf, 'PNG', optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def hybrid_crop(im, x):
    left, col = im.crop((8, 82, 141, 206)), im.crop((x - 2, 82, x + 61, 206))
    out = Image.new('RGB', (left.width + col.width, left.height), 'white')
    out.paste(left, (0, 0))
    out.paste(col, (left.width, 0))
    return out


def extract_swatches(products=None):
    """{제품 ID: [{label, hex}]}, 그림 조각, 그림별 정보를 돌려준다."""
    all_ids = {p['id']: p for p in products}
    sheets = swatch_sheets() + swatch_sheets_rows(products)
    swatches, crops, sheet_info = {}, {}, []
    for fname, title, labels, items in sheets:
        im = Image.open(IMAGES / fname).convert('RGB')
        check(len(items) == SWATCH_EXPECT[fname], '%s: 뽑은 제품 %d개, 기대 %d개' % (fname, len(items), SWATCH_EXPECT[fname]))
        order = []
        for pid, boxes, crop in items:
            check(pid in all_ids, '%s: products.json에 없는 제품 ID %s' % (fname, pid))
            swatches[pid] = [{'label': lab, 'hex': sample(im, b, '%s / %s / %s' % (fname, pid, lab))} for lab, b in zip(labels, boxes)]
            crops[pid] = png_b64(hybrid_crop(im, crop[1]) if crop[0] == 'hybrid' else im.crop(crop))
            order.append(pid)
        sheet_info.append((fname, title, order))
    return swatches, crops, sheet_info


def biocoat_swatches(products):
    ids_ = {p['id'] for p in products}
    if not (INCLUDE_BIOCOAT_SWATCHES and BIOCOAT_IMAGE.exists()):
        return {}, {}, None
    im = Image.open(BIOCOAT_IMAGE).convert('RGB')
    xs = [1195, 1232, 1268, 1305]
    rows = [('biocoat-5608g', 249, ['금색']), ('biocoat-5800', 305, ['금색', '녹색', '청색', '검정']), ('biocoat-3308w', 365, ['유백색']),
            ('biocoat-6000', 419, ['금색', '녹색', '청색', '검정']), ('biocoat-6100', 479, ['금색', '녹색', '청색', '검정']),
            ('biocoat-3308d', 537, ['흰색']), ('biocoat-1300d', 593, ['흰색'])]  # fmt: skip
    swatches, crops = {}, {}
    for pid, y, labs in rows:
        check(pid in ids_, 'Biocoat: products.json에 없는 제품 ID ' + pid)
        swatches[pid] = [{'label': lab, 'hex': sample(im, (xs[k], y, 29, 29), 'biocoat-lineup / %s / %s' % (pid, lab))} for k, lab in enumerate(labs)]
        crops[pid] = png_b64(im.crop((85, y - 18, 1385, y + 47)))
    return swatches, crops, ('biocoat-lineup.png', 'Biocoat 카탈로그 3쪽(제안)', list(swatches))


# --- 검토 표 --------------------------------------------------------------------------------------------
CSS = '''body{font:14px/1.55 "Malgun Gothic",sans-serif;margin:24px auto;max-width:1280px;padding:0 16px;color:#111}
h1{font-size:22px}h2{font-size:17px;margin:36px 0 6px;padding-top:12px;border-top:2px solid #111}h3{font-size:15px;margin:20px 0 6px}
table{border-collapse:collapse;width:100%;margin:6px 0}th,td{border:1px solid #bbb;padding:4px 8px;text-align:left;vertical-align:top}
th{background:#eee}.id{font-family:Consolas,monospace;font-size:12px}.note{color:#555}.warn{color:#a52825;font-weight:700}
.sw{display:inline-block;width:34px;height:20px;border:1px solid #333;vertical-align:middle;margin-right:6px}
img{max-width:100%;height:auto;display:block}.n{white-space:nowrap}'''


def esc(x):
    return html.escape(str(x))


def table(headers, rows):
    if not rows:
        return '<p>없음</p>'
    head = ''.join('<th>%s</th>' % h for h in headers)
    body = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % c for c in r) for r in rows)
    return '<table><tr>%s</tr>%s</table>' % (head, body)


def render_review(products, cls, unresolved, exact, same, swatches, crops, sheet_info, counts, rule_counts, extra):
    by_id = {p['id']: p for p in products}

    def prod(pid):
        p = by_id[pid]
        return ['<span class="id">%s</span>' % esc(pid), esc(p['grade']), esc(CATEGORY_LABEL[p['category']])]

    def col(c):
        return esc(COLOR_LABEL.get(c, c)) if c else '-'

    out = ['<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>제품 분류 검토 표</title><style>%s</style></head><body>' % CSS,
           '<h1>제품 분류 검토 표</h1><p class="note">원본 데이터는 바꾸지 않았다. 아래 값은 계산한 제안이며 사용자 확인 뒤에 원본에 반영한다.</p>']  # fmt: skip
    if failures:
        out.append('<p class="warn">명세와 어긋난 점 %d건</p><ul>%s</ul>' % (len(failures), ''.join('<li>%s</li>' % esc(f) for f in failures)))
    # 1 요약
    out.append('<h2>1. 요약</h2>')
    out.append('<p>제품 %d개. 값을 정하지 못한 제품 %d개. 똑같은 제품 묶음 %d개. 이름만 같은 묶음 %d개. 색상 견본이 있는 제품 %d개(Biocoat 제안 %d개 포함). 주요 용도가 정해진 제품 %d개.</p>'
               % (len(products), len(unresolved), len(exact), len(same), len(swatches), extra['biocoat_n'], extra['app_n']))  # fmt: skip
    out.append(table(['분류', '제품 수', '필터 값별 제품 수'], [
        [esc(CATEGORY_LABEL[c]), sum(1 for p in products if p['category'] == c),
         esc(' / '.join('%s %s %s' % (FIELD_LABEL[f], VALUE_LABEL[k], n) for f, d in counts.get(c, {}).items() for k, n in d.items())) or '필터 없음']
        for c in CATEGORY_LABEL]))  # fmt: skip
    out.append('<p>색상 규칙별 제품 수: ' + esc(', '.join('%s %d' % (k, v) for k, v in rule_counts.items())) + '</p>')
    # 2 미정
    out.append('<h2>2. 값을 정하지 못한 제품</h2>')
    out.append(table(['제품 ID', '제품명', '분류', '빠진 값'], [prod(i) + [esc(', '.join(f for f in FILTERS.get(by_id[i]['category'], []) if not cls[i][f]))] for i in unresolved]))
    # 3 규칙 2, 3
    out.append('<h2>3. 색상 &mdash; 제품명에 색 낱말이 없어 다른 근거로 정한 제품</h2>')
    out.append(table(['제품 ID', '제품명', '분류', '정한 색', '근거'], [
        prod(i) + [col(cls[i]['color'][0]), esc(cls[i]['colorBasis'] + ('  [C.I. 이름]' if cls[i]['colorRule'] == 'ci' else '  [카탈로그 종류 표기]'))]
        for i in cls if cls[i]['colorRule'] in ('ci', 'catalog')]))  # fmt: skip
    # 4 불일치
    out.append('<h2>4. 색상 &mdash; 제품명과 C.I. 이름의 색이 다른 제품</h2>')
    out.append(table(['제품 ID', '제품명', '분류', '제품명의 색(적용한 값)', 'C.I. 이름과 그 색'], [
        prod(i) + [col(cls[i]['color'][0]), esc('%s = %s &rarr; ' % (cls[i]['ciKey'], cls[i]['ciValue'])).replace('&amp;rarr;', '&rarr;') + col(cls[i]['colorByCi'])]
        for i in cls if cls[i]['colorRule'] == 'name' and cls[i]['colorByCi'] and cls[i]['colorByCi'] != cls[i]['color'][0]]))  # fmt: skip
    # 5 Hybridized
    out.append('<h2>5. 색상 &mdash; Hybridized Pigment 7개</h2><p class="note">사용자가 정한 값이다.</p>')
    out.append(table(['제품 ID', '제품명', '분류', '색'], [prod(i) + [col(c)] for i, c in HYBRID_COLOR.items()]))
    # 6 공정
    out.append('<h2>6. 공정과 세정 방식</h2>')
    rows = []
    for p in products:
        if p['category'] not in ('cleaner', 'coating'):
            continue
        spec_proc, src = process_from_specs(p)
        spec_set = set(spec_proc or ())
        mine = set(cls[p['id']]['process'])
        diff = spec_set != mine
        mark = ''
        if diff:
            decided = p['id'] in BIOCLE_USER_DECIDED or p['id'] in BIOCOAT_USER_DECIDED
            mark = '<span class="warn">사양과 다름 (%s)</span>' % ('사용자 결정' if decided else '확인 필요')
        rows.append(prod(p['id']) + [esc(', '.join(PROCESS_LABEL[x] for x in cls[p['id']]['process'])), esc(src), mark])
    out.append(table(['제품 ID', '제품명', '분류', '넣은 값', '사양에서 읽은 값(출처)', '표시'], rows))
    # 7 계열
    out.append('<h2>7. 계열&middot;산지&middot;종류</h2>')
    rows = []
    for c, d in counts.items():
        if 'series' in d:
            rows.append([esc(CATEGORY_LABEL[c])] + [esc(' / '.join('%s %d' % (SERIES_LABEL[k], n) for k, n in d['series'].items()))])
    out.append(table(['분류', '값별 제품 수'], rows))
    out.append('<h3>염료 &ldquo;혼합&middot;미표기&rdquo;</h3>')
    out.append(table(['제품 ID', '제품명', '분류'], [prod(i) for i in cls if by_id[i]['category'] == 'dye' and cls[i]['series'] == ['mixed']]))
    # 8 용도
    out.append('<h2>8. 주요 용도 문구</h2>')
    out.append(table(['제품 ID', '제품명', '분류', '주요 용도', '출처'], [prod(i) + [esc(cls[i]['application']), esc(cls[i]['applicationSource'])] for i in cls if cls[i]['application']]))
    # 9 완전 중복
    out.append('<h2>9. 똑같은 제품(지울 후보)</h2>')
    out.append(table(['남길 제품', '지울 제품'], [[' / '.join(prod(g[0])), '<br>'.join(' / '.join(prod(i)) for i in g[1:])] for g in exact]))
    # 10 이름만 같은
    out.append('<h2>10. 이름만 같은 제품</h2><p class="note">사양이 서로 달라 자동으로 지우지 않았다. 어떻게 할지 알려 주세요.</p>')
    rows = []
    for g in same:
        for i in g['ids']:
            rows.append(prod(i) + [esc(g['sources'][i]), esc(', '.join(g['conflicts'])), esc(', '.join(g['onlyOne'][i]))])
    out.append(table(['제품 ID', '제품명', '분류', '출처', '값이 다른 사양 항목(묶음 전체)', '이 제품에만 있는 사양 항목'], rows))
    # 11 견본
    out.append('<h2>11. 색상 견본</h2><p class="note">원본 그림 조각 옆의 사각형은 뽑은 색을 그대로 칠한 것이다.</p>')
    for fname, title, order in sheet_info:
        out.append('<h3>%s%s</h3>' % (esc(title), ' <span class="warn">제안: 사용자 확인 필요</span>' if fname == 'biocoat-lineup.png' else ''))
        rows = []
        for i in order:
            sw = ' '.join('<span class="n"><span class="sw" style="background:%s"></span>%s %s</span>' % (s['hex'], esc(s['label']), s['hex']) for s in swatches[i])
            rows.append(prod(i) + ['<img src="data:image/png;base64,%s" alt="">' % crops[i], sw])
        out.append(table(['제품 ID', '제품명', '분류', '원본 그림 조각', '뽑은 색'], rows))
    out.append('</body></html>')
    return '\n'.join(out)


# --- 합치기와 반영 -----------------------------------------------------------------------------------
def stop(group, why):
    sys.exit('멈춤: 묶음 %s: %s' % (group[0] if group else '-', why))


def empty(v):
    return v in (None, '', [])


def merge_products(products, cls, swatches):
    """같은 등급 묶음 18개를 합치고 새 필드를 붙인다. (합친 레코드, 별칭, 요약, 풀리지 않은 충돌)을 돌려준다."""
    by_id = {p['id']: p for p in products}
    aliases, summary, unresolved, keep_of, merged_of = {}, [], [], {}, {}
    for line in MERGE:
        group = ids(line)
        recs = []
        for i in group:
            if i not in by_id:
                stop(group, '제품 ID %s 없음' % i)
            recs.append(by_id[i])
        keep = recs[0]
        if len({r['category'] for r in recs}) != 1:
            stop(group, 'category가 다르다')
        bases = [GRADE_SUFFIX.sub('', r['grade']) for r in recs]
        if len(set(bases)) != 1:
            stop(group, '등급명이 다르다: %s' % bases)
        grade = bases[0]
        former = list(OrderedDict.fromkeys(r['grade'] for r in recs if r['grade'] != grade))
        specs = dict(keep['specs'])
        conflict_keys = []
        for r in recs[1:]:
            for k, v in r['specs'].items():
                if k not in specs:
                    specs[k] = v
                elif specs[k] != v and k not in conflict_keys:
                    conflict_keys.append(k)
        # 충돌 키는 묶음의 모든 레코드를 다시 훑어 값이 다른지 확인한다(남는 값이 아닌 값끼리 다를 수도 있다).
        resolved = SPEC_CONFLICT_RESOLUTIONS.get(keep['id'], {})
        conflicts_info = []
        for k in conflict_keys:
            vals = {r['id']: r['specs'][k] for r in recs if k in r['specs']}
            cas = {r['id']: (r.get('casNo') or r['specs'].get('CAS No.')) for r in recs}
            if k in resolved:
                if resolved[k] not in vals.values():
                    stop(group, '%s의 풀이 값 %r이 어느 레코드에도 없다' % (k, resolved[k]))
                dropped = [v for v in OrderedDict.fromkeys(vals.values()) if v != resolved[k]]
                specs[k] = resolved[k]
                conflicts_info.append((k, resolved[k], dropped))
            else:
                unresolved.append((keep['id'], k, vals, cas))
        for k in resolved:
            if k not in conflict_keys:
                stop(group, 'SPEC_CONFLICT_RESOLUTIONS의 %s는 충돌이 아니다' % k)
        name = keep['name']
        names = [r['name'] for r in recs]
        name_changed = False
        if len(set(names)) > 1:
            if 'Composition' not in resolved or 'Composition' not in conflict_keys:
                stop(group, 'name이 다른데 풀린 Composition 충돌이 없다: %s' % names)
            name = next(r['name'] for r in recs if r['specs'].get('Composition') == resolved['Composition'])
            name_changed = name != keep['name']
        for field in ('color', 'series'):
            if len({tuple(cls[r['id']][field]) for r in recs}) != 1:
                stop(group, '%s가 묶음 안에서 다르다' % field)
        for r in recs[1:]:
            if not empty(r.get('casNo')) and r.get('casNo') != keep.get('casNo'):
                stop(group, '%s의 casNo %r가 남는 레코드 %r와 다르다' % (r['id'], r.get('casNo'), keep.get('casNo')))
        rest = lambda r: {k: v for k, v in r.items() if k not in ('id', 'grade', 'name', 'casNo', 'specs') and not empty(v)}  # noqa: E731
        for r in recs[1:]:
            if rest(r) != rest(keep):
                diff = sorted(k for k in set(rest(r)) | set(rest(keep)) if rest(r).get(k) != rest(keep).get(k))
                stop(group, '%s와 남는 레코드의 나머지 필드가 다르다: %s' % (r['id'], diff))
        out = deepcopy(keep)
        out['grade'], out['specs'], out['name'] = grade, specs, name
        keep_of[keep['id']] = out
        for r in recs[1:]:
            aliases[r['id']] = keep['id']
        summary.append({'id': keep['id'], 'grade': grade, 'specKeys': len(specs), 'former': former,
                        'conflicts': conflicts_info, 'nameChanged': name_changed})  # fmt: skip
        merged_of[keep['id']] = former
    gone = set(aliases)
    merged = []
    for p in products:
        if p['id'] in gone:
            continue
        r = keep_of.get(p['id']) or deepcopy(p)
        c = cls[p['id']]
        for f in ('color', 'series', 'process'):
            if f in FILTERS.get(p['category'], []):
                r[f] = list(c[f])
        if c['application']:
            r['application'] = c['application']
        if swatches.get(p['id']):
            r['swatches'] = deepcopy(swatches[p['id']])
        if merged_of.get(p['id']):
            r['formerGrades'] = list(merged_of[p['id']])
        merged.append(r)
    return merged, aliases, summary, unresolved


def category_json(merged, old):
    """categories.json 새 내용. 표면처리제를 하위 2개로 바꿔 같은 자리에 두고 filters를 붙인다."""
    flat = []
    for item in old:
        flat.extend(item['children'] if item.get('children') else [item])
    out = []
    for item in flat:
        cid = item['id']
        entry = {k: item[k] for k in ('id', 'slug', 'label', 'description') if k in item}
        filters = []
        for f in FILTERS.get(cid, []):
            have = {v for p in merged if p['category'] == cid for v in p[f]}
            order = list(COLOR_LABEL) if f == 'color' else OPTION_ORDER[(cid, f)]
            filters.append({'field': f, 'label': FILTER_LABEL[(cid, f)],
                            'options': [{'id': v, 'label': VALUE_LABEL[v]} for v in order if v in have]})  # fmt: skip
        if filters:
            entry['filters'] = filters
        out.append(entry)
    return out


def dumps(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def apply_changes(products, cls, unresolved, swatches, biocoat_n):
    if failures or unresolved:
        for f in failures:
            print('어긋남:', f)
        print('반영 중단: 어긋남 %d건, 미정 %d개' % (len(failures), len(unresolved)))
        return 1
    if biocoat_n != 7:
        print('반영 중단: Biocoat 색상 견본 %d개, 기대 7개 (출처 그림 %s)' % (biocoat_n, BIOCOAT_IMAGE))
        return 1
    # 읽기는 줄바꿈을 LF로 읽는다. 작업 폴더가 CRLF여도 저장소(LF)와 같은 글을 다시 만들 수 있어야 한다.
    old_cats = json.loads(CATEGORIES.read_text(encoding='utf-8'))
    for path, data in ((PRODUCTS, products), (CATEGORIES, old_cats)):
        if dumps(data) != path.read_text(encoding='utf-8'):
            print('반영 중단: %s 를 다시 직렬화한 글이 파일 내용과 다르다(새 필드 말고 다른 바이트가 바뀐다)' % path.name)
            return 1
    merged, aliases, summary, conflicts = merge_products(products, cls, swatches)
    if conflicts:
        for pid, key, vals, cas in conflicts:
            print('풀리지 않은 충돌: %s / %s' % (pid, key))
            for i, v in vals.items():
                print('    %s = %r  (CAS No. %s)' % (i, v, cas[i]))
        return 1
    cats = category_json(merged, old_cats)
    by_id = {p['id']: p for p in merged}
    sw_n = [p for p in merged if p.get('swatches')]
    ok = (len(merged) == 413, len(aliases) == 25, len(set(aliases.values())) == 18, len(sw_n) == 175,
          sum(1 for p in sw_n if p['category'] == 'coating') == 7, max(len(p['swatches']) for p in sw_n) == 4,
          sum(1 for p in merged if p['category'] == 'inorganic') == 128,
          sum(1 for p in merged if p.get('series') == ['complex-oxide']) == 27,
          by_id['green-2024']['specs']['Composition'] == 'Co-Zn-Ni-Ti',
          by_id['green-2024']['name'] == 'inorganic 안료 등급: Co-Zn-Ni-Ti')  # fmt: skip
    if not all(ok):
        print('반영 중단: 명세의 건수 단언과 다르다', ok)
        print('제품 %d, 별칭 %d, 가리키는 제품 %d, 견본 제품 %d, inorganic %d, complex-oxide %d' % (
            len(merged), len(aliases), len(set(aliases.values())), len(sw_n),
            sum(1 for p in merged if p['category'] == 'inorganic'),
            sum(1 for p in merged if p.get('series') == ['complex-oxide'])))  # fmt: skip
        return 1
    PRODUCTS.write_text(dumps(merged), encoding='utf-8', newline='\n')
    CATEGORIES.write_text(dumps(cats), encoding='utf-8', newline='\n')
    ALIASES.write_text(dumps(aliases), encoding='utf-8', newline='\n')
    for s in summary:
        print('%s | %s | 사양 키 %d | 예전 표기 %s | 충돌 %s | name 변경 %s' % (
            s['id'], s['grade'], s['specKeys'], s['former'],
            [(k, '남김 %r' % v, '버림 %r' % d) for k, v, d in s['conflicts']] or '없음', s['nameChanged']))  # fmt: skip
    for c in cats:
        n = sum(1 for p in merged if p['category'] == c['id'])
        detail = {f['field']: {o['id']: sum(1 for p in merged if p['category'] == c['id'] and o['id'] in p[f['field']]) for o in f['options']} for f in c.get('filters', [])}
        print('%s %d %s' % (c['id'], n, json.dumps(detail, ensure_ascii=False)))
    print('제품 %d개, 별칭 %d개, 색상 견본 제품 %d개' % (len(merged), len(aliases), len(sw_n)))
    return 0


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if ALIASES.exists():
        print('이미 반영됨. 이 도구는 반영 전 원본에서만 돈다')
        return 0
    apply = '--apply' in sys.argv[1:]
    products = json.loads(PRODUCTS.read_text(encoding='utf-8'))
    check(len(products) == 438, '제품 수 %d, 기대 438' % len(products))
    cls = classify(products)
    by_id = {p['id']: p for p in products}
    unresolved = [i for i, r in cls.items() if any(not r[f] for f in FILTERS.get(by_id[i]['category'], []))]
    # 분류별 필터 값 수
    counts = {}
    for p in products:
        for f in FILTERS.get(p['category'], []):
            for v in cls[p['id']][f]:
                counts.setdefault(p['category'], {}).setdefault(f, Counter())[v] += 1
    counts = {c: {f: dict(sorted(d.items())) for f, d in fs.items()} for c, fs in counts.items()}
    for c, expect in SERIES_EXPECT.items():
        got = counts.get(c, {}).get('series', {})
        check(got == expect, '%s 계열 수 %s, 기대 %s' % (c, got, expect))
    app_ids = [i for i, r in cls.items() if r['application']]
    check(len(app_ids) == 52, '주요 용도가 정해진 제품 %d개, 기대 52개' % len(app_ids))
    check(all(len(cls[i]['application']) <= 200 for i in app_ids), '200자를 넘는 주요 용도: ' + ', '.join(i for i in app_ids if len(cls[i]['application']) > 200))
    rule_counts = Counter(r['colorRule'] for r in cls.values() if r['colorRule'])
    rule_counts = OrderedDict((k, rule_counts.get(k, 0)) for k in ('name', 'ci', 'catalog', 'user', 'unresolved'))
    exact, same = find_duplicates(products)

    swatches, crops, sheet_info = extract_swatches(products)
    check(len(swatches) == 193, '색상 견본 제품 %d개, 기대 193개' % len(swatches))
    check(not any(len(v) < 1 for v in swatches.values()), '빈 견본')
    # 제품 대응 검사
    for fname, title, order in sheet_info:
        for i in order:
            s = by_id[i]['specs']
            if fname == 'Complex Inorganic Color Pigment.png':
                check('CIGN' in s, '대응 검사: %s 사양에 CIGN 없음' % i)
            elif fname == 'Infrared reflective pigment.png':
                check('TSR measured range [400-2100 nm]' in s, '대응 검사: %s 사양에 TSR 키 없음' % i)
            elif fname == 'Cr-free pigment.png':
                check('CIGN' not in s and 'TSR measured range [400-2100 nm]' not in s, '대응 검사: %s 에 CIGN 또는 TSR 키 있음' % i)
    bio_sw, bio_crops, bio_info = biocoat_swatches(products)
    biocoat_n = len(bio_sw)
    swatches.update(bio_sw)
    crops.update(bio_crops)
    if bio_info:
        sheet_info.append(bio_info)

    # 필터 값 누락 검사(분류 필터가 있는 제품은 값이 있거나 미정 목록에 있어야 한다)
    for i, r in cls.items():
        for f in FILTERS.get(by_id[i]['category'], []):
            check(bool(r[f]) or i in unresolved, '필터 값 누락: %s %s' % (i, f))

    if apply:
        return apply_changes(products, cls, unresolved, swatches, biocoat_n)

    proposal = OrderedDict()
    proposal['products'] = OrderedDict(
        (i, OrderedDict(color=r['color'], colorRule=r['colorRule'], series=r['series'], process=r['process'],
                        application=r['application'], swatches=swatches.get(i, [])))
        for i, r in cls.items())  # fmt: skip
    proposal['unresolved'] = unresolved
    proposal['exactDuplicates'] = exact
    proposal['sameName'] = [{'ids': g['ids'], 'conflicts': g['conflicts']} for g in same]
    proposal['counts'] = counts
    proposal['failures'] = failures
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'proposal.json').write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    extra = {'biocoat_n': biocoat_n, 'app_n': len(app_ids)}
    page = render_review(products, cls, unresolved, exact, same, swatches, crops, sheet_info, counts, rule_counts, extra)
    (OUT / 'index.html').write_text(page, encoding='utf-8', newline='\n')

    print('제품 %d개' % len(products))
    print('색상 규칙별:', dict(rule_counts))
    print('분류별 필터 값 수:', json.dumps(counts, ensure_ascii=False))
    print('미정 %d개: %s' % (len(unresolved), ', '.join(unresolved)))
    print('완전 중복 묶음 %d개, 이름만 같은 묶음 %d개' % (len(exact), len(same)))
    print('색상 견본 제품 %d개(Biocoat %d개 포함), 주요 용도 %d개' % (len(swatches), biocoat_n, len(app_ids)))
    for f in failures:
        print('어긋남:', f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
