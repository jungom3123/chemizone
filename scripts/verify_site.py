"""Run all site checks in a disposable checkout with an ephemeral HTTP server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def fingerprints(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for name in ['content','web_build','templates','scripts']
            for p in (root/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts}

def main():
    before=fingerprints(ROOT)
    output=ROOT/'production_artifacts/site-verification'
    output.mkdir(parents=True,exist_ok=True)
    results=[]
    with TemporaryDirectory(prefix='chemizone-site-qa-') as folder:
        root=Path(folder)
        for name in ['content','web_build','templates','scripts']:
            shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__'))
        for name in ['requirements-dev.txt']:
            if (ROOT/name).exists():shutil.copyfile(ROOT/name,root/name)
        (root/'production_artifacts/design-qa').mkdir(parents=True)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root/'web_build')))
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        env={**os.environ,'PYTHONIOENCODING':'utf-8','CHEMIZONE_TEST_ORIGIN':f'http://127.0.0.1:{server.server_port}'}
        commands=[
            [sys.executable,'scripts/build_site.py'],
            [sys.executable,'scripts/test_build_site.py'],
            ['node','scripts/test_catalog_search.cjs'],
            ['node','scripts/verify_category_model.cjs'],
            [sys.executable,'scripts/verify_blog.py'],
            [sys.executable,'scripts/verify_contact_form.py'],
            [sys.executable,'scripts/verify_catalog_cleanup.py'],
            [sys.executable,'scripts/verify_llm_resources.py'],
            [sys.executable,'scripts/test_catalog_browser.py'],
            [sys.executable,'scripts/verify_ui.py'],
            [sys.executable,'scripts/package_cafe24.py'],
        ]
        # Step names on the command line run only those checks (build_site always runs first) when memory is short.
        only=set(sys.argv[1:])
        unknown=only-{Path(c[-1]).stem for c in commands}
        if unknown:
            server.shutdown();server.server_close();worker.join()
            raise SystemExit('unknown check: '+', '.join(sorted(unknown)))
        if only:commands=[c for c in commands if Path(c[-1]).stem in only|{'build_site'}]
        try:
            for command in commands:
                name=Path(command[-1]).stem
                start=time.perf_counter()
                with (output/(name+'.log')).open('w',encoding='utf-8') as log:
                    result=subprocess.run(command,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
                results.append({'check':name,'exit_code':result.returncode,'seconds':round(time.perf_counter()-start,2)})
                print(('PASS' if result.returncode==0 else 'FAIL')+': '+name,flush=True)
                if result.returncode:
                    print((output/(name+'.log')).read_text(encoding='utf-8')[-4500:],flush=True)
                    raise RuntimeError(name+' failed')
        finally:
            server.shutdown();server.server_close();worker.join()
            assert fingerprints(ROOT)==before,'Verification modified original project files'
            (output/'summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS: '+('selected checks ('+', '.join(r['check'] for r in results)+')' if len(sys.argv)>1 else 'all checks')+'; original sources and public output unchanged',flush=True)

if __name__=='__main__':main()
