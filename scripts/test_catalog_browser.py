"""Browser acceptance tests for product discovery and navigation."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import quote, urlsplit, parse_qs
import json
import os
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def verify(browser, origin):
    page = browser.new_page(viewport={'width':1440,'height':960})
    page.route('https://cdn.jsdelivr.net/**',lambda r:r.abort())
    errors=[]; requests=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:requests.append(r.url))
    page.goto(origin+'/products.html')
    expect(page.locator('.product-card')).to_have_count(24)
    assert not any('products-details.json' in u for u in requests)
    search=page.locator('#product-search')
    search.fill('BIOCLE341'); search.press('Enter')
    search.fill('TOP3080'); search.press('Enter')
    page.go_back()
    expect(search).to_have_value('BIOCLE341')
    page.go_forward()
    expect(search).to_have_value('TOP3080')
    page.goto(origin+'/products.html')
    for query in ['BIOCLE341','BIOCLE 341','BIOCLE-341','ＢＩＯＣＬＥ－３４１']:
        search.fill(query)
        expect(page.locator('.product-card')).to_have_count(1)
        expect(page.locator('.product-grade')).to_have_text('BIOCLE - 341')
    assert parse_qs(urlsplit(page.locator('.product-detail-btn').get_attribute('href')).query)['q']==['ＢＩＯＣＬＥ－３４１']
    search.fill('BIOCLE')
    search.press('ArrowUp')
    options=page.locator('#product-suggestions [role=option]')
    expect(options.last).to_have_attribute('aria-selected','true')
    search.press('ArrowDown')
    expect(options.last).to_have_attribute('aria-selected','true')
    search.press('ArrowLeft')
    assert search.get_attribute('aria-activedescendant') is None
    search.press('Enter')
    expect(search).to_have_value('BIOCLE')
    search.fill('BIOCLE 341')
    expect(page.locator('#product-suggestions [role=option]')).to_have_count(1)
    search.press('ArrowDown');search.press('Enter')
    expect(search).to_have_value('BIOCLE - 341')
    expect(page.locator('[role=dialog]')).to_have_count(0)
    assert 'q=' in page.url
    # Composition must not filter on unfinished Korean syllables or accept Enter.
    previous_url=page.url
    search.evaluate("e=>{e.dispatchEvent(new CompositionEvent('compositionstart'));e.value='세';e.dispatchEvent(new InputEvent('input',{isComposing:true}));e.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,bubbles:true}));}")
    assert page.url==previous_url
    expect(page.locator('#product-suggestions')).to_be_hidden()
    search.evaluate("e=>{e.value='세척';e.dispatchEvent(new CompositionEvent('compositionend'));}")
    assert parse_qs(urlsplit(page.url).query)['q']==['세척']
    search.fill('BIOCLE 341')
    page.reload()
    expect(search).to_have_value('BIOCLE 341')
    page.locator('.product-detail-btn').click()
    expect(page.get_by_role('dialog')).to_be_visible()
    expect(page.get_by_role('dialog')).to_contain_text('12±0.5')
    assert 'product=biocle-341' in page.url
    assert any('products-details.json' in u for u in requests)
    product_url=page.url
    page.context.grant_permissions(['clipboard-read','clipboard-write'])
    page.get_by_role('button',name='제품 링크 복사',exact=True).click()
    expect(page.locator('[data-copy-status]')).to_have_text('제품 링크를 복사했습니다.')
    assert page.evaluate('navigator.clipboard.readText()')==product_url
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_be_hidden()
    assert 'product=' not in page.url
    page.go_forward()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('Escape')
    page.goto(product_url)
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_be_hidden()
    assert 'q=' in page.url and 'product=' not in page.url
    search.fill('no-such-product-999')
    expect(page.locator('.no-results')).to_be_visible()
    page.get_by_role('button',name='검색·필터 모두 초기화',exact=True).click()
    expect(search).to_have_value('')
    expect(page.locator('.product-card')).to_have_count(24)
    page.locator('#catalog-pagination').get_by_role('button',name='2 페이지',exact=True).click()
    assert 'page=2' in page.url
    second=page.locator('.product-grade').first.inner_text()
    page.reload();expect(page.locator('.product-grade').first).to_have_text(second)
    page.goto(origin+'/products.html?page=9999')
    expect(page.locator('.product-card')).to_have_count(24)
    assert 'page=18' in page.url
    page.goto(origin+'/products.html?category=coating&q=Top-3080')
    expect(page.locator('.product-card')).to_have_count(1)
    page.goto(origin+'/products.html?product=missing')
    expect(page.locator('#catalog-notice')).to_contain_text('찾을 수 없습니다')
    expect(page.locator('.product-card')).to_have_count(24)
    # Failed detail requests can be retried without losing the selected product.
    page.route('**/products-details.json*',lambda r:r.abort())
    page.locator('.product-detail-btn').first.click()
    expect(page.get_by_role('button',name='다시 시도',exact=True)).to_be_visible()
    page.unroute('**/products-details.json*')
    page.get_by_role('button',name='다시 시도',exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('12±0.5')
    page.keyboard.press('Escape')
    # Malformed JSON payloads must retain the selected product and allow a fresh retry.
    for payload in [None, [], 'invalid', 7, False, {},
                    {'biocle-341': {'id':'other','specs':{}}},
                    {'biocle-341': {'id':'biocle-341'}}]:
        page.route('**/products-details.json*',
                   lambda route:route.fulfill(content_type='application/json',body=json.dumps(payload)))
        page.goto(origin+'/products.html?product=biocle-341')
        expect(page.get_by_role('button',name='다시 시도',exact=True)).to_be_visible()
        assert 'product=biocle-341' in page.url
        page.unroute('**/products-details.json*')
        page.get_by_role('button',name='다시 시도',exact=True).click()
        expect(page.get_by_role('dialog')).to_contain_text('12±0.5')
        page.keyboard.press('Escape')
    for width in [1440,390,320]:
        page.set_viewport_size({'width':width,'height':960})
        for name in ['index.html','about.html','products.html']:
            page.goto(origin+'/'+name)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,name)
        search.fill('BIOCLE')
        expect(page.locator('#product-suggestions')).to_be_visible()
        assert page.locator('#product-suggestions [role=option]').count() <= 8
        search.press('Escape')
        expect(page.locator('#product-suggestions')).to_be_hidden()
        expect(search).to_have_value('BIOCLE')
        search.fill('BIOCLE 341')
        page.locator('#product-suggestions [role=option]').first.click()
        expect(search).to_have_value('BIOCLE - 341')
        page.locator('.product-detail-btn').click()
        expect(page.get_by_role('dialog')).to_contain_text('12±0.5')
        assert page.get_by_role('dialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
        page.keyboard.press('Escape')
    # A slow response for a closed product cannot replace the newly selected one.
    page.goto(origin+'/products.html')
    delayed=[]
    page.route('**/products-details.json*',lambda route:delayed.append(route))
    page.locator('.product-detail-btn').first.click()
    expect(page.get_by_role('dialog')).to_contain_text('불러오는 중')
    page.wait_for_function("performance.getEntriesByType('resource').length>0")
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_be_hidden()
    search.fill('BIOCLE 42LD')
    page.locator('.product-detail-btn').first.click()
    expect(page.get_by_role('dialog')).to_contain_text('BIOCLE - 42LD')
    assert delayed
    delayed[0].continue_()
    expect(page.get_by_role('dialog').locator('.modal-grade')).to_have_text('BIOCLE - 42LD')
    page.unroute('**/products-details.json*')
    assert not errors, errors
    touch=browser.new_context(has_touch=True,viewport={'width':390,'height':844})
    mobile=touch.new_page()
    mobile.goto(origin+'/products.html')
    mobile.locator('#product-search').fill('BIOCLE 341')
    mobile.locator('#product-suggestions [role=option]').first.tap()
    expect(mobile.locator('#product-search')).to_have_value('BIOCLE - 341')
    expect(mobile.locator('.product-card')).to_have_count(1)
    expect(mobile.locator('[role=dialog]')).to_have_count(0)
    touch.close()
    context=browser.new_context(java_script_enabled=False)
    plain=context.new_page()
    plain.goto(origin+'/products.html')
    expect(plain.locator('.product-card')).to_have_count(432)
    assert plain.locator('.product-card a').first.get_attribute('href').startswith('contact.html?product=')
    context.close()
    page.close()
    print('PASS: autocomplete, spelling, pagination, share/history, lazy details/retry, 1440/390/320px, no-JS catalog')

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'web_build')))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            try:verify(browser,f'http://127.0.0.1:{server.server_port}')
            finally:browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()

if __name__=='__main__':main()
