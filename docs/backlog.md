# 백로그

구현 전 요구사항을 기록한다. 착수할 때 이 문서와 `CLAUDE.md`를 먼저 읽고, 완료한 항목은 `CHANGELOG.md`에 옮긴 뒤 여기서 지운다.

## 1. 제품 포장 단위 (2026-12-10 등록)

제품 표의 "포장 단위" 열은 지금 모든 제품(413개)이 값이 없어 "-"로 보인다. 사용자가 제품별 포장 단위를 나중에 알려 주기로 했다. 받으면 `content/catalog/products.json`의 각 제품 `specs`에 `"포장 단위"` 항목으로 넣고(생성기 `scripts/build_product_catalog.py`의 `packaging()`이 `포장 단위` 또는 `Package`를 읽는다) 다시 빌드·검증한다.
