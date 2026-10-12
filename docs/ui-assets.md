# 홈페이지 UI 이미지와 아이콘

확인일: 2026-10-12

## 홈 대표 사진

- 출처: 사용자가 홈 사진 교체용으로 제공한 `codex-clipboard-19b2e768-1f00-47c6-acdf-d656dbe1d882.png`.
- 피사체: 케미존 로고가 부착된 건물 외관. 건물의 구체적인 용도나 위치는 추가로 추정하지 않음.
- 배포 파일: `web_build/assets/chemizone-building-640.webp`, `chemizone-building-1200.webp`.
- 처리: 원본 1672×941 구도를 유지하고 640×360, 1200×675 WebP로 축소·압축. 색상 변경, 합성, 크롭 없음.
- 홈페이지 대체 텍스트: 케미존 로고가 부착된 건물 외관.
- 이전 안료 사진의 출처 문구는 홈에서 제거함.

## 이전 참고 사진 (현재 홈에서 사용하지 않음)

- 작품: [Indian pigments](https://commons.wikimedia.org/wiki/File:Indian_pigments.jpg)
- 사진가: Dan Brady
- 피사체: 인도 고아 시장에 진열된 여러 색상의 안료 분말
- 라이선스: [Creative Commons Attribution 2.0](https://creativecommons.org/licenses/by/2.0/)
- 원본: https://upload.wikimedia.org/wikipedia/commons/f/fb/Indian_pigments.jpg
- 배포 파일: `web_build/assets/pigments-640.webp`, `pigments-1200.webp`
- 처리: 원본 4:3 비율과 전체 구도를 유지하고 640×480, 1200×900 WebP로 축소·압축. 색상 변경, 합성, 크롭 없음.
- 표기: 사진 바로 아래에 촬영 대상, 작가, 원본 링크, 라이선스 링크, 크기 조정 사실을 표시.
- 사용 범위: 안료 소재의 참고 사진. 케미존 제품, 시설, 생산·시험 현장 사진으로 표현하지 않음.

## 인터페이스 아이콘

- 기존 Lucide 단색 아이콘을 프로젝트용 듀오톤 SVG로 수정했습니다. 선·면의 불투명도를 달리하며 배경 타일은 사용하지 않습니다.
- 아이콘: check, chevron-down, circle-alert, arrow-up-right, arrow-right, search, close
- 배포 위치: `web_build/assets/icons/`
- 기존 도형의 출처: [Lucide](https://lucide.dev/), `lucide-static@0.468.0`. 동봉된 `LICENSE`의 ISC 라이선스를 유지합니다. arrow-right, search, close는 같은 규격으로 작성했습니다.
- 사용: 체크 표시, 펼침·접힘 화살표, 오류 안내, 이동 링크에 사용. 장식용 아이콘은 접근성 트리에서 제외하고 버튼·오류 문구로 의미 전달.
