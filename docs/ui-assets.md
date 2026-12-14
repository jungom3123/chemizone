# 홈페이지 UI 이미지와 아이콘

확인일: 2026-10-12

## 홈 대표 사진

- 출처: 사용자가 2026-12-09 홈 배너 교체용으로 제공한 분자 구조 그림(1344×756 PNG).
- 배포 파일: `web_build/assets/hero-molecules-640.webp`, `hero-molecules-1200.webp`.
- 처리: 구도를 유지하고 640×360, 1200×675 WebP로 축소·압축. 색상 변경, 합성, 크롭 없음.
- 흰색 흐림 효과 없이 그대로 보인다. 그림 왼쪽이 밝아 PC에서는 제목을 그림 위에 두고, 850px 이하에서는 제목 아래에 그림을 둔다.
- 장식용 그림이라 대체 텍스트는 비워 둔다(`alt=""`).
- 이전 건물 외관 사진(`chemizone-building-*.webp`)은 홈에서 빼면서 삭제했다.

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

## 파비콘과 링크 미리보기 이미지

확인일: 2026-10-21

- 파비콘: 브랜드 레드 `#C4312D` 바탕에 흰색 C 모양을 그린 임시 마크. 공식 심볼이 정해지면 교체한다. 배포 파일은 `web_build/favicon.ico`(16·32·48px), `web_build/assets/favicon.svg`, `web_build/assets/apple-touch-icon.png`(180×180, 투명 없음).
- 링크 미리보기(OG): `web_build/assets/og-image.jpg`(1200×630). 홈 배너 `hero-molecules-1200.webp`(1200×675)에서 위 22px·아래 23px만 잘라 비율을 맞췄다(2026-12-10). 색상 변경·합성 없음.
- 생성기(`scripts/build_llm_resources.py`)가 공개 13페이지 모두에 아이콘 링크와 `og:*`·`twitter:card` 태그를 넣는다. 제목·설명은 페이지의 `<title>`과 검색 설명을 쓰며, 홈은 템플릿의 기존 OG 문구를 유지한다. 이미지 절대 주소는 빌드 기준 주소를 따른다.

## 기술 블로그 사진

확인일: 2026-11-30

- 글 24편에 글마다 2장, 모두 48장을 넣었다. 전부 [Pexels](https://www.pexels.com/license/)에서 받았다.
- 새 글도 게시할 때 같은 방식으로 2장을 넣는다(`.claude/skills/blog-daily/SKILL.md`의 "사진 2장 넣기").
- 라이선스: Pexels License. 상업적 사용 가능, 출처 표기 의무 없음, 수정 가능. 금지 사항은 사진 속 사람·브랜드가 우리 제품을 보증하는 것처럼 쓰기, 원본 그대로 판매·재배포, 상표로 쓰기다. 그래서 얼굴이 크게 나오거나 상표가 보이는 사진은 고르지 않았다.
- 함께 검토한 사이트: pxhere·Little Visuals(CC0), Pixabay·Unsplash(상업적 사용 가능, 단 Pixabay는 자동 수집 금지, Unsplash는 공식 API 외 자동 수집 금지), picjumbo(무료 사진 상업적 사용 가능, 핫링크 금지). morguefile은 라이선스 페이지가 접속을 거부(403)해 규정을 확인하지 못해 쓰지 않았다.
- 처리: 가운데를 기준으로 3:2로 자르고 1200×800 WebP(품질 78)로 줄였다. 색상 변경·합성 없음.
- 배포 위치: `web_build/assets/blog/<글 주소>-<번호>.webp`. 원본 글(`content/blog/*.json`)의 `bodyHtml`에 `<figure>`로 넣고, 캡션에 "사진: Pexels"와 원본 사진 링크를 단다.
- 사용 범위: 글 내용을 돕는 참고 사진이다. 케미존 제품·시설·시험 현장 사진으로 표현하지 않는다.

| 파일 | 원본 |
| --- | --- |
| `blog-ai-chemical-industry-1.webp` | https://www.pexels.com/photo/close-up-of-a-lab-worker-distributing-medication-into-capsules-8940509/ |
| `blog-ai-chemical-industry-2.webp` | https://www.pexels.com/photo/industrial-refinery-at-twilight-in-rotterdam-32399141/ |
| `blog-aircon-smell-1.webp` | https://www.pexels.com/photo/wall-mounted-air-conditioner-in-modern-interior-38788452/ |
| `blog-aircon-smell-2.webp` | https://www.pexels.com/photo/man-hand-holding-remote-16695385/ |
| `blog-aircon-water-spray-1.webp` | https://www.pexels.com/photo/8439294/ |
| `blog-aircon-water-spray-2.webp` | https://www.pexels.com/photo/6316065/ |
| `blog-battery-cold-weather-1.webp` | https://www.pexels.com/photo/a-person-holding-a-mobile-phone-while-taking-picture-13092014/ |
| `blog-battery-cold-weather-2.webp` | https://www.pexels.com/photo/close-up-of-a-the-process-of-charging-an-electric-car-10800215/ |
| `blog-bicycle-chain-winter-1.webp` | https://www.pexels.com/photo/36225700/ |
| `blog-bicycle-chain-winter-2.webp` | https://www.pexels.com/photo/15312644/ |
| `blog-black-car-summer-heat-1.webp` | https://www.pexels.com/photo/modern-black-car-in-forest-10982211/ |
| `blog-black-car-summer-heat-2.webp` | https://www.pexels.com/photo/person-in-a-vehicle-with-legs-stretched-on-the-dashboard-2847037/ |
| `blog-black-plastic-recycling-1.webp` | https://www.pexels.com/photo/36751334/ |
| `blog-black-plastic-recycling-2.webp` | https://www.pexels.com/photo/6613050/ |
| `blog-candle-dyes-1.webp` | https://www.pexels.com/photo/7234543/ |
| `blog-candle-dyes-2.webp` | https://www.pexels.com/photo/13745116/ |
| `blog-coating-methods-1.webp` | https://www.pexels.com/photo/a-man-painting-the-metal-5657435/ |
| `blog-coating-methods-2.webp` | https://www.pexels.com/photo/industrial-metal-rolls-in-a-factory-setting-37598393/ |
| `blog-coating-performance-1.webp` | https://www.pexels.com/photo/water-droplets-on-a-black-surface-11540169/ |
| `blog-coating-performance-2.webp` | https://www.pexels.com/photo/air-conditioning-unit-on-residential-wall-41253532/ |
| `blog-dishwasher-vs-dish-soap-1.webp` | https://www.pexels.com/photo/empty-dishwasher-3829549/ |
| `blog-dishwasher-vs-dish-soap-2.webp` | https://www.pexels.com/photo/woman-holding-an-eco-friendly-dish-sponge-5237879/ |
| `blog-ev-battery-fire-1.webp` | https://www.pexels.com/photo/15745156/ |
| `blog-ev-battery-fire-2.webp` | https://www.pexels.com/photo/3846205/ |
| `blog-ev-fast-charging-80-1.webp` | https://www.pexels.com/photo/electric-vehicle-charging-close-up-in-sunlight-37576219/ |
| `blog-ev-fast-charging-80-2.webp` | https://www.pexels.com/photo/modern-electric-vehicle-charging-station-outdoor-33661082/ |
| `blog-fire-resistant-plastics-1.webp` | https://www.pexels.com/photo/close-up-photo-of-flames-9667194/ |
| `blog-fire-resistant-plastics-2.webp` | https://www.pexels.com/photo/copper-wire-28286038/ |
| `blog-flame-retardant-wallpaper-1.webp` | https://www.pexels.com/photo/assorted-color-rolled-paper-beside-white-textile-1037776/ |
| `blog-flame-retardant-wallpaper-2.webp` | https://www.pexels.com/photo/interior-of-restaurant-10135116/ |
| `blog-flame-retardants-1.webp` | https://www.pexels.com/photo/colorful-plastic-pellets-on-white-background-38741337/ |
| `blog-flame-retardants-2.webp` | https://www.pexels.com/photo/scientist-mixing-liquid-in-vial-8851788/ |
| `blog-fluorescent-colors-glow-1.webp` | https://www.pexels.com/photo/open-notebook-beside-highlighters-6192516/ |
| `blog-fluorescent-colors-glow-2.webp` | https://www.pexels.com/photo/orange-safety-vests-and-blue-helmets-hanging-34442873/ |
| `blog-gasoline-yellow-color-1.webp` | https://www.pexels.com/photo/colorful-fuel-pumps-at-a-gas-station-31161428/ |
| `blog-gasoline-yellow-color-2.webp` | https://www.pexels.com/photo/light-aircraft-filling-station-in-open-field-36894444/ |
| `blog-glasses-fog-1.webp` | https://www.pexels.com/photo/close-up-photo-of-black-framed-eyeglasses-14214639/ |
| `blog-glasses-fog-2.webp` | https://www.pexels.com/photo/clear-glass-panel-with-water-droplets-531768/ |
| `blog-how-cleaners-remove-dirt-1.webp` | https://www.pexels.com/photo/abstract-close-up-of-oil-and-water-bubbles-33967141/ |
| `blog-how-cleaners-remove-dirt-2.webp` | https://www.pexels.com/photo/close-up-shot-of-a-hand-washing-9871625/ |
| `blog-industrial-cleaners-1.webp` | https://www.pexels.com/photo/close-up-of-precision-machined-metal-parts-28752153/ |
| `blog-industrial-cleaners-2.webp` | https://www.pexels.com/photo/a-person-wiping-a-part-of-a-metal-engine-7565174/ |
| `blog-lfp-vs-ncm-battery-1.webp` | https://www.pexels.com/photo/close-up-photo-of-batteries-698485/ |
| `blog-lfp-vs-ncm-battery-2.webp` | https://www.pexels.com/photo/charging-of-a-vehicle-i-9799743/ |
| `blog-metal-surface-treatment-1.webp` | https://www.pexels.com/photo/industrial-factory-floor-with-machinery-31352672/ |
| `blog-metal-surface-treatment-2.webp` | https://www.pexels.com/photo/industrial-powder-coating-process-in-action-36215204/ |
| `blog-new-tools-oil-coating-1.webp` | https://www.pexels.com/photo/5583081/ |
| `blog-new-tools-oil-coating-2.webp` | https://www.pexels.com/photo/1435909/ |
| `blog-paint-color-mismatch-1.webp` | https://www.pexels.com/photo/4616238/ |
| `blog-paint-color-mismatch-2.webp` | https://www.pexels.com/photo/5583126/ |
| `blog-painting-over-rust-1.webp` | https://www.pexels.com/photo/rusty-green-metal-gate-in-natural-setting-36875595/ |
| `blog-painting-over-rust-2.webp` | https://www.pexels.com/photo/woman-painting-a-metal-railing-13779227/ |
| `blog-phone-battery-lifespan-1.webp` | https://www.pexels.com/photo/black-android-smartphones-on-brown-wooden-surface-4387770/ |
| `blog-phone-battery-lifespan-2.webp` | https://www.pexels.com/photo/silhouette-photo-of-woman-taking-photo-of-sunset-1491025/ |
| `blog-plastic-container-stains-1.webp` | https://www.pexels.com/photo/homemade-chicken-stew-in-plastic-container-38003491/ |
| `blog-plastic-container-stains-2.webp` | https://www.pexels.com/photo/ripe-vegetables-and-glass-jars-placed-on-kitchen-counter-7262904/ |
| `blog-polyester-dye-transfer-1.webp` | https://www.pexels.com/photo/16678677/ |
| `blog-polyester-dye-transfer-2.webp` | https://www.pexels.com/photo/4386143/ |
| `blog-power-bank-swelling-1.webp` | https://www.pexels.com/photo/modern-power-bank-and-multi-connector-cable-on-grey-surface-34338614/ |
| `blog-power-bank-swelling-2.webp` | https://www.pexels.com/photo/collection-of-batteries-in-a-box-on-blue-background-38040016/ |
| `blog-printer-four-colors-1.webp` | https://www.pexels.com/photo/23534042/ |
| `blog-printer-four-colors-2.webp` | https://www.pexels.com/photo/9550363/ |
| `blog-purple-royal-color-1.webp` | https://www.pexels.com/photo/close-up-of-murex-shell-held-indoors-32965905/ |
| `blog-purple-royal-color-2.webp` | https://www.pexels.com/photo/close-up-photo-of-person-s-hand-4631973/ |
| `blog-range-hood-grease-1.webp` | https://www.pexels.com/photo/stainless-steel-cooking-pots-on-stove-11179240/ |
| `blog-range-hood-grease-2.webp` | https://www.pexels.com/photo/person-spraying-all-purpose-cleaner-to-a-cloth-9462314/ |
| `blog-road-salt-car-rust-1.webp` | https://www.pexels.com/photo/cars-on-city-street-in-winter-10720194/ |
| `blog-road-salt-car-rust-2.webp` | https://www.pexels.com/photo/rusty-vintage-car-wreck-16254081/ |
| `blog-rust-preventive-oils-1.webp` | https://www.pexels.com/photo/full-shot-of-rusty-screws-5571776/ |
| `blog-rust-preventive-oils-2.webp` | https://www.pexels.com/photo/close-up-view-of-auto-mechanical-gears-7568428/ |
| `blog-seaside-aircon-corrosion-1.webp` | https://www.pexels.com/photo/3964341/ |
| `blog-seaside-aircon-corrosion-2.webp` | https://www.pexels.com/photo/18262498/ |
| `blog-toy-pigment-heavy-metals-1.webp` | https://www.pexels.com/photo/plastic-toy-guns-5257434/ |
| `blog-toy-pigment-heavy-metals-2.webp` | https://www.pexels.com/photo/girl-holding-a-toy-7296459/ |
| `blog-ultramarine-history-1.webp` | https://www.pexels.com/photo/polished-lapis-lazuli-stone-on-white-background-37942952/ |
| `blog-ultramarine-history-2.webp` | https://www.pexels.com/photo/vibrant-frescoes-in-a-historic-roman-chapel-35708935/ |
| `blog-ultramarine-pigments-1.webp` | https://www.pexels.com/photo/different-colors-of-holi-powder-7176723/ |
| `blog-ultramarine-pigments-2.webp` | https://www.pexels.com/photo/close-up-shot-of-a-person-mixing-a-blue-paint-7256447/ |
| `blog-ultrasonic-cleaner-1.webp` | https://www.pexels.com/photo/5201938/ |
| `blog-ultrasonic-cleaner-2.webp` | https://www.pexels.com/photo/14593018/ |
| `blog-water-displacing-rust-spray-1.webp` | https://www.pexels.com/photo/close-up-shot-of-water-droplets-on-a-gold-surface-9821737/ |
| `blog-water-displacing-rust-spray-2.webp` | https://www.pexels.com/photo/hands-cleaning-bicycle-gears-with-cloth-outdoors-38597828/ |
| `blog-white-scale-deposits-1.webp` | https://www.pexels.com/photo/electric-glass-kettle-with-water-10965749/ |
| `blog-white-scale-deposits-2.webp` | https://www.pexels.com/photo/industrial-architecture-of-zollverein-in-essen-30321822/ |
| `blog-aluminum-pot-dishwasher-1.webp` | https://www.pexels.com/photo/3829559/ |
| `blog-aluminum-pot-dishwasher-2.webp` | https://www.pexels.com/photo/31523404/ |
| `blog-stainless-sink-rust-1.webp` | https://www.pexels.com/photo/9462311/ |
| `blog-stainless-sink-rust-2.webp` | https://www.pexels.com/photo/34295405/ |
| `blog-tv-monitor-screen-cleaning-1.webp` | https://www.pexels.com/photo/6980724/ |
| `blog-tv-monitor-screen-cleaning-2.webp` | https://www.pexels.com/photo/11370616/ |
| `blog-why-colors-fade-1.webp` | https://www.pexels.com/photo/rustic-abandoned-video-audio-studio-frontage-33611095/ |
| `blog-why-colors-fade-2.webp` | https://www.pexels.com/photo/towels-hanging-on-a-clothesline-10156021/ |
| `blog-why-rust-forms-1.webp` | https://www.pexels.com/photo/brown-chains-114108/ |
| `blog-why-rust-forms-2.webp` | https://www.pexels.com/photo/decaying-boat-moored-in-harbor-15766626/ |
| `blog-stainless-pot-polishing-residue-1.webp` | https://www.pexels.com/photo/man-polishing-at-grinder-9322929/ |
| `blog-stainless-pot-polishing-residue-2.webp` | https://www.pexels.com/photo/stainless-steel-pot-on-brown-wooden-board-8271803/ |
| `blog-power-bank-airplane-1.webp` | https://www.pexels.com/photo/airport-luggage-carts-loaded-with-colorful-bags-31234522/ |
| `blog-power-bank-airplane-2.webp` | https://www.pexels.com/photo/white-power-bank-and-blue-coated-wires-4072683/ |
| `blog-sandwich-panel-fire-1.webp` | https://www.pexels.com/photo/10501161/ |
| `blog-sandwich-panel-fire-2.webp` | https://www.pexels.com/photo/28553445/ |
