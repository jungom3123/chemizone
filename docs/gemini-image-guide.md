# 제미나이 이미지 생성 경험 (2026-12-12)

홈·비즈니스 이미지 18장을 제미나이로 다시 만들며 알게 된 것입니다. 프롬프트 원문은 `docs/image-prompts.md`에 있습니다.

## 계정

- jspark@chemizone.co.kr 계정(제미나이 주소 `gemini.google.com/u/3/`)으로 만듭니다.
- 라이브러리에 새 스타일을 만들지 않고, `@chemizonephoto`·`@chemizoneillust`는 쓰지 않습니다(사용자 결정).

## 스타일

입력창에 `@`와 스타일 이름을 치고 나타나는 메뉴에서 골라야 적용됩니다. 글자로만 적으면 적용되지 않습니다.

| 용도 | 스타일 | 결과 |
| --- | --- | --- |
| 사진 (배너, 홈 카드, 탭 상단) | `@tabletop` (탁자) | 밝은 단색 배경에 물건만 놓인 제품 사진. 제품이 가장 잘 보여 채택 |
| 일러스트 (사업 영역 카드) | `@arttoy` (아트 토이) | 흰 배경의 단순한 3D 물건. 채택 |
| 사진 | `@velvetfrost` (벨벳 프로스트) | 어둡고 거친 직광 플래시 스냅 사진. 이름과 달리 부드럽지 않아 버림 |

- **스타일은 이름으로 짐작하지 말고** 한 장을 먼저 만들어 보고 정합니다.
- **`@arttoy`는 물건에 만화 눈·입을 붙입니다.** 프롬프트가 짧을수록 더 그렇습니다. 끝에 `realistic object with no cartoon face or eyes`를 꼭 넣습니다.
- **한 묶음은 한 번에 만듭니다.** 같은 `@arttoy`라도 먼저 만든 9·11번은 점토 질감, 나중 것은 실사에 가까워 묶음 안에서 톤이 달라졌습니다.
- `@tabletop`도 배경색이 가끔 바뀝니다(4번 연한 주황). 다른 장과 나란히 놓고 확인합니다.

## 프롬프트 수준

**짧게, 제품 하나만.** 처음 쓴 긴 프롬프트(조명, 분위기, 소품을 자세히 묘사)는 요소가 너무 많아 "우리 제품이 뭔지 안 보인다"는 피드백을 받았습니다. 자세히 쓸수록 스타일도 덜 먹습니다.

- 한두 문장으로 씁니다: **무엇(제품 하나) + 담긴 것(병, 비커, 접시, 롤) + 단순한 배경**.
- 조명·분위기·카메라 묘사는 쓰지 않고 스타일에 맡깁니다.
- 끝에 고정 문구를 붙입니다.
  - 사진: `Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.`
  - 일러스트: `Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.`
- 글이 겹치는 배너는 `empty space on the left`처럼 빈 자리만 적습니다.
- **눈에 안 보이는 성질은 그려지지 않습니다.** "얇은 투명 방청 피막"(9번)은 결과에서 보이지 않았습니다. 제품이 담긴 병이나 색이 있는 분말처럼 보이는 것으로 바꿔 씁니다.

예: `A glass bottle of clear electrolyte additive. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.`

## 비율과 후처리

- 제미나이 비율은 1:1, 9:16, 3:4, 4:3, 16:9뿐입니다. 가까운 비율로 만든 뒤 가운데를 잘라 맞춥니다: 12:5·16:10 → 16:9, 4:5 → 3:4, 4:3 → 4:3.
- 원본 오른쪽 아래에 제미나이 반짝이 마크가 박혀 있습니다. 짧은 변 1752px 기준 오른쪽·아래 160px(비례)를 잘라 낸 뒤 비율을 맞추면 사라집니다.
- 사이트에는 webp(품질 80)로 넣습니다.

## 검수

- 글자, 로고, 사람 얼굴, 만화 얼굴이 있으면 다시 만듭니다. 캘리퍼 눈금 숫자처럼 작은 글자도 걸립니다(2번).
- 병 바닥의 흐린 점무늬는 확대해서 읽히는 글자가 아니면 그대로 둡니다.

## 작업 방식

- **Aside 에이전트(`aside exec`)에 맡기는 것이 편합니다.** 장별 지시는 영어로 한 줄씩 줍니다(`[Image n] style @tabletop, aspect ratio 16:9, prompt: ...`). 한국어 이름표는 에이전트에게 깨져 전달됐습니다.
- 다운로드는 `Downloads` 폴더에 `Gemini_Generated_Image_<id>.png`로 쌓입니다. 고른 파일 id를 기록해 둡니다.
- "이미지 생성 도구를 쓸 수 없음"이나 사용 한도 응답이 자주 납니다. 3분 기다렸다가 다시 시도하고, 세 번 넘게 실패하면 나중에 이어서 합니다.
