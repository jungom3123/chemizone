"""Compare initial local transfer and input-to-layout cost using identical Chromium conditions."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from contextlib import contextmanager
import argparse
import json
import statistics
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

@contextmanager
def serve(folder):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(folder)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:yield f'http://127.0.0.1:{server.server_port}'
    finally:server.shutdown();server.server_close();worker.join()

def measure(browser,folder):
    with serve(folder) as origin:
        context=browser.new_context(viewport={'width':1440,'height':960})
        page=context.new_page()
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin) else r.abort())
        responses=[]
        page.on('response',lambda r:responses.append(r))
        page.goto(origin+'/products.html',wait_until='networkidle')
        initial=[{'path':r.url.removeprefix(origin),'bytes':len(r.body())} for r in responses if r.ok and r.url.startswith(origin)]
        cards=page.locator('.product-card').count()
        values=page.evaluate("""() => {
            const input=document.querySelector('#product-search');
            const queries=['BIOCLE','BIOCLE - 341','Yellow','','Blue','','BIOCLE',''];
            const times=[];
            for(let round=0;round<7;round++) for(const query of queries) {
                input.value=query;
                const start=performance.now();
                input.dispatchEvent(new Event('input',{bubbles:true}));
                document.querySelector('#products-grid').getBoundingClientRect();
                if(round>0) times.push(performance.now()-start);
            }
            return times;
        }""")
        context.close()
        return {'initial_bytes':sum(r['bytes'] for r in initial),'initial_cards':cards,'resources':initial,
                'search_samples':len(values),'search_median_ms':round(statistics.median(values),2),
                'search_p95_ms':round(sorted(values)[int(.95*(len(values)-1))],2)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--current',type=Path,default=Path(__file__).resolve().parents[1]/'web_build')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:result={'conditions':'1440x960 Chromium; fresh context; localhost HTTP without compression; external resources blocked; input event through synchronous layout, 48 samples',
                    'baseline':measure(browser,args.baseline),'current':measure(browser,args.current)}
        finally:browser.close()
    result['transfer_reduction_percent']=round(100*(1-result['current']['initial_bytes']/result['baseline']['initial_bytes']),1)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
