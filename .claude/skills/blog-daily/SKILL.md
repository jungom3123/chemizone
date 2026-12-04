---
name: blog-daily
description: 케미존 기술 블로그의 새 주제 5개를 제안하고, 사용자가 고른 주제를 Fable 5.2가 새 터미널에서 쓰게 한 뒤 검토·로컬 게시(빌드·검증·커밋·푸시)까지 한다. 평일 오전 9시 예약 작업이 이 스킬로 세션을 연다. "블로그 주제 제안", "오늘 블로그 글" 요청에도 사용한다.
---

# 블로그 주제 제안 → Fable 작성 → 로컬 게시

한국어로 답한다. Netlify CLI 배포는 따로 하지 않는다. main 푸시로 Netlify가 자동 배포한다.

## 1. 주제 5개 제안

1. `content/blog/blog-*.json`의 title·keywords·excerpt를 모두 읽는다(초안 포함). 제안 기록 `production_artifacts/blog-daily/topics.md`가 있으면 함께 읽는다.
2. 기존 글과도, 제안 기록에 있는 주제(상태와 관계없이)와도 겹치지 않는 주제 5개를 만든다. 각 주제는 아래 세 기준을 모두 만족해야 한다.
   - 화학 업계가 아닌 일반인이 궁금해서 검색할 만한가?
   - 실생활의 문제나 궁금증을 해결해 주는가?
   - 마무리가 케미존 실제 제품(`content/catalog/products.json`, `categories.json`)으로 이어지는가?
3. 제안 기록에 5개를 덧붙인다. 파일이 없으면 `# 블로그 주제 제안 기록` 제목으로 만든다. 한 줄에 하나: `- YYYY-MM-DD | 제안 | 제목 | 연결 제품 ID`.
4. 번호 목록으로 보여 준다: 제목 · 독자가 검색할 만한 질문 한 줄 · 연결할 제품 카테고리와 대표 제품 ID. 그리고 번호를 골라 달라고 묻고 멈춘다.

제안 기록의 상태는 `제안` → `선택`(사용자가 고름) → `게시 <커밋 해시>`(푸시 완료) 순으로 그 줄만 고친다. 기록에 있는 주제를 사용자가 직접 지목하면 다시 써도 된다.

## 2. Fable에게 작성 맡기기 (사용자가 번호를 고른 뒤)

1. 제안 기록에서 고른 주제의 상태를 `선택`으로 고친다. 영문 slug를 정한다(`blog-` + 소문자·숫자·하이픈, 기존 파일과 겹치지 않게).
2. `.claude/skills/blog-daily/writer-brief.md`를 읽고 `{{TITLE}}`, `{{SLUG}}`, `{{DATE}}`(오늘, `YYYY-MM-DDT10:00:00+09:00`), `{{NOTES}}`(관련 기존 글, 제품 방향)를 채워 `production_artifacts/blog-daily/brief-{{SLUG}}.md`로 저장한다.
3. 새 터미널에서 Fable 5.2를 시작한다.
   ```
   hc run --bg --name fable-{{SLUG 앞 20자}} --cwd "<프로젝트 루트>" claude --model claude-fable-5-2 --permission-mode auto
   hc send fable-... "<브리프 절대경로> 파일을 읽고 그대로 수행해줘."
   ```
   첫 `hc send`가 시작 화면에 묻히면 `hc read`로 확인하고 한 번 더 보낸다.
4. `hc wait fable-... --timeout 590`을 반복한다. 상태가 blocked면 `hc read`로 화면을 본다. 읽기 전용 명령이면 `hc keys fable-... 1`로 승인하고, 쓰기·삭제·외부 전송이면 사용자에게 묻는다.
5. 끝나면 Fable의 보고(사용한 출처, 확인 못 한 점)를 읽고 `hc kill fable-...`.

## 3. 검토

- 글을 끝까지 읽는다. 쉬운 말, 생활 예시로 시작, 과장 광고 없음, 기존 글과 내용 중복 없음.
- 관련 제품 ID가 products.json에 있는지, 본문의 제품 수치(농도·온도 등)가 카탈로그와 같은지 대조한다.
- 출처는 각주 방식인지 본다: 본문에 "○○에 따르면", "~라고 설명합니다" 같은 간접 인용이 없고, 사실을 말한 문장 끝에 각주 번호가 있으며, 참고 자료 항목이 "사이트 이름 — 페이지 제목" 링크인지. 형식은 생성기가 검사하지만 말투는 직접 읽어야 한다.
- Fable이 "원문 대조가 필요하다"고 한 수치는 web-fetch로 원문을 확인하고 문장을 고친다. 확인되지 않으면 문장을 뺀다.

## 3-1. 사진 2장 넣기

기존 글 24편과 같은 방식이다. 라이선스 검토와 사진 목록은 `docs/ui-assets.md`의 "기술 블로그 사진"에 있다.

1. **찾기**: Aside 브라우저로 Pexels(`https://www.pexels.com/ko-kr/search/<영문 검색어>/`)를 검색한다. 글의 h2 소제목 중 사진이 내용을 도울 두 곳을 고르고, 곳마다 맞는 사진 하나를 고른다. Aside를 쓸 수 없으면 사용자에게 알리고 다른 브라우저를 써도 되는지 묻는다.
2. **고르는 기준**: 얼굴이 크게 나오거나 상표·로고가 보이는 사진은 빼고, 이미 쓴 사진(`docs/ui-assets.md` 표)은 다시 쓰지 않는다. 케미존 제품·시설처럼 보이게 쓰지 않는다. 맞는 사진이 없으면 그 자리는 비우고 보고한다.
3. **받기·변환**: 검색 결과 `<img>`의 src에서 `?` 뒤를 지우고 `?auto=compress&w=1880`을 붙여 받는다. Pillow로 가운데 기준 3:2로 자르고 1200×800 WebP(품질 78)로 `web_build/assets/blog/<slug>-1.webp`, `-2.webp`에 저장한다.
4. **넣기**: 고른 h2 아래 첫 `<p>` 바로 뒤에 넣는다. 다른 본문 글자는 건드리지 않는다.
   ```html
   <figure><img src="assets/blog/<slug>-1.webp" alt="<사진 내용을 설명하는 한국어>" width="1200" height="800" loading="lazy" decoding="async"><figcaption>사진: <a href="<Pexels 사진 페이지 주소>">Pexels</a></figcaption></figure>
   ```
5. **기록**: `docs/ui-assets.md` 사진 표에 두 줄(파일, Pexels 사진 페이지 주소)을 추가한다.

## 4. 로컬 게시

1. `"draft": true` → `false`.
2. `python scripts/verify_site.py` — 12단계 모두 PASS여야 한다. 실패하면 원인을 고치고 다시 돌린다.
3. `python scripts/build_site.py`로 실제 `web_build`에 반영한다.
4. `python -m http.server`로 `web_build`를 띄우고 Playwright로 새 글을 390px·1440px에서 열어 가로 넘침·콘솔 오류가 없는지, 사진 2장이 보이는지, 스크린샷이 기존 글과 같은 틀인지 확인한다.
5. `CHANGELOG.md` 맨 위 오늘 날짜에 한 줄 추가.
6. 커밋 하나: `feat: publish blog post on <주제 영문 요약>` (글 JSON, web_build 변경과 사진, `docs/ui-assets.md`, CHANGELOG만). `git push origin main`. 제안 기록의 상태를 `게시 <커밋 해시>`로 고친다(기록 파일은 git 제외라 커밋하지 않는다).
7. 보고: 글 제목, 커밋 해시, 검증 결과, 확인한 출처와 고친 문장, 넣은 사진 2장(위치와 Pexels 주소). 푸시 후 몇 분 뒤 `https://chemizone.netlify.app/<slug>.html`이 열리는지 확인해 운영 반영 여부를 함께 알린다. 404면 Netlify 사용량 소진 등으로 배포되지 않았을 수 있다고 알린다.
