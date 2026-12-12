# 개발·빌드·검증 안내

## 설치와 실행

Python 3.10 이상과 Node.js 22.18 이상이 필요합니다. 프로젝트 루트에서 실행합니다.

```powershell
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
npm ci
python scripts/build_site.py
npm run verify
```

ZIP은 `export-site.cmd`로 실행합니다. 로컬 관리자 화면은 2026-12-09에 없앴습니다. 콘텐츠는 `content/`의 JSON을 고친 뒤 빌드합니다. 정적 화면만 확인할 때는 `python -m http.server 8000 --bind 127.0.0.1 --directory web_build` 후 `http://127.0.0.1:8000`을 엽니다. 상세 JSON을 불러오므로 HTML을 파일로 직접 열지 않습니다.

## 수정할 원본

- 블로그: `content/blog/blog-*.json`, 상세 디자인: `templates/blog-post.html`
- 제품과 사양: `content/catalog/products.json`. 기존 제품 ID와 서로 다른 동일 등급 제품을 보존합니다.
- 연구개발: `content/research/page.json`
- 고정 페이지: `templates/pages/*.html`, 공통 메뉴·푸터: `templates/partials/`
- 공통 스타일과 동작: `web_build/css/style.css`, `web_build/js/app.js`
- 제품 검색: `web_build/js/catalog-search.js`(매칭·정렬·페이지), `web_build/js/catalog.js`(화면·URL·상세)

공개 HTML, Markdown, sitemap, products_data.js, products-details.json은 생성 결과입니다. 직접 수정하면 다음 빌드에서 덮어씁니다.

## 안전한 빌드와 내보내기

`build_site.py`가 전체 입력 검증, 임시 폴더 생성, 생성 결과 검사, 공개 폴더 교체를 담당합니다. 기존 build_blog.py build, build_product_catalog.py, build_research.py, build_llm_resources.py 명령도 이 진입점으로 연결됩니다. 도메인 변경이 승인된 경우에만 `--site-url https://승인된주소`를 사용합니다.

빌드·ZIP은 같은 OS 프로세스 잠금을 사용합니다. 겹친 요청은 완료 후 재시도 안내로 거절됩니다. ZIP 내보내기는 공개 폴더·ZIP·manifest를 모두 임시로 생성·검증한 뒤 한 교체 기록으로 반영합니다. 생성/검증 실패는 이전 파일을 그대로 유지하고, 교체 실패는 이전 파일을 복구합니다.

중단 기록은 `production_artifacts/publication.json`, 교체 전 사본은 `production_artifacts/builds/`에 있습니다. 다음 빌드·내보내기가 잠금을 얻으면 미완료 교체를 먼저 복구합니다. 미완료 기록이 있을 때 이 폴더나 사본을 먼저 삭제하지 마세요. 게시 확정 후 사본 정리만 실패하면 게시 성공을 유지하고 다음 실행에서 정리를 재시도합니다. 파일을 잡고 있는 프로그램 때문에 복구가 실패하면 해당 프로그램을 닫고 같은 명령을 다시 실행합니다.

ZIP에는 지연 로딩용 공개 JSON을 포함합니다. 업로드 시 HTML·JS·JSON을 같은 빌드 버전으로 함께 반영합니다. 원격 파일 삭제나 운영 배포는 이 도구가 자동 수행하지 않습니다. `admin/`·`scripts/`·`content/`·`templates/`·`production_artifacts/` 경로나 `.py` 파일이 ZIP에 들어가면 내보내기가 중단됩니다.

생성기는 운영체제와 관계없이 LF 줄바꿈으로 파일을 씁니다. `.gitattributes`가 `web_build/`를 LF로 고정하므로 작업 폴더·커밋·배포본의 바이트와 `?v=` 해시가 같습니다. Windows에서 CRLF로 체크아웃된 예전 사본이면 해시가 배포본과 달라지니 다시 체크아웃하거나 빌드합니다.

## 배포 후 점검

배포를 마친 뒤 공개 주소에서 읽기 전용으로 점검합니다. 실패 항목이 있으면 종료 코드 1입니다.

```powershell
# 운영 Cloudflare Pages(2026-12-12 Netlify에서 옮김): 검색용 주소는 아직 빌드 기본값(www.chemizone.co.kr)을 가리킴
# Pages가 .html 주소를 확장자 없는 주소로 308 리다이렉트하는데 점검 스크립트가 이를 따라가지 않아 페이지 검사가 FAIL로 나옴
python scripts/check_deployed_site.py https://chemizone.pages.dev --canonical-origin http://www.chemizone.co.kr
# 정식 도메인 연결 후: 사이트맵·canonical이 공개 주소와 같아야 함
python scripts/check_deployed_site.py https://승인된주소
```

검사 항목: robots.txt·sitemap.xml·llms.txt·rnd.html·Markdown·파비콘·OG 이미지 응답과 Markdown 형식, robots.txt의 Sitemap 주소, 사이트맵 각 주소의 HTTP 200·canonical·noindex 메타와 X-Robots-Tag, HTML이 가리키는 CSS·JS·SVG·상세 JSON의 `?v=` 해시와 실제 내용 일치, 관리자·원본 경로 비공개. 모바일 실기기 흐름, 링크 미리보기, 테스트 문의 도착은 스크립트가 목록만 출력하므로 직접 확인합니다. 결과는 Notion 칸반의 "배포 후 운영 점검" 카드에 기록합니다.

## 검색과 주소 규칙

정규화는 검색 인덱스에만 적용합니다. NFKC, 소문자 변환, 공백·하이픈 제거로 `BIOCLE341`, `BIOCLE 341`, `BIOCLE-341`이 일치합니다. 자동완성은 한 글자 이상, 현재 분류·태그 안에서 최대 8개이며 정확/접두/부분 일치 순입니다. 후보 선택은 등급명을 채우고 결과 1페이지를 보여줍니다.

주소 매개변수는 `q`, `category`, `color`, `series`, `process`, `tag`, `page`, `product`입니다. `subcategory`는 예전 주소를 새 분류로 옮기는 데만 쓰입니다. 첫 입력은 직전 확정 상태를 보존한 편집 항목을 만들고, 이어지는 입력은 그 항목을 갱신합니다. Enter·후보 선택은 편집 항목을 확정합니다. 분류·페이지·상세 이동과 뒤로/앞으로도 같은 상태를 복원합니다. 직접 연 상세를 닫으면 product만 제거합니다.

페이지당 24개이며 JS가 꺼지면 413개 전체 정적 표와 문의 링크가 남습니다. 상세 사양은 첫 상세 열기에 한 번 불러오고 메모리에 재사용합니다. 실패하면 재시도하며, 닫았거나 다른 제품을 고른 뒤 도착한 응답은 버립니다. JS·JSON·CSS에는 내용에 따른 버전 해시를 붙입니다.

## 제품 분류 원본

- 제품 정보와 색상 견본(`swatches`: 이름과 `#RRGGBB` 색 값, 4개까지)은 `content/catalog/products.json`을 직접 고친 뒤 빌드해서 바꿉니다. 분류와 필터 정의는 `categories.json`에 있습니다.
- `scripts/classify_catalog.py`는 이번 분류 작업에 쓴 일회성 도구입니다. 이후의 원본은 `products.json`이며 이 스크립트를 다시 돌리지 않습니다.
- `node scripts/compare_catalog_source.cjs <git 참조>`는 기준 참조(보통 `main`)와 비교해 남은 제품의 기존 필드가 그대로인지, 합쳐서 없어진 레코드의 사양이 합친 제품에 모두 있는지 검사하고 버린 값을 예외로 찍습니다.
- `content/catalog/product-aliases.json`은 합쳐서 없어진 제품 ID(25개)를 합친 제품(18개)으로 연결하는 별칭 파일입니다. 이전 주소와 블로그 링크가 이 파일로 열립니다.
- 레코드의 `formerGrades`(합치기 전 등급명)는 검색에만 쓰이고 화면에는 나오지 않습니다.

## 검증

`npm run verify`는 JavaScript 린트·포맷·구문 검사, 검색·분류 회귀 검사와 아래 사이트 전체 검증을 실행합니다. 빠른 정적 검사는 `npm run check`, JavaScript 회귀 검사만 실행할 때는 `npm test`를 사용합니다. 애플리케이션은 JavaScript이므로 별도 TypeScript 타입 검사 설정은 없으며, `check:syntax`는 구문 검사입니다.

### Anti-slop와 포맷

`tools/oxlint/anti-slop/`에 복사한 플러그인을 `.oxlintrc.json`에서 등록합니다. 일반 규칙 18개와 `oxc/no-accumulating-spread`를 모두 오류로 처리하며, 경고도 `--deny-warnings`로 검증을 실패시킵니다. `oxlint`와 `@oxlint/plugins`는 `1.87.0`으로 함께 고정했습니다. 갱신할 때도 두 패키지를 같은 버전으로 유지합니다.

설치된 에이전트 도구·Netlify 내부 자료·임시 산출물·플러그인 자체는 검사에서 제외합니다. `web_build/js/products_data.js`는 린트 대상에 포함하되 압축된 생성 데이터이므로 Prettier 대상에서는 제외합니다. 이 파일의 공백과 브라우저 전역 선언은 `scripts/build_product_catalog.py`에서 생성하므로 결과 파일만 직접 수정하지 않습니다. 여러 브라우저 스크립트가 공유하는 함수·데이터는 `globalThis`에 명시적으로 공개합니다. Oxlint는 ESLint의 `/* exported ... */` 주석을 지원하지 않으므로 실제 전역 연결로 사용 관계를 표시합니다.

수정 순서는 `npm run lint:fix` → `npm run format` → `npm run check`입니다. 같은 자동 수정·포맷을 한 번 더 실행해 변경이 없는지 확인합니다. 규칙을 끄거나 무시 주석으로 오류를 숨기지 않습니다. `no-array-filter-map`은 배열로 확인되는 수신자만 검사하므로 모든 반복 순회를 탐지하는 것은 아닙니다.

플러그인 원본 저장소와 커밋은 제공된 스킬에서 확인되지 않았습니다. [설치 출처](../tools/oxlint/anti-slop/UPSTREAM.md)에 이 한계와 Git 최초 설치 커밋으로 복구할 수 있는 원본 스냅샷·파일별 SHA-256을 기록했습니다. TypeScript 플러그인 실행 환경은 [Oxlint 설정 안내](https://oxc.rs/docs/guide/usage/linter/config)를 참고합니다.

### 사이트 전체 검증

`python scripts/verify_site.py`는 임시 복사본과 임의 포트 서버에서 빌드 실패/복구, 순수 검색, 기존 분류·블로그·문의·카탈로그·검색 자료, 브라우저 흐름, ZIP 검사를 순서대로 실행합니다. 원본과 공개 출력의 파일 집합·해시가 유지되는지 확인하고 서버·임시 복사본을 정리합니다. 실행 중 원본 파일을 편집하지 마세요. 로그와 결과는 `production_artifacts/site-verification/`에 남습니다.

브라우저 검증은 1440·390·320px, 한글 조합 이벤트, 실제 터치 입력, 키보드, 복사, URL 복원, 지연 응답·재시도, JavaScript 비활성화를 포함합니다. `scripts/verify_ui.py`는 공개 14개 페이지와 404의 가로 넘침·활성 메뉴·브레드크럼·모바일 하단 문의 버튼·주 버튼 개수·글 목차 이동·모바일 메뉴와 문의 안내 위치를 검사하며 전체 검증에도 포함됩니다. 실제 보조기기 음성 출력과 운영 호스팅 전송 환경은 별도 확인 대상입니다.

동일 환경의 변경 전후 측정:

```powershell
python scripts/measure_catalog.py --baseline 이전산출물폴더 --output production_artifacts/performance.json
```

이 측정은 localhost·압축 없음·외부 자산 제외 조건에서 초기 응답 본문 바이트와 입력 이벤트부터 동기 레이아웃까지의 시간을 비교합니다. 운영 CDN의 전송량이나 실사용자의 전체 입력 지연으로 해석하지 않습니다.
