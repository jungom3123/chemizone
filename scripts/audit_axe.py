"""Item 1: axe-core violations on every page at 1440 and 390px, plus the open product dialog and mobile menu."""
import argparse
import sys
from playwright.sync_api import sync_playwright
from quality_common import ROOT, pages, serve, write_report

AXE = (ROOT / 'node_modules/axe-core/axe.min.js').read_text(encoding='utf-8')
STATES = [('products.html?product=biocle-63sb', 390, 'dialog'), ('index.html', 390, 'menu')]


def run_axe(page):
    page.add_script_tag(content=AXE)
    return page.evaluate("""async () => {
        const result = await axe.run(document, { resultTypes: ['violations'] });
        return result.violations.map(v => ({ id: v.id, impact: v.impact, help: v.help,
            nodes: v.nodes.map(n => n.target.join(' ')).slice(0, 5), count: v.nodes.length }));
    }""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*', help='page files to check')
    args = parser.parse_args()
    found = []
    with serve() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route('https://**', lambda route: route.abort())
        targets = [(name, width, None) for width in (1440, 390) for name in (args.only or pages())] + ([] if args.only else STATES)
        for name, width, state in targets:
            page.set_viewport_size({'width': width, 'height': 900})
            page.goto(f'{origin}/{name}', wait_until='load')
            if state == 'dialog':
                page.get_by_role('dialog').wait_for()
            if state == 'menu':
                page.get_by_role('button', name='메뉴 열기').click()
            # Content fades in as it enters the viewport; reveal it all and let the motion finish before measuring.
            page.evaluate('''async () => {
                for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) {
                    scrollTo(0, y); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                }
                scrollTo(0, 0);
                await Promise.all(document.getAnimations().map(a => a.finished.catch(() => {})));
                await new Promise(r => setTimeout(r, 450));
            }''')
            for violation in run_axe(page):
                found.append({'page': name, 'width': width, 'state': state, **violation})
        browser.close()
    nodes = sum(v['count'] for v in found)
    write_report('axe', {'violations': len(found), 'nodes': nodes, 'items': found})
    rules = {}
    for v in found:
        rules.setdefault(v['id'], [0, set()])
        rules[v['id']][0] += v['count']
        rules[v['id']][1].add(v['page'])
    for rule, (count, where) in sorted(rules.items(), key=lambda item: -item[1][0]):
        print(f'  {rule}: {count} nodes on {len(where)} pages, e.g. {sorted(where)[:3]}')
    print(f'axe: {len(found)} violations ({nodes} nodes) across {len(targets)} page states')
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
