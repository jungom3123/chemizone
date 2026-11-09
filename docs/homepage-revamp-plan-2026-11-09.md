# 홈페이지 개편 구현 계획 (2026-11-09)

2026-11-04 회의와 카탈로그 3종을 기준으로 제품 구성과 홈 진입을 개편한다. 이 문서만 보고 구현할 수 있도록 카탈로그 원문 중 필요한 값은 부록에 옮겨 두었다. 작업 전에 `CLAUDE.md`를 먼저 읽는다. 특히 원본 → 생성기 → 공개 출력 구조, 제품 데이터 규칙, UI 규칙을 따른다.

## 0. 범위

**포함**
1. 홈 "어떤 제품이 필요하세요?"를 제품군 나열에서 용도 중심 카드로 바꾼다.
2. Biocoat 신규 라인업 7종을 등록하고, 구 라인업 5종은 아래로 내린다.
3. Biocle 컴프레서 라인업 5종을 맨 위로 올린다. 이 중 Biocle-340은 신규로 등록한다.
4. 제지약품 분류를 신설하고, 방염액 FL-1191·FP-119를 그 분류로 옮긴다.
5. 이차전지 소재 분류를 신설하고 VC·FEC를 등록한다.
6. 주력 안료(Ultramarine Blue, Ti-Ni-Sb Yellow 5000)를 무기안료 맨 위로 올린다.
7. 난연제/방염제는 유지하되 분류 맨 끝에 두고 홈 카드에서는 뺀다.
8. 회사 소개에 인증·특허를 추가한다.

**제외 (자료가 없거나 미정)**
- 꼬오륜 절연 세척제, 일액형 코팅제(개발 중), TiO2, 지력제(PM)·응집제 개별 제품
- 자사 양극 바인더·슬러리 개별 제품. 사양 자료가 없으므로 분류 설명 문구에만 넣는다.
- 이차전지 설비·고객사 방문·견적 이야기, HSC 고객사(CATL·BYD 등) 노출
- HSC 카탈로그의 VC·FEC 외 품목(LiFSI 등 6종, 음극재, PAA 바인더, 나트륨·고체 전해질). 회의에서 언급한 것은 VC·FEC뿐이다.
- 도메인·canonical 변경, 운영 배포

## 1. 미리 정한 기본값 (Danny 확인 전까지 이대로 진행)

| # | 쟁점 | 기본값 |
|---|---|---|
| D1 | 기존 Biocle 4종의 사이트 사양이 카탈로그와 다름(부록 A-2) | **기존 사양 값은 바꾸지 않는다** (CLAUDE.md "원본 사양 값 보존"). 설명(description)에 카탈로그 소개 문구와 핵심 특성만 추가한다. 차이표는 PR 본문에 그대로 옮겨 확인을 받는다. |
| D2 | Biocle-340과 기존 BIOCLE-341 | 사양이 달라(pH 10.7 vs 12, 비중 1.02 vs 1.016) **합치지 않고** `biocle-340`을 신규 등록한다. 341은 그대로 둔다. |
| D3 | Biocoat 구 라인업 5종(Primer-1080/2080/3733, Top-3080/3708) | 삭제하지 않고 신규 7종 뒤에 둔다. |
| D4 | 주력 안료 | 이기윤 대표 확인 전이다. 카탈로그에 있는 `india-ultramarine-pigment`, `yellow-5000`, `yellow-5000-2`, `yellow-5000-3`(Ti-Ni-Sb, 티탄 옐로)만 무기안료 맨 앞으로 옮긴다. TiO2는 데이터가 없어 제외한다. |
| D5 | 제지약품 하위 분류(지력제/방염액/응집제) | 지금은 방염액 제품만 있으므로 **하위 분류 없는 단일 분류**로 만든다. 이유는 2-3절 참고. |

## 2. 구현 단계

### 2-1. 카테고리 (`content/catalog/categories.json`)

배열 순서가 곧 제품 찾기 필터의 순서다. 최종 순서와 신규 항목은 다음과 같다.

```json
[
  {"id": "surface", "label": "표면처리제", "description": "세척·방청·열교환기 코팅", "children": [
    {"id": "cleaner", "slug": "biocle", "label": "Biocle", "description": "산업용 세척제 / 방청제"},
    {"id": "coating", "slug": "biocoat", "label": "Biocoat", "description": "열교환기 내식·친수·항균 도료"}
  ]},
  {"id": "inorganic", "label": "무기안료", "description": "울트라마린·티탄 옐로·산화철·복합 무기안료"},
  {"id": "organic", "label": "유기안료", "description": "플라스틱·도료·잉크용 안료"},
  {"id": "dye", "label": "염료", "description": "용제·분산 염료"},
  {"id": "paper", "label": "제지약품", "description": "제지·벽지용 방염액, 지력제·응집제 상담"},
  {"id": "battery", "label": "이차전지 소재", "description": "HSC 전해액 첨가제 · 양극 바인더·슬러리 · 음극 소재 개발 중"},
  {"id": "flame", "label": "난연제 / 방염제", "description": "수지 난연·수용성 방염"}
]
```

- 기존 ID(`surface`, `cleaner`, `coating`, `flame`, `inorganic`, `organic`, `dye`)와 slug는 바꾸지 않는다. 기존 링크가 깨지지 않게 하기 위해서다.
- 관리자 분류 선택지는 `catalog.CATEGORIES`에서 자동으로 읽으므로 손댈 필요가 없다.

### 2-2. 제품 데이터 (`content/catalog/products.json`)

화면 기본 정렬은 이 파일의 배열 순서다(`catalog-search.js`의 `_order`). 그래서 "위로 올리기"는 필드를 추가하지 않고 **배열 순서를 바꾸는 것**으로 처리한다. `featured` 같은 필드는 관리자 저장(`admin_server.py`가 필드를 화이트리스트로 다시 만든다) 때 사라지므로 쓰지 않는다.

순서를 바꾸는 법은 다음과 같다. 기존 레코드 내용은 D1 설명 추가 외에는 바이트 단위로 보존한다.

1. **cleaner 블록 맨 앞:** `biocle-63sb`, `biocle-20ld`, `biocle-842ld`, `biocle-340`(신규), `biocle-878nr`. 나머지 cleaner는 원래 순서를 유지한다.
2. **coating 블록 맨 앞:** 신규 7종을 카탈로그 순서대로 둔다(`biocoat-5608g`, `biocoat-5800`, `biocoat-3308w`, `biocoat-6000`, `biocoat-6100`, `biocoat-3308d`, `biocoat-1300d`). 그 뒤에 구 5종을 원래 순서대로 둔다.
3. **inorganic 블록 맨 앞:** `india-ultramarine-pigment`, `yellow-5000`, `yellow-5000-2`, `yellow-5000-3`
4. `fl-1191`, `fp-119`는 `category`만 `flame`에서 `paper`로 바꾸고 ID·사양은 그대로 둔다. `gs-guanidine-sulphamate`(원료)는 `flame`에 남긴다.
5. **신규 battery 2종:** `vc-vinylene-carbonate`, `fec-fluoroethylene-carbonate`
6. 블록 순서는 categories.json 순서(surface → inorganic → organic → dye → paper → battery → flame)에 맞춘다.

**신규 레코드 형식**
- 필드는 `id, category, grade, name, description, specs, recordType: "product"`이다.
- `description` HTML은 기존 `biocle-63sb`의 구조와 인라인 스타일을 그대로 따른다. 구조는 `<p>` 소개, `<h5 class="desc-heading">핵심 특성</h5>`, `<ol>` 3항목 순서다.
- 값은 부록 A·B·C의 원문을 쓴다. 수치와 CAS는 원문 표기 그대로 둔다.

**결과 개수 (테스트 기대값)**

| 분류 | 개수 |
|---|---|
| 전체 | 432 (422 + 340 1 + Biocoat 7 + battery 2) |
| cleaner | 18 |
| coating | 12 |
| surface | 30 |
| flame | 15 |
| paper | 2 |
| battery | 2 |
| inorganic / organic / dye | 153 / 102 / 128 (변화 없음) |

### 2-3. 하위 분류를 가진 부모는 계속 surface 하나만 둔다

`web_build/js/catalog.js`(15–17, 54, 56, 204, 473행)와 `scripts/build_llm_resources.py`의 `render_category_navigation`(38–43행)은 `surface`만 하위 분류를 가진다고 가정한다. `surface-category`, `surface-toggle`, `surface-subcategories` ID도 하드코딩되어 있다. 그래서 제지약품과 이차전지 소재를 **하위 분류 없는 단일 분류**로 만들면 이 코드를 고칠 필요가 없다.

shortcut: 지력제·응집제 제품 자료가 들어와 제지약품에 하위 분류가 필요해지면, 그때 두 파일의 surface 하드코딩을 부모 ID 기반으로 일반화한다.

### 2-4. 홈 용도 카드 (`content/catalog/applications.json` 신규 + `render_home_categories`)

지금은 `scripts/build_llm_resources.py`의 `render_home_categories`가 `TREE` 상위 분류마다 카드를 하나씩 만든다. 이를 용도 목록 파일로 바꾼다.

`content/catalog/applications.json`:
```json
[
  {"title": "에어컨 열교환기 코팅", "description": "알루미늄 핀·MCC·MCE에 내식·친수·항균 기능을 주는 Biocoat 수계 도료", "category": "coating"},
  {"title": "금속 부품 세척·방청", "description": "컴프레서 등 금속 부품의 스프레이·초음파 탈지와 공정 간 방청", "category": "cleaner"},
  {"title": "플라스틱·도료 착색(무기)", "description": "울트라마린 블루, 티탄 옐로 등 내열·내후성 무기안료", "category": "inorganic"},
  {"title": "플라스틱·잉크 착색(유기)", "description": "플라스틱·도료·잉크용 유기안료", "category": "organic"},
  {"title": "용제·분산 염색", "description": "용제 염료와 분산 염료", "category": "dye"},
  {"title": "제지·벽지 방염", "description": "방염 벽지용 수용성 방염액과 PVC 벽지용 방염제", "category": "paper"},
  {"title": "이차전지 소재", "description": "HSC 전해액 첨가제 VC·FEC 공식 대리점, 양극 바인더·슬러리", "category": "battery"}
]
```

- `render_home_categories`는 이 파일을 읽어 `category_url(item['category'])`로 링크를 만든다. 카드 마크업은 지금 형식(`article.category-card` …)을 그대로 쓴다.
- `category`가 `LEAVES`에 없으면 `ValueError`를 던져 빌드를 멈춘다. 이 검증은 `test_build_site.py`의 실패 회귀 목록에 한 건 추가한다(기존 13건 패턴을 따른다).
- 난연제는 홈 카드에 넣지 않는다. 제품 찾기 필터에는 맨 끝에 남는다.
- 카드 7개를 1440·390·320px에서 확인한다. 기존 `categories-grid` CSS로 깨지지 않으면 CSS는 건드리지 않는다.
- `templates/pages/index.html`의 정적 카드 마크업은 생성기가 덮어쓰지만, 템플릿 원문도 새 카드와 맞춰 둔다.

### 2-5. 회사 소개 (`templates/pages/about.html`)

기존 섹션 구조를 따라 "인증·특허" 구간을 하나 추가한다. 주 버튼은 추가하지 않는다. 카드는 쓰지 않고 구분선 목록으로 만든다.
- ISO 9001 / ISO 14001 품질·환경 경영시스템 인증
- 기술혁신형 중소기업(Inno-Biz) 인증, 고용노동부 강소기업, 산업통상부 신기술 인증
- 수계(Water-borne) 친환경 코팅 기술 인증
- 특허: 에어컨 열교환기용 일액형 내식·친수 코팅제 및 이의 제조방법 (특허 제10-1677526호)
- 공급 실적: LG전자 에어컨 Gold Fin용 Biocoat, 삼성전자·대우컴프레셔 Biocle/Biocoat 공급

연혁·거점(수원·용인·쑤저우·우시/남경)은 카탈로그끼리도 표기가 달라서(Biocle은 우시, HSC는 남경) 이번에는 넣지 않는다.

### 2-6. 테스트·문서 갱신

| 파일 | 변경 |
|---|---|
| `scripts/verify_category_model.cjs` | 422→432, 상위 분류 5→7, surface 22→30, cleaner 17→18, coating 5→12, PASS 문구 |
| `scripts/test_catalog_browser.py` | 정적 카드 422→432. 순서·개수에 의존하는 기대값(예: 94행 14건)은 원인을 확인하고 데이터 변경에 맞춰 고친다. 테스트를 끄지 않는다. |
| `scripts/verify_catalog_cleanup.py` | 대표 대화상자 4개가 여전히 존재하는 ID인지 확인 |
| `CLAUDE.md`, `docs/development.md` | 제품 수 422→432 |
| `CHANGELOG.md` | 맨 위에 2026-11-?? 한국어 요약 |

## 3. 검증

```powershell
python scripts/build_site.py
npm run lint:fix; npm run format; npm run check   # 두 번 실행해 변경 없어야 함
npm run verify                                   # verify_site.py 12단계 포함
```

완료 기준:
- `npm run verify` 전체 통과. 로그 위치는 `production_artifacts/site-verification/`이다.
- 기존 422개 제품의 ID·사양 값 불변. `fl-1191`, `fp-119`는 category만 변경된다. 비교 스크립트로 확인하고 결과를 PR 본문에 적는다.
- 홈 용도 카드 7개가 각각 올바른 필터 화면으로 이동한다.
- 제품 찾기 첫 화면에서 Biocle 5종, Biocoat 신규 7종, 주력 안료가 각 분류의 맨 앞에 보인다.
- 빌드를 두 번 실행해 결과가 바이트 단위로 같다(`test_repeat_build_is_byte_identical`).

## 4. 작업 단위 제안 (PR 3개)

1. 데이터: 2-1, 2-2와 관련 테스트·문서 갱신
2. 홈 용도 카드: 2-4
3. 회사 소개: 2-5와 CHANGELOG 정리

PR마다 `npm run verify`를 통과시킨다. 운영 배포는 하지 않는다.

---

## 부록 A. Biocle 컴프레서 라인업 (출처: Chemizone_Biocle Catalog for Compressor_2.pptx)

### A-1. 신규 `biocle-340`

- grade: `BIOCLE - 340` (기존 표기 `BIOCLE - 341` 형식을 따름)
- name: 무수세 세척 라인 전용 유기 알칼리 세척제
- 소개: BIOCLE-340은 수세 공정(Rinse Step)을 생략하는 무수세 세척 라인에 특화된 유기 알칼리 탈지 세정제입니다. 대우 컴프레셔 라인에 장기간 공급 중인 품질이 검증된 제품으로, 탈지 후 금속 표면에 얼룩을 남기지 않아 용수 비용과 폐수를 대폭 줄여줍니다.
- 핵심 특성
  1. 잔류물 제로 유기 알칼리: 무기염이 없는 특수 유기 알칼리 포뮬러로, 수세 공정 없이 건조시켜도 백화 현상이나 얼룩이 없습니다.
  2. 금속 강력 세정 및 윤활성 제공: 주철 및 동합금 등 금속 재질 컴프레서 부품의 유분과 절삭 가공유를 안정적으로 탈지합니다.
  3. 에너지 절감형 세정력: 저온에서도 양호한 세정력을 나타내며, 50~65℃ 승온 시 난세정 유분에 대한 세정 성능을 발휘합니다.
- specs: `{"적용 공정": "Spray", "외관": "무색 투명 액체", "pH (1%)": "10.7 ± 0.5", "비중 (25°C)": "1.02 ± 0.05", "권장 농도": "2 ~ 5%", "권장 사용 온도": "50~65℃"}`

### A-2. 기존 4종 (설명 보강용, 사양 차이는 D1에 따라 확인 대기)

| ID | 카탈로그 소개(요지) | 사이트 사양 | 카탈로그 사양 |
|---|---|---|---|
| biocle-63sb | SUS·동 소재 컴프레서 부품용 스프레이 알칼리 탈지제. 대우 컴프레셔 장기 공급. 고압 분사 시 기포 제어 | 외관 투명한액체, 사용온도 40~60℃, 비중 없음 | 외관 미황색 투명 액체, 비중 1.05 ± 0.05, 권장 사용 온도 50~70℃ |
| biocle-20ld | 초음파 전용 액상 알칼리 세정제. 삼성전자 등 컴프레서 정밀 부품 라인 10년 이상 공급 | pH 13.7±0.5, 비중 1.13, 사용온도 50~65℃ | pH(1%) 12.0 ± 0.5, 비중 1.14 ± 0.05, 50~70℃ |
| biocle-842ld | 알루미늄·경금속 컴프레서 부품용 침지·초음파 겸용 탈지제. 삼성전자 양산 라인 사용. 세정 후 나트륨 Free | pH 9.5±0.5, 비중 1.10, 50~80℃ | 동일 (pH(1%) 9.5 ± 0.5, 1.10 ± 0.05, 50~80℃) |
| biocle-878nr | 스프레이 전용 수용성 알칼리 방청제. 삼성전자 등 장기 공급. 건조 후 백화·얼룩 없음, 냉동기유 상용성 | pH(1%) 11~12, 사용온도 50~60℃ | pH(1%) 11.5 ± 0.5, 비중 1.02 ± 0.01, 50~65℃ |

핵심 특성 3항목(설명 보강에 사용):
- **63SB:** ① 고압 스프레이 저거품 포뮬러: 연속 분사 시 거품 트러블과 노즐 막힘·압력 감소 차단 ② 난세정 오일 제거: 열처리유·소성가공유·금속 가공유를 신속히 유화 분해 ③ 방청제 연계: Biocle-878NR과 연계 사용으로 탈지·방청 시너지
- **20LD:** ① 초음파 캐비테이션 침투: 미세 내부 유로 오염 정밀 세정 ② 소재 안정성: 표면 변색·에칭 손상 없음 ③ 저농도 고효율·수지 세정: 플라스틱 부품 세정 가능, 이종 재질 복합 부품 적용
- **842LD:** ① 경금속 완벽 보호: 알루미늄 표면 얼룩·에칭·변색 없음 ② 세정 후 나트륨 Free: 잔류세제로 인한 후공정 영향 없음 ③ 고착 오염물 가온 세정력: 50~80℃에서 경화 유분·Light Grease·Wax 분해
- **878NR:** ① 얼룩 없는 투명 초박막 피막: 세정 없이 즉시 후공정 투입 ② 이종 금속 동시 처리 안정성: 알루미늄·비철금속이 섞여도 변색·부식 없음 ③ 냉동기유 호환성: 슬러지·침전물 생성 방지

공통 문구: "유해화학물질 미함유 친환경 수용성 제품"

## 부록 B. Biocoat 신규 7종 (출처: Chemizone Biocoat Functional Coating Solutions_KR.pdf)

공통: 알루미늄 열교환기용 수계 도료. 실리카 미함유 유기 타입으로 핀 프레스 금형 마모를 줄이고, VOC를 최소화한다. RTR = Roll to Roll Coating.

| id | grade | name(한 줄) | specs |
|---|---|---|---|
| biocoat-5608g | Biocoat-5608G | LG전자 Gold Fin 공급으로 검증된 표준 내식·친수 코팅제 | 코팅 시스템: 2-Coat RTR / 구성: 상도 Biocoat-Top 5608G 친수층, 하도 Biocoat-Primer 5608G 내식층 / 적용 부위: 에어컨 실외기 열교환기 (Fin / Tube) / 내식성: SST 2,000h+ / 컬러: 골드 |
| biocoat-5800 | Biocoat-5800 Series | 장기 친수성 향상 & 멀티 컬러의 실외·실내 겸용 도료 | 2-Coat RTR / 상도 Biocoat-Top 5800 친수층, 하도 Biocoat-Primer 5800 내식층 / 에어컨 실외기 & 실내기 열교환기 전 부품 / 골드 · 그린 · 블루 · 블랙 |
| biocoat-3308w | Biocoat-3308W | 공정 단축 & 원가 절감을 위한 1-Coat 실내기 전용 수계 도료 | 1-Coat RTR / 단일 도막: 내식·친수 기능층, 프라이머 불필요 / 에어컨 실내기 열교환기 전용 / 유백색 (Off-White) |
| biocoat-6000 | Biocoat-6000 Series | 항균 & 탈취 듀얼 케어 기능성 컬러 도료 | 2-Coat RTR / 상도 Biocoat-Top 6000 친수층, 하도 Biocoat-Primer 6000 내식층 / 프리미엄 에어컨 실내기 & 실외기 열교환기 / 항균 99.9% / 골드 · 그린 · 블루 · 블랙 |
| biocoat-6100 | Biocoat-6100 Series | 물튀김(Water Carrying) 방지 & 내오염 특화 도료 | 2-Coat RTR / 상도 Biocoat-Top 6100 친수층, 하도 Biocoat-Primer 6100 내식층 / 프리미엄 에어컨 실내기 & 실외기 열교환기 / 항균 99.9% / 골드 · 그린 · 블루 · 블랙 |
| biocoat-3308d | Biocoat-3308D | MCC(Micro Channel Condenser) 전용 유무기 하이브리드 고내식 코팅제 | 1-Coat Dipping / 단일 도막: 유무기 하이브리드 고내식 초박막층 / 에어컨 실외기 마이크로채널 콘덴서(MCC) / 타입: 유무기 복합 하이브리드 1-Coat |
| biocoat-1300d | Biocoat-1300D | 마이크로채널 에바포레이터(MCE) 전용 고친수 코팅제 | 1-Coat Dipping / 단일 도막: 유무기 하이브리드 고친수 초박막층 / 에어컨 실내기 마이크로채널 에바포레이터(MCE) / 타입: 유무기 복합 하이브리드 1-Coat |

specs 키는 `코팅 시스템`, `구성`, `적용 부위`, `컬러`(있을 때), `내식성`/`항균`/`타입`(있을 때)으로 통일한다.

소개·핵심 특성 원문:
- **5608G:** 글로벌 가전 브랜드(LG전자) 실외기 열교환기에 적용되어 우수한 내식성과 품질 안정성이 검증된 수계 2-Coat 타입의 표준 열경화성 내식/친수 도료입니다. ① 필드 검증 신뢰성: 10년 이상 대량 양산 및 장기 신뢰성 확보 ② 우수한 기본 내식성: 가혹한 외부 환경 및 염해 조건에서 알루미늄 부식 차단 (SST 2,000h+) ③ 공정 친화성 및 친환경 수계 시스템: 실리카 미함유 유기 타입으로 핀 프레스 금형 마모 극소화, VOC 최소화
- **5800:** 기존 5608G 대비 내식 성능은 유지하며 친수 지속성을 대폭 개선하여 실외기부터 실내기까지 적용 가능한 프리미엄 2-Coat 도료입니다. ① 장기 친수 유지력: 장기 운전 조건에서도 친수 도막 유지 ② 브랜드 맞춤 컬러링: 골드·그린·블루·블랙 등 고객사 맞춤 색상 ③ 범용성: 내식성과 항균성 동시 보유, 실외기·실내기 통합 적용으로 재고 관리 효율화
- **3308W:** 별도의 프라이머(하도) 없이 1회 코팅만으로 필요한 친수 성능을 구현하는 유백색 1-Coat 코팅제로 실내기 열교환기에 적합합니다. ① 원가 절감: 2-Coat 대비 코팅·경화 공정 1회 단축 ② 실내기 최적화 외관: 유백색 도막 ③ 우수한 친수성: 단일 도막으로도 응축수를 매끄럽게 배출
- **6000:** 나노 코팅 기술로 항균 성능(99.9%)과 함께 에어컨 가동 시 발생하는 악취를 잡아주는 탈취 기능이 특화된 고급형 2-Coat 도료입니다. ① 나노 기술 기반 항균 & 탈취: 세균 번식 99.9% 억제, 냄새 유발 물질 흡착·분해 ② 검증된 고내식 하도 + 친수 복합 시스템 ③ 전천후 적용성: 실내·실외기 모두 적용, 다양한 컬러
- **6100:** 표면장력 제어로 에어컨 고속 운전 시 발생하는 물방울 튀김 현상을 해결하고 방오(Anti-Fouling) 성능을 극대화한 고급 라인입니다. ① Water Carrying 차단: 응축수가 바람에 흩날리거나 튀는 현상 저하 ② 강력한 내오염: 먼지·유분·대기 오염 물질 고착 방지 ③ 99.9% 항균 성능
- **3308D:** 실외기용 MCC 표면에 유무기 복합 하이브리드 도막을 형성하는 1-Coat 고내식 코팅제입니다. 롤코팅으로 대응하기 어려운 MCC 구조에 디핑 공정으로 균일한 초박막을 형성합니다. ① 고내식 성능 ② 초박막 코팅: 열교환 효율 저하 최소화 ③ 디핑 공정 대응: 복잡한 채널·핀 구조 내부까지 코팅
- **1300D:** 실내기용 MCE에 고친수 기능을 부여하는 유무기 복합 하이브리드 1-Coat 코팅제입니다. 고친수 성능과 함께 기본적인 내식 성능도 일부 확보했습니다. ① 고친수 성능: 응축수를 빠르게 배출해 열교환 효율 유지, 소음·냄새 방지 ② 내식성 겸비 ③ 초박막 디핑 1-Coat

## 부록 C. 이차전지 소재 (출처: ChemizoneXHSC_Product Catalog for Battery.pptx)

공통 소개 문구: 케미존은 Jiangsu HSC New Energy Materials의 한국 공식 대리점(Official Agent)입니다. TDS·MSDS·CoA는 문의 시 제공합니다.

| id | grade | name | specs |
|---|---|---|---|
| vc-vinylene-carbonate | VC (Vinylene Carbonate) | SEI 피막 형성으로 수명과 효율을 개선하는 대표 전해액 첨가제 | 화학식: C3H2O3 / CAS No.: 872-36-6 / 양산 단계: 양산 / 제조사: Jiangsu HSC New Energy Materials / 규격: 국가 표준 주도 규격 |
| fec-fluoroethylene-carbonate | FEC (Fluoroethylene Carbonate) | 고전압 및 실리콘 음극용 고성능 피막 형성 첨가제 | 화학식: C3H3FO3 / CAS No.: 114435-02-8 / 양산 단계: 양산 / 제조사: Jiangsu HSC New Energy Materials / 규격: 산업 표준 주도 규격 |

분류 설명과 홈 카드에는 "양극 바인더·슬러리(자사)"와 "음극 소재 개발 중"을 문구로만 넣는다. 자사 바인더·슬러리 제품 자료가 들어오면 그때 제품으로 등록한다.
