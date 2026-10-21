"""Post-deployment checklist for a public URL. Read-only HTTP GET requests.

Examples:
  python scripts/check_deployed_site.py https://chemizone.netlify.app --canonical-origin http://www.chemizone.co.kr
  python scripts/check_deployed_site.py https://www.chemizone.co.kr
"""
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit, parse_qs
from urllib.request import Request, urlopen
import argparse
import hashlib
import re
import sys
import xml.etree.ElementTree as ET

RESOURCES = ['robots.txt', 'sitemap.xml', 'llms.txt', 'rnd.html', 'products.html.md', 'catalog/coating.md',
             'favicon.ico', 'assets/og-image.jpg']
PRIVATE = ['admin/', 'admin/index.html', 'admin/admin.js', 'scripts/admin_server.py',
           'content/catalog/products.json', 'production_artifacts/publication.json']
MANUAL = [
    '모바일 실기기에서 제품 검색 → 자동완성 → 사양 보기 → 이 제품 문의하기',
    '카카오톡·슬랙 링크 미리보기의 제목·설명·이미지 (카카오는 공유 디버거에서 캐시 초기화)',
    '문의 접수가 연결된 뒤 테스트 문의 1건 도착',
]


class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical, self.robots, self.assets = None, [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        if tag == 'meta' and (attrs.get('name') or '').lower() == 'robots':
            self.robots.append(attrs.get('content') or '')
        for key in ('src', 'href'):
            if '?v=' in (attrs.get(key) or ''):
                self.assets.append(attrs[key])


def fetch(url):
    request = Request(url, headers={'User-Agent': 'chemizone-deploy-check/1.0'})
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.headers, response.read(), response.geturl()
    except HTTPError as error:
        return error.code, error.headers, error.read(), url


def check(base, canonical_origin):
    results = []

    def record(ok, label, detail=''):
        results.append(ok)
        print(('PASS ' if ok else 'FAIL ') + label + (' — ' + detail if detail else ''))

    def same_host(final):
        return urlsplit(final).netloc == urlsplit(base).netloc

    for path in RESOURCES:
        status, headers, _, final = fetch(base + path)
        kind = headers.get('Content-Type', '')
        ok = status == 200 and same_host(final)
        if path.endswith('.md'):
            ok = ok and kind.startswith(('text/markdown', 'text/plain'))
        record(ok, '/' + path, f'{status} {kind}')

    robots = fetch(base + 'robots.txt')[2].decode('utf-8', 'replace')
    expected_sitemap = canonical_origin + 'sitemap.xml'
    record('Sitemap: ' + expected_sitemap in robots, 'robots.txt Sitemap 주소', expected_sitemap)

    sitemap = ET.fromstring(fetch(base + 'sitemap.xml')[2])
    locations = [node.text.strip() for node in sitemap.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    record(bool(locations) and all(loc.startswith(canonical_origin) for loc in locations),
           f'사이트맵 {len(locations)}개 주소가 {canonical_origin} 기준')

    assets = set()
    for location in locations:
        page = location[len(canonical_origin):]
        status, headers, body, final = fetch(base + page)
        head = Head()
        head.feed(body.decode('utf-8', 'replace'))
        assets.update(urljoin(final, asset) for asset in head.assets)
        noindex = any('noindex' in value.lower() for value in head.robots + headers.get_all('X-Robots-Tag', []))
        problems = [message for failed, message in [
            (status != 200 or not same_host(final), f'HTTP {status} {final}'),
            (head.canonical != location, f'canonical {head.canonical}'),
            (noindex, 'noindex'),
        ] if failed]
        record(not problems, '/' + page, ', '.join(problems))

    # products_data.js names the details JSON relative to the page, with its own version hash.
    for asset in sorted(assets):
        if '/js/products_data.js' in asset:
            match = re.search(r'PRODUCT_DETAILS_URL = "([^"]+)"', fetch(asset)[2].decode('utf-8', 'replace'))
            if match:
                assets.add(urljoin(base, match.group(1)))
    for asset in sorted(assets):
        version = parse_qs(urlsplit(asset).query).get('v', [''])[0]
        status, _, body, _ = fetch(asset)
        digest = hashlib.sha256(body).hexdigest()[:12]
        record(status == 200 and digest == version, '자산 버전 ' + urlsplit(asset).path,
               f'{status} v={version} 실제={digest}')

    for path in PRIVATE:
        status = fetch(base + path)[0]
        record(status != 200, '비공개 경로 /' + path, f'HTTP {status}')

    print('\n수동 확인:')
    for item in MANUAL:
        print('- ' + item)
    print(f'\n자동 점검 {sum(results)}/{len(results)} 통과')
    return all(results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('base', help='점검할 공개 주소')
    parser.add_argument('--canonical-origin', help='사이트맵·canonical이 가리켜야 할 주소. 생략하면 base와 같음')
    args = parser.parse_args()
    base = args.base.rstrip('/') + '/'
    canonical = (args.canonical_origin or base).rstrip('/') + '/'
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(0 if check(base, canonical) else 1)
