"""Package the public site for uploading into the Cafe24 web root."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json
root=Path(__file__).resolve().parents[1]
web=root/'web_build'
out=root/'production_artifacts'/'cafe24'
out.mkdir(exist_ok=True)
allowed={'.html','.css','.js','.png','.jpg','.jpeg','.webp','.svg','.ico','.woff','.woff2','.txt','.md','.xml'}
paths=sorted(p for p in web.rglob('*') if p.is_file() and p.suffix.lower() in allowed)
manifest=[]
archive=out/'chemizone-cafe24-site.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
 for path in paths:
  relative=path.relative_to(web).as_posix()
  data=path.read_bytes()
  z.writestr(relative,data)
  manifest.append({'path':relative,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
with ZipFile(archive) as z:
 assert z.testzip() is None
 assert {'index.html','products.html','llms.txt','robots.txt','sitemap.xml'}.issubset(z.namelist())
 assert not any(name.startswith('web_build/') for name in z.namelist())
 for item in manifest:
  assert hashlib.sha256(z.read(item['path'])).hexdigest()==item['sha256']
(out/'upload-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'archive':str(archive),'files':len(manifest),'bytes':archive.stat().st_size,'verified':True},ensure_ascii=False))
