# 홈·비즈니스 이미지 프롬프트 (18장)

이미지 생성 세션용 작업 목록입니다. 동영상 없이 전부 정지 이미지로 만듭니다.

## 저장 규칙

- 각 이미지를 아래 **저장 경로**에 그 이름 그대로 PNG로 저장해 `feat/home-business-areas` 브랜치에 커밋합니다. 지금 그 경로에는 같은 이름의 회색 임시 이미지가 있으니 덮어쓰면 됩니다.
- 크기는 표의 비율만 맞으면 됩니다(픽셀은 더 커도 됨). 사이트용 webp 변환과 용량 줄이기는 사이트 작업 쪽에서 합니다.
- 프롬프트는 아래 코드 블록을 그대로 넣습니다. 장면마다 케미존 제품 하나(분말, 용액, 코팅된 부품)가 분명히 보이도록 짧게 쓰고, 분위기·조명 묘사는 스타일에 맡깁니다.
- 스타일은 제미나이 기본 스타일을 씁니다. 1~7번과 17·18번 사진은 `@tabletop`(탁자), 8~16번 일러스트는 `@arttoy`(아트 토이)입니다. 라이브러리에 새 스타일을 만들지 않습니다. 스타일·프롬프트 수준·후처리 경험은 `docs/gemini-image-guide.md`에 있습니다.
- 글자, 로고, 회사·브랜드 이름, 사람 얼굴이 들어간 결과는 다시 만듭니다.

| # | 저장 경로 | 비율 | 쓰는 곳 |
| --- | --- | --- | --- |
| 1 | `web_build/assets/business/01-home-hero.png` | 2400×1000 (12:5) | 홈 메인 배너 (글은 왼쪽 위에 겹침) |
| 2 | `web_build/assets/business/02-home-surface.png` | 1000×1250 (4:5) | 홈 사업 카드: 표면처리 |
| 3 | `web_build/assets/business/03-home-pigment.png` | 1000×1250 (4:5) | 홈 사업 카드: 안료 및 염료 |
| 4 | `web_build/assets/business/04-home-battery.png` | 1000×1250 (4:5) | 홈 사업 카드: 2차전지 |
| 5 | `web_build/assets/business/05-surface-header.png` | 1200×750 (16:10) | 비즈니스 페이지 표면처리 탭 상단 |
| 6 | `web_build/assets/business/06-pigment-header.png` | 1200×750 (16:10) | 비즈니스 페이지 안료 및 염료 탭 상단 |
| 7 | `web_build/assets/business/07-battery-header.png` | 1200×750 (16:10) | 비즈니스 페이지 2차전지 탭 상단 |
| 8 | `web_build/assets/business/08-surface-cutting-degreasing.png` | 800×600 (4:3) | 사업 영역 카드: 수용성 절삭유 및 탈지제 |
| 9 | `web_build/assets/business/09-surface-conversion-rustproof.png` | 800×600 (4:3) | 사업 영역 카드: 화성피막 및 방청제 |
| 10 | `web_build/assets/business/10-surface-functional-coating.png` | 800×600 (4:3) | 사업 영역 카드: 내식·친수 기능성 코팅제 |
| 11 | `web_build/assets/business/11-pigment-inorganic.png` | 800×600 (4:3) | 사업 영역 카드: 무기안료 |
| 12 | `web_build/assets/business/12-pigment-organic.png` | 800×600 (4:3) | 사업 영역 카드: 유기안료 |
| 13 | `web_build/assets/business/13-pigment-dyes.png` | 800×600 (4:3) | 사업 영역 카드: 염료 |
| 14 | `web_build/assets/business/14-battery-binder-slurry.png` | 800×600 (4:3) | 사업 영역 카드: 전극 바인더·슬러리 |
| 15 | `web_build/assets/business/15-battery-electrolyte-additive.png` | 800×600 (4:3) | 사업 영역 카드: 전해액 기능성 첨가제 |
| 16 | `web_build/assets/business/16-battery-carbon-coating.png` | 800×600 (4:3) | 사업 영역 카드: 집전체 카본코팅제 |
| 17 | `web_build/assets/business/17-electronics-header.png` | 1200×750 (16:10) | 비즈니스 페이지 전자소재 탭 상단(숨김 탭) |
| 18 | `web_build/assets/business/18-chemicals-header.png` | 1200×750 (16:10) | 비즈니스 페이지 기타화학소재 탭 상단(숨김 탭) |

## 1. 홈 메인 배너 (글은 왼쪽 위에 겹침)

- 저장 경로: `web_build/assets/business/01-home-hero.png`
- 크기·비율: 2400×1000 (12:5)

```text
A wide shot of a few glass bottles and dishes holding blue, white and yellow pigment powders and clear chemical liquids on a white lab bench, empty space on the left. No text, no labels, no logos, no people.
```

## 2. 홈 사업 카드: 표면처리

- 저장 경로: `web_build/assets/business/02-home-surface.png`
- 크기·비율: 1000×1250 (4:5)

```text
An aluminum heat exchanger fin block with a clear protective coating, water spreading flat on its surface. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 3. 홈 사업 카드: 안료 및 염료

- 저장 경로: `web_build/assets/business/03-home-pigment.png`
- 크기·비율: 1000×1250 (4:5)

```text
Three small mounds of pigment powder: ultramarine blue, white and yellow. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 4. 홈 사업 카드: 2차전지

- 저장 경로: `web_build/assets/business/04-home-battery.png`
- 크기·비율: 1000×1250 (4:5)

```text
A roll of copper foil coated with a uniform black electrode layer. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 5. 비즈니스 페이지 표면처리 탭 상단

- 저장 경로: `web_build/assets/business/05-surface-header.png`
- 크기·비율: 1200×750 (16:10)

```text
A bottle of clear metal cleaning liquid next to a shiny, freshly cleaned aluminum part. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 6. 비즈니스 페이지 안료 및 염료 탭 상단

- 저장 경로: `web_build/assets/business/06-pigment-header.png`
- 크기·비율: 1200×750 (16:10)

```text
Glass dishes of blue, white and yellow pigment powder with matching colored plastic pellets. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 7. 비즈니스 페이지 2차전지 탭 상단

- 저장 경로: `web_build/assets/business/07-battery-header.png`
- 크기·비율: 1200×750 (16:10)

```text
A beaker of black electrode slurry and a small bottle of clear electrolyte additive. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 8. 사업 영역 카드: 수용성 절삭유 및 탈지제

- 저장 경로: `web_build/assets/business/08-surface-cutting-degreasing.png`
- 크기·비율: 800×600 (4:3)

```text
A container of milky water-soluble cutting fluid and a clean metal part. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 9. 사업 영역 카드: 화성피막 및 방청제

- 저장 경로: `web_build/assets/business/09-surface-conversion-rustproof.png`
- 크기·비율: 800×600 (4:3)

```text
A steel plate with a thin clear anti-rust film on its surface. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 10. 사업 영역 카드: 내식·친수 기능성 코팅제

- 저장 경로: `web_build/assets/business/10-surface-functional-coating.png`
- 크기·비율: 800×600 (4:3)

```text
An aluminum fin block with water spreading flat on its coated fins. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 11. 사업 영역 카드: 무기안료

- 저장 경로: `web_build/assets/business/11-pigment-inorganic.png`
- 크기·비율: 800×600 (4:3)

```text
A mound of deep blue inorganic pigment powder. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 12. 사업 영역 카드: 유기안료

- 저장 경로: `web_build/assets/business/12-pigment-organic.png`
- 크기·비율: 800×600 (4:3)

```text
A jar of bright red organic pigment powder. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 13. 사업 영역 카드: 염료

- 저장 경로: `web_build/assets/business/13-pigment-dyes.png`
- 크기·비율: 800×600 (4:3)

```text
A glass flask of transparent colored dye solution. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 14. 사업 영역 카드: 전극 바인더·슬러리

- 저장 경로: `web_build/assets/business/14-battery-binder-slurry.png`
- 크기·비율: 800×600 (4:3)

```text
A container of black electrode binder slurry. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 15. 사업 영역 카드: 전해액 기능성 첨가제

- 저장 경로: `web_build/assets/business/15-battery-electrolyte-additive.png`
- 크기·비율: 800×600 (4:3)

```text
A bottle of clear electrolyte additive liquid. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 16. 사업 영역 카드: 집전체 카본코팅제

- 저장 경로: `web_build/assets/business/16-battery-carbon-coating.png`
- 크기·비율: 800×600 (4:3)

```text
A roll of metal foil with a thin black carbon coating. Single product as the clear subject, plain white background, few objects, realistic object with no cartoon face or eyes. No text, no labels, no logos, no people.
```

## 17. 비즈니스 페이지 전자소재 탭 상단 (숨김 탭)

- 저장 경로: `web_build/assets/business/17-electronics-header.png`
- 크기·비율: 1200×750 (16:10)

```text
A bottle of clear high-purity electronic cleaning solvent next to a glass display substrate. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 18. 비즈니스 페이지 기타화학소재 탭 상단 (숨김 탭)

- 저장 경로: `web_build/assets/business/18-chemicals-header.png`
- 크기·비율: 1200×750 (16:10)

```text
A beaker of water-treatment polymer solution and a bottle of flame-retardant liquid. Single product as the clear subject, plain light background, few objects. No text, no labels, no logos, no people.
```

## 만들지 않는 것

- 공정 4단계 그림과 강점 3개는 사이트에서 직접 그립니다.
- 숨긴 사업(전자소재, 기타화학소재)의 사업 영역 카드 그림은 공개를 정할 때 따로 만듭니다. 지금은 탭 상단 사진(17·18번)을 카드에도 함께 씁니다.
