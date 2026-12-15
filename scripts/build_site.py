"""Build the public site in isolation and publish only validated output."""
from pathlib import Path
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, unquote
from bs4 import BeautifulSoup
from html import escape
import argparse
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from site_transaction import project_lock, recover_publication, publish

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['index', 'about', 'business', 'products', 'rnd', 'blog', 'contact', 'privacy', '404']
# Pretendard is served from this site: an outside font host is one more connection before text appears.
FONT = 'assets/fonts/pretendard/pretendardvariable-dynamic-subset.css'
FONT_SOURCE = ROOT/'node_modules/pretendard/dist'


def vendor_font(web, source=None):
    """Copy the Pretendard web font (variable, split by character range) and its licence into the site."""
    source = source or FONT_SOURCE
    target = web/'assets/fonts/pretendard'
    if not (source/'web/variable').is_dir():
        if not (target/'pretendardvariable-dynamic-subset.css').is_file():
            raise RuntimeError('Pretendard is missing: run npm ci')
        return
    target.mkdir(parents=True, exist_ok=True)
    files = {path.name: path for path in (source/'web/variable/woff2-dynamic-subset').glob('*.woff2')}
    for stale in target.glob('*.woff2'):
        if stale.name not in files: stale.unlink()
    for name, path in files.items():
        if not (target/name).is_file() or (target/name).read_bytes() != path.read_bytes():
            shutil.copyfile(path, target/name)
    css = (source/'web/variable/pretendardvariable-dynamic-subset.css').read_text(encoding='utf-8')
    (target/'pretendardvariable-dynamic-subset.css').write_text(css.replace('./woff2-dynamic-subset/', ''), encoding='utf-8', newline='\n')
    shutil.copyfile(source/'LICENSE.txt', target/'LICENSE.txt')

def render_shell(root, web):
    header = (root/'templates/partials/header.html').read_text(encoding='utf-8')
    footer = (root/'templates/partials/footer.html').read_text(encoding='utf-8')
    for path in web.glob('*.html'):
        soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        current = 'blog' if path.stem.startswith('blog-') else 'products' if path.stem.startswith('product-') else path.stem
        nav = BeautifulSoup(header, 'html.parser').header
        for link in nav.select('.nav-item a'):
            active = link.get('id') == 'nav-'+('home' if current == 'index' else current)
            link.parent['class'] = ['nav-item'] + (['active'] if active else [])
            link.attrs.pop('aria-current', None)
            if active: link['aria-current'] = 'page'
        old = soup.select_one('body > header')
        if old: old.replace_with(nav)
        else: soup.body.insert(1, nav)
        old = soup.select_one('body > footer')
        new = BeautifulSoup(footer, 'html.parser').footer
        if old: old.replace_with(new)
        else: soup.body.append(new)
        if path.stem not in ('index', '404'):
            trail = [('index.html', '홈')] + ([('blog.html', '기술 블로그')] if path.stem.startswith('blog-') else [])
            trail += [('products.html', '제품 소개')] if path.stem.startswith('product-') else []
            crumbs = ''.join(f'<li><a href="{href}">{label}</a></li>' for href, label in trail)
            crumbs += f'<li aria-current="page">{escape(soup.h1.get_text(" ", strip=True))}</li>'
            new = BeautifulSoup(f'<nav aria-label="현재 위치" class="breadcrumb"><ol class="container">{crumbs}</ol></nav>', 'html.parser').nav
            old = soup.select_one('main > .breadcrumb')
            if old: old.replace_with(new)
            else: soup.main.insert(0, new)
        if not soup.select_one('.skip-link'):
            skip = soup.new_tag('a', href='#main-content', attrs={'class':'skip-link'})
            skip.string = '본문 바로가기'; soup.body.insert(0, skip)
        for old in soup.select('link[rel=preconnect][href="https://cdn.jsdelivr.net"]'):
            old.decompose()
        # The font stylesheet does not hold up the first paint: text shows in the system font and
        # switches to Pretendard when it arrives. Without JavaScript the noscript copy applies it.
        for old in soup.select('link[data-font], noscript[data-font]'):
            old.decompose()
        font = soup.new_tag('link', rel='stylesheet', href=FONT, media='print', onload="this.media='all'", attrs={'data-font':'pretendard'})
        fallback = soup.new_tag('noscript', attrs={'data-font':'pretendard'})
        fallback.append(soup.new_tag('link', rel='stylesheet', href=FONT))
        soup.head.append(font)
        soup.head.append(fallback)
        path.write_text(str(soup).strip()+'\n', encoding='utf-8', newline='\n')

def root_relative(path):
    # Hosts serve 404.html at any missing URL depth, so relative links would break.
    soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    for node, attr in [(n, 'src') for n in soup.select('[src]')] + [(n, 'href') for n in soup.select('[href]')]:
        url = urlsplit(node[attr])
        if not (url.scheme or url.netloc or node[attr].startswith(('/', '#'))): node[attr] = '/'+node[attr]
    path.write_text(str(soup).strip()+'\n', encoding='utf-8', newline='\n')

def validate_output(web):
    for path in web.glob('*.html'):
        soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        if len(soup.select('main')) != 1 or not soup.h1 or len(soup.select('body > header')) != 1:
            raise ValueError(f'{path.name}: incomplete page structure')
        for node, attr in [(n, 'src') for n in soup.select('[src]')] + [(n, 'href') for n in soup.select('a[href],link[href]')]:
            raw = node[attr]
            url = urlsplit(raw)
            if url.scheme or url.netloc or not url.path: continue
            target = (web/unquote(url.path.lstrip('/'))).resolve()
            if not target.is_relative_to(web.resolve()) or not target.is_file():
                raise ValueError(f'{path.name}: missing local resource {raw}')
    tree = ET.parse(web/'sitemap.xml')
    names = {urlsplit(e.text).path.rsplit('/',1)[-1] for e in tree.iter() if e.tag.endswith('}loc')}
    if names != {p.name for p in web.glob('*.html')} - {'404.html'}:
        raise ValueError('Sitemap does not match the public page set')

def preserve_dates(previous, web):
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    old = ET.parse(previous/'sitemap.xml')
    dates = {urlsplit(e.find(ns+'loc').text).path.rsplit('/',1)[-1]: e.findtext(ns+'lastmod') for e in old.getroot()}
    tree = ET.parse(web/'sitemap.xml')
    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    for entry in tree.getroot():
        name = urlsplit(entry.find(ns+'loc').text).path.rsplit('/',1)[-1]
        before = previous/name
        def content(path):
            soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
            return soup.get_text(' ',strip=True)
        unchanged = before.exists() and content(before) == content(web/name)
        node = entry.find(ns+'lastmod')
        if node is None: node = ET.SubElement(entry, ns+'lastmod')
        node.text = dates.get(name) if unchanged and dates.get(name) else today
    ET.indent(tree, space='  ')
    # A binary stream makes ElementTree write LF on every platform.
    with (web/'sitemap.xml').open('wb') as stream:
        tree.write(stream, encoding='utf-8', xml_declaration=True)

@contextmanager
def stage_site(root, site_url=None):
    """Yield a validated staged site. Caller holds the project lock and publishes it."""
    import build_blog as blog
    import build_product_catalog as catalog
    import build_product_pages as product_pages
    import build_research as research
    import build_business as business
    import build_llm_resources as llm
    root = Path(root).resolve()
    previous = root/'web_build'
    origin = site_url or llm.configured_origin(previous)
    url = urlsplit(origin)
    if url.scheme not in ['http','https'] or not url.netloc or url.path not in ['', '/'] or url.query or url.fragment:
        raise ValueError('site-url must be an HTTP(S) origin without a path')
    # Reject every source error before even creating a staging output.
    products = catalog.load_products(root/'content/catalog/products.json')
    research.load(root/'content/research/page.json')
    business.load(root/'content/business/page.json')
    for source in (root/'content/blog').glob('blog-*.json'):
        post = blog.validate_post(json.loads(source.read_text(encoding='utf-8')))
        if source.stem != post['slug']: raise ValueError('Blog filename and slug differ')
    staging = root/'production_artifacts/builds'
    staging.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='site-', dir=staging) as folder:
        web = Path(folder)/'web_build'
        shutil.copytree(previous, web)
        vendor_font(web)
        for name in PAGES:
            shutil.copyfile(root/'templates/pages'/(name+'.html'), web/(name+'.html'))
        blog.render(root, web, origin)
        research.render(root, web)
        business.render(root, web)
        products = catalog.render(root, web)
        product_pages.render(root, web, products)
        render_shell(root, web)
        llm.render(root, web, origin, products)
        root_relative(web/'404.html')
        preserve_dates(previous, web)
        validate_output(web)
        count = len(list(web.glob('*.html')))
        yield web, {'pages':count, 'products':len(products), 'origin':origin, 'published':True}

def build_site(root=None, site_url=None):
    root = Path(root or ROOT).resolve()
    with project_lock(root):
        recover_publication(root)
        with stage_site(root, site_url) as (web, result):
            publish(root, [(web, root/'web_build')])
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-url')
    args = parser.parse_args()
    try: print(json.dumps(build_site(site_url=args.site_url), ensure_ascii=False))
    except (ValueError, OSError, RuntimeError) as error: parser.exit(1, str(error)+'\n')

if __name__ == '__main__':
    main()
