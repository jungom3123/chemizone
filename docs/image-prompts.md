# 홈·비즈니스 이미지 프롬프트 (16장)

이미지 생성 세션용 작업 목록입니다. 동영상 없이 전부 정지 이미지로 만듭니다.

## 저장 규칙

- 각 이미지를 아래 **저장 경로**에 그 이름 그대로 PNG로 저장해 `feat/home-business-areas` 브랜치에 커밋합니다. 지금 그 경로에는 같은 이름의 회색 임시 이미지가 있으니 덮어쓰면 됩니다.
- 크기는 표의 비율만 맞으면 됩니다(픽셀은 더 커도 됨). 사이트용 webp 변환과 용량 줄이기는 사이트 작업 쪽에서 합니다.
- 프롬프트는 아래 코드 블록 전체(끝의 공통 문구 포함)를 그대로 넣습니다. 1~7번은 사진, 8~16번은 같은 그림체의 일러스트입니다. 같은 묶음끼리 톤이 맞도록 스타일 지정이 가능하면 묶음마다 같은 스타일을 씁니다.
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

## 1. 홈 메인 배너 (글은 왼쪽 위에 겹침)

- 저장 경로: `web_build/assets/business/01-home-hero.png`
- 크기·비율: 2400×1000 (12:5)

```text
Wide panorama of a modern chemical R&D laboratory and pilot production area, stainless steel glass-lined reactors and lab benches on the right half, the left 40% kept calm and softly out of focus for headline text overlay. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 2. 홈 사업 카드: 표면처리

- 저장 경로: `web_build/assets/business/02-home-surface.png`
- 크기·비율: 1000×1250 (4:5)

```text
Close-up of aluminum heat exchanger fins receiving a fine protective coating spray, metallic surfaces with crisp reflections, subtle water droplets beading on a hydrophilic coated surface. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 3. 홈 사업 카드: 안료 및 염료

- 저장 경로: `web_build/assets/business/03-home-pigment.png`
- 크기·비율: 1000×1250 (4:5)

```text
Three neat mounds of fine pigment powder on a white lab surface: deep ultramarine blue, pure titanium dioxide white, and bright titanium yellow, with a laboratory spatula, top-down angled view. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 4. 홈 사업 카드: 2차전지

- 저장 경로: `web_build/assets/business/04-home-battery.png`
- 크기·비율: 1000×1250 (4:5)

```text
Lithium-ion battery electrode coating line close-up, a roll of copper foil and a roll of aluminum foil with a dark uniform electrode coating, clean room environment. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 5. 비즈니스 페이지 표면처리 탭 상단

- 저장 경로: `web_build/assets/business/05-surface-header.png`
- 크기·비율: 1200×750 (16:10)

```text
Precision CNC machining of an aluminum part with water-soluble cutting fluid mist, next to finished coated heat exchanger panels, industrial plant background. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 6. 비즈니스 페이지 안료 및 염료 탭 상단

- 저장 경로: `web_build/assets/business/06-pigment-header.png`
- 크기·비율: 1200×750 (16:10)

```text
Laboratory glass dishes holding ultramarine blue, titanium white and titanium yellow pigment powders beside colored plastic masterbatch pellets in matching colors. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 7. 비즈니스 페이지 2차전지 탭 상단

- 저장 경로: `web_build/assets/business/07-battery-header.png`
- 크기·비율: 1200×750 (16:10)

```text
Battery materials laboratory with a beaker of dark electrode slurry, a small bottle of clear electrolyte additive, and coated copper and aluminum foil samples on a clean bench. Bright, clean, high-key industrial photography, cool neutral white and light gray palette, soft daylight, shallow depth of field, photorealistic, no text, no logos, no brand names, no people's faces.
```

## 8. 사업 영역 카드: 수용성 절삭유 및 탈지제

- 저장 경로: `web_build/assets/business/08-surface-cutting-degreasing.png`
- 크기·비율: 800×600 (4:3)

```text
A metal drill bit cutting an aluminum block with milky coolant, next to a clean metal part being rinsed in a degreasing bath. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 9. 사업 영역 카드: 화성피막 및 방청제

- 저장 경로: `web_build/assets/business/09-surface-conversion-rustproof.png`
- 크기·비율: 800×600 (4:3)

```text
A steel plate half covered by a thin protective film with a shield symbol, and a spray bottle applying rust preventive. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 10. 사업 영역 카드: 내식·친수 기능성 코팅제

- 저장 경로: `web_build/assets/business/10-surface-functional-coating.png`
- 크기·비율: 800×600 (4:3)

```text
An aluminum heat exchanger fin block with water droplets spreading flat on its coated fins. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 11. 사업 영역 카드: 무기안료

- 저장 경로: `web_build/assets/business/11-pigment-inorganic.png`
- 크기·비율: 800×600 (4:3)

```text
A mound of deep blue pigment powder beside mineral crystals and a small kiln, suggesting heat stability. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 12. 사업 영역 카드: 유기안료

- 저장 경로: `web_build/assets/business/12-pigment-organic.png`
- 크기·비율: 800×600 (4:3)

```text
Vivid colored powder bursting from a jar onto plastic pellets and an ink drop. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 13. 사업 영역 카드: 염료

- 저장 경로: `web_build/assets/business/13-pigment-dyes.png`
- 크기·비율: 800×600 (4:3)

```text
Clear glass flasks of transparent colored liquids with a ribbon of dyed fabric. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 14. 사업 영역 카드: 전극 바인더·슬러리

- 저장 경로: `web_build/assets/business/14-battery-binder-slurry.png`
- 크기·비율: 800×600 (4:3)

```text
A mixing vessel of dark slurry being coated onto a metal foil roll, with a simple polymer chain model above. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 15. 사업 영역 카드: 전해액 기능성 첨가제

- 저장 경로: `web_build/assets/business/15-battery-electrolyte-additive.png`
- 크기·비율: 800×600 (4:3)

```text
A bottle of clear electrolyte and a layered electrode surface with a thin glowing protective layer. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 16. 사업 영역 카드: 집전체 카본코팅제

- 저장 경로: `web_build/assets/business/16-battery-carbon-coating.png`
- 크기·비율: 800×600 (4:3)

```text
Copper and aluminum foil rolls with a thin black carbon coating layer, and small carbon particles. Clean isometric 3D illustration, soft gradients, light gray and steel blue tones with one muted accent color, white background, no text, no labels.
```

## 만들지 않는 것

- 공정 4단계 그림과 강점 3개는 사이트에서 직접 그립니다.
- 숨긴 사업(전자소재, 기타화학소재)은 공개를 정할 때 따로 프롬프트를 드립니다. 지금은 `17-electronics-header.png`, `18-chemicals-header.png` 회색 임시 이미지만 있습니다.
