"""Check public page navigation, reading aids and narrow layouts in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import argparse
import json
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'production_artifacts/ui-2026-10-12' / ('before' if args.baseline else 'after')
    output.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'web_build')))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    origin = f'http://127.0.0.1:{server.server_port}'
    results, errors = [], []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.route('https://**', lambda route: route.abort())
            page.on('pageerror', lambda error: errors.append(str(error)))
            for width in [1440, 390, 320]:
                page.set_viewport_size({'width': width, 'height': 960})
                for file in sorted((ROOT / 'web_build').glob('*.html')):
                    page.goto(origin + '/' + file.name)
                    expect(page.locator('main h1')).to_have_count(1)
                    in_menu = file.stem not in ['privacy', '404']
                    expect(page.locator('.nav-item a[aria-current=page]')).to_have_count(1 if in_menu else 0)
                    expect(page.locator('main > .breadcrumb [aria-current=page]')).to_have_count(
                        0 if file.stem in ['index', '404'] else 1)
                    cta = page.locator('.mobile-cta')
                    if width < 850 and file.stem != 'contact':
                        expect(cta).to_be_visible()
                        page.evaluate('scrollTo(0, document.body.scrollHeight)')
                        footer = page.locator('.footer-bottom').bounding_box()
                        assert footer['y'] + footer['height'] <= cta.bounding_box()['y'] + 1, f'{file.name}: CTA hides footer'
                    else:
                        expect(cta).to_be_hidden()
                    overflow = page.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
                    assert not overflow, f'{file.name} overflows at {width}px'
                    primary = page.locator('main .btn-primary:visible').count()
                    if not args.baseline:
                        assert primary <= 1, f'{file.name}: competing primary actions'
                        for link in page.locator('.post-toc a').all():
                            expect(page.locator(link.get_attribute('href'))).to_have_count(1)
                        if file.stem.startswith('blog-'):
                            expect(page.locator('.post-summary')).to_be_visible()
                            assert page.locator('.post-toc a').count() == page.locator('.post-content h2').count()
                            assert page.evaluate("[...document.querySelectorAll('.post-content a:not(sup > a)')].every(a => getComputedStyle(a).textDecorationLine.includes('underline'))"), f'{file.name}: body link without underline'
                            footnote = page.locator('.post-content sup > a[href^="#source-"]').first
                            if footnote.count() and width >= 850:
                                footnote.hover()
                                expect(footnote.locator('xpath=following-sibling::*[@role="tooltip"]')).to_be_visible()
                                page.mouse.move(0, 0)
                                expect(footnote.locator('xpath=following-sibling::*[@role="tooltip"]')).to_be_hidden()
                        if file.stem == 'contact':
                            notice = page.locator('.contact-form-card > .form-note')
                            expect(notice).to_contain_text('자동 전송되지 않습니다')
                            assert notice.bounding_box()['y'] < page.locator('#inquiry-type').bounding_box()['y']
                    if width == 1440 or file.stem in ['index', 'business', 'products', 'contact', 'rnd', 'blog', 'blog-coating-methods']:
                        page.screenshot(path=str(output / f'{file.stem}-{width}.png'), full_page=True)
                    text = page.locator('main').inner_text()
                    results.append({'page': file.name, 'width': width, 'overflow': overflow,
                                    'primary_actions': primary, 'visible_characters': len(''.join(text.split()))})
                if not args.baseline and width < 850:
                    page.goto(origin + '/index.html')
                    page.get_by_role('button', name='메뉴 열기').click()
                    expect(page.get_by_role('link', name='제품', exact=True).first).to_be_visible()
                    page.get_by_role('button', name='메뉴 닫기').press('Escape')
                    expect(page.get_by_role('button', name='메뉴 열기')).to_be_focused()
            if not args.baseline:
                page.goto(origin + '/products.html')
                expect(page.get_by_role('combobox', name='제품 검색', exact=True)).to_be_visible()
                page.goto(origin + '/blog.html')
                posts = len(list((ROOT / 'web_build').glob('blog-*.html')))
                search = page.get_by_role('combobox', name='글 검색', exact=True)
                search.click()
                options = page.locator('#blog-suggestions [role=option]')
                expect(options.first).to_be_visible()
                box = page.locator('#blog-suggestions')
                assert box.evaluate('e => e.clientHeight <= 320 && e.scrollHeight > e.clientHeight'), 'Tag list must scroll inside'
                label = options.nth(1).locator('strong').inner_text()
                options.nth(1).click()
                expect(search).to_have_value(label)
                page.reload()
                expect(page.locator('.blog-tag-count')).to_contain_text(label)
                title = page.locator('.blog-title').first.inner_text()
                search.fill(title[:4])
                expect(page.locator('#blog-suggestions [role=option]', has_text=title)).to_be_visible()
                search.fill('')
                assert page.locator('.blog-card:visible').count() == posts
                category = page.locator('.blog-categories .filter-btn').nth(1)
                category.click()
                expect(category).to_have_attribute('aria-pressed', 'true')
                assert 0 < page.locator('.blog-card:visible').count() < posts
                page.get_by_role('button', name='분류 전체보기').click()
                assert page.locator('.blog-card:visible').count() == posts
                page.goto(origin + '/blog.html?tag=no-such-tag&category=no-such-category')
                expect(search).to_have_value('')
                assert page.locator('.blog-card:visible').count() == posts, 'Unknown filters must show every post'
                page.goto(origin + '/blog-coating-methods.html')
                target = page.locator('.post-toc a').first
                fragment = target.get_attribute('href')
                target.click()
                assert page.url.endswith(fragment)
                y = page.locator(fragment).bounding_box()['y']
                assert 72 <= y < 350, 'Sticky header obscures article heading'
            browser.close()
        assert not errors, errors
        (output / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'PASS: {len(results)} page/viewport checks, navigation, reading aids, no horizontal overflow or JS errors')
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


if __name__ == '__main__':
    main()
