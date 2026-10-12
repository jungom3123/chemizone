# 개발·빌드·검증 안내

## 설치와 실행

Python 3.10 이상과 Node.js 18 이상이 필요합니다. 프로젝트 루트에서 실행합니다.

```powershell
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/build_site.py
python scripts/verify_site.py
```

관리자는 `start-admin.cmd`, ZIP은 `export-site.cmd`로 실행합니다. 정적 화면만 확인할 때는 `python -m http.server 8000 --bind 127.0.0.1 --directory web_build` 후 `http://127.0.0.1:8000`을 엽니다. 상세 JSON을 불러오므로 HTML을 파일로 직접 열지 않습니다.

## 수정할 원본

- 블로그: `content/blog/blog-*.json`, 상세 디자인: `templates/blog-post.html`
- 제품과 사양: `content/catalog/products.json`. 기존 제품 ID와 서로 다른 동일 등급 제품을 보존합니다.
- 연구개발: `content/research/page.json`
- 고정 페이지: `templates/pages/*.html`, 공통 메뉴·푸터: `templates/partials/`
- 공통 스타일과 동작: `web_build/css/style.css`, `web_build/js/app.js`
- 제품 검색: `web_build/js/catalog-search.js`(매칭·정렬·페이지), `web_build/js/catalog.js`(화면·URL·상세)

공개 HTML, Markdown, sitemap, products_data.js, products-details.json은 생성 결과입니다. 직접 수정하면 다음 빌드에서 덮어씁니다. 관리자에서 사용하는 요소 ID는 변경 시 관리자 회귀 검증을 함께 수행합니다.

## 안전한 빌드와 내보내기

`build_site.py`가 전체 입력 검증, 임시 폴더 생성, 생성 결과 검사, 공개 폴더 교체를 담당합니다. 기존 build_blog.py build, build_product_catalog.py, build_research.py, build_llm_resources.py 명령도 이 진입점으로 연결됩니다. 도메인 변경이 승인된 경우에만 `--site-url https://승인된주소`를 사용합니다.

관리자 저장·빌드·ZIP은 같은 OS 프로세스 잠금을 사용합니다. 겹친 요청은 완료 후 재시도 안내로 거절됩니다. ZIP 내보내기는 공개 폴더·ZIP·manifest를 모두 임시로 생성·검증한 뒤 한 교체 기록으로 반영합니다. 생성/검증 실패는 이전 파일을 그대로 유지하고, 교체 실패는 이전 파일을 복구합니다.

중단 기록은 `production_artifacts/publication.json`, 교체 전 사본은 `production_artifacts/builds/`에 있습니다. 다음 빌드·저장·내보내기가 잠금을 얻으면 미완료 교체를 먼저 복구합니다. 미완료 기록이 있을 때 이 폴더나 사본을 먼저 삭제하지 마세요. 게시 확정 후 사본 정리만 실패하면 게시 성공을 유지하고 다음 실행에서 정리를 재시도합니다. 파일을 잡고 있는 프로그램 때문에 복구가 실패하면 해당 프로그램을 닫고 같은 명령을 다시 실행합니다. 관리자의 콘텐츠 백업·충돌 검사도 유지됩니다.

ZIP에는 지연 로딩용 공개 JSON을 포함합니다. 업로드 시 HTML·JS·JSON을 같은 빌드 버전으로 함께 반영합니다. 원격 파일 삭제나 운영 배포는 이 도구가 자동 수행하지 않습니다.

## 검색과 주소 규칙

정규화는 검색 인덱스에만 적용합니다. NFKC, 소문자 변환, 공백·하이픈 제거로 `BIOCLE341`, `BIOCLE 341`, `BIOCLE-341`이 일치합니다. 자동완성은 한 글자 이상, 현재 분류·태그 안에서 최대 8개이며 정확/접두/부분 일치 순입니다. 후보 선택은 등급명을 채우고 결과 1페이지를 보여줍니다.

주소 매개변수는 `q`, `category`, `subcategory`, `tag`, `page`, `product`입니다. 첫 입력은 직전 확정 상태를 보존한 편집 항목을 만들고, 이어지는 입력은 그 항목을 갱신합니다. Enter·후보 선택은 편집 항목을 확정합니다. 분류·페이지·상세 이동과 뒤로/앞으로도 같은 상태를 복원합니다. 직접 연 상세를 닫으면 product만 제거합니다.

페이지당 24개이며 JS가 꺼지면 422개 전체 정적 목록과 문의 링크가 남습니다. 상세 사양은 첫 상세 열기에 한 번 불러오고 메모리에 재사용합니다. 실패하면 재시도하며, 닫았거나 다른 제품을 고른 뒤 도착한 응답은 버립니다. JS·JSON·CSS에는 내용에 따른 버전 해시를 붙입니다.

## 검증

`python scripts/verify_site.py`는 임시 복사본과 임의 포트 서버에서 빌드 실패/복구, 순수 검색, 기존 분류·블로그·관리자·문의·카탈로그·검색 자료, 브라우저 흐름, ZIP 검사를 순서대로 실행합니다. 원본과 공개 출력의 파일 집합·해시가 유지되는지 확인하고 서버·임시 복사본을 정리합니다. 실행 중 원본 파일을 편집하지 마세요. 로그와 결과는 `production_artifacts/site-verification/`에 남습니다.

브라우저 검증은 1440·390·320px, 한글 조합 이벤트, 실제 터치 입력, 키보드, 복사, URL 복원, 지연 응답·재시도, JavaScript 비활성화를 포함합니다. `scripts/verify_ui.py`는 공개 13개 페이지의 가로 넘침·활성 메뉴·주 버튼 개수·글 목차 이동·모바일 메뉴와 문의 안내 위치를 검사하며 전체 검증에도 포함됩니다. 실제 보조기기 음성 출력과 운영 호스팅 전송 환경은 별도 확인 대상입니다.

동일 환경의 변경 전후 측정:

```powershell
python scripts/measure_catalog.py --baseline 이전산출물폴더 --output production_artifacts/performance.json
```

이 측정은 localhost·압축 없음·외부 자산 제외 조건에서 초기 응답 본문 바이트와 입력 이벤트부터 동기 레이아웃까지의 시간을 비교합니다. 운영 CDN의 전송량이나 실사용자의 전체 입력 지연으로 해석하지 않습니다.
