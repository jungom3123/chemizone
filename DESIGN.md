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
| --size-dot | 8px | - | - | - | Home photo dot diameter |
| --size-dot-active | 24px | - | - | - | Width of the dot for the photo on show |
| --space-dot-gap | 8px | - | - | - | Gap between home photo dots |
| --blur-photo | 12px | - | - | - | Blur of the photo behind a business introduction |
| --color-veil | rgb(255 255 255 / .8) | - | - | - | White veil over that blurred photo |
| --motion-slide | 1200ms | - | - | - | One home photo sliding out |
| --motion-hold | 5000ms | - | - | - | One home photo staying |
| --size-display | 42px | - | 36px | 32px | Page h1 |
| --size-heading | 32px | - | - | 28px | Section h2 |
| --size-card | 24px | - | - | 22px | Item titles |
| --radius-action | 3px | - | - | - | Buttons and fields |

Add a token to this table before using a new spacing, size or radius value in screen CSS.

## Motion

- Motion only confirms an action or reveals the next content. Never animate product IDs, specifications or form errors.
- Durations come from three tokens: --motion-fast 150ms (hover, focus), --motion-base 250ms (menus, dialogs), --motion-enter 400ms (content entering the viewport). One easing token: --ease-out cubic-bezier(.2,.7,.2,1).
- Entering content moves at most 12px and staggers by 60ms per item, five items at most.
- Respect prefers-reduced-motion: reduce by removing every animation and transition. Content must be fully visible without JavaScript.
- Exception: the home hero photos advance without a visitor action and travel one photo width. Their timing comes from --motion-slide (one photo sliding out) and --motion-hold (one photo staying). A visible pause button is required, and under prefers-reduced-motion: reduce the photos never start on their own.
- A selection indicator (header menu underline, business tab box, contents bar) slides from the previous item to the new one over --motion-base with --ease-out.
- Switching a business tab brings the new panel in 12px from the side the visitor moved towards, over --motion-enter. The line-up table does not move.
- The dot of the home photo on show widens to --size-dot-active over --motion-slide. Dots only show position; they are not controls.
