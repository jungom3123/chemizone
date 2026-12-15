# Chemizone Design Rules

## Chemizone UI rules — 2026-10-12

These project rules supersede the historical KakaoBank reference in [docs/design-reference-kakaobank.md](docs/design-reference-kakaobank.md). Public pages guide visitors through finding a product, checking specifications and contacting Chemizone.

- Keep conventional logo-left navigation and a clear current-page indicator. Use Korean task labels such as 제품, 사양 보기 and 문의 내용 확인.
- Use one filled primary action at most per page or active dialog. Secondary actions are text links. Selected filters and pagination use a border, weight and colour, not another filled primary button.
- Group content with headings, whitespace and dividing rules. No detached rounded cards, shadows, pastel icon tiles or pastel research-stage panels. Forms, menus and dialogs remain recognizable functional controls.
- Use the existing red `#C4312D` for primary actions and current state, black text and neutral backgrounds. Icons combine opaque and translucent layers of the same colour, with no backing box.
- Shorten navigation, summaries and introductory text. Preserve product IDs, specification values, full technical articles, citations, addresses and privacy information. Longer research articles get a summary and linked contents.
- Make the inquiry limitation visible before fields: the form only previews entered information and does not automatically send or store it. Email and telephone are the actual contact channels.
- Validate all 14 public routes and the 404 page at 1440, 390 and 320px, plus search, dialogs, inquiry validation and content editing. Source templates and generators must reproduce the same UI on rebuild.
- Fixed or floating elements (sticky header, mobile contact bar, dialogs) must never cover page content. Reserve their height with padding so the last line of every page stays visible above the mobile contact bar.

## Chemizone project adaptation — 2026-09-17

The KakaoBank reference describes the original visual source. Chemizone now uses its own logo red `#C4312D` for primary actions, active categories and selected inquiry types, with `#A52825` hover and `#FFF3F2` selected surfaces. White and gray remain the page backgrounds. Black outlines, borders, check icons and explicit error text supplement colour. The original reference yellow is not used.

Public categories are defined in `content/catalog/categories.json`: Biocle, Biocoat, 무기안료, 유기안료, 염료, 제지약품, 이차전지 소재, 난연제 / 방염제. Filters are defined in `filters` of the same file. Original product IDs and stored leaf categories remain unchanged. The homepage uses the user-provided Chemizone building image, documented in `docs/ui-assets.md`, with its complete framing preserved.

## Checked rules

`python scripts/audit_design.py` checks these rules in `web_build/css/style.css`, every `<style>` block and `style=""` attribute of every page, inline SVG colours, and the product descriptions the detail dialog and product pages insert. The build is in order when it reports 0 violations.

1. Colour: the only accent colours are the brand reds `#C4312D` (`--color-brand`), `#A52825` (`--color-brand-hover`) and `#FFF3F2` (`--color-brand-soft`). Every other colour is a neutral grey with equal red, green and blue (white and black included). Error states use `--color-error` (= hover red) and `--color-error-surface` (= soft red). Exceptions: product swatches, which take their colour from product data, and the customer logos in `assets/customers`.
2. Spacing: every `margin`, `padding` and `gap` value is `0`, `auto`, a token from the spacing scale below or a page token (`--space-section` and the other `--space-*` rows of the table), or a `calc()` of tokens with no literal length. Negative space is written `calc(-1 * var(--space-N))`.
3. Type size: every `font-size` is a token from the type scale below or a `--size-*` token, `inherit`, `1em` or `100%`.
4. Product descriptions in `content/catalog/products.json` carry no `style` attributes; the dialog and product pages style them through shared classes.

### Spacing scale

| Token | Value | Typical use |
|---|---|---|
| --space-1 | 1px | Hairline offsets next to borders |
| --space-2 | 2px | Underline and focus offsets |
| --space-4 | 4px | Space inside a compact control |
| --space-6 | 6px | Tag and swatch gaps |
| --space-8 | 8px | Icon to label, small gaps |
| --space-12 | 12px | Control padding, list gaps |
| --space-16 | 16px | Field padding, paragraph spacing |
| --space-20 | 20px | Space between related blocks |
| --space-24 | 24px | Mobile page gutter, card padding |
| --space-28 | 28px | Space under a header block |
| --space-32 | 32px | Desktop page gutter, group spacing |
| --space-40 | 40px | Space between groups in a section |
| --space-48 | 48px | Dialog padding, heading rows |
| --space-56 | 56px | Large layout gaps |
| --space-64 | 64px | Mobile contact bar height |
| --space-72 | 72px | Large section gaps |
| --space-80 | 80px | Largest layout gap |

### Type scale

| Token | Value | Typical use |
|---|---|---|
| --text-12 | 12px | Tags, captions |
| --text-13 | 13px | Table cells on phones, helper text |
| --text-14 | 14px | Table text, meta lines, breadcrumbs |
| --text-15 | 15px | Buttons, links, compact lists |
| --text-16 | 16px | Body text |
| --text-17 | 17px | Article body text |
| --text-18 | 18px | Summaries, emphasised lines |
| --text-20 | 20px | Small headings |
| --text-22 | 22px | Card headings on phones, footer logo |
| --text-24 | 24px | Card headings |
| --text-28 | 28px | Headings on phones |
| --text-40 | 40px | Success symbol |

## Tokens

Color swatch squares in the catalog take their colour from product data (`swatches` in `content/catalog/products.json`), so they are the one exception to the token-only colour rule.

Screen CSS takes spacing, type size, radius, blur, veil colour and slide timing from these `:root` variables in `web_build/css/style.css`. A dash keeps the value of the wider column.

| Token | Desktop | 1100px and below | 850px and below | 560px and below | Use |
|---|---|---|---|---|---|
| --layout-max | 1200px | - | - | - | Content width |
| --space-page-top | 32px | - | - | 24px | Page introduction top |
| --space-page-bottom | 28px | - | - | 24px | Page introduction bottom |
| --space-content-start | 32px | - | - | 24px | First content after the introduction |
| --space-section | 72px | 64px | - | 56px | Between sections |
| --size-hero | 64px | 56px | 44px | 32px | Home headline |
| --size-lead | 20px | - | - | 18px | Business division introduction text |
| --size-tab | 18px | 16px | - | 15px | Business tab label |
| --size-tab-height | 64px | - | - | 52px | Business tab height |
| --blur-photo | 4px | - | - | - | Blur of the photo behind a business introduction |
| --color-veil | rgb(255 255 255 / .7) | - | - | - | White veil over that blurred photo |
| --size-display | 42px | - | 36px | 32px | Page h1 |
| --size-heading | 32px | - | - | 28px | Section h2 |
| --size-card | 24px | - | - | 22px | Item titles |
| --radius-action | 3px | - | - | - | Buttons and fields |

Add a token to these tables before using a new spacing, size or radius value in screen CSS. Values between two steps use the nearer step.

## Motion

- Motion only confirms an action or reveals the next content. Never animate product IDs, specifications or form errors.
- Durations come from three tokens: --motion-fast 150ms (hover, focus), --motion-base 250ms (menus, dialogs), --motion-enter 400ms (content entering the viewport). One easing token: --ease-out cubic-bezier(.2,.7,.2,1).
- Entering content moves at most 12px and staggers by 60ms per item, five items at most.
- Respect prefers-reduced-motion: reduce by removing every animation and transition. Content must be fully visible without JavaScript.
- A selection indicator (header menu underline, business tab box, contents bar) slides from the previous item to the new one over --motion-base with --ease-out.
- Switching a business tab brings the new panel in 12px from the side the visitor moved towards, over --motion-enter. The line-up table does not move.
