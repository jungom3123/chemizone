"""Check public page navigation, reading aids and narrow layouts in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import argparse
import base64
import json
import re
from playwright.sync_api import Error as PlaywrightError, TimeoutError as PlaywrightTimeout, sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass


CONTRAST_JS = r"""async ([png, colours]) => {
    const image = new Image();
    image.src = 'data:image/png;base64,' + png;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.width;
    canvas.height = image.height;
    const context = canvas.getContext('2d');
    context.drawImage(image, 0, 0);
    const pixels = context.getImageData(0, 0, image.width, image.height).data;
    const linear = (value) => (value / 255 <= 0.04045 ? value / 255 / 12.92 : ((value / 255 + 0.055) / 1.055) ** 2.4);
    const luminance = (r, g, b) => 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
    const texts = colours.map((colour) => luminance(...colour.match(/[\d.]+/g).slice(0, 3).map(Number)));
    let lowest = 21;
    for (let i = 0; i < pixels.length; i += 4) {
        const back = luminance(pixels[i], pixels[i + 1], pixels[i + 2]);
        for (const text of texts) lowest = Math.min(lowest, (Math.max(back, text) + 0.05) / (Math.min(back, text) + 0.05));
    }
    return lowest;
}"""

# Reads the pixel at each point of a photographed area and returns the lowest contrast between a dot and its four neighbours.
DOT_CONTRAST_JS = r"""async ([png, dots, scale]) => {
    const image = new Image();
    image.src = 'data:image/png;base64,' + png;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.width;
    canvas.height = image.height;
    const context = canvas.getContext('2d');
    context.drawImage(image, 0, 0);
    const linear = (value) => (value / 255 <= 0.04045 ? value / 255 / 12.92 : ((value / 255 + 0.055) / 1.055) ** 2.4);
    const at = (x, y) => {
        const [r, g, b] = context.getImageData(Math.round(x * scale), Math.round(y * scale), 1, 1).data;
        return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
    };
    const ratio = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    return dots.map(({ x, y, w, h }) => {
        const centre = at(x + w / 2, y + h / 2);
        const sides = [[-1, 0], [1, 0], [0, -1], [0, 1]].map(([dx, dy]) => {
            const edge = (d, size) => (d < 0 ? -1 : d > 0 ? size : size / 2);
            const first = at(x + edge(dx, w) + dx * 0.5, y + edge(dy, h) + dy * 0.5);
            const second = at(x + edge(dx, w) + dx * 1.5, y + edge(dy, h) + dy * 1.5);
            return Math.max(ratio(centre, first), ratio(centre, second));
        });
        return Math.min(...sides);
    });
}"""


def lowest_contrast(page, box, texts):
    """Lowest WCAG contrast between the texts' colours and any pixel behind `box`, photographed with the texts hidden."""
    colours = [text.evaluate('e => getComputedStyle(e).color') for text in texts]
    for text in texts:
        text.evaluate("e => { e.style.visibility = 'hidden'; }")
    png = base64.b64encode(box.screenshot()).decode()
    for text in texts:
        text.evaluate("e => { e.style.visibility = ''; }")
    return page.evaluate(CONTRAST_JS, [png, colours])


def swipe(page, start, end, kind='touch'):
    """Dispatch a sideways swipe on the home photos, from x=start to x=end."""
    slides = page.locator('.hero-slides')
    slides.dispatch_event('pointerdown', {'pointerType': kind, 'clientX': start, 'clientY': 300})
    slides.dispatch_event('pointerup', {'pointerType': kind, 'clientX': end, 'clientY': 300})


SHORT_TIMES = ':root{--motion-hold:300ms;--motion-slide:200ms}'
WATCH_SLIDES = ("window.__slides = []; new MutationObserver(() => window.__slides.push("
                "document.querySelector('.hero-slides').dataset.slide)).observe("
                "document.querySelector('.hero-slides'), {attributes: true, attributeFilter: ['data-slide']})")
CURRENT_DOTS = "[...document.querySelectorAll('.hero-slides-dot')].map((d, i) => d.classList.contains('is-current') ? i : -1).filter((i) => i >= 0)"


def box_of(page, selector):
    return page.locator(selector).first.bounding_box()


def token(page, name):
    return page.evaluate(f"parseFloat(getComputedStyle(document.documentElement).getPropertyValue('{name}'))")


def inside(inner, outer, slack=1):
    return (inner['x'] >= outer['x'] - slack and inner['y'] >= outer['y'] - slack
            and inner['x'] + inner['width'] <= outer['x'] + outer['width'] + slack
            and inner['y'] + inner['height'] <= outer['y'] + outer['height'] + slack)


def overlaps(a, b):
    return not (a['x'] + a['width'] <= b['x'] or b['x'] + b['width'] <= a['x']
                or a['y'] + a['height'] <= b['y'] or b['y'] + b['height'] <= a['y'])


def check_home_hero(browser, page, origin):
    """Home photos: markup, dots, pause button, swipe, reduced motion and the no-script state."""
    home = origin + '/index.html'
    page.set_viewport_size({'width': 1440, 'height': 960})
    page.goto(home)
    expect(page.locator('.hero-slide')).to_have_count(3)
    expect(page.locator('.hero-slides-dot')).to_have_count(3)
    expect(page.locator('main h1')).to_have_count(1)
    expect(page.locator('.hero-slides-dots')).to_have_attribute('aria-hidden', 'true')
    assert page.locator('.hero-slides button').count() == 1, '1440: only the pause button may sit in the photos'
    size = page.evaluate("getComputedStyle(document.querySelector('main h1')).fontSize")
    assert float(size[:-2]) == token(page, '--size-hero'), f'1440: h1 size {size} differs from --size-hero'
    toggle = page.locator('.hero-slides-toggle')
    expect(page.locator('.hero-slides-controls')).to_be_visible()
    expect(toggle).to_have_text('사진 멈춤')
    assert page.evaluate(CURRENT_DOTS) == [0], '1440: first dot must be current'
    toggle.click()
    expect(toggle).to_have_text('사진 재생')
    page.add_style_tag(content=SHORT_TIMES)
    page.evaluate(WATCH_SLIDES)
    page.wait_for_timeout(1200)
    assert page.evaluate('window.__slides') == [], '1440: photos moved while paused'
    toggle.focus()
    page.keyboard.press('Enter')
    expect(toggle).to_have_text('사진 멈춤')
    page.wait_for_function('window.__slides.length >= 3')
    assert page.evaluate('window.__slides.slice(0, 3)') == ['1', '2', '0'], '1440: photos must loop 1, 2, 0'
    toggle.click()
    expect(toggle).to_have_text('사진 재생')

    for width in [1440, 390, 320]:
        page.set_viewport_size({'width': width, 'height': 960})
        page.goto(home)
        dots = [page.locator('.hero-slides-dot').nth(i).bounding_box() for i in range(3)]
        dot, active, gap = token(page, '--size-dot'), token(page, '--size-dot-active'), token(page, '--space-dot-gap')
        assert abs(dots[0]['width'] - active) <= 0.5, f'{width}: current dot width {dots[0]["width"]}'
        for other in dots[1:]:
            assert abs(other['width'] - dot) <= 0.5 and abs(other['height'] - dot) <= 0.5, f'{width}: dot size'
        for left, right in zip(dots, dots[1:]):
            assert abs(right['x'] - left['x'] - left['width'] - gap) <= 0.5, f'{width}: dot gap'
        slides, controls = box_of(page, '.hero-slides'), box_of(page, '.hero-slides-controls')
        group, button = box_of(page, '.hero-slides-dots'), box_of(page, '.hero-slides-toggle')
        assert inside(controls, slides), f'{width}: controls leave the photos'
        assert not overlaps(group, button), f'{width}: dots overlap the pause button'
        if width == 1440:
            assert abs(group['x'] + group['width'] / 2 - slides['x'] - slides['width'] / 2) <= 1, '1440: dots not centred'
            assert abs(button['x'] + button['width'] - controls['x'] - controls['width']) <= 1, '1440: button not at the right'
            assert not overlaps(group, box_of(page, '.hero-title')), '1440: dots overlap the headline'
        else:
            gap_to_button = button['x'] - group['x'] - group['width']
            assert 0 <= gap_to_button <= 13, f'{width}: dots must sit just left of the button ({gap_to_button})'
            assert abs(button['x'] + button['width'] - controls['x'] - controls['width']) <= 1, f'{width}: button not at the right'
            title, layout = box_of(page, '.hero-title'), box_of(page, '.hero-layout')
            assert title['y'] + title['height'] <= slides['y'] + 1, f'{width}: headline must sit above the photos'
            assert abs(slides['y'] + slides['height'] - layout['y'] - layout['height']) <= 1, f'{width}: gap below the photos'
            assert not page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), f'{width}: overflow'

    page.set_viewport_size({'width': 390, 'height': 960})
    page.goto(home)
    page.locator('.hero-slides-toggle').click()
    page.add_style_tag(content=SHORT_TIMES)
    page.evaluate(WATCH_SLIDES)
    expect(page.locator('.hero-slides')).to_have_css('touch-action', 'pan-y')
    current = lambda: page.locator('.hero-slides').get_attribute('data-slide')
    swipe(page, 300, 100)
    assert current() == '1' and page.evaluate(CURRENT_DOTS) == [1], '390: swipe left must show photo 1'
    expect(page.locator('.hero-slides-toggle')).to_have_text('사진 재생')
    page.wait_for_timeout(1200)
    assert current() == '1', '390: paused photos moved after a swipe'
    swipe(page, 100, 300)
    assert current() == '0', '390: swipe right must show photo 0'
    swipe(page, 100, 300)
    assert current() == '2', '390: swipe right from the first must show the last'
    assert page.locator('.hero-slide').first.get_attribute('data-state') == 'returning', '390: photo 0 must leave to the right'
    swipe(page, 200, 180)
    swipe(page, 300, 100, 'mouse')
    slides = page.locator('.hero-slides')
    slides.dispatch_event('pointerdown', {'pointerType': 'touch', 'clientX': 300, 'clientY': 300})
    slides.dispatch_event('pointercancel', {'pointerType': 'touch'})
    slides.dispatch_event('pointerup', {'pointerType': 'touch', 'clientX': 100, 'clientY': 300})
    assert current() == '2', '390: short, mouse and cancelled swipes must not change the photo'
    page.add_style_tag(content=':root{--motion-hold:1500ms}')
    page.locator('.hero-slides-toggle').click()
    page.wait_for_timeout(1000)
    swipe(page, 300, 100)
    after = current()
    page.wait_for_timeout(1000)
    assert current() == after, '390: a swipe must restart the dwell time'
    page.wait_for_function(f"document.querySelector('.hero-slides').dataset.slide !== '{after}'", timeout=3000)

    page.emulate_media(reduced_motion='reduce')
    try:
        page.set_viewport_size({'width': 1440, 'height': 960})
        page.goto(home)
        expect(page.locator('.hero-slides-toggle')).to_be_hidden()
        assert page.locator('.hero-slides-toggle').get_attribute('hidden') is not None, 'reduced: pause button needs hidden'
        expect(page.locator('.hero-slides-controls')).to_be_visible()
        expect(page.locator('.hero-slides-dots')).to_be_visible()
        slides, group = box_of(page, '.hero-slides'), box_of(page, '.hero-slides-dots')
        assert abs(group['x'] + group['width'] / 2 - slides['x'] - slides['width'] / 2) <= 1, 'reduced: dots not centred'
        page.wait_for_timeout(300)
        assert current() == '0', 'reduced: photos advanced on their own'
        page.wait_for_function("[...document.querySelectorAll('.hero-slide img')].every((i) => i.complete && i.naturalWidth)")
        still = ('none', 'matrix(1, 0, 0, 1, 0, 0)')
        for index in range(3):
            if index:
                swipe(page, 300, 100)
                page.evaluate('new Promise(requestAnimationFrame)')
            assert current() == str(index), f'reduced: photo {index} not shown'
            transform = page.locator('.hero-slide').nth(index).evaluate('e => getComputedStyle(e).transform')
            assert transform in still, f'reduced: photo {index} still moving ({transform})'
            contrast = lowest_contrast(page, page.locator('.hero-content'), [page.locator('.hero-title')])
            assert contrast >= 4.5, f'reduced: headline contrast {contrast:.2f} on photo {index}'
            print(f'  home hero photo {index}: lowest headline contrast {contrast:.2f}')
            area = {'x': group['x'] - 4, 'y': group['y'] - 4, 'width': group['width'] + 8, 'height': group['height'] + 8}
            png = base64.b64encode(page.screenshot(clip=area)).decode()
            dots = [{**page.locator('.hero-slides-dot').nth(i).bounding_box()} for i in range(3)]
            dots = [{'x': d['x'] - area['x'], 'y': d['y'] - area['y'], 'w': d['width'], 'h': d['height']} for d in dots]
            for number, ratio in enumerate(page.evaluate(DOT_CONTRAST_JS, [png, dots, 1])):
                assert ratio >= 3, f'reduced: dot {number} contrast {ratio:.2f} on photo {index}'
        page.set_viewport_size({'width': 390, 'height': 960})
        page.goto(home)
        swipe(page, 300, 100)
        page.evaluate('new Promise(requestAnimationFrame)')
        assert current() == '1', 'reduced 390: swipe must show photo 1'
        assert page.locator('.hero-slide').nth(1).evaluate('e => getComputedStyle(e).transform') in still
        controls, group = box_of(page, '.hero-slides-controls'), box_of(page, '.hero-slides-dots')
        assert abs(group['x'] + group['width'] - controls['x'] - controls['width']) <= 1, 'reduced 390: dots not at the right'
    finally:
        page.emulate_media(reduced_motion='no-preference')

    context = browser.new_context(java_script_enabled=False, viewport={'width': 1440, 'height': 960})
    try:
        plain = context.new_page()
        plain.route('https://**', lambda route: route.abort())
        plain.goto(home)
        expect(plain.locator('.hero-slides-controls')).to_be_hidden()
        assert plain.locator('.hero-slide:visible').count() == 1, 'no script: only the first photo may show'
    finally:
        context.close()


def resolved_colour(page, name):
    """Computed rgb() of a colour token."""
    return page.evaluate(
        "n => { const e = document.createElement('i'); e.style.color = `var(${n})`; document.body.append(e);"
        " const c = getComputedStyle(e).color; e.remove(); return c; }", name)


INDICATOR = '.business-tabs-indicator'
SAME_BOX = """([indicator, selector, n]) => {
    const a = document.querySelector(indicator).getBoundingClientRect();
    const b = document.querySelectorAll(selector)[n].getBoundingClientRect();
    return ['left', 'top', 'right', 'bottom'].every((key) => Math.abs(a[key] - b[key]) <= 1);
}"""
BAR_ON_LINKS = """(toc) => {
    const bar = document.querySelector(toc + ' .toc-indicator').getBoundingClientRect();
    const links = [...document.querySelectorAll(toc + ' a[aria-current]')].map((link) => link.getBoundingClientRect());
    return links.length > 0 && Math.abs(bar.top - links[0].top) <= 1 && Math.abs(bar.bottom - links.at(-1).bottom) <= 1;
}"""


def settled(page, expression, arg, message):
    """Wait up to 2s for a slide to end; fail with the message otherwise."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=2000)
    except PlaywrightTimeout:
        raise AssertionError(message) from None


def check_business_tabs(page, origin):
    """Business tabs: six equal boxed tabs fill each row, the selected one is white, wide screens stick the bar."""
    rows_expected = {1440: 6, 768: 3, 390: 2, 320: 2}
    for width, per_row in rows_expected.items():
        where = f'{width}px business tabs'
        page.set_viewport_size({'width': width, 'height': 960})
        page.goto(origin + '/business.html')
        tabs = page.locator('a.business-tab')
        count = tabs.count()
        assert count == page.locator('.business-panel').count() == 6, f'{where}: {count} tabs for the panels'
        boxes = [tabs.nth(i).bounding_box() for i in range(count)]
        assert all(abs(b['width'] - boxes[0]['width']) <= 1 and abs(b['height'] - boxes[0]['height']) <= 1
                   for b in boxes), f'{where}: tab sizes differ'
        rows = {}
        for b in boxes:
            rows.setdefault(round(b['y']), []).append(b)
        assert all(len(row) == per_row for row in rows.values()), f'{where}: expected {per_row} tabs per row'
        strip = box_of(page, 'ul.business-tabs')
        for row in rows.values():
            row.sort(key=lambda b: b['x'])
            assert abs(row[0]['x'] - strip['x']) <= 1, f'{where}: row starts off the edge'
            assert abs(row[-1]['x'] + row[-1]['width'] - strip['x'] - strip['width']) <= 1, f'{where}: row ends off the edge'
            gaps = [b['x'] - a['x'] - a['width'] for a, b in zip(row, row[1:])]
            assert all(gap <= 1.5 for gap in gaps), f'{where}: gap between tabs over 1px'
        scrolls = page.evaluate(
            "[...document.querySelectorAll('ul.business-tabs, a.business-tab')].every(e => e.scrollWidth <= e.clientWidth)")
        assert scrolls, f'{where}: tabs scroll or clip'
        size = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--size-tab').trim()")
        height = token(page, '--size-tab-height')
        sizes = page.evaluate("[...document.querySelectorAll('a.business-tab')].map(e => getComputedStyle(e).fontSize)")
        assert set(sizes) == {size}, f'{where}: tab font size {sizes} differs from --size-tab {size}'
        assert all(b['height'] >= height - 0.5 for b in boxes), f'{where}: tabs lower than --size-tab-height'
        selected = tabs.locator('xpath=self::*[@aria-current]')
        assert selected.count() == 1, f'{where}: {selected.count()} selected tabs'
        style = selected.evaluate("e => { const s = getComputedStyle(e); return [s.fontWeight, s.backgroundColor]; }")
        assert int(style[0]) >= 700 and style[1] == 'rgba(0, 0, 0, 0)', f'{where}: selected tab {style}'
        assert page.locator('.business-tabs-indicator').count() == 1, f'{where}: needs one selection indicator'
        box = page.locator('.business-tabs-indicator').evaluate(
            "e => { const s = getComputedStyle(e); return [s.backgroundColor, s.borderBottomWidth]; }")
        assert box[0] == resolved_colour(page, '--color-bg-base'), f'{where}: indicator {box}'
        assert width != 1440 or box[1] == '0px', f'{where}: indicator must be open at the bottom'
        assert page.evaluate(SAME_BOX, [INDICATOR, 'a.business-tab', 0]), f'{where}: indicator is not on the selected tab'
        plain = page.evaluate(
            "[...document.querySelectorAll('a.business-tab:not([aria-current])')].map(e => [getComputedStyle(e).fontWeight,"
            " getComputedStyle(e.parentElement).backgroundColor])")
        grey = resolved_colour(page, '--border-color')
        assert all(w == '400' and bg == grey for w, bg in plain), f'{where}: other tabs {plain}'
        tabs.nth(2).click()
        assert page.locator('a.business-tab[aria-current]').count() == 1, f'{where}: several selected tabs'
        assert tabs.nth(2).get_attribute('aria-current'), f'{where}: third tab not selected'
        panels = page.locator('.business-panel:visible')
        assert panels.count() == 1, f'{where}: {panels.count()} panels visible'
        assert panels.first.get_attribute('id') == tabs.nth(2).get_attribute('href')[1:], f'{where}: wrong panel'
        position = page.evaluate("getComputedStyle(document.querySelector('.business-tabs-nav')).position")
        assert position == ('sticky' if width == 1440 else 'relative'), f'{where}: tab bar is {position}'


def check_business_intro(page, origin):
    """Division introductions: text centred over the blurred, veiled photo band, readable and inside the page."""
    lows = {}
    for width in [1440, 390, 320]:
        page.set_viewport_size({'width': width, 'height': 960})
        page.goto(origin + '/business.html')
        tabs = page.locator('a.business-tab')
        assert tabs.count() == 6, f'{width}px business intro: {tabs.count()} tabs'
        lead = f"{token(page, '--size-lead'):g}px"
        for index in range(6):
            tabs.nth(index).click()
            page.wait_for_function("() => !document.querySelector('.business-panel[data-enter]')", timeout=2000)
            panel = page.locator('.business-panel:visible')
            where = f"{width}px business intro {panel.get_attribute('id')}"
            band, copy, visual = (panel.locator(f'.business-panel-{part}') for part in ['head', 'copy', 'visual'])
            band_box, copy_box, visual_box = band.bounding_box(), copy.bounding_box(), visual.bounding_box()
            assert abs(copy_box['x'] + copy_box['width'] / 2 - band_box['x'] - band_box['width'] / 2) <= 1, f'{where}: text off centre'
            assert panel.locator('.business-panel-copy p').evaluate('e => getComputedStyle(e).textAlign') == 'center', f'{where}: text not centred'
            assert all(abs(visual_box[key] - band_box[key]) <= 1 for key in ['x', 'y', 'width', 'height']), f'{where}: photo does not cover the band'
            assert 'blur(' in visual.locator('img').evaluate('e => getComputedStyle(e).filter'), f'{where}: photo is not blurred'
            size = panel.locator('.business-panel-copy p').evaluate('e => getComputedStyle(e).fontSize')
            assert size == lead, f'{where}: intro text {size} differs from --size-lead {lead}'
            if width != 320:
                page.wait_for_function(
                    "e => { const i = e.querySelector('img'); return i.complete && i.naturalWidth > 0; }",
                    arg=visual.element_handle())
                parts = [panel.locator(f'.business-panel-copy {tag}') for tag in ['span.section-subtitle', 'h2', 'p']]
                low = lowest_contrast(page, copy, parts)
                lows.setdefault(width, []).append(round(low, 2))
                assert low >= 4.5, f'{where}: lowest contrast {low:.2f}'
            assert not page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), f'{where}: page overflows'
    for width, values in lows.items():
        print(f'  business intro {width}px lowest contrast per division: {values}')


def launch_with_page_transitions(playwright):
    """Playwright's bundled Chromium 149 never reveals the new page of a cross-document view transition, so use an installed browser."""
    for channel in ['msedge', 'chrome']:
        try:
            return playwright.chromium.launch(channel=channel)
        except PlaywrightError:
            continue
    return None


def check_header_slide(playwright, origin):
    """Menu underline: named for view transitions, slides between pages, off for reduced motion."""
    css = (ROOT / 'web_build/css/style.css').read_text(encoding='utf-8')
    assert css.count('@view-transition') == 1, 'style.css must hold @view-transition exactly once'
    assert re.search(r'@media\s*\(prefers-reduced-motion:\s*no-preference\)\s*\{\s*@view-transition', css), \
        '@view-transition must sit inside the no-preference media rule'
    assert css.count('view-transition-name:nav-indicator') == 1, 'nav-indicator must be named exactly once'
    browser = launch_with_page_transitions(playwright)
    if browser is None:
        # shortcut: machines with only Playwright's Chromium cannot run this check; install Edge or Chrome to cover it.
        print('SKIP: menu underline transition check needs Microsoft Edge or Google Chrome installed')
        return
    try:
        slide_header(browser, origin)
    finally:
        browser.close()


def slide_header(browser, origin):
    page = browser.new_page(viewport={'width': 1440, 'height': 960})
    page.route('https://**', lambda route: route.abort())
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    # Runs in every new document: note which view-transition parts animate when the page is revealed.
    page.add_init_script("""addEventListener('pagereveal', (event) => {
        if (!event.viewTransition) return;
        event.viewTransition.ready.then(() => {
            window.__transitionParts = document.getAnimations().map((animation) =>
                [animation.effect.pseudoElement, animation.effect.getTiming().duration]);
        });
    });""")
    page.goto(origin + '/index.html')
    page.locator('#nav-products').click()
    try:
        page.wait_for_function('window.__transitionParts', timeout=5000)
    except PlaywrightTimeout:
        raise AssertionError('menu underline transition did not start') from None
    parts = page.evaluate('window.__transitionParts')
    group = [part for part in parts if part[0] == '::view-transition-group(nav-indicator)']
    assert group and group[0][1] == 250, f'nav-indicator group animation {parts}'
    assert not any(part[0] == '::view-transition-group(root)' for part in parts), f'page body is transitioning: {parts}'
    assert page.locator('.nav-item a[aria-current=page]').inner_text().strip() == '제품'
    assert not errors, errors
    page.emulate_media(reduced_motion='reduce')
    page.goto(origin + '/index.html')
    page.locator('#nav-about').click()
    page.wait_for_url('**/about.html')
    page.wait_for_timeout(500)
    assert page.evaluate('window.__transitionParts') is None, 'reduced motion must not start a transition'


def check_selection_slide(page, origin):
    """Tab box and contents bar slide to the selected item; panels enter from the side; reduced motion is instant."""
    page.set_viewport_size({'width': 1440, 'height': 960})
    page.goto(origin + '/business.html')
    assert page.locator('.business-panel[data-enter]').count() == 0, 'panel entering on first load'
    assert page.evaluate(SAME_BOX, [INDICATOR, 'a.business-tab', 0]), 'indicator is not on the first tab on load'

    def press(index):
        return page.evaluate("""(n) => {
            const panel = document.querySelectorAll('.business-panel')[n];
            document.querySelectorAll('a.business-tab')[n].click();
            return [panel.dataset.enter,
                getComputedStyle(panel.querySelector('.business-block:has(.business-table-wrap)')).transform,
                getComputedStyle(panel.querySelector('.business-panel-head')).animationName];
        }""", index)

    assert press(3) == ['next', 'none', 'business-enter-next'], 'moving to a later tab'
    settled(page, "() => !document.querySelector('.business-panel[data-enter]')", None, 'data-enter stays after the slide')
    settled(page, SAME_BOX, [INDICATOR, 'a.business-tab', 3], 'indicator did not reach the fourth tab')
    assert press(0)[0] == 'prev', 'moving to an earlier tab'
    settled(page, "() => !document.querySelector('.business-panel[data-enter]')", None, 'data-enter stays after the slide back')
    page.evaluate("[1, 2, 4].forEach((n) => document.querySelectorAll('a.business-tab')[n].click())")
    assert page.locator('a.business-tab[aria-current]').count() == 1
    assert page.locator('a.business-tab').nth(4).get_attribute('aria-current')
    assert page.locator('.business-panel[hidden][data-enter]').count() == 0, 'hidden panel keeps data-enter'
    settled(page, "() => !document.querySelector('.business-panel[data-enter]')", None, 'data-enter stays after rapid clicks')
    settled(page, SAME_BOX, [INDICATOR, 'a.business-tab', 4], 'indicator did not reach the fifth tab')

    page.set_viewport_size({'width': 390, 'height': 960})
    page.goto(origin + '/business.html')
    page.locator('a.business-tab').nth(3).click()
    settled(page, SAME_BOX, [INDICATOR, 'a.business-tab', 3], 'indicator is off the fourth tab at 390px')

    page.set_viewport_size({'width': 1440, 'height': 960})
    page.emulate_media(reduced_motion='reduce')
    page.goto(origin + '/business.html')
    still = page.evaluate("""async () => {
        document.querySelectorAll('a.business-tab')[3].click();
        await new Promise(requestAnimationFrame);
        const a = document.querySelector('.business-tabs-indicator').getBoundingClientRect();
        const b = document.querySelectorAll('a.business-tab')[3].getBoundingClientRect();
        return [Math.abs(a.left - b.left) <= 1 && Math.abs(a.top - b.top) <= 1,
            document.querySelectorAll('.business-panel')[3].dataset.enter];
    }""")
    assert still == [True, None], f'reduced motion must be instant: {still}'
    page.emulate_media(reduced_motion='no-preference')

    page.goto(origin + '/about.html')
    assert page.locator('.about-toc .toc-indicator').count() == 1, 'about contents needs one bar'
    page.evaluate("document.getElementById('certs').scrollIntoView()")
    settled(page, "() => document.querySelectorAll('.about-toc a[aria-current]').length >= 2 && (" + BAR_ON_LINKS + ")('.about-toc')",
            None, 'about contents bar does not cover the marked links')

    page.goto(origin + '/blog-coating-methods.html')
    assert page.locator('.post-toc .toc-indicator').count() == 1, 'post contents needs one bar'
    page.locator('.post-toc a').nth(1).click()
    settled(page, "() => (" + BAR_ON_LINKS + ")('.post-toc')", None, 'post contents bar does not cover the marked link')

    page.set_viewport_size({'width': 390, 'height': 960})
    page.goto(origin + '/blog-coating-methods.html')
    expect(page.locator('.post-toc .toc-indicator')).to_be_hidden()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'production_artifacts/ui-2026-10-12' / ('before' if args.baseline else 'after')
    output.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'web_build')))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    origin = f'http://127.0.0.1:{server.server_port}'
    results, errors = [], []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.route('https://**', lambda route: route.abort())
            page.on('pageerror', lambda error: errors.append(str(error)))
            for width in [1440, 390, 320]:
                page.set_viewport_size({'width': width, 'height': 960})
                for file in sorted((ROOT / 'web_build').glob('*.html')):
                    page.goto(origin + '/' + file.name)
                    expect(page.locator('main h1')).to_have_count(1)
                    in_menu = file.stem not in ['privacy', '404']
                    expect(page.locator('.nav-item a[aria-current=page]')).to_have_count(1 if in_menu else 0)
                    expect(page.locator('main > .breadcrumb [aria-current=page]')).to_have_count(
                        0 if file.stem in ['index', '404'] else 1)
                    cta = page.locator('.mobile-cta')
                    if width < 850 and file.stem != 'contact':
                        expect(cta).to_be_visible()
                        page.evaluate('scrollTo(0, document.body.scrollHeight)')
                        footer = page.locator('.footer-bottom').bounding_box()
                        assert footer['y'] + footer['height'] <= cta.bounding_box()['y'] + 1, f'{file.name}: CTA hides footer'
                    else:
                        expect(cta).to_be_hidden()
                    overflow = page.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
                    assert not overflow, f'{file.name} overflows at {width}px'
                    primary = page.locator('main .btn-primary:visible').count()
                    if not args.baseline:
                        if width == 1440:
                            named = page.evaluate("""() => [...document.querySelectorAll('.header *')]
                                .flatMap((e) => [null, '::before', '::after'].map((pseudo) => getComputedStyle(e, pseudo).viewTransitionName))
                                .filter((name) => name === 'nav-indicator').length""")
                            assert named == (1 if in_menu else 0), f'{file.name}: {named} menu indicators'
                        assert primary <= 1, f'{file.name}: competing primary actions'
                        for link in page.locator('.post-toc a').all():
                            expect(page.locator(link.get_attribute('href'))).to_have_count(1)
                        if file.stem.startswith('blog-'):
                            expect(page.locator('.post-summary')).to_be_visible()
                            assert page.locator('.post-toc a').count() == page.locator('.post-content h2').count()
                            assert page.evaluate("[...document.querySelectorAll('.post-content a:not(sup > a)')].every(a => getComputedStyle(a).textDecorationLine.includes('underline'))"), f'{file.name}: body link without underline'
                            footnote = page.locator('.post-content sup > a[href^="#source-"]').first
                            if footnote.count() and width >= 850:
                                footnote.hover()
                                expect(footnote.locator('xpath=following-sibling::*[@role="tooltip"]')).to_be_visible()
                                page.mouse.move(0, 0)
                                expect(footnote.locator('xpath=following-sibling::*[@role="tooltip"]')).to_be_hidden()
                        if file.stem == 'contact':
                            notice = page.locator('.contact-form-card > .form-note')
                            expect(notice).to_contain_text('자동 전송되지 않습니다')
                            assert notice.bounding_box()['y'] < page.locator('#inquiry-type').bounding_box()['y']
                    if width == 1440 or file.stem in ['index', 'business', 'products', 'contact', 'rnd', 'blog', 'blog-coating-methods']:
                        page.screenshot(path=str(output / f'{file.stem}-{width}.png'), full_page=True)
                    text = page.locator('main').inner_text()
                    results.append({'page': file.name, 'width': width, 'overflow': overflow,
                                    'primary_actions': primary, 'visible_characters': len(''.join(text.split()))})
                if not args.baseline and width < 850:
                    page.goto(origin + '/index.html')
                    page.get_by_role('button', name='메뉴 열기').click()
                    expect(page.get_by_role('link', name='제품', exact=True).first).to_be_visible()
                    page.get_by_role('button', name='메뉴 닫기').press('Escape')
                    expect(page.get_by_role('button', name='메뉴 열기')).to_be_focused()
            if not args.baseline:
                page.goto(origin + '/products.html')
                expect(page.get_by_role('combobox', name='제품 검색', exact=True)).to_be_visible()
                page.goto(origin + '/blog.html')
                posts = len(list((ROOT / 'web_build').glob('blog-*.html')))
                search = page.get_by_role('combobox', name='글 검색', exact=True)
                search.click()
                options = page.locator('#blog-suggestions [role=option]')
                expect(options.first).to_be_visible()
                box = page.locator('#blog-suggestions')
                assert box.evaluate('e => e.clientHeight <= 320 && e.scrollHeight > e.clientHeight'), 'Tag list must scroll inside'
                label = options.nth(1).locator('strong').inner_text()
                options.nth(1).click()
                expect(search).to_have_value(label)
                page.reload()
                expect(page.locator('.blog-tag-count')).to_contain_text(label)
                title = page.locator('.blog-title').first.inner_text()
                search.fill(title[:4])
                expect(page.locator('#blog-suggestions [role=option]', has_text=title)).to_be_visible()
                search.fill('')
                assert page.locator('.blog-card:visible').count() == posts
                category = page.locator('.blog-categories .filter-btn').nth(1)
                category.click()
                expect(category).to_have_attribute('aria-pressed', 'true')
                assert 0 < page.locator('.blog-card:visible').count() < posts
                page.get_by_role('button', name='분류 전체보기').click()
                assert page.locator('.blog-card:visible').count() == posts
                page.goto(origin + '/blog.html?tag=no-such-tag&category=no-such-category')
                expect(search).to_have_value('')
                assert page.locator('.blog-card:visible').count() == posts, 'Unknown filters must show every post'
                page.goto(origin + '/blog-coating-methods.html')
                target = page.locator('.post-toc a').first
                fragment = target.get_attribute('href')
                target.click()
                assert page.url.endswith(fragment)
                y = page.locator(fragment).bounding_box()['y']
                assert 72 <= y < 350, 'Sticky header obscures article heading'
            if not args.baseline:
                check_home_hero(browser, page, origin)
                check_business_tabs(page, origin)
                check_business_intro(page, origin)
                check_selection_slide(page, origin)
                check_header_slide(playwright, origin)
            browser.close()
        assert not errors, errors
        (output / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'PASS: {len(results)} page/viewport checks, navigation, reading aids, no horizontal overflow or JS errors')
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


if __name__ == '__main__':
    main()
