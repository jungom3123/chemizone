# 백로그

구현 전 요구사항을 기록한다. 착수할 때 이 문서와 `CLAUDE.md`를 먼저 읽고, 완료한 항목은 `CHANGELOG.md`에 옮긴 뒤 여기서 지운다.

## 1. 제품 포장 단위 (2026-12-10 등록)

제품 표의 "포장 단위" 열은 지금 모든 제품(413개)이 값이 없어 "-"로 보인다. 사용자가 제품별 포장 단위를 나중에 알려 주기로 했다. 받으면 `content/catalog/products.json`의 각 제품 `specs`에 `"포장 단위"` 항목으로 넣고(생성기 `scripts/build_product_catalog.py`의 `packaging()`이 `포장 단위` 또는 `Package`를 읽는다) 다시 빌드·검증한다.

## 3. 회사 소개 페이지 개선 (2026-12-12 등록)

사용자가 회사 소개서를 첨부하면 그 내용으로 회사 소개 페이지를 개선한다. 소개서를 받기 전에는 착수하지 않는다.

## 4. 제품 추가: HSC 전해액 첨가제 (2026-12-12 등록)

사용자가 카탈로그를 첨부하면 HSC 전해액 첨가제 제품을 `content/catalog/products.json`에 추가한다. 카탈로그의 사양 값·CAS 표기를 그대로 옮기고, 기존 제품 ID는 바꾸지 않는다.

## 5. 비즈니스 페이지 안료 브랜드 확인 (2026-12-15 등록)

비즈니스 페이지 문구 검토(2026-12-14) 11~15번. 사용자가 확인한 뒤 `content/business/page.json`의 안료 및 염료 라인업 표를 고친다. 확인할 것:

- 울트라마린 블루 취급 브랜드 "바이브란츠(Vibrantz), 수달산(Sudarshan)": 두 회사 제품을 실제로 취급하는지. 사이트 제품의 Nubiola 등급이 Vibrantz 제품인지(Nubiola → Ferro → Vibrantz).
- 이산화티타늄 "베네토(Venator)": Venator 제품을 취급하는지. 카탈로그 원문의 제조사 목록(Millennium, Hitox, Dupont, Huntsman, Ishihara, KERR-McGEE, 중국산)에는 없다. 이산화티타늄을 제품 목록에 올릴지.
- 티탄 옐로 "토마테크(Tomatec)": 이 회사 제품이 맞는지.
- 표기: 상호를 영문만 쓸지(Vibrantz, Sudarshan / Venator / Tomatec), 품목 이름을 "티탄 옐로"로 맞출지.

## 6. 전자소재 MEG 표기 확인 (2026-12-15 등록)

비즈니스 페이지 문구 검토 27번. 전자소재 라인업 표의 "MEG (Ethylene Glycol Monoethyl Ether)"가 취급 물질과 맞는지 확인한다. MEG는 보통 모노에틸렌글리콜(Monoethylene Glycol)의 약어이고, 에틸렌글리콜 모노에틸에테르는 보통 EGEE·ECS로 쓴다. 확인 뒤 약어나 풀이 가운데 하나를 고친다.
