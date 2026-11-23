# 리디자인 랩

케미존 홈페이지를 영역별로 나눠 변경 제안을 AS-IS / TO-BE로 비교하는 로컬 전용 사이트입니다. 공개 사이트 빌드·배포에는 포함되지 않습니다.

## 실행

```powershell
python redesign-lab/serve.py --open     # 또는 redesign-lab/start-lab.cmd 더블클릭
```

브라우저에서 `http://127.0.0.1:8770/redesign-lab/`가 열립니다. `web_build`는 `/`에 그대로 서비스되어 실제 공개 페이지와 같은 경로로 열립니다.

## 쓰는 법

1. 카드 위에 마우스를 올리고 좌우로 움직이면 AS-IS(왼쪽)와 TO-BE(오른쪽) 경계가 따라 움직입니다.
2. 카드를 누르면 상세 창이 열립니다. 실제 `web_build` 페이지를 불러와 TO-BE 시안을 덧입힌 화면을 스와이프나 나란히 보기로 비교하고, 데스크톱 1280 / 모바일 390 폭을 바꿔 볼 수 있습니다.
3. 문제, 변경 내용, 차이점, 레퍼런스, 고칠 파일, 완료 기준, 프롬프트는 상세 창에서만 보입니다.
4. 마음에 드는 항목에 "선택"을 체크합니다. 선택은 브라우저에 저장됩니다.
5. 아래 막대의 "요청 프롬프트 보기"를 눌러 복사한 뒤 Claude Code 대화창에 붙여 넣습니다.

## 파일

| 파일 | 역할 |
|---|---|
| `items.js` | 항목 데이터: 영역, 문제, 변경, 차이, 레퍼런스, 고칠 파일, 완료 기준, TO-BE 시안(CSS/JS), DESIGN.md 변경 문구 |
| `specimen.js` | 실제 페이지에서 대상 영역만 남기고 AS-IS/TO-BE를 그리는 공용 코드 (랩 화면과 캡처가 함께 씀) |
| `lab.js`, `lab.css`, `index.html` | 카드 목록, 상세 창, 스와이프 비교, 선택, 프롬프트 생성 |
| `serve.py` | 로컬 서버 (`web_build`를 `/`, 랩을 `/redesign-lab/`) |
| `capture.py` | 카드 썸네일 `shots/*.jpg` 생성 |

## 썸네일 다시 만들기

공개 사이트가 바뀌면 카드 썸네일을 다시 찍습니다. 상세 창의 비교 화면은 항상 현재 `web_build`를 바로 불러오므로 다시 찍지 않아도 됩니다.

```powershell
python redesign-lab/capture.py                     # 전체
python redesign-lab/capture.py home-hero-search     # 일부 항목만
```

## 항목 추가

`items.js`의 `ITEMS`에 객체를 하나 추가합니다. 화면 항목은 `page`(web_build 기준 경로), `target`(남길 영역 선택자), `after.css`/`after.js`(시안)를 채우고, 썸네일에서 넓은 영역의 일부만 보이려면 `focus: [왼쪽 px, 폭 px]`를 줍니다. DESIGN.md 항목은 `kind: 'doc'`과 `before.text`/`after.text`를 채웁니다. 레퍼런스는 `REFS`에 등록한 키로 연결합니다.
