"""Isolated API, persistence, rollback and publishing regression tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import Request, build_opener, HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
import json, shutil, threading, hashlib
import admin_server as admin
import build_blog as blog
import build_product_catalog as catalog
import build_llm_resources as llm
import build_research as research


def run():
    with TemporaryDirectory(prefix='chemizone-admin-qa-') as folder:
        root = Path(folder)
        for name in ['content','web_build','templates','admin']:
            shutil.copytree(admin.ROOT/name,root/name)
        from contextlib import ExitStack
        with ExitStack() as stack:
            for module, mapping in [(admin,{'ROOT':root,'WEB':root/'web_build','ADMIN':root/'admin'}),
                (blog,{'ROOT':root,'WEB':root/'web_build','CONTENT':root/'content/blog','SCHEMA':root/'content/blog/post.schema.json','TEMPLATE':root/'templates/blog-post.html'}),
                (catalog,{'ROOT':root,'SOURCE':root/'content/catalog/products.json','OUTPUT':root/'web_build/js/products_data.js'}),
                (llm,{'ROOT':root,'WEB':root/'web_build'}),
                (research,{'ROOT':root,'WEB':root/'web_build','SOURCE':root/'content/research/page.json'})]:
                for key,value in mapping.items(): stack.enter_context(patch.object(module,key,value))
            server=admin.ThreadingHTTPServer(('127.0.0.1',0),admin.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            opener=build_opener(HTTPCookieProcessor(CookieJar()))
            csrf=''
            def request(path,data=None,expected=200,token=True,origin=True):
                headers={}
                if data is not None:
                    headers={'Content-Type':'application/json'}
                    if origin:headers['Origin']=base
                    if token:headers['X-CSRF-Token']=csrf
                req=Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
                try:
                    response=opener.open(req)
                except HTTPError as error:response=error
                body=response.read();assert response.status==expected,(path,response.status,body)
                return json.loads(body) if 'application/json' in response.headers.get('Content-Type','') else body.decode('utf-8')
            try:
                request('/api/content',expected=401)
                request('/api/posts/save',{},expected=401)
                request('/api/research/save',{},expected=401)
                request('/api/login',{'username':'admin','password':'wrong'},expected=401)
                login=request('/api/login',{'username':'admin','password':'0000'});csrf=login['csrf']
                request('/api/products/save',{},expected=403,token=False)
                request('/api/research/save',{},expected=403,token=False)
                request('/api/products/save',{},expected=403,origin=False)
                for path in ['/content/catalog/products.json','/scripts/admin_server.py','/admin/../content/catalog/products.json','/production_artifacts/admin-backups','/%2e%2e/content/catalog/products.json']:
                    request(path,expected=404)
                initial=request('/api/content')
                request('/api/sanitize',{'html':'<p onclick="x()">안전</p><script>x()</script>'})
                # Research shares the same transaction, revision and private-source protections.
                request('/content/research/page.json',expected=404)
                baseline=json.loads(json.dumps(initial['research']))
                changed=json.loads(json.dumps(baseline))
                changed['title']='연구개발 QA'
                changed['projects'][0]['name']='PAM <script>QA</script> & 시험'
                changed['projects'][0]['stage']=6
                changed['projects'][1]['stage']=1
                changed['projects'][2]['stage']=3
                changed['projects'].reverse()
                changed['projects'].append({'id':'','name':'추가 개발 부문','description':'첫 문단\n\n둘째 문단','stage':5})
                result=request('/api/research/save',{'id':'research','revision':initial['revision'],'item':changed})
                saved=result['item']
                assert len(saved['projects'])==4 and saved['projects'][-1]['id'].startswith('project-')
                assert [p['id'] for p in saved['projects'][:3]]==[p['id'] for p in reversed(baseline['projects'])]
                assert '연구개발 QA' in request('/rnd.html') and '추가 개발 부문' in request('/rnd.html.md')
                assert '<script>QA</script>' not in request('/rnd.html')
                assert '&lt;script&gt;QA&lt;/script&gt;' in request('/assets/rnd-pipeline-mobile.svg')
                assert '06 양산' in request('/assets/rnd-pipeline-desktop.svg')
                assert request('/api/content')['research']==saved
                request('/api/research/save',{'id':'research','revision':initial['revision'],'item':saved},expected=409)
                request('/api/products/save',{'revision':initial['revision'],'item':{}},expected=409)
                before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['content','web_build'] for p in (root/folder).rglob('*') if p.is_file()}
                for invalid_stage in [0,7,True,'4']:
                    invalid=json.loads(json.dumps(saved));invalid['projects'][0]['stage']=invalid_stage
                    request('/api/research/save',{'id':'research','revision':result['revision'],'item':invalid},expected=400)
                invalid=json.loads(json.dumps(saved));invalid['projects'].append(dict(invalid['projects'][0]))
                request('/api/research/save',{'id':'research','revision':result['revision'],'item':invalid},expected=400)
                request('/api/research/delete',{'id':'research','revision':result['revision']},expected=400)
                with patch.object(research,'render',side_effect=RuntimeError('intentional research builder failure')):
                    request('/api/research/save',{'id':'research','revision':result['revision'],'item':baseline},expected=500)
                after={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['content','web_build'] for p in (root/folder).rglob('*') if p.is_file()}
                assert before==after,'Research transaction did not roll back exactly'
                empty=dict(saved,projects=[])
                result=request('/api/research/save',{'id':'research','revision':result['revision'],'item':empty})
                assert '등록된 개발 부문이 없습니다.' in request('/rnd.html')
                # Re-adding deleted entries creates new IDs; restore the isolated fixture for the other suites.
                research.SOURCE.write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                blog.build()
                initial=request('/api/content')
                assert initial['research']==baseline
                # Existing Korean IDs and specification-only products must remain editable.
                original=next(p for p in initial['products'] if any(ord(c)>127 for c in p['id']))
                edited=dict(original, grade=original['grade']+' QA')
                result=request('/api/products/save',{'revision':initial['revision'],'id':original['id'],'item':edited})
                assert result['item']['id']==original['id']
                # Restore original bytes before the independent create/delete flow.
                catalog.SOURCE.write_text(json.dumps(initial['products'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                blog.build()
                initial=request('/api/content')
                post={'title':'QA 글 <안전>','description':'검색 설명','category':'검수 분류','excerpt':'요약','homeExcerpt':'','publishedAt':'2026-09-09','keywords':['한글 태그','A&B'],'draft':False,'bodyHtml':'<h2>제목</h2><p onclick="alert(1)">내용<script>alert(1)</script></p><table><tr><td>셀</td></tr></table>','citationsHtml':'','relatedProducts':[]}
                result=request('/api/posts/save',{'revision':initial['revision'],'item':post});slug=result['item']['slug']
                assert 'onclick' not in result['item']['bodyHtml'] and '<script' not in result['item']['bodyHtml']
                assert 'QA 글' in request('/'+slug+'.html')
                request('/api/posts/save',{'revision':initial['revision'],'id':slug,'item':post},expected=409)
                post.update(title='QA 수정 글',keywords=['새 태그'])
                result=request('/api/posts/save',{'revision':result['revision'],'id':slug,'item':post})
                assert 'QA 수정 글' in request('/'+slug+'.html') and '새 태그' in request('/blog.html')
                post['draft']=True
                result=request('/api/posts/save',{'revision':result['revision'],'id':slug,'item':post})
                request('/'+slug+'.html',expected=404)
                result=request('/api/posts/delete',{'revision':result['revision'],'id':slug})
                product={'grade':'QA <제품>','name':'테스트 등급','category':'flame','description':'<p>제품 소개</p>','specs':{'물성':'A & B'},'tags':['검수 태그']}
                result=request('/api/products/save',{'revision':result['revision'],'item':product});pid=result['item']['id']
                assert pid in request('/js/products_data.js')
                product.update(grade='QA 수정 제품',category='organic',tags=['수정 태그'])
                result=request('/api/products/save',{'revision':result['revision'],'id':pid,'item':product})
                assert any(p['id']==pid and p['category']=='organic' for p in request('/api/content')['products'])
                # Force a builder failure after a source write and verify byte-for-byte rollback.
                def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['content','web_build'] for p in (root/folder).rglob('*') if p.is_file()}
                before=hashes()
                with patch.object(blog,'build',side_effect=RuntimeError('intentional QA failure')):
                    request('/api/products/save',{'revision':result['revision'],'id':pid,'item':product},expected=500)
                assert hashes()==before,'Rollback did not restore exact file contents'
                result=request('/api/products/delete',{'revision':result['revision'],'id':pid})
                final=request('/api/content')
                assert final['posts']==initial['posts'] and final['products']==initial['products']
                # All posts may be deleted; no stale detail/Markdown/sitemap entries remain.
                # Delete a post no remaining post links to; the server refuses deletes that break links.
                remaining=list(final['posts'])
                while remaining:
                    p=next(p for p in remaining if not any(f'href="{p["slug"]}.html' in q['bodyHtml'] for q in remaining if q is not p))
                    remaining.remove(p)
                    result=request('/api/posts/delete',{'revision':result['revision'],'id':p['slug']})
                assert not list((root/'web_build').glob('blog-*.html'))
                assert '등록된 글이 없습니다.' in request('/blog.html')
                request('/api/logout',{})
                request('/api/content',expected=401)
                print('PASS: research edit/add/reorder/empty/stages/escaping/rollback; authentication, CSRF/origin, private paths, CRUD/persistence, stale revision, HTML sanitation, draft/unpublish, byte-exact rollback, last-post delete, logout.')
            finally:
                server.shutdown();server.server_close()


if __name__=='__main__':run()
