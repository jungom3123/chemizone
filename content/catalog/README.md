# 제품 카탈로그 관리

`products.json`은 검토한 개별 제품의 원본이다. `web_build/js/products_data.js`(검색 요약)와 `web_build/js/products-details.json`(원본 상세)은 생성 결과이므로 직접 수정하지 않는다.

- 제품 데이터에는 실제 제품명·등급과 사양 또는 구체적인 사용 설명이 있어야 한다.
- `recordType`은 `product`만 허용한다. 6개 대분류는 제품의 category 속성으로 기록한다.
- 제품군 제목, 제조사 목록, 표의 물성 항목명은 제품으로 등록하지 않는다. `non-product-titles.json`은 확인된 오등록 제목 목록이다.
- 원본 표의 제품명 열을 기준으로 항목을 만든다. Toda 표는 Variety가 아니라 Term이 등급이다. Chrome Oxide Green 표는 열에 제품명, 행에 물성이 있으므로 제품 열별로 전환한다.
- 여러 제품을 담은 목록은 각 실제 제품으로 분리한다. 제품명·C.I. Name·수치는 원문 값을 유지한다.
- 세척제처럼 표가 없어도 구체적인 제품 설명과 사용 방법이 있는 항목은 유지한다. 빈 사양 표는 화면에 출력하지 않는다.
- 같은 등급이라도 원본 사양이 다르면 임의로 합치지 않는다. 제품 ID는 고유해야 한다.

공개 파일과 LLM 문서 갱신:

```powershell
python scripts/build_site.py
```

이 명령은 전체 원본 검증 → 임시 HTML·JS·JSON·Markdown 생성 → 결과 검사 → 공개 폴더 교체 순서로 실행한다. 기존 개별 빌드 명령도 같은 진입점을 호출한다. 배포 ZIP은 `python scripts/package_cafe24.py`로 다시 생성한다.

이번 정리 내역은 `production_artifacts/catalog-cleanup.json`에 기록했다. 기존 원본 문서 자체는 보존했다.
