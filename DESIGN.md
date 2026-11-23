# Chemizone Design Rules

## Chemizone UI rules — 2026-10-12

These project rules supersede the historical KakaoBank reference in [docs/design-reference-kakaobank.md](docs/design-reference-kakaobank.md). Public pages guide visitors through finding a product, checking specifications and contacting Chemizone.

- Keep conventional logo-left navigation and a clear current-page indicator. Use Korean task labels such as 제품 찾기, 사양 보기 and 문의 내용 확인.
- Use one filled primary action at most per page or active dialog. Secondary actions are text links. Selected filters and pagination use a border, weight and colour, not another filled primary button.
- Group content with headings, whitespace and dividing rules. No detached rounded cards, shadows, pastel icon tiles or pastel research-stage panels. Forms, menus and dialogs remain recognizable functional controls.
- Use the existing red `#C4312D` for primary actions and current state, black text and neutral backgrounds. Icons combine opaque and translucent layers of the same colour, with no backing box.
- Shorten navigation, summaries and introductory text. Preserve product IDs, specification values, full technical articles, citations, addresses and privacy information. Longer research articles get a summary and linked contents.
- Make the inquiry limitation visible before fields: the form only previews entered information and does not automatically send or store it. Email and telephone are the actual contact channels.
- Validate all 14 public routes and the 404 page at 1440, 390 and 320px, plus search, dialogs, inquiry validation and content editing. Source templates and generators must reproduce the same UI on rebuild.
- Fixed or floating elements (sticky header, mobile contact bar, dialogs) must never cover page content. Reserve their height with padding so the last line of every page stays visible above the mobile contact bar.

## Chemizone project adaptation — 2026-09-17

The KakaoBank reference describes the original visual source. Chemizone now uses its own logo red `#C4312D` for primary actions, active categories and selected inquiry types, with `#A52825` hover and `#FFF3F2` selected surfaces. White and gray remain the page backgrounds. Black outlines, borders, check icons and explicit error text supplement colour. The original reference yellow is not used.

Public categories are defined in `content/catalog/categories.json`: 표면처리제 (Biocle / Biocoat), 난연제 / 방염제, 무기안료, 유기안료, 염료. Original product IDs and stored leaf categories remain unchanged. The homepage uses the user-provided Chemizone building image, documented in `docs/ui-assets.md`, with its complete framing preserved. Shared page spacing uses 32px top / 28px bottom for desktop introductions and 24px on mobile; the following content starts after 32px / 24px respectively.
