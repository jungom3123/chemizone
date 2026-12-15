"""Item 7: at every width from 320 to 1920px, every page has no horizontal scroll, no console error and no overlap.

Horizontal scroll is checked at every 1px. Overlap is checked every 10px and 1px either side of each CSS
breakpoint. Overlap means two pieces of visible content (text lines, images, form controls) cover each other by
more than 2px in both directions; sticky or fixed bars and the elements inside them are left out because they
float over scrolling content by design.
"""
import argparse
import re
import sys
from multiprocessing import Pool
from playwright.sync_api import sync_playwright
from quality_common import WEB, pages, serve, write_report

OVERLAP_JS = r"""() => {
    const floating = (e) => { for (; e && e !== document.body; e = e.parentElement) {
        const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') return true; } return false; };
    const visible = (e) => { for (; e; e = e.parentElement) { const s = getComputedStyle(e);
        if (s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0' || e.hidden) return false;
        if (s.clipPath && s.clipPath.startsWith('inset(50%')) return false;
        if (s.clip && s.clip.startsWith('rect(0')) return false; } return true; };
    // A picture inside an absolutely placed layer is a backdrop that text is meant to sit on.
    const backdrop = (e) => { for (; e && e.tagName !== 'MAIN'; e = e.parentElement)
        if (getComputedStyle(e).position === 'absolute') return true; return false; };
    const boxes = [];
    const walker = document.createTreeWalker(document.querySelector('main') || document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
        if (!n.textContent.trim() || !visible(n.parentElement) || floating(n.parentElement)) continue;
        const range = document.createRange(); range.selectNodeContents(n);
        for (const r of range.getClientRects()) if (r.width > 1 && r.height > 1) boxes.push([r, n.parentElement]);
    }
    for (const e of document.querySelectorAll('main img, main svg, main input, main select, main textarea, main button, footer img')) {
        if (!visible(e) || floating(e) || backdrop(e)) continue;
        const r = e.getBoundingClientRect(); if (r.width > 1 && r.height > 1) boxes.push([r, e]);
    }
    boxes.sort((a, b) => a[0].top - b[0].top);
    const hits = [];
    for (let i = 0; i < boxes.length; i++) {
        const [a, ea] = boxes[i];
        for (let j = i + 1; j < boxes.length && boxes[j][0].top < a.bottom - 2; j++) {
            const [b, eb] = boxes[j];
            if (ea === eb || ea.contains(eb) || eb.contains(ea)) continue;
            const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
            const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
            if (w > 2 && h > 2) {
                const name = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '');
                hits.push(name(ea) + ' × ' + name(eb) + ' "' + (ea.textContent || '').trim().slice(0, 20) + '"');
            }
        }
    }
    return hits.slice(0, 5).concat(hits.length > 5 ? ['…' + hits.length] : []);
}"""


def breakpoints():
    css = (WEB / 'css/style.css').read_text(encoding='utf-8')
    found = {int(n) for n in re.findall(r'(?:max|min)-width:\s*(\d+)px', css)}
    return sorted({w for n in found for w in (n - 1, n, n + 1) if 320 <= w <= 1920})


def check_page(job):
    name, step = job
    overlap_widths = set(range(320, 1921, 10)) | set(breakpoints()) | {1920}
    result = {'page': name, 'overflow': [], 'overlap': {}, 'console': []}
    with serve() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 1920, 'height': 900})
        page.on('console', lambda m: m.type == 'error' and result['console'].append(m.text[:160]))
        page.on('pageerror', lambda e: result['console'].append(str(e)[:160]))
        page.goto(f'{origin}/{name}', wait_until='load')
        page.wait_for_timeout(300)
        for width in range(1920, 319, -step):
            page.set_viewport_size({'width': width, 'height': 900})
            if page.evaluate('document.documentElement.scrollWidth > document.documentElement.clientWidth'):
                result['overflow'].append(width)
            if width in overlap_widths:
                hits = page.evaluate(OVERLAP_JS)
                if hits:
                    result['overlap'][width] = hits
        browser.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*')
    parser.add_argument('--step', type=int, default=1)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    names = args.only or pages()
    with Pool(args.workers) as pool:
        results = pool.map(check_page, [(n, args.step) for n in names], chunksize=1)
    bad = [r for r in results if r['overflow'] or r['overlap'] or r['console']]
    totals = {'overflow_widths': sum(len(r['overflow']) for r in results),
              'overlap_widths': sum(len(r['overlap']) for r in results),
              'console_errors': sum(len(r['console']) for r in results)}
    write_report('widths', {'pages': len(results), 'step': args.step, **totals, 'items': bad})
    for r in bad[:30]:
        o = r['overflow']
        print(f"  {r['page']}: overflow {len(o)} widths {o[:3]}{'…' if len(o) > 3 else ''}; "
              f"overlap {len(r['overlap'])} widths {list(r['overlap'].items())[:1]}; console {r['console'][:2]}")
    print(f"widths: {len(results)} pages, {totals}")
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
