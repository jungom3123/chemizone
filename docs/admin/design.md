# 콘텐츠 관리 기술 설계

## 아키텍처
Python 표준 HTTP 서버 + 기존 beautifulsoup4 빌더를 사용한다. 로컬 /admin에서 별도 관리 UI를 제공한다. 서버 세션 쿠키(HttpOnly, SameSite=Strict), 동일 Origin 확인 및 CSRF 토큰으로 쓰기를 보호한다. 로그인 실패 횟수를 제한하고 세션은 8시간 후 만료한다.

원본 JSON → 공용 빌더 → web_build HTML/JS/Markdown/sitemap 구조를 유지한다. 백업은 공개 폴더 밖 production_artifacts/admin-backups에 저장한다. 쓰기는 직렬화하며 전체 콘텐츠 리비전으로 충돌을 감지한다. 빌더 실패 시 원본/공개 파일을 복구한다.

## 시퀀스
```mermaid
sequenceDiagram
  actor 운영자
  participant UI as /admin
  participant API as 로컬 Python 서버
  participant Source as JSON 원본/백업
  participant Build as 공용 빌더
  운영자->>UI: 로그인
  UI->>API: 계정 제출
  API-->>UI: 세션 쿠키 및 CSRF 토큰
  UI->>API: 콘텐츠 조회
  API-->>UI: 글/제품/리비전
  운영자->>UI: 작성/수정/삭제 확인
  UI->>API: 변경 내용 + 리비전 + CSRF
  API->>API: 인증/검증/충돌 검사
  API->>Source: 백업 후 원본 변경
  API->>Build: 기존 렌더러 실행
  alt 생성 성공
    API-->>UI: 새 리비전 및 공개 미리보기 링크
  else 생성 실패
    API->>Source: 원본과 출력 복구
    API-->>UI: 입력을 유지한 오류 안내
  end
```

## 구현 고려사항
- 리치 텍스트 편집기와 HTML 편집 전환 제공. 허용된 HTML만 저장하여 스크립트/임의 스타일로 인한 깨짐을 방지한다.
- 표, 제목, 목록, 강조, 링크는 공용 CSS로 표시한다.
- 블로그 keywords와 제품 tags를 탐색 태그로 사용한다. 기존 category 값은 보존한다.
- ID는 신규 생성 시 자동 발급하고 수정 중에는 바꾸지 않는다.
- 제품 사양과 관련 품목은 반복 입력 행으로 제공한다.
- 초안, 마지막 글 삭제, 긴 제목, 빈 결과도 지원한다.
- 기존 DESIGN.md는 디자인 참고 자료로 유지한다. 이 문서는 기능 아키텍처만 정의한다.

## 연구개발 편집 확장 — 2026-09-18
- `content/research/page.json`은 페이지 문구와 순서가 있는 개발 부문 목록의 원본이다. 각 부문은 고정 ID, 이름, 일반 텍스트 설명, 1–6 단계 값을 가진다.
- `GET /api/content`는 `research`, `researchStages`, `researchLimits`를 포함한다. `POST /api/research/save`는 `id: research`, 전체 `item`, 공통 `revision`을 받는다. 페이지 삭제는 거부한다.
- 신규 부문의 ID는 서버가 발급하며 기존 ID는 유지한다. 부문 삭제와 순서 변경은 전체 목록 저장으로 처리한다. 원본 파일은 공통 리비전·백업·롤백에 포함된다.
- 공용 검색 자료 빌더에서 연구개발 빌더를 먼저 실행한다. 관리자 저장, 블로그 재생성, 배포 파일 내보내기에 모두 같은 렌더러가 적용된다.
- 일반 텍스트를 HTML·SVG에 안전하게 이스케이프한다. 고정 6단계 도식의 제품 위치, 긴 이름 줄바꿈, 여러 제품의 묶음 높이는 원본에서 계산한다. 빈 부문 목록도 지원한다.
