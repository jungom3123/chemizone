import os
BASE = os.environ.get('CHEMIZONE_TEST_ORIGIN', 'http://127.0.0.1:8765')
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import urlopen, Request
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright,expect
import json,re,hashlib,subprocess,sys,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]; web=root/'web_build'
pages=[p for p in web.glob('*.html') if p.name!='404.html']
page_count=len(pages)
all_products=json.loads((root/'content/catalog/products.json').read_text(encoding='utf-8'))
product_count=len(all_products)
coating_count=sum(p['category']=='coating' for p in all_products)
markdown_count=len(list(web.glob('*.html.md')))+len(list(web.glob('catalog/*.md')))
first_url=urlsplit(ET.parse(web/'sitemap.xml').find('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc').text)
origin=first_url.scheme+'://'+first_url.netloc
files=[web/'llms.txt',web/'robots.txt',web/'sitemap.xml',*web.glob('*.html'),*web.glob('*.html.md'),*web.glob('catalog/*.md')]
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
subprocess.run([sys.executable,str(root/'scripts/build_llm_resources.py')],check=True,capture_output=True)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items()), 'Generator must be idempotent'
resources=[web/'llms.txt',web/'robots.txt',web/'sitemap.xml',*web.glob('*.html.md'),*web.glob('catalog/*.md')]
for path in resources:
 url=BASE+'/'+path.relative_to(web).as_posix()
 with urlopen(Request(url,headers={'User-Agent':'OAI-SearchBot'})) as response:
  assert response.status==200
  assert response.read()==path.read_bytes()
links=0
for path in [web/'llms.txt',*web.glob('*.html.md'),*web.glob('catalog/*.md')]:
 text=path.read_text(encoding='utf-8')
 assert text.startswith('# ')
 assert '127.0.0.1' not in text and 'localhost' not in text
 assert not re.search(r'<(?:script|style|form)\b',text)
 # stop at ')' so text such as '(주)' after a link is not read as part of the URL
 for raw in re.findall(r'\]\(([^\s)]+)\)',text):
  url=urlsplit(raw)
  if url.netloc==first_url.netloc:
   assert url.scheme==first_url.scheme, 'Mixed production protocols'
   target=web/unquote(url.path.lstrip('/'))
   assert target.is_file(), (path.name,raw)
   links+=1
for path in pages:
 soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
 assert len(soup.select('link[rel="canonical"]'))==1
 assert soup.select_one('link[rel="canonical"]')['href']==origin+'/'+path.name
 assert soup.select_one('link[rel="describedby"]')['href']=='/llms.txt'
 assert (web/soup.select_one('link[rel="alternate"]')['href'].lstrip('/')).exists()
 for icon in soup.select('link[rel="icon"], link[rel="apple-touch-icon"]'): assert (web/icon['href']).is_file()
 assert len(soup.select('link[rel="icon"]'))==2 and soup.select_one('link[rel="apple-touch-icon"]')
 assert soup.select_one('meta[property="og:url"]')['content']==origin+'/'+path.name
 image=soup.select_one('meta[property="og:image"]')['content']
 # Product pages carry their own share image; every other page shares the building photo.
 if path.name.startswith('product-'):
  assert image.startswith(origin+'/assets/og/products/') and (web/image[len(origin)+1:]).is_file()
  assert any(json.loads(t.string).get('@type')=='Product' for t in soup.select('script[type="application/ld+json"]'))
 else:
  assert image==origin+'/assets/og-image.jpg'
 assert soup.select_one('meta[property="og:title"]')['content'] and soup.select_one('meta[property="og:description"]')['content']
 for tag in soup.select('script[type="application/ld+json"]'):json.loads(tag.string)
assert sum(len(re.findall(r'^제품 ID: ',p.read_text(encoding='utf-8'),re.M)) for p in web.glob('catalog/*.md'))==product_count
robot=RobotFileParser(); robot.parse((web/'robots.txt').read_text().splitlines())
for agent in ['OAI-SearchBot','Googlebot','bingbot','PerplexityBot','Claude-SearchBot']:
 for path in ['/','/products.html','/llms.txt','/catalog/coating.md']:
  assert robot.can_fetch(agent,origin+path)
assert len(ET.parse(web/'sitemap.xml').getroot())==page_count
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True)
 context=browser.new_context(java_script_enabled=False)
 page=context.new_page()
 page.goto(BASE+'/products.html',wait_until='networkidle')
 expect(page.locator('.product-row')).to_have_count(product_count)
 expect(page.locator('#catalog-noscript')).to_be_visible()
 assert page.locator('.product-row a').first.get_attribute('href').startswith('product-')
 context.close()
 page=browser.new_page(viewport={'width':390,'height':844})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(BASE+'/products.html?category=coating',wait_until='networkidle')
 expect(page.locator('.product-row')).to_have_count(coating_count)
 page.locator('#product-search').fill('Top-3080')
 expect(page.locator('.product-row')).to_have_count(1)
 page.locator('.product-detail-btn').click()
 expect(page.get_by_role('dialog')).to_be_visible()
 expect(page.get_by_role('dialog')).to_contain_text('제조 후 3개월')
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors
 browser.close()
result={'resources_http_200':len(resources),'markdown_documents':markdown_count,'validated_local_content_links':links,'product_entries':product_count,'canonical_pages':page_count,'sitemap_pages':page_count,'idempotent':True,'javascript_disabled_catalog':'pass','interactive_catalog':'pass','crawler_access':'pass','production_deployed':False}
(root/'production_artifacts/llm-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
