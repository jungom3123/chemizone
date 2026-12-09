# 제품 카탈로그 관리

`products.json`은 검토한 개별 제품의 원본이다. `web_build/js/products_data.js`(검색 요약)와 `web_build/js/products-details.json`(원본 상세)은 생성 결과이므로 직접 수정하지 않는다.

- 제품 데이터에는 실제 제품명·등급과 사양 또는 구체적인 사용 설명이 있어야 한다.
- `recordType`은 `product`만 허용한다. 분류 8개(`cleaner` Biocle, `coating` Biocoat, `inorganic`, `organic`, `dye`, `paper`, `battery`, `flame`)는 제품의 category 속성으로 기록한다.
- 제품군 제목, 제조사 목록, 표의 물성 항목명은 제품으로 등록하지 않는다. `non-product-titles.json`은 확인된 오등록 제목 목록이다.
- 원본 표의 제품명 열을 기준으로 항목을 만든다. Toda 표는 Variety가 아니라 Term이 등급이다. Chrome Oxide Green 표는 열에 제품명, 행에 물성이 있으므로 제품 열별로 전환한다.
- 여러 제품을 담은 목록은 각 실제 제품으로 분리한다. 제품명·C.I. Name·수치는 원문 값을 유지한다.
- 세척제처럼 표가 없어도 구체적인 제품 설명과 사용 방법이 있는 항목은 유지한다. 빈 사양 표는 화면에 출력하지 않는다.
- 같은 등급이라도 원본 사양이 다르면 임의로 합치지 않는다. 제품 ID는 고유해야 한다. 예외는 아래 "합친 제품과 별칭"의 18개다.

공개 파일과 LLM 문서 갱신:

```powershell
python scripts/build_site.py
```

이 명령은 전체 원본 검증 → 임시 HTML·JS·JSON·Markdown 생성 → 결과 검사 → 공개 폴더 교체 순서로 실행한다. 기존 개별 빌드 명령도 같은 진입점을 호출한다. 배포 ZIP은 `python scripts/package_cafe24.py`로 다시 생성한다.

이번 정리 내역은 `production_artifacts/catalog-cleanup.json`에 기록했다. 기존 원본 문서 자체는 보존했다.

## 필터와 제품 필드

필터 정의는 `categories.json`의 분류마다 `filters`(최대 2개)에 있다. 항목은 `field`(`color`, `series`, `process` 중 하나, 한 분류에서 중복 금지), `label`(화면 이름), `options`(`id`와 `label`, 1개 이상, 배열 순서가 화면 순서)다. 제품이 0개인 값은 넣지 않는다. 필터가 없는 분류(`paper`, `battery`)에는 `filters` 키가 없다. `cleaner`와 `coating`의 `slug`(`biocle`, `biocoat`)는 예전 주소(`category=surface&subcategory=<slug>`)를 해석하는 데 쓴다.

제품 레코드 맨 끝에 붙는 필드(해당하는 것만, 이 순서):

| 필드 | 형식 | 뜻 |
|---|---|---|
| `color` | 문자열 배열 | 분류에 `color` 필터가 있으면 필수. 그 필터의 `options[].id` 중 정확히 1개 |
| `series` | 문자열 배열 | `series` 필터가 있으면 필수. 정확히 1개 |
| `process` | 문자열 배열 | `process` 필터가 있으면 필수. 1개 이상, 중복 없음 |
| `application` | 문자열 | 선택. 표의 "주요 용도" 칸. 1~200자 |
| `swatches` | `{label, hex}` 배열 | 선택. 색상 견본 1~4개. `label`은 1~40자, `hex`는 `#`과 대문자 16진수 6자리 |
| `formerGrades` | 문자열 배열 | 선택. 합친 제품의 예전 등급 표기. 검색에만 쓰고 화면에는 보이지 않는다 |

## 합친 제품과 별칭

복합 산화물 안료 18개는 카탈로그의 표 여러 개(일반 / Cr-Free / 적외선 반사)에 따로 실렸던 같은 등급이다. 사용자 결정(2026-12-09)으로 사양 표 하나를 가진 한 제품에 모았다. 남는 제품은 표 순서가 가장 앞인 레코드이고, `specs`는 묶음 사양의 합집합이며, `grade`는 끝의 `(Cr Free)`, `(IRR)`, `(IRR/Cr Free)`를 뗀 이름이다. 색상 견본은 남는 레코드의 것만 쓴다. 제품 438개가 413개가 되었다.

`product-aliases.json`은 `{ "<없어진 제품 ID>": "<남은 제품 ID>" }` 형식의 객체(항목 25개)다. 키는 `products.json`에 없는 ID, 값은 있는 ID여야 한다. 예전 주소의 `product=` 값을 남은 제품으로 바꿔 읽는 데 쓴다.

## 편집

관리자 화면은 없어졌다. 제품 정보와 색상 견본은 이 폴더의 JSON을 직접 고치고 `python scripts/build_site.py`로 반영한다.
