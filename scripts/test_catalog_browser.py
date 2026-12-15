"""Browser acceptance tests for product discovery and navigation."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import quote, urlsplit, parse_qs
import json
import math
import os
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT/'content'/'catalog'
PRODUCTS = json.loads((CATALOG/'products.json').read_text(encoding='utf-8'))
ALIASES = json.loads((CATALOG/'product-aliases.json').read_text(encoding='utf-8'))
BY_ID = {item['id']:item for item in PRODUCTS}
TOTAL = len(PRODUCTS)
# There is no all-products view: the page opens on the first category, and paging is checked in the largest one.
FIRST = sum(1 for item in PRODUCTS if item['category']=='cleaner')
PAGED = sum(1 for item in PRODUCTS if item['category']=='inorganic')
LAST_PAGE = math.ceil(PAGED/24)
LAST_COUNT = PAGED-24*(LAST_PAGE-1)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def query(page):
    return parse_qs(urlsplit(page.url).query)

def count_of(rule):
    return sum(1 for item in PRODUCTS if rule(item))

def verify_table(page, origin):
    """Table columns, three-level filters, addresses, aliases, merged products and swatches."""
    page.goto(origin+'/products.html?category=inorganic')
    heads=[t.strip() for t in page.locator('.catalog-table thead th').all_inner_texts()]
    assert heads==['제품 코드(제품명)','주요 용도(Application)','CAS No.','화학식','포장 단위','색상 견본'],heads
    # Mixture categories drop CAS No. and formula; categories without swatches drop the swatch column.
    for category,shown in (('cleaner',['제품 코드(제품명)','주요 용도(Application)','포장 단위']),
                           ('coating',['제품 코드(제품명)','주요 용도(Application)','포장 단위','색상 견본']),
                           ('flame',['제품 코드(제품명)','주요 용도(Application)','CAS No.','화학식','포장 단위'])):
        page.goto(origin+f'/products.html?category={category}')
        expect(page.locator('.catalog-table thead th:visible')).to_have_text(shown)
        expect(page.locator('.product-row').first.locator(':scope > :visible')).to_have_count(len(shown))
    page.goto(origin+'/products.html?q=BIOCLE+341')
    row=page.locator('.product-row[data-id="biocle-341"]')
    expect(row).to_have_count(1)
    expect(row.locator('td').nth(2)).to_have_text('-')
    expect(row.locator('.swatch-cell')).to_be_empty()
    expect(row.locator('.swatch-list')).to_have_count(0)
    page.goto(origin+'/products.html?q=100ED')
    swatches=page.locator('.product-row[data-id="toda-japan-100ed"] .swatch-list .swatch')
    expect(swatches).to_have_count(2)
    assert swatches.first.get_attribute('title').startswith('Full shade #')
    # Filters: the first filter appears with the category, the second after the first is chosen.
    page.goto(origin+'/products.html?category=inorganic')
    expect(page.locator('.filter-group')).to_have_count(1)
    page.locator('[data-filter=color][data-value=red]').click()
    assert query(page)['color']==['red']
    expect(page.locator('.filter-group')).to_have_count(2)
    # Wide screens nest each filter under the choice that opened it.
    assert page.locator('#filter-inorganic').locator('xpath=..').locator('.filter-group[data-filter=color]').count()==1
    assert page.locator('[data-filter=color][data-value=red]').locator('xpath=..').locator('.filter-group[data-filter=series]').count()==1
    # The last filter takes several values like checkboxes; the first takes one like a radio.
    page.locator('[data-filter=series][data-value=hybrid]').click()
    page.locator('[data-filter=series][data-value=iron-oxide]').click()
    assert sorted(query(page)['series'])==['hybrid','iron-oxide']
    both=count_of(lambda i:i['category']=='inorganic' and 'red' in i.get('color',[]) and {'hybrid','iron-oxide'}&set(i.get('series',[])))
    expect(page.locator('#catalog-result-count')).to_contain_text(f'{both}개')
    page.locator('[data-filter=series][data-value=hybrid]').click()
    assert query(page)['series']==['iron-oxide']
    expected=count_of(lambda i:i['category']=='inorganic' and 'red' in i.get('color',[]) and 'iron-oxide' in i.get('series',[]))
    assert expected>0
    expect(page.locator('.product-row')).to_have_count(min(expected,24))
    expect(page.locator('#catalog-result-count')).to_contain_text(f'{expected}개')
    page.reload()
    for key,value in (('color','red'),('series','iron-oxide')):
        expect(page.locator(f'[data-filter={key}][data-value={value}]')).to_have_attribute('aria-pressed','true')
    page.go_back()
    assert sorted(query(page)['series'])==['hybrid','iron-oxide']
    # Filters have no "전체" option; pressing the chosen value again clears it and closes the level below.
    page.goto(origin+'/products.html?category=inorganic&color=red&series=iron-oxide')
    expect(page.locator('.filter-option[data-value=""]')).to_have_count(0)
    page.locator('[data-filter=color][data-value=red]').click()
    assert not {'color','series'}&set(query(page))
    expect(page.locator('.filter-group')).to_have_count(1)
    for bad in ('?category=inorganic&color=nope&series=iron-oxide','?category=paper&color=red','?color=red'):
        page.goto(origin+'/products.html'+bad)
        expect(page.locator('#catalog-result-count')).to_contain_text('개')
        assert not {'color','series'}&set(query(page)),bad
    page.goto(origin+'/products.html?category=cleaner&process=immersion')
    expect(page.locator('.product-row[data-id="biocle-44sb"]')).to_have_count(1)
    # Old addresses and aliases are rewritten to the new form.
    page.goto(origin+'/products.html?category=surface&subcategory=biocoat&product=biocoat-6000')
    assert query(page)['category']==['coating'] and 'subcategory' not in query(page)
    expect(page.get_by_role('dialog')).to_be_visible()
    page.goto(origin+'/products.html?category=surface')
    assert query(page)['category']==['cleaner']
    expect(page.locator('.product-row')).to_have_count(FIRST)
    # A search looks across every category and selects none.
    page.goto(origin+'/products.html?category=inorganic&color=red&q=BIOCLE')
    assert 'category' not in query(page) and 'color' not in query(page)
    expect(page.locator('.filter-btn.active')).to_have_count(0)
    expect(page.locator('.product-row')).to_have_count(FIRST)
    gone,kept=next(iter(ALIASES.items()))
    page.goto(origin+'/products.html?product='+quote(gone))
    assert query(page)['product']==[kept]
    expect(page.get_by_role('dialog')).to_be_visible()
    # A merged product opens one specification table holding both former records' keys.
    merged=BY_ID['yellow-5000']
    assert 'Cd (ppm)' in merged['specs'] and 'TSR measured range [400-2100 nm]' in merged['specs']
    page.goto(origin+'/products.html?product=yellow-5000')
    dialog=page.get_by_role('dialog')
    expect(dialog.locator('.modal-grade')).to_have_text(merged['grade'])
    names=dialog.locator('.modal-table').first.locator('th')
    expect(names.filter(has_text='Cd (ppm)')).to_have_count(1)
    expect(names.filter(has_text='TSR measured range [400-2100 nm]')).to_have_count(1)
    expect(dialog.locator('.modal-swatches li')).to_have_count(len(merged['swatches']))
    page.goto(origin+'/products.html?product=biocle-341')
    expect(page.get_by_role('dialog')).to_be_visible()
    expect(page.locator('.modal-swatches')).to_have_count(0)
    # Former grade names stay searchable.
    former=[i for i in PRODUCTS if any('IRR' in g for g in i.get('formerGrades',[]))]
    assert former
    page.goto(origin+'/products.html?q=IRR')
    assert page.locator(f'.product-row[data-id="{former[0]["id"]}"]').count()==1
    # Any cell opens the dialog.
    page.goto(origin+'/products.html')
    page.locator('.product-row').first.locator('td:visible').last.click()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('Escape')

def verify(browser, origin):
    page = browser.new_page(viewport={'width':1440,'height':960})
    page.route('https://cdn.jsdelivr.net/**',lambda r:r.abort())
    errors=[]; requests=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:requests.append(r.url))
    page.goto(origin+'/products.html')
    expect(page.locator('.product-row')).to_have_count(FIRST)
    expect(page.locator('#filter-cleaner')).to_have_attribute('aria-pressed','true')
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
        expect(page.locator('.product-row')).to_have_count(1)
        expect(page.locator('.product-detail-btn')).to_have_text('BIOCLE - 341')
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
    expect(page.locator('.product-row')).to_have_count(FIRST)
    page.locator('#filter-inorganic').click()
    page.locator('#catalog-pagination').get_by_role('button',name='2 페이지',exact=True).click()
    assert 'page=2' in page.url
    second=page.locator('.product-detail-btn').first.inner_text()
    page.reload();expect(page.locator('.product-detail-btn').first).to_have_text(second)
    page.goto(origin+'/products.html?category=inorganic&page=9999')
    expect(page.locator('.product-row')).to_have_count(LAST_COUNT)
    assert f'page={LAST_PAGE}' in page.url
    verify_table(page, origin)
    page.goto(origin+'/products.html?category=coating&q=Top-3080')
    expect(page.locator('.product-row')).to_have_count(1)
    page.goto(origin+'/products.html?product=missing')
    expect(page.locator('#catalog-notice')).to_contain_text('찾을 수 없습니다')
    expect(page.locator('.product-row')).to_have_count(FIRST)
    page.goto(origin+'/products.html')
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
        page.goto(origin+'/products.html?product=biocoat-6000')
        expect(page.locator('.modal-swatches li')).to_have_count(4)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,'modal')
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
    expect(mobile.locator('.product-row')).to_have_count(1)
    expect(mobile.locator('[role=dialog]')).to_have_count(0)
    touch.close()
    context=browser.new_context(java_script_enabled=False)
    plain=context.new_page()
    plain.goto(origin+'/products.html')
    expect(plain.locator('.product-row')).to_have_count(TOTAL)
    # Without JavaScript a product name opens that product's own page.
    assert plain.locator('.product-row a').first.get_attribute('href').startswith('product-')
    context.close()
    page.close()
    print('PASS: autocomplete, spelling, pagination, share/history, lazy details/retry, table, three-level filters, aliases, swatches, 1440/390/320px, no-JS catalog')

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
