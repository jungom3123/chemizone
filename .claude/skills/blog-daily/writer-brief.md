# 케미존 기술 블로그 새 글 작성 의뢰

작업 폴더: 케미존 홈페이지 프로젝트 루트(현재 폴더). `cd`를 붙이지 말고 현재 폴더에서 명령을 실행한다.
당신의 역할은 **글 원본 JSON 1개 작성까지**다. 빌드·검증·커밋·배포는 하지 않는다.

## 쓸 글
- 파일: `content/blog/{{SLUG}}.json` (slug = 파일명)
- 주제: {{TITLE}} (기존 글처럼 짧게 다듬어도 된다)
- 메모: {{NOTES}}

## 먼저 읽을 것
- `content/blog/README.md`(필드 설명), `content/blog/post.schema.json`(추가 필드 금지)
- 기존 글 `content/blog/blog-*.json` — 문체, HTML 구조(h2 소제목, p, table-scroll 비교표, citationsHtml 형식)를 그대로 따른다
- `content/catalog/products.json`, `categories.json` — 관련 제품은 실제 존재하는 제품 ID만 쓴다

## 독자와 방향
- 독자는 화학 업계 사람이 아닌 일반인이다. 쉬운 말로, 실생활 예시로 시작한다.
- 실생활의 궁금증을 실제로 해결한다(왜 그런지 + 집에서 할 수 있는 일).
- 마무리는 "산업 현장에서는 이 원리를 이렇게 쓴다 → 관련 제품"으로 자연스럽게 잇는다. 과장 광고 문구는 쓰지 않는다. 케미존에 대해 사실이 아닌 내용을 지어내지 않는다.
- 겹치는 기존 글이 있으면 원리 중심의 입문 글로 쓰고 끝에서 `<a href="blog-기존글.html">`로 안내한다.

## 규칙
- `draft`는 true, `publishedAt`은 "{{DATE}}".
- category는 기존 글들의 값 중 맞는 것을 쓰고, 없으면 짧게 새로 정한다.
- 작성자·기관 정보를 넣지 않는다. 출처에 내부 폴더·파일 경로를 쓰지 않는다.
- 사실 주장(수치, 기관, 사례)은 실제로 확인한 공개 출처만 쓴다. 확인 못 한 내용은 쓰지 않는다.
- 출처는 각주로 단다. 본문은 우리가 직접 설명하는 말투로 쓰고 "○○ 사이트의 △△ 항목에 따르면", "~라고 설명합니다" 같은 간접 인용을 쓰지 않는다. 그 사실을 말한 문장의 마침표 바로 뒤에 `<sup><a href="#source-N">N</a></sup>`을 붙인다. N은 citationsHtml `<ol>`의 N번째 `<li>`이고, 그 항목은 `<li><a href="공개 URL">사이트 이름 — 페이지 제목</a>: 메모</li>` 형식이다(가운데 ` — `). 번호는 본문에 처음 나오는 순서대로 1부터 매기고, 같은 출처를 다시 쓰면 같은 번호를 단다. 예시: `content/blog/blog-candle-dyes.json`.
- 본문에 외부(`http`) 링크를 넣지 않는다. 사진 캡션의 Pexels 링크와 우리 사이트의 다른 글·제품 페이지 링크(`blog-….html`, `products.html?...`)는 지금처럼 본문 링크로 쓴다.
- 제품 수치(농도·온도)는 products.json 값 그대로 쓴다.
- 비교표는 `<div class="table-scroll" role="region" aria-label="..." tabindex="0">` 안에 넣는다.
- 분량은 기존 글과 비슷하게. relatedProducts는 2~3개, href는 `products.html?category=<분류>&product=<실제ID>`. 분류는 `cleaner`(Biocle), `coating`(Biocoat), `inorganic`, `organic`, `dye`, `paper`, `battery`, `flame` 중 하나이고 `subcategory`는 쓰지 않는다. ID는 `content/catalog/products.json`에 있는 것만(`product-aliases.json`의 옛 ID 금지).

## 끝나면
`python -X utf8 -c "import json,sys;sys.path.insert(0,'scripts');import build_blog;build_blog.validate_post(json.load(open('content/blog/{{SLUG}}.json',encoding='utf-8')))"`로 JSON과 각주 규칙을 검사하고(실패하면 고친다), 제목·사용한 출처·관련 제품·원문 대조가 필요한 수치를 짧게 보고한 뒤 멈춘다.
