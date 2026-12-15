"""Item 4: DESIGN.md rules a script can check.

Colour: only the brand reds (#C4312D, #A52825, #FFF3F2) and neutral greys (equal R, G and B, any alpha) appear.
Spacing: margin, padding, gap and inset-free spacing take 0, auto or a --space-* token.
Type: font-size takes a --size-* or --text-* token (or inherit).
Checked in style.css, every <style> block and style="" attribute of every page, and the product descriptions the
detail dialog and product pages insert. Product colour swatches (data-driven) are the one documented exception.
"""
import json
import re
import sys
from bs4 import BeautifulSoup
from quality_common import WEB, pages, write_report

BRAND = {'c4312d', 'a52825', 'fff3f2'}
NAMED_NEUTRAL = {'white', 'black', 'transparent', 'currentcolor', 'inherit', 'initial', 'unset', 'none', 'gray', 'grey',
                 'silver'}
SPACING = re.compile(r'^(?:margin|padding|gap|row-gap|column-gap)(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?)?$')
COLOUR_PROPS = re.compile(r'(?:^|-)(?:color|background|border|outline|fill|stroke|shadow|decoration)')
HEX = re.compile(r'#([0-9a-f]{3,8})\b', re.I)
FUNC = re.compile(r'\b(rgba?|hsla?)\(([^)]*)\)', re.I)
TOKEN = re.compile(r'var\(--(space|size|text|layout)-[a-z0-9-]+\)')


def neutral_hex(value):
    value = value.lower()
    if len(value) in (3, 4):
        value = ''.join(c * 2 for c in value[:3])
    value = value[:6]
    return value in BRAND or value[0:2] == value[2:4] == value[4:6]


def colour_problems(value):
    problems = [m.group(0) for m in HEX.finditer(value) if not neutral_hex(m.group(1))]
    for name, args in FUNC.findall(value):
        parts = re.split(r'[\s,/]+', args.strip())
        if name.lower().startswith('hsl'):
            if not re.fullmatch(r'0*(?:\.0+)?%?', parts[1]):
                problems.append(f'{name}({args})')
        elif len({p for p in parts[:3]}) > 1 and not (name == 'rgb' and 'var' in args):
            rgb = ''.join(f'{int(float(p)):02x}' for p in parts[:3])
            if rgb not in BRAND:
                problems.append(f'{name}({args})')
    for word in re.findall(r'(?<![-#\w])([a-z]+)(?![-\w(])', value.lower()):
        if word in {'red', 'blue', 'green', 'yellow', 'orange', 'purple', 'pink', 'navy', 'teal', 'olive', 'maroon',
                    'lime', 'aqua', 'fuchsia', 'cyan', 'magenta', 'brown', 'gold', 'violet', 'crimson', 'tomato'}:
            problems.append(word)
    return problems


def parts(value):
    """Split a CSS value on spaces outside brackets, so calc(-1 * var(--x)) stays whole."""
    result, depth, current = [], 0, ''
    for char in value:
        depth += (char == '(') - (char == ')')
        if char.isspace() and depth == 0:
            if current:
                result.append(current)
            current = ''
        else:
            current += char
    return result + ([current] if current else [])


def spacing_ok(value):
    value = re.sub(r'!important', '', value).strip()
    for part in parts(value):
        if part in ('0', 'auto', 'inherit', 'initial', 'unset') or re.fullmatch(r'0(?:px|rem|em|%)?', part):
            continue
        if TOKEN.fullmatch(part) or (part.startswith('calc(') and not re.search(r'\d+(?:\.\d+)?(?:px|rem|em)', part)):
            continue
        if re.fullmatch(r'(?:calc\()?-?var\(--(?:space|size|layout)-[a-z0-9-]+\)\)?', part):
            continue
        if re.fullmatch(r'calc\(-1 \* var\(--space-[a-z0-9-]+\)\)', part):
            continue
        return False
    return True


def size_ok(value):
    value = value.replace('!important', '').strip()
    return value in ('inherit', '1em', '100%') or bool(re.fullmatch(r'var\(--(?:size|text)-[a-z0-9-]+\)', value))


def declarations(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    for block in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        selector = ' '.join(block.group(1).split())
        for decl in block.group(2).split(';'):
            if ':' in decl:
                prop, value = decl.split(':', 1)
                yield selector, prop.strip().lower(), value.strip()


def check(where, selector, prop, value, found):
    if prop.startswith('--'):
        # Token definitions: colour tokens must keep to the palette; spacing and type tokens define the scale.
        if colour_problems(value):
            found.append({'where': where, 'rule': 'colour', 'selector': selector, 'declaration': f'{prop}: {value}'})
        return
    if (COLOUR_PROPS.search(prop) or prop in ('color', 'background')) and colour_problems(value):
        found.append({'where': where, 'rule': 'colour', 'selector': selector, 'declaration': f'{prop}: {value}'})
    if SPACING.match(prop) and not spacing_ok(value):
        found.append({'where': where, 'rule': 'spacing', 'selector': selector, 'declaration': f'{prop}: {value}'})
    if prop == 'font-size' and not size_ok(value):
        found.append({'where': where, 'rule': 'font-size', 'selector': selector, 'declaration': f'{prop}: {value}'})
    if prop == 'font' and re.search(r'\d+px', value):
        found.append({'where': where, 'rule': 'font-size', 'selector': selector, 'declaration': f'{prop}: {value}'})


def inline(where, soup, found):
    for element in soup.select('[fill], [stroke], [stop-color], [color]'):
        for attribute in ('fill', 'stroke', 'stop-color', 'color'):
            value = element.get(attribute)
            if value and colour_problems(value):
                found.append({'where': where, 'rule': 'colour', 'selector': element.name, 'declaration': f'{attribute}="{value}"'})
    for element in soup.select('[style]'):
        if 'swatch' in ' '.join(element.get('class', [])):
            continue
        for decl in element['style'].split(';'):
            if ':' in decl:
                prop, value = decl.split(':', 1)
                check(where, element.name, prop.strip().lower(), value.strip(), found)


def main():
    found = []
    css_files = sorted(WEB.glob('css/*.css'))
    for path in css_files:
        for selector, prop, value in declarations(path.read_text(encoding='utf-8')):
            check(path.name, selector, prop, value, found)
    for name in pages():
        soup = BeautifulSoup((WEB / name).read_text(encoding='utf-8'), 'html.parser')
        for style in soup.select('style'):
            for selector, prop, value in declarations(style.get_text()):
                check(name, selector, prop, value, found)
        inline(name, soup, found)
    # Customer logos are other companies' trademarks and keep their own colours (documented exception).
    for path in sorted(p for p in WEB.glob('assets/**/*.svg') if 'customers' not in p.parts):
        inline(path.relative_to(WEB).as_posix(), BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser'), found)
    details = WEB / 'js/products-details.json'
    if details.exists():
        for product_id, detail in json.loads(details.read_text(encoding='utf-8')).items():
            html = detail.get('description', '') if isinstance(detail, dict) else ''
            inline(f'products-details.json#{product_id}', BeautifulSoup(html, 'html.parser'), found)
    summary = {}
    for item in found:
        summary[item['rule']] = summary.get(item['rule'], 0) + 1
    write_report('design', {'violations': len(found), 'by_rule': summary, 'items': found})
    for item in found[:40]:
        print(f"  {item['rule']}: {item['where']} {item['selector'][:60]} -> {item['declaration'][:80]}")
    print(f'design rules: {len(found)} violations {summary}')
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
