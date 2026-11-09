# 기술 블로그 글 작성

## 저장 구조

`blog-*.json`이 글 원본이다. HTML, 홈 카드, 블로그 목록, 검색용 JSON-LD, Markdown 문서를 각각 따로 작성하지 않는다.

글 원본에는 제목, 발행일, 분류, 설명, 키워드, 요약문, 본문, 참고 자료, 관련 제품, 초안 여부만 저장한다. 작성자 이름, 소속 부서, 기관 정보는 입력·저장·출력하지 않는다. 회사 공통 푸터의 연락처나 글의 참고 문헌은 글 작성자 정보와 별개다.

`post.schema.json`은 허용 필드를 명시하며 추가 필드를 허용하지 않는다. 생성기는 저장 구조를 검사하고 알 수 없는 필드가 있으면 게시 전에 중단한다. 따라서 작성자나 기관 필드를 임의로 추가해도 화면에서만 숨긴 채 저장하는 방식으로 처리하지 않는다.

## 새 글 작성

프로젝트 루트에서 실행한다. Python과 beautifulsoup4가 필요하다.

```powershell
python scripts/build_blog.py new blog-new-topic --title "새 기술 글 제목" --date 2026-09-07
```

`content/blog/blog-new-topic.json`에 초안이 만들어진다. 이미 같은 파일이 있으면 덮어쓰지 않는다. 날짜를 생략하면 실행일을 사용한다. 작성자·기관 입력 옵션은 없다.

아래 항목을 작성한다.

| 필드 | 내용 |
| --- | --- |
| slug | blog-로 시작하는 영문 소문자·숫자·하이픈 주소. 파일명과 일치해야 함 |
| draft | 초안은 true, 게시 준비가 끝나면 false |
| title | 글 제목 |
| publishedAt | 발행일 또는 시간대를 포함한 ISO 날짜·시간 |
| category | 글 분류 |
| description | 검색 결과용 설명 |
| keywords | 키워드 문자열 배열 |
| excerpt | 블로그 목록용 요약 |
| homeExcerpt | 홈 카드 요약. 비어 있으면 excerpt 사용 |
| bodyHtml | 본문 HTML. 기존 글과 동일하게 문단·소제목·비교표 사용 |
| citationsHtml | 참고 문헌 HTML. 없으면 빈 문자열 |
| relatedProducts | label과 href만 갖는 관련 제품 배열. href는 products.html?category=... 형식 |

공통 스크립트·메타데이터·프로필 카드 등은 본문에 넣지 않는다. HTML에 프로필을 수동 작성하여 저장 규칙을 우회하지 않는다.

출처에는 자료명이나 공개 URL을 기재한다. 내부 폴더명·파일 경로는 기재하지 않는다. 생성기는 알려진 내부 경로가 출처에 포함되면 게시를 중단한다.

## 게시 파일 생성

```powershell
python scripts/build_blog.py build
```

이 명령은 모든 원본을 먼저 검증한 후 게시 준비된 글만 처리한다.

1. 공통 템플릿으로 상세 HTML과 작성자·기관 정보가 없는 BlogPosting JSON-LD 생성.
2. 발행일 기준으로 블로그 전체 목록과 홈 최신 글 3개 생성. 목록·상세에는 날짜와 분류만 표시.
3. 최근 글·관련 제품 링크와 사이트맵 갱신.
4. llms.txt와 페이지별 Markdown 재생성. 새 글도 목록에 자동 포함.

초안은 공개 HTML을 생성하지 않는다. 이미 공개된 글을 draft로 바꾸면 비공개로 전환된다. 다음 빌드가 `web_build`의 해당 `blog-ID.html`·`.html.md`를 지우고 블로그 목록·홈·사이트맵에서도 뺀다. 이미 업로드한 호스팅의 원격 파일은 지워지지 않으므로 직접 삭제해야 한다(삭제도 같다).

게시 날짜는 원본의 publishedAt을 사용하며, 사이트맵의 내용 변경일은 실제 출력 변경이 있을 때 갱신한다. 새 글의 비교표는 기존 글과 같이 table-scroll 영역 안에 넣어 모바일에서 읽을 수 있도록 작성한다.

## 검증과 카페24 패키지

```powershell
python scripts/verify_blog.py
python scripts/verify_llm_resources.py
python scripts/package_cafe24.py
```

LLM 검증은 로컬 서버가 8765 포트에서 실행 중이어야 한다. 카페24 ZIP은 공개 사이트 파일만 포함하며 원본 JSON, 스키마, 작성 스크립트는 포함하지 않는다. 생성과 패키징은 운영 서버에 자동 업로드하지 않는다.
