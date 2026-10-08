"""Verify authorless storage, draft creation, publishing and derived documents."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from copy import deepcopy
from bs4 import BeautifulSoup
import hashlib,json,subprocess,sys
import build_blog as blog

root=Path(__file__).resolve().parents[1]
web=root/'web_build'
source_paths=sorted((root/'content/blog').glob('blog-*.json'))
posts=[blog.validate_post(json.loads(p.read_text(encoding='utf-8'))) for p in source_paths]
for key in ['author','authors','publisher','institution','organization','affiliation','worksFor','writer']:
 invalid=deepcopy(posts[0]);invalid[key]='Not allowed'
 try:blog.validate_post(invalid)
 except ValueError:pass
 else:raise AssertionError(f'{key} must be rejected')
with TemporaryDirectory(prefix='chemizone-blog-') as directory:
 with patch.object(blog,'CONTENT',Path(directory)):
  draft_path=blog.save_draft('blog-verification-draft','Draft check','2026-09-07')
  draft=json.loads(draft_path.read_text(encoding='utf-8'))
  assert draft['draft'] is True
  assert set(draft)==set(json.loads(blog.SCHEMA.read_text(encoding='utf-8'))['properties'])
  try:blog.save_draft('blog-verification-draft','Do not overwrite','2026-09-07')
  except FileExistsError:pass
  else:raise AssertionError('Existing source overwritten')
  draft.update(draft=False,description='Example summary',category='Example',excerpt='Example',bodyHtml='<p>Example article.</p>')
  rendered=blog.render_post(blog.validate_post(draft),'http://www.chemizone.co.kr')
  schema=json.loads(BeautifulSoup(rendered,'html.parser').select_one('script[type="application/ld+json"]').string)
  assert schema['headline']=='Draft check'
  assert not {'author','publisher','worksFor','organization'}&set(schema)

subprocess.run([sys.executable,str(root/'scripts/build_blog.py'),'build'],check=True,capture_output=True)
files=[*web.glob('*.html'),*web.glob('*.html.md'),web/'llms.txt',web/'sitemap.xml']
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
subprocess.run([sys.executable,str(root/'scripts/build_blog.py'),'build'],check=True,capture_output=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items()), 'Publishing must be repeatable'
for post in posts:
 if post['draft']:continue
 path=web/(post['slug']+'.html')
 soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
 schema=json.loads(soup.select_one('script[type="application/ld+json"]').string)
 assert not {'author','publisher','worksFor','organization'}&set(schema)
 assert soup.select_one('.post-content').get_text(' ',strip=True)==BeautifulSoup(post['bodyHtml'],'html.parser').get_text(' ',strip=True)
 assert soup.select_one('.post-header time')['datetime']==post['publishedAt']
 assert len(soup.select('.sidebar-widget'))==bool(post['relatedProducts'])
 for output in [path,web/(post['slug']+'.html.md')]:
  text=output.read_text(encoding='utf-8')
  assert '작성자' not in text and '기관:' not in text
  assert all(name not in text for name in ['김진우','박민석','정은지'])
for name in ['index.html','blog.html']:
 soup=BeautifulSoup((web/name).read_text(encoding='utf-8'),'html.parser')
 for meta in soup.select('.blog-meta'):
  assert meta.select_one('time') is not None
  assert len(meta.select('span'))==1
  assert '작성자' not in meta.get_text() and '기관' not in meta.get_text()
print(f'PASS: {len(posts)} source posts, 8 forbidden metadata fields, draft creation/no-overwrite, authorless new-post rendering, repeated publishing, preserved bodies/dates, HTML and Markdown outputs.')
