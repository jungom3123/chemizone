"""Build and publish a verified ZIP for the Cafe24 web root."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
from build_site import stage_site
from site_transaction import project_lock, recover_publication, publish

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'.html','.css','.js','.json','.png','.jpg','.jpeg','.webp','.svg','.ico','.woff','.woff2','.txt','.md','.xml'}
# The local admin, its backups and the sources must never reach public hosting.
PRIVATE_FOLDERS = {'admin','admin-backups','production_artifacts','scripts','content','templates'}

def validate_archive(archive, manifest):
    with ZipFile(archive) as zipped:
        if zipped.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        if not {'index.html','products.html','llms.txt','robots.txt','sitemap.xml'}.issubset(zipped.namelist()):
            raise ValueError('ZIP is missing required public files')
        for name in zipped.namelist():
            if PRIVATE_FOLDERS.intersection(name.split('/')[:-1]) or name.endswith('.py'):
                raise ValueError('ZIP contains a private file: '+name)
        for item in manifest:
            if hashlib.sha256(zipped.read(item['path'])).hexdigest() != item['sha256']:
                raise ValueError('ZIP manifest mismatch')

def package(root=None):
    root = Path(root or ROOT).resolve()
    with project_lock(root):
        recover_publication(root)
        out = root/'production_artifacts/cafe24'
        out.mkdir(parents=True, exist_ok=True)
        with stage_site(root) as (web, _), TemporaryDirectory(prefix='zip-', dir=root/'production_artifacts/builds') as temp:
            archive = Path(temp)/'site.zip'
            manifest = []
            with ZipFile(archive, 'w', ZIP_DEFLATED) as zipped:
                for path in sorted(web.rglob('*')):
                    if not path.is_file() or path.suffix.lower() not in ALLOWED: continue
                    name = path.relative_to(web).as_posix()
                    data = path.read_bytes()
                    zipped.writestr(name, data)
                    manifest.append({'path':name, 'bytes':len(data), 'sha256':hashlib.sha256(data).hexdigest()})
            validate_archive(archive, manifest)
            metadata = Path(temp)/'manifest.json'
            metadata.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            size = archive.stat().st_size
            publish(root, [(web,root/'web_build'),(archive,out/'chemizone-cafe24-site.zip'),(metadata,out/'upload-manifest.json')])
        return {'archive':str(out/'chemizone-cafe24-site.zip'), 'files':len(manifest),'bytes':size,'verified':True}

if __name__ == '__main__':
    print(json.dumps(package(), ensure_ascii=False))
