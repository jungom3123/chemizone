# 기술 블로그 콘텐츠 추가 — 2026-09-21

케미존 기술·구매 담당 독자를 위해 네 편을 추가했다. 각 글은 개념 설명, 공정·평가 기준, 명시적인 가정 사례, 케미존 제품 연결 순서로 구성했다. 기존 세 편은 유지되어 게시 글은 총 일곱 편이다.

| 글 | 원본 | 마무리 제품 연결 |
| --- | --- | --- |
| 금속 표면처리의 흐름: 탈지 세정에서 피막 형성과 도장까지 | `content/blog/blog-metal-surface-treatment.json` | BIOCLE-44SB·7D, BIOCOAT Primer-1080·Top-3080 |
| 코팅 성능을 읽는 6가지 기준: 친수성부터 도막취·항균성까지 | `content/blog/blog-coating-performance.json` | BIOCOAT Primer-1080·3733, Top-3080·3708 |
| MCC·MCE와 코팅 방법의 차이: Dipping·Spray·PCM 선택 가이드 | `content/blog/blog-coating-methods.json` | BIOCOAT의 공개 Roll coat 용도와 적용 검토 |
| 방청유를 발랐는데 왜 녹이 생길까요? 원인과 공정별 방청 선택 | `content/blog/blog-rust-preventive-oils.json` | 수용성 방청제 BIOCLE-87NR·878NR, 세정제 341·42LD |

## 기술 설명과 제품 근거

- MCC와 MCE는 사용자가 확인한 Microchannel Condenser / Microchannel Evaporator이다. Dipping·Spray와 같은 도포 방법으로 분류하지 않았다. PCM은 Pre-Coated Metal과 선도장 생산 흐름으로 설명했다.
- 도막취는 도막에서 발생하거나 기인하는 냄새로 정의했다. 친수성·내식성·냄새·열교환 성능·항균성·색상을 각각 평가하도록 설명했다.
- 제품명·용도·조건은 `content/catalog/products.json`에 대조했다. BIOCOAT의 공개 처리 방법은 Roll coat이다. 확인되지 않은 침지·분사 적합성, MCC/MCE 납품 실적, 항균 수치·효율 향상률을 주장하지 않았다.
- BIOCLE-87NR·878NR은 유성 방청유가 아닌 수용성 공정 방청제로 구분했다. 제품 사양을 모든 환경의 보호 기간 보증으로 표현하지 않았다.
- 사례는 공정 점검을 위한 가정이며 실제 고객 성과나 시험 데이터로 제시하지 않았다.

공개 기술 근거는 본문에서 해당 주장 가까이에 연결했다: [Nippon Paint 전처리](https://www.nipponpaint-surf.com/products/groundwork/), [기능성 피막](https://www.nipponpaint-surf.com/products/functional_film/), [NCCA 공정](https://www.coilcoating.org/process), [ASTM B117-26](https://store.astm.org/b0117-26.html), [ISO 22196](https://www.iso.org/standard/54431.html), [AMPP 부식](https://www.ampp.org/technical-research/what-is-corrosion), [FUCHS 공정 방청](https://www.fuchs.com/us/en/part-2-how-to-keep-your-parts-in-good-condition-with-in-process-corrosion-protection/), [Konica Minolta 색 측정](https://www.konicaminolta.com/instruments/knowledge/color/part3/04.html), [Kaltra 친수 코팅](https://www.kaltra.com/single-post/2022/09/12/hydrophilic-coating-microchannel-coil), [Brinker Dip Coating](https://brinkerlab.unm.edu/assets/publications/2013-publications/dip-coating-brinkerdipcoating2013.pdf), [Nordson 분사 매뉴얼](https://emanuals.nordson.com/finishing/files/Cont-Liq/1601053.pdf).

## 생성과 운영

`python scripts/build_blog.py build`로 기존 파이프라인을 사용했다. 네 HTML/Markdown, 블로그 목록, 홈 최신 세 글, sitemap, llms를 갱신했다. 카테고리·태그·관련 제품 상세·기술 문의 링크를 포함한다. 글 순서는 기존 날짜/slug 정렬 규칙을 따른다.

외부 출처 링크는 `bodyHtml`에 두고 `citationsHtml`에는 문헌명과 내부 카탈로그 링크를 둔다. 기존 validator의 내부 파일경로 감지 정규식이 `https://`의 일부도 감지하기 때문이다. 글에서 공개 원문을 열 수 있도록 유지하면서 게시 스크립트는 수정하지 않았다.

## 확인된 자동 검사

- 신규 네 JSON 스키마 및 원본/HTML/Markdown 전체 본문 일치, 목록7·홈3, 내부 제품ID·링크·sitemap·llms 확인 통과.
- 커밋할 19개 파일을 포함한 staged 전체 트리를 별도 폴더에 추출하고 `scripts/verify_blog.py` 실행: 종료0. 재생성 전후 공개 파일 해시가 모두 같았다.
- verifier의 출력에 하드코딩된 `3 source posts`는 실제 게시글 개수가 아니다. 별도 원본 검사에서 일곱 편을 확인했다.
- 신규 Markdown의 카테고리 줄 끝 두 공백은 기존 생성기가 사용하는 Markdown 줄바꿈이다. 이를 보존하고 나머지 공백 오류를 확인했다.

## 독립 검수·QA 및 전달

별도 세션의 계획 검수, 내용/build 검수와 QA 지시 검수를 거쳐 독립 QA-001~004가 통과했다. 공개 자료 HTTP 200 및 파일 일치 22건, Markdown 19개, 내부 콘텐츠 링크 605개, 제품 422개, canonical/sitemap 13페이지를 확인했다. LLM verifier의 정적 접두부만 분리 실행했고 전체 외부 Playwright 테스트 통과로 보고하지 않았다.

실제 브라우저의 1440px 화면에서 목록→네 글→관련 제품 상세와 MCC 태그 필터를 확인했다. 존재하지 않는 태그에서 0개·빈 안내가 표시되고 모든 태그에서 7개로 복구됐다. 실제 390×844px 화면에서 네 글의 제목·본문·비교표·제품 마무리를 확인했다. 문서/body 375px로 전체 가로 넘침이 없고, 표 컨테이너 327px 안에 540px 표가 들어가며 키보드 가로 스크롤 0→213px를 확인했다. 실제 화면 PNG 23장과 로그를 보존했다.

모바일 전환 뒤 목록 제목 클릭 2회가 스크롤만 일으키고 이동하지 않았다. 원인을 제품 결함으로 단정하지 않고 동일 시도를 중단했다. Master의 명시적 접근 변경 결정 후 이미 확인한 글 URL을 직접 열어 모바일 표시를 검사했다. 따라서 PC 클릭 탐색과 모바일 화면 검증을 구분하며 모바일 클릭 탐색 통과는 주장하지 않는다. 선택된 IAB에서 실제 viewport 기능을 확인해 초기 대안인 iframe 대신 직접 viewport를 사용했고, 검사 뒤 임시 크기 설정을 초기화했다.

이 문서는 QA 이후 작성했다. 커밋·푸시 결과는 실제 Git 실행 기록과 최종 전달 메시지로 남기며, 이 문서에 선행 성공을 기입하지 않는다.

로컬 open-workflow 근거: `production_artifacts/open-workflow/blog-20260921/`. 이 ignored 폴더의 원본 스냅샷·검수 보고서·실행 로그·스크린샷은 커밋하지 않는다. 기존 관리자·연구개발 작업은 이번 커밋에서 제외하며, CHANGELOG와 llms의 사전 수정도 작업트리에 보존한다.

실제 운영 호스팅 배포는 이번 저장소 변경과 별개이며 수행하지 않았다. 사용자 최종 수락과 Seed 규칙 채택은 자동으로 승인하지 않는다.
