import os
BASE = os.environ.get('CHEMIZONE_TEST_ORIGIN', 'http://127.0.0.1:8765')
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright,expect
import json
from catalog_categories import matches
root=Path.cwd(); web=root/'web_build'
products=json.loads((root/'content/catalog/products.json').read_text(encoding='utf-8'))
excluded=set(json.loads((root/'content/catalog/non-product-titles.json').read_text(encoding='utf-8')))
assert len({p['id'] for p in products})==len(products)
assert not excluded.intersection(p['grade'] for p in products)
assert next(p for p in products if p['grade']=='100CR')['specs']['pH-Value']=='4-7'
assert next(p for p in products if p['grade']=='190ED')['specs']['Particle size (㎛)']=='0.68'
assert next(p for p in products if p['grade']=='ND - 812 [JAPAN]')['specs']['Cr₂O₃ content']=='Min. 99.3%'
assert next(p for p in products if p['grade']=='Oil Yellow 5001')['specs']['C.I. Name']=='Solvent Yellow 16'
assert any(p['grade']=='Fast Red SC' and p['specs'].get('C.I. Name')=='Pigment Red 49:1' for p in products)
for path in web.glob('blog-*.html*'):
 text=path.read_text(encoding='utf-8')
 assert 'background_catalog/' not in text and 'catalog_text.md' not in text
 assert '작성자' not in text and '기관:' not in text
for path in [web/'index.html',web/'index.html.md']:
 assert 'CHEMIZONE · 정밀 화학 솔루션' not in path.read_text(encoding='utf-8')
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True)
 page=browser.new_page()
 errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':960})
  page.goto(BASE+'/products.html',wait_until='networkidle')
  expect(page.locator('.product-card')).to_have_count(min(24,len(products)))
  for button in page.locator('.filter-btn').all():
   button.click()
   category=button.get_attribute('data-category')
   expected=sum(matches(x,category) for x in products)
   expect(page.locator('.product-card')).to_have_count(min(24,expected))
  page.locator('#filter-all').click()
  for grade in ['ND - 812 [JAPAN]','190ED','Oil Yellow 5001','BIOCLE - 7D']:
   page.locator('#product-search').fill(grade)
   page.get_by_role('link',name=grade+' 사양 보기',exact=True).click()
   dialog=page.get_by_role('dialog')
   expect(dialog.locator('.modal-grade')).to_be_visible()
   assert dialog.evaluate('(e)=>e.scrollWidth<=e.clientWidth')
   for section in dialog.locator('.modal-section').all():
    if section.locator('.modal-table').count():assert section.locator('td').count()>0
   if grade=='BIOCLE - 7D':assert dialog.locator('.modal-section-title').filter(has_text='제품 사양').count()==0
   if grade=='ND - 812 [JAPAN]':page.screenshot(path=f'production_artifacts/design-qa/real-product-{width}.png')
   page.keyboard.press('Escape')
  page.goto(BASE+'/index.html',wait_until='networkidle')
  assert page.locator('.hero-content > .section-subtitle').count()==0
  page.screenshot(path=f'production_artifacts/design-qa/home-cleaned-{width}.png')
  page.goto(BASE+'/blog-industrial-cleaners.html',wait_until='networkidle')
  assert '작성자' not in page.locator('main').inner_text()
  citations=page.locator('.post-citations'); citations.scroll_into_view_if_needed()
  assert 'background_catalog' not in citations.inner_text()
  source=json.loads((root/'content/blog/blog-industrial-cleaners.json').read_text(encoding='utf-8'))
  # Citation items now hold links; compare without whitespace so tag boundaries do not add spaces.
  expected_citations=''.join(BeautifulSoup(source['citationsHtml'],'html.parser').get_text().split())
  assert ''.join(citations.inner_text().split())==expected_citations
  page.screenshot(path=f'production_artifacts/design-qa/citations-cleaned-{width}.png')
 assert not errors
 browser.close()
print('PASS: Real product identity/source values, category counters, 4 representative dialogs at desktop/mobile, no empty tables, authorless articles, public citation names, removed home eyebrow.')
