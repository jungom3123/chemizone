"""Build publication regressions. All experiments use isolated copies."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]

def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}

class BuildPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='chemizone-build-test-')
        self.addCleanup(self.temp.cleanup)
        # Windows temp paths may be 8.3 short names; transactions compare resolved long paths.
        self.root = Path(self.temp.name).resolve()
        for name in ['scripts', 'content', 'web_build', 'templates']:
            shutil.copytree(ROOT/name, self.root/name, ignore=shutil.ignore_patterns('__pycache__'))

    def test_invalid_research_keeps_previous_output(self):
        post = next((self.root/'content/blog').glob('blog-*.json'))
        data = json.loads(post.read_text(encoding='utf-8'))
        data['title'] = 'Changed title before downstream failure'
        post.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        research = self.root/'content/research/page.json'
        data = json.loads(research.read_text(encoding='utf-8'))
        data['title'] = ''
        research.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        before = hashes(self.root/'web_build')
        result = subprocess.run([sys.executable, 'scripts/build_blog.py', 'build'],
                                cwd=self.root, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, hashes(self.root/'web_build'),
                         'Failed builds must leave every previous output byte unchanged')

    def test_invalid_product_and_blog_keep_output(self):
        first=json.loads((self.root/'content/catalog/products.json').read_text(encoding='utf-8'))[0]
        categories=json.loads((self.root/'content/catalog/categories.json').read_text(encoding='utf-8'))
        self.assertEqual(first['id'],'biocle-63sb')
        self.assertIn('process',[f['field'] for c in categories if c['id']==first['category'] for f in c.get('filters',[])])
        for relative, change in [
            ('content/catalog/products.json', lambda data: data[0].update(grade='')),
            ('content/catalog/products.json', lambda data: data[0].pop('process')),
            ('content/catalog/products.json', lambda data: data[0].update(process=['nope'])),
            ('content/catalog/products.json', lambda data: data[0].update(swatches=[{'label':'x','hex':'red'}])),
            ('content/catalog/products.json', lambda data: data[0].update(formerGrades=[''])),
            ('content/catalog/product-aliases.json', lambda data: data.update(ghost='missing-product')),
            ('content/catalog/applications.json', lambda data: data[0].update(category='unknown')),
            ('content/blog/blog-flame-retardants.json', lambda data: data.update(title=''))]:
            with self.subTest(relative=relative):
                path=self.root/relative;original=path.read_bytes()
                data=json.loads(original);change(data)
                path.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
                before=hashes(self.root/'web_build')
                result=subprocess.run([sys.executable,'scripts/build_site.py'],cwd=self.root,capture_output=True)
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(before,hashes(self.root/'web_build'))
                path.write_bytes(original)

    def test_generation_failure_keeps_output(self):
        import build_site
        from unittest.mock import patch
        before=hashes(self.root/'web_build')
        with patch('build_research.render',side_effect=RuntimeError('injected renderer failure')):
            with self.assertRaises(RuntimeError):
                build_site.build_site(self.root)
        self.assertEqual(before,hashes(self.root/'web_build'))

    def test_publication_failure_restores_output(self):
        import build_site
        import site_transaction as tx
        from unittest.mock import patch
        before=hashes(self.root/'web_build')
        original=tx.os.replace
        def fail_stage(source,target):
            if Path(source).name=='web_build' and Path(source).parent.name.startswith('site-') and Path(target)==self.root/'web_build':
                raise PermissionError('injected promotion failure')
            return original(source,target)
        with patch.object(tx.os,'replace',side_effect=fail_stage):
            with self.assertRaises(PermissionError):
                build_site.build_site(self.root)
        self.assertEqual(before,hashes(self.root/'web_build'))
        self.assertFalse((self.root/'production_artifacts/publication.json').exists())

    def test_interrupted_publication_recovers_old_output(self):
        import site_transaction as tx
        before=hashes(self.root/'web_build')
        area=self.root/'production_artifacts/builds/interrupted';area.mkdir(parents=True)
        backup=area/'backup';stage=area/'stage'
        shutil.copytree(self.root/'web_build',stage)
        (stage/'index.html').write_text('Incomplete new site',encoding='utf-8')
        (self.root/'web_build').rename(backup)
        stage.rename(self.root/'web_build')
        journal={'phase':'prepared','entries':[{'target':'web_build','stage':str(stage.relative_to(self.root)),'backup':str(backup.relative_to(self.root)),'existed':True}]}
        (self.root/'production_artifacts/publication.json').write_text(json.dumps(journal),encoding='utf-8')
        with tx.project_lock(self.root):
            tx.recover_publication(self.root)
        self.assertEqual(before,hashes(self.root/'web_build'))

    def test_committed_publication_retains_new_output(self):
        import site_transaction as tx
        area=self.root/'production_artifacts/builds/committed';area.mkdir(parents=True)
        shutil.copytree(self.root/'web_build',area/'backup')
        (self.root/'web_build/index.html').write_text('Committed output',encoding='utf-8')
        journal={'phase':'committed','entries':[{'target':'web_build','stage':str((area/'stage').relative_to(self.root)),'backup':str((area/'backup').relative_to(self.root)),'existed':True}]}
        (self.root/'production_artifacts/publication.json').write_text(json.dumps(journal),encoding='utf-8')
        with tx.project_lock(self.root):
            tx.recover_publication(self.root)
        self.assertEqual((self.root/'web_build/index.html').read_text(encoding='utf-8'),'Committed output')

    def test_lock_rejects_other_process(self):
        from site_transaction import project_lock
        program="import sys;sys.path.insert(0,sys.argv[1]);from site_transaction import project_lock\nwith project_lock(sys.argv[2]): print('unexpected acquisition')"
        with project_lock(self.root):
            with project_lock(self.root): pass
            result=subprocess.run([sys.executable,'-c',program,str(ROOT/'scripts'),str(self.root)],capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'BuildBusyError',result.stderr)

    def test_zip_validation_failure_preserves_previous_package(self):
        import package_cafe24
        from unittest.mock import patch
        folder=self.root/'production_artifacts/cafe24';folder.mkdir(parents=True)
        (folder/'chemizone-cafe24-site.zip').write_bytes(b'previous archive')
        (folder/'upload-manifest.json').write_bytes(b'previous manifest')
        before=hashes(folder)
        web_before=hashes(self.root/'web_build')
        source=self.root/'content/research/page.json'
        data=json.loads(source.read_text(encoding='utf-8'));data['title']='Changed research title'
        source.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        with patch.object(package_cafe24,'validate_archive',side_effect=ValueError('injected zip check failure')):
            with self.assertRaises(ValueError):
                package_cafe24.package(self.root)
        self.assertEqual(before,hashes(folder))
        self.assertEqual(web_before,hashes(self.root/'web_build'))

    def test_package_rejects_admin_files(self):
        import package_cafe24
        folder=self.root/'production_artifacts/cafe24';folder.mkdir(parents=True)
        (folder/'chemizone-cafe24-site.zip').write_bytes(b'previous archive')
        (folder/'upload-manifest.json').write_bytes(b'previous manifest')
        (self.root/'web_build/admin').mkdir()
        (self.root/'web_build/admin/index.html').write_text('<!doctype html>',encoding='utf-8')
        before=hashes(folder)
        with self.assertRaisesRegex(ValueError,'private file: admin/index.html'):
            package_cafe24.package(self.root)
        self.assertEqual(before,hashes(folder))

    def test_partial_package_promotion_restores_all_outputs(self):
        import package_cafe24
        import site_transaction as tx
        from unittest.mock import patch
        folder=self.root/'production_artifacts/cafe24';folder.mkdir(parents=True)
        (folder/'chemizone-cafe24-site.zip').write_bytes(b'old archive')
        (folder/'upload-manifest.json').write_bytes(b'old manifest')
        before=hashes(folder);web_before=hashes(self.root/'web_build')
        original=tx.os.replace
        def fail_manifest(source,target):
            if Path(source).name=='manifest.json' and Path(target).name=='upload-manifest.json':
                raise PermissionError('injected manifest promotion failure')
            return original(source,target)
        with patch.object(tx.os,'replace',side_effect=fail_manifest):
            with self.assertRaises(PermissionError): package_cafe24.package(self.root)
        self.assertEqual(before,hashes(folder))
        self.assertEqual(web_before,hashes(self.root/'web_build'))

    def test_interrupted_creation_removes_new_target(self):
        import site_transaction as tx
        area=self.root/'production_artifacts/builds/interrupted-new';area.mkdir(parents=True)
        target=self.root/'production_artifacts/cafe24/chemizone-cafe24-site.zip'
        target.parent.mkdir(parents=True);target.write_bytes(b'incomplete first archive')
        journal={'phase':'prepared','entries':[{'target':str(target.relative_to(self.root)),
            'stage':str((area/'stage').relative_to(self.root)),
            'backup':str((area/'backup').relative_to(self.root)),'existed':False}]}
        (self.root/'production_artifacts/publication.json').write_text(json.dumps(journal),encoding='utf-8')
        with tx.project_lock(self.root): tx.recover_publication(self.root)
        self.assertFalse(target.exists())

    def test_first_page_static_cards_preserve_tags(self):
        import build_site
        from bs4 import BeautifulSoup
        source=self.root/'content/catalog/products.json'
        data=json.loads(source.read_text(encoding='utf-8'));data[0]['tags']=['검토용 태그']
        source.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        build_site.build_site(self.root)
        soup=BeautifulSoup((self.root/'web_build/products.html').read_text(encoding='utf-8'),'html.parser')
        self.assertEqual(soup.select_one('.product-row .content-tag').get_text(),'#검토용 태그')

    def test_catalog_index_and_static_table(self):
        import build_site
        from bs4 import BeautifulSoup
        build_site.build_site(self.root)
        web=self.root/'web_build'
        source=self.root/'content/catalog'
        products=json.loads((source/'products.json').read_text(encoding='utf-8'))
        categories=json.loads((source/'categories.json').read_text(encoding='utf-8'))
        aliases=json.loads((source/'product-aliases.json').read_text(encoding='utf-8'))
        values={}
        for line in (web/'js/products_data.js').read_text(encoding='utf-8').splitlines():
            if line.startswith('globalThis.'):
                name,_,payload=line[len('globalThis.'):].partition(' = ')
                values[name]=json.loads(payload.rstrip(';'))
        self.assertEqual(list(values),['PRODUCT_CATEGORIES','PRODUCT_ALIASES','PRODUCTS_DATA','PRODUCT_DETAILS_URL'])
        self.assertEqual(values['PRODUCT_CATEGORIES'],categories)
        self.assertEqual(values['PRODUCT_ALIASES'],aliases)
        keys=['id','grade','name','category','chemicalName','ciName','aliases','casNo','formula','packaging','application',
              'color','series','process','swatches','summary','searchText','tags']
        fields={c['id']:{f['field'] for f in c.get('filters',[])} for c in categories}
        index=values['PRODUCTS_DATA']
        self.assertEqual(len(index),len(products))
        former=0
        for item,product in zip(index,products):
            self.assertEqual(list(item),keys)
            for field in ['color','series','process']:
                self.assertEqual(item[field],product[field] if field in fields[product['category']] else [])
            self.assertEqual(item['swatches'],product.get('swatches',[]))
            self.assertEqual(item['application'],product.get('application',''))
            for text in product.get('formerGrades',[]):
                self.assertIn(text,item['searchText'])
            former+=bool(product.get('formerGrades'))
        self.assertGreaterEqual(former,1)
        details=json.loads((web/'js/products-details.json').read_text(encoding='utf-8'))
        self.assertEqual(details,{p['id']:p for p in products})
        soup=BeautifulSoup((web/'products.html').read_text(encoding='utf-8'),'html.parser')
        first=[p for p in products if p['category']==products[0]['category']][:24]
        self.assertEqual([r['data-id'] for r in soup.select('#products-grid > tr.product-row')],[p['id'] for p in first])
        self.assertEqual(len(soup.select('.product-row')),len(products))
        for table in soup.select('table.catalog-table'):
            self.assertEqual(len(table.select('thead th')),6)
        self.assertIsNone(soup.select_one('noscript tbody[id]'))
        def row(product):
            return soup.select_one(f'.product-row[data-id="{product["id"]}"]')
        with_swatches=next(p for p in products if p.get('swatches'))
        cells=row(with_swatches).select('td.swatch-cell > .swatch-list > .swatch')
        self.assertEqual(len(cells),len(with_swatches['swatches']))
        for cell,expected in zip(cells,with_swatches['swatches']):
            self.assertEqual(cell['title'],expected['label']+' '+expected['hex'])
        self.assertTrue(row(with_swatches).select_one('a')['href'].startswith('product-'))
        self.assertTrue((web/row(with_swatches).select_one('a')['href']).is_file())
        without=next(p for p in products if not p.get('swatches') and not p.get('application'))
        self.assertEqual(row(without).select_one('td.swatch-cell').contents,[])
        self.assertEqual(row(without).select('td')[0].get_text(),'-')
        alias=next(iter(aliases.values()))
        merged=next(p for p in products if p['id']==alias)
        text=(web/f'catalog/{merged["category"]}.md').read_text(encoding='utf-8')
        start=text.index('## '+merged['grade']+'\n')
        section=text[start:text.find('\n## ',start+1) if '\n## ' in text[start+1:] else len(text)]
        for value in merged['specs'].values():
            if str(value).strip():
                self.assertIn(str(value).replace('|','\\|'),section)

    def test_committed_cleanup_failure_does_not_report_build_failure(self):
        import build_site
        import site_transaction as tx
        from unittest.mock import patch
        remove=tx._remove
        def busy_backup(root,path):
            if path.name=='0' and path.parent.name.startswith('publish-'):
                raise PermissionError('backup is temporarily held by another program')
            return remove(root,path)
        with patch.object(tx,'_remove',side_effect=busy_backup):
            result=build_site.build_site(self.root)
        self.assertTrue(result['published'])
        journal=self.root/'production_artifacts/publication.json'
        self.assertEqual(json.loads(journal.read_text(encoding='utf-8'))['phase'],'committed')
        with tx.project_lock(self.root): tx.recover_publication(self.root)
        self.assertFalse(journal.exists())

    def test_repeat_build_is_byte_identical(self):
        import build_site
        build_site.build_site(self.root)
        before=hashes(self.root/'web_build')
        build_site.build_site(self.root)
        self.assertEqual(before,hashes(self.root/'web_build'))

class FootnoteRuleTests(unittest.TestCase):
    def check(self, body, sources):
        sys.path.insert(0, str(ROOT/'scripts'))
        import build_blog
        items = ''.join(f'<li><a href="{url}">Site — Page</a></li>' if url else '<li>Site — Page</li>' for url in sources)
        build_blog.validate_footnotes({'slug': 'blog-test', 'bodyHtml': body, 'citationsHtml': f'<ol>{items}</ol>'})

    def test_footnotes(self):
        note = lambda n: f'<sup><a href="#source-{n}">{n}</a></sup>'
        self.check(f'<p>A.{note(1)} B.{note(2)} A again.{note(1)} <a href="blog-x.html">x</a></p>'
                   '<figure><figcaption><a href="https://pexels.com/p">Pexels</a></figcaption></figure>',
                   ['https://a.example', 'https://b.example'])
        bad = [('<p><a href="https://a.example">a</a></p>', ['https://a.example']),
               (f'<p>B.{note(2)} A.{note(1)}</p>', ['https://a.example', 'https://b.example']),
               (f'<p>A.{note(1)}</p>', [None]),
               (f'<p>A.{note(2)}</p>', ['https://a.example']),
               ('<p>A.<a href="#source-1">1</a></p>', ['https://a.example'])]
        for body, sources in bad:
            with self.assertRaises(ValueError, msg=body):
                self.check(body, sources)

class BusinessHomeCardTests(unittest.TestCase):
    def test_home_visible_hides_card_but_keeps_tab(self):
        sys.path.insert(0, str(ROOT/'scripts'))
        import build_business
        data = json.loads((ROOT/'content/business/page.json').read_text(encoding='utf-8'))
        result = build_business.validate(data)
        shown = [d['id'] for d in result['divisions'] if d['visible']]
        on_home = [d['id'] for d in result['divisions'] if d['visible'] and d['home']['visible']]
        with TemporaryDirectory() as temp:
            web = Path(temp)
            for name in ['business.html', 'index.html']:
                shutil.copy(ROOT/'web_build'/name, web/name)
            build_business.render(ROOT, web)
            self.assertEqual((web/'business.html').read_text(encoding='utf-8').count('class="business-tab"'), len(shown))
            self.assertEqual((web/'index.html').read_text(encoding='utf-8').count('class="home-business-card"'), len(on_home))
        self.assertLess(len(on_home), len(shown), 'content should keep at least one division off the home cards')
        data['divisions'][0]['home']['visible'] = 'no'
        with self.assertRaises(ValueError):
            build_business.validate(data)

if __name__ == '__main__':
    unittest.main()
