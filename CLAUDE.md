# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트 개요

주식회사 케미존(Chemizone) 기업 홈페이지. 정적 HTML 사이트를 Python 생성기로 빌드하고, 로컬 Python 관리자(CMS)로 콘텐츠를 편집한다. 프레임워크·번들러 없음. 공개 페이지 14개(고정 7 + 기술 글 7, 사이트맵 제외 404 별도), 제품 438개.

- 저장소: `github.com/jungom3123/chemizone`. 작업 이력은 Notion `바이브 코딩` DB의 "케미존 홈페이지" 페이지와 `CHANGELOG.md`에 기록한다.
- 운영: Netlify `chemizone.netlify.app`. main에 푸시해 `web_build`가 바뀌면 자동 배포된다(따로 CLI 배포하지 않는다). Netlify 사용량이 소진되면 푸시해도 반영되지 않는다. 정식 도메인·문의 접수 방식은 미확정이며 canonical은 아직 `http://www.chemizone.co.kr`를 가리킨다. DNS·canonical을 임의로 바꾸지 않는다.
- 이 PC의 `.git`은 다른 계정(CodexSandboxOffline) 소유라 전역 git 설정에 `safe.directory`로 등록해 두었다. `dubious ownership` 오류가 다시 나면 `git config --global --add safe.directory "C:/Users/Administrator/Desktop/c/케미존 홈페이지"`를 실행한다.

## 자주 쓰는 명령

Python 3.10+, Node 22.18+. 프로젝트 루트에서 실행한다.

```powershell
python -m pip install -r requirements-dev.txt   # beautifulsoup4, playwright
python -m playwright install chromium
npm ci

python scripts/build_site.py                    # 전체 빌드(원본 검증 → 임시 생성 → 검사 → web_build 교체)
python scripts/build_site.py --site-url https://승인된주소   # 도메인 변경이 승인된 경우에만

npm run verify        # lint + format:check + check:syntax + npm test + python scripts/verify_site.py
npm run check         # 정적 검사만 (lint, format:check, check:syntax)
npm test              # node scripts/test_catalog_search.cjs && node scripts/verify_category_model.cjs
npm run lint:fix && npm run format && npm run check   # 자동 수정 순서. 두 번 실행해 변경이 없어야 함

python scripts/verify_site.py   # 임시 복사본 + 임의 포트 서버에서 12단계 전체 검증
python scripts/verify_ui.py     # 15페이지(404 포함) × 1440/390/320px UI만 검사
python scripts/test_build_site.py   # 빌드 실패/복구 회귀 14개 (unittest)
python -m unittest scripts.test_build_site.BuildPublicationTests.test_repeat_build_is_byte_identical   # 단일 테스트

python -m http.server 8000 --bind 127.0.0.1 --directory web_build   # 정적 미리보기. 파일로 직접 열지 말 것(상세 JSON 로딩)
python scripts/check_deployed_site.py https://chemizone.netlify.app --canonical-origin http://www.chemizone.co.kr   # 배포 후 공개 주소 점검(읽기 전용)
start-admin.cmd            # 관리자: http://127.0.0.1:8765/admin (python scripts/admin_server.py --open, --port)
export-site.cmd            # 카페24 업로드용 ZIP (python scripts/package_cafe24.py)
python redesign-lab/serve.py --open   # 리디자인 비교 랩(로컬 전용) http://127.0.0.1:8770/redesign-lab/ , 썸네일은 python redesign-lab/capture.py
```

`verify_site.py`는 `build_site → test_build_site → test_catalog_search → verify_category_model → verify_blog → verify_admin → verify_contact_form → verify_catalog_cleanup → verify_llm_resources → test_catalog_browser → verify_ui → package_cafe24` 순서로 실행하며, 로그는 `production_artifacts/site-verification/`에 남는다. 실행 중 원본 파일을 편집하지 않는다. 개별 `verify_*.py` 중 일부(`verify_blog.py`, `verify_llm_resources.py`)는 작업 폴더의 출력을 직접 수정하거나 8765 포트 서버를 가정하므로, 단독 실행보다 `verify_site.py`를 쓴다.

## 아키텍처

**원본 → 생성기 → 공개 출력** 한 방향 파이프라인이다. 생성 결과를 직접 고치면 다음 빌드에서 덮어쓴다.

| 수정할 원본 | 생성되는 결과 |
|---|---|
| `content/blog/blog-*.json` (스키마 `post.schema.json`, 추가 필드 금지) | `web_build/blog-*.html`, `blog.html`, 홈 최신 글 3개 |
| `content/catalog/products.json`, `categories.json` | `web_build/js/products_data.js`(검색 요약, 압축), `products-details.json`(상세, 지연 로딩), `products.html` 정적 카드 438개 |
| `content/research/page.json` | `web_build/rnd.html`, `assets/rnd-pipeline-{desktop,mobile}.svg` |
| `templates/pages/*.html`, `templates/partials/{header,footer}.html`, `templates/blog-post.html` | 모든 공개 HTML |
| `web_build/css/style.css`, `web_build/js/{app,catalog,catalog-search}.js` | 직접 편집하는 유일한 web_build 파일 (해시 버전은 빌드가 붙임) |

모든 HTML, `*.html.md`, `catalog/*.md`, `llms.txt`, `sitemap.xml`, `robots.txt`는 생성 결과다.

**빌드 진입점** `scripts/build_site.py`가 `build_blog.py`, `build_product_catalog.py`, `build_research.py`, `build_llm_resources.py`를 순서대로 호출한다. 개별 생성기 명령도 이 진입점으로 연결된다. `site_transaction.py`가 OS 프로세스 잠금, 임시 폴더 생성, 교체 기록(`production_artifacts/publication.json`), 교체 전 사본(`production_artifacts/builds/`), 중단 복구를 담당한다. 관리자 저장·CLI 빌드·ZIP 내보내기가 같은 잠금을 공유하며, 실패 시 이전 파일을 유지하고 다음 실행에서 미완료 교체를 먼저 복구한다. 미완료 기록이 있을 때 이 폴더나 사본을 먼저 삭제하지 않는다.

**브라우저 JS**는 세 파일로 나뉜다. `catalog-search.js`는 순수 함수(정규화·매칭·정렬·페이지, Node 테스트 대상), `catalog.js`는 제품 화면·URL 상태(`q, category, subcategory, tag, page, product`)·상세 모달·지연 로딩, `app.js`는 공통 내비게이션·모바일 메뉴·문의 양식·블로그 필터·목차. 여러 스크립트가 공유하는 함수·데이터는 `globalThis`에 명시적으로 공개한다(Oxlint가 `/* exported */` 주석을 지원하지 않음).

**관리자** `scripts/admin_server.py` + `admin/`은 127.0.0.1에만 바인딩되는 로컬 CMS다. 인증·CSRF/Origin 검사·리비전 충돌(409)·저장 전 백업(`production_artifacts/admin-backups/`)·생성 실패 시 바이트 단위 복구를 서버가 수행한다. 초기 계정은 admin/0000이며 `CHEMIZONE_ADMIN_PASSWORD`로 대체할 수 있다. 관리자 파일과 백업은 배포 ZIP에 포함되지 않는다. 관리자가 참조하는 공개 HTML의 요소 ID를 바꾸면 `verify_admin.py` 회귀를 함께 돌린다.

**배포** `package_cafe24.py`가 `web_build`를 검증 후 ZIP과 manifest로 묶는다. 운영 업로드·원격 파일 삭제는 자동화되어 있지 않다. Netlify는 main의 `web_build` 변경을 자동 배포하므로 main 푸시가 곧 운영 반영이다. 배포 커밋은 Notion 페이지에 기록한다.

`production_artifacts/`는 git 제외이며 검증 로그·백업·ZIP·감사 자료가 모인다. `.netlify/`, `research-2026-09-07/`(사업 조사 메모), 루트 `debug.log`는 빌드와 무관한 로컬 전용 파일로 git에서 제외한다.

`web_build/`는 `.gitattributes`로 LF 고정이고 생성기도 `newline='
'`으로 쓴다. `?v=` 해시가 바이트 기준이므로 새 생성 코드도 LF로 써야 배포본과 해시가 맞는다.

## 코드 규칙

- Oxlint `anti-slop` 플러그인 18개 규칙 + `oxc/no-accumulating-spread`를 오류로, 경고도 `--deny-warnings`로 실패시킨다. 규칙을 끄거나 무시 주석으로 숨기지 않는다. 플러그인 원본은 `tools/oxlint/anti-slop/`에 바이트 그대로 보존(`.gitattributes -text`)하고 수정하지 않는다.
- Prettier: 작은따옴표, 들여쓰기 4칸, 120자, LF, trailing comma 없음. 대상은 `admin/*.js`, `web_build/js/{app,catalog,catalog-search}.js`, `scripts/*.cjs`. `products_data.js`는 린트 대상이지만 생성 파일이라 Prettier 제외.
- `oxlint`와 `@oxlint/plugins`는 같은 버전(1.87.0)으로 함께 올린다.
- 제품 데이터: 기존 제품 ID, 원본 사양 값, CAS·C.I. 표기를 보존한다. 같은 등급이라도 사양이 다르면 합치지 않는다. 혼합물에 CAS가 없는 것은 오류가 아니다. 빈 사양 표는 화면에 출력하지 않는다.
- 블로그: 작성자·기관 정보를 저장·출력하지 않는다. 출처에 내부 경로를 적지 않는다(생성기가 중단함). 공개 글을 draft로 바꾸면 비공개로 전환되어 다음 빌드가 생성 파일·목록·사이트맵에서 뺀다. 호스팅에 이미 올린 원격 파일은 수동으로 삭제한다.
- 기존 콘텐츠를 테스트용으로 파괴하지 않는다. 임시 항목을 만들고 검수 후 삭제한다. 검증은 임시 복사본에서 한다.
- 완료 판단은 자동 검증과 실제 브라우저 결과를 따른다. 실제 문의 전송·운영 배포·DNS 변경은 승인 없이 하지 않는다.

## UI 규칙 (DESIGN.md 상단 "Chemizone UI rules" 요약)

- 방문 동선은 제품 찾기 → 사양 보기 → 이 제품 문의하기. 메뉴·제목·버튼 문구는 동작 중심 한국어.
- 페이지와 활성 대화상자마다 채워진 주 버튼은 최대 1개. 보조 동작은 텍스트 링크, 선택 상태는 테두리·굵기·색.
- 브랜드 레드 `#C4312D`(hover `#A52825`, 선택 배경 `#FFF3F2`), 검정 글자, 흰색·회색 배경. 아이콘은 같은 색의 불투명·반투명 레이어 듀오톤, 배경 박스 없음. 분리된 카드·그림자·파스텔 타일 금지. 구분선과 여백으로 그룹화.
- 문의 양식은 미리보기만 하고 전송하지 않는다는 안내를 입력 전에 표시한다. 제품 ID·사양·기술 글 본문·출처·주소·개인정보 안내는 줄이지 않는다.
- 14개 공개 경로와 404를 1440·390·320px에서 검증한다(`verify_ui.py`). 템플릿과 생성기가 재빌드 후에도 같은 UI를 재현해야 한다.
- 카카오뱅크 디자인 참고 자료는 `docs/design-reference-kakaobank.md`로 옮겼다. 과거 참고용이며 이 프로젝트의 규칙이 아니다.

## 문서

`docs/development.md`(빌드·검증·복구), `docs/admin/README.md`(관리자 사용), `docs/admin/requirements.md`(EARS 승인 기준), `docs/improvement-review-2026-10-08.md`(개선안 10건과 완료 기준), `docs/ui-refresh-2026-10-12.md`(UI 규칙 결정). 의미 있는 변경은 `CHANGELOG.md` 맨 위에 날짜별 한국어 요약으로 추가한다.
