from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'chemizone-compintel-2026-09-07.html'
if OUT.exists():
    raise SystemExit('Existing report: do not overwrite without checking.')

sources = {
 'catalog': dict(title='케미존 제품 카탈로그', publisher='케미존 제공 작업자료', date='작성일 미표기', url='../background_catalog/catalog_text.md', claim='BIOCLE 세척·방청, BIOCOAT 내식·친수 코팅, 안료 취급 기술 기반', note='원문 열람. 현행 TDS·SDS 및 실측 성능은 별도 확인 필요.'),
 'company': dict(title='케미존 회사소개', publisher='케미존 제공 작업자료', date='작성일 미표기', url='../background_catalog/company_introduction.md', claim='취급 제품 및 공장/연구소 소개', note='시설 장비, 생산능력, 처방 소유권을 입증하지 않음.'),
 'surtec_lt': dict(title='Low-temperature cleaning', publisher='SurTec', date='게시일 미표기', url='https://www.surtec.com/en/applications/industrial-parts-cleaning/low-temperature-cleaning/', claim='저온 세척, 탈유와 욕 수명, 041 LT 상온 세척·방청 포지셔닝', note='공식 제품 설명. 독립 비교시험 결과 아님.'),
 'master': dict(title='Master STAGES CLEAN 3011', publisher='Master Fluid Solutions', date='게시일 미표기', url='https://www.masterfluids.com/kr/ko/products/show-product-description.php?pid=CLEAN3011', claim='다금속 세척·방청, 실온 고압분사 저기포, 한국어 제품 안내', note='국내 거래가격·납기는 확인하지 않음. 무잔류 표제와 방청막 형성 설명을 구분.'),
 'skf': dict(title='A clean start for bearing performance', publisher='SKF Evolution', date='2020-08-13', url='https://evolution.skf.com/en/a-clean-start-for-bearing-performance/', claim='베어링 제조 중 오염 관리 및 여러 단계 세척의 필요성', note='제조 공정 사례. SKF 개선 수치를 케미존 제품 성능으로 옮기지 않음.'),
 'spg': dict(title='2025 Investor Relations', publisher='SPG / KRX KIND', date='2025-07 자료', url='https://kind.krx.co.kr/external/dst/irReference/16973/SPG%20IR_%EA%B8%B0%EC%97%85%EC%86%8C%EA%B0%9C%EC%84%9C_202507.pdf', claim='국내 정밀감속기 제조 기반', note='PDF 열람. 현재 약품 공급처·구매 의사 미확인.'),
 'nippon': dict(title='Functional Agents', publisher='Nippon Paint Surf Chemicals', date='게시일 미표기', url='https://www.nipponpaint-surf.com/en/products/functional_film/', claim='핀재 프리코팅·완성품 후코팅 구분, SURFALCOAT 프라이머/친수 제품', note='Dry Temp와 케미존 PMT의 정의가 같다고 가정하지 않음.'),
 'daikin': dict(title='Workshop services: Blygold treatment', publisher='Daikin UK', date='게시일 미표기', url='https://www.daikin.co.uk/en_gb/installers/support/workshop.html', claim='해안·오염 환경용 열교환기 내식 후처리 서비스', note='영국 적용 사례. 한국 구매량·케미존 적합성을 입증하지 않음.'),
 'iea': dict(title='Global Energy Review 2026: Technology — Heat pumps', publisher='IEA', date='2026년 보고서 / 2025년 판매', url='https://www.iea.org/reports/global-energy-review-2026/technology-heat-pumps', claim='2025 세계 판매 약 -2%, 유럽 +11%, 미국 약 -13%', note='지역별 시장 차이의 반증 근거. 코팅제 시장 규모와 다름.'),
 'lg': dict(title='고효율 히트펌프로 탄소감축 나선다', publisher='LG전자 / LG', date='2026-04-14', url='https://lg.co.kr/media/release/30035', claim='LG의 히트펌프 기반 탄소감축 사업 추진', note='제품 확대 방향의 신호. 코팅 공급자 모집 또는 인증 완료의 근거 아님.'),
 'surtec_ev': dict(title='Automotive brochure: Components Solutions', publisher='SurTec', date='원문 파일 표제 2024 / 정확한 발행일 미확인', url='https://www.surtec.com/ecomaXL/files/SurTec_Automotive_brochure.pdf?download=1&referringPage=SURTEC_EN_automotive', claim='알루미늄 배터리 냉각판 세척에 102 FL 명시', note='공식 검색 인덱스의 해당 본문 확인. 전체 PDF 직접 열람은 하지 않음; 구판은 용량 제한.'),
 'surtec102': dict(title='SurTec 102 FL', publisher='SurTec', date='게시일 미표기', url='https://www.surtec.com/fr/produits-et-services/surtec-102-fl/', claim='알루미늄용 약알칼리 세척 제품', note='공식 개별 제품 페이지 직접 열람. 102 FL HP와 별도 등급.'),
 'henkel_clean': dict(title='Boron-free cleaner for automotive aluminum components', publisher='Henkel', date='2023-10-18', url='https://www.henkel.com/press-and-media/press-releases-and-kits/2023-10-18-henkel-launches-high-performing-boron-free-cleaner-for-automotive-aluminum-components-1893274', claim='C-AK 14415, 알루미늄 배터리 하우징 등 저에칭·붕소 무첨가 세척 용도', note='공급사 설명. 구체 고객 라인 승인 상태는 미확인.'),
 'ecoclean': dict(title='E-Mobility Cleaning solutions', publisher='SBS Ecoclean Group', date='게시일 미표기', url='https://emobility-parts-cleaning.com/', claim='냉각 유로·용접·접착 오염 문제 및 습식 외 대체 세척 공정', note='설비사 설명. 모든 부품에 습식 화학 세척이 필수라는 주장 배제.'),
 'hanjung': dict(title='한중엔시에스 기업설명회 자료', publisher='한중엔시에스 / KRX KIND', date='2025-07-02', url='https://kind.krx.co.kr/external/dst/irReference/16945/250702%20%ED%95%9C%EC%A4%91%EC%97%94%EC%8B%9C%EC%97%90%EC%8A%A4%20%EA%B8%B0%EC%97%85%EC%84%A4%EB%AA%85%ED%9A%8C(IR)%20%EC%9E%90%EB%A3%8C%20V9.pdf', claim='알루미늄 냉각판 제조와 브레이징 라인, EV 제품 개발 방향', note='PDF 20·24·34쪽. 2026년 EV 양산 완료로 확대하지 않음.'),
 'borer': dict(title='deconex OP: Optoelectronics cleaning', publisher='Borer Chemie', date='게시일 미표기', url='https://www.borer.swiss/en/deconex-op', claim='맨유리 가공 후·AR 코팅 전 세척 및 센서 커버유리 적용', note='제조사 공정 설명. 케미존 LCD 세정제의 광학 승인 근거 아님.'),
 'borer163': dict(title='Download centre: deconex OP 163', publisher='Borer Chemie', date='게시일 미표기', url='https://www.borer.swiss/en/downloadcenter', claim='정밀광학용 중성·salt-free 농축액 분류', note='공식 다운로드 목록 확인. 별도 농도·성능 수치는 추정하지 않음.'),
 'optron': dict(title='BPF', publisher='옵트론텍', date='게시일 미표기', url='https://www.optrontec.net/en/bandpassfilter', claim='광학 필터와 전용 AVI 미세먼지/결함 검사', note='공식 제품 페이지. 현재 세정제 수요와 교체 계획 미확인.'),
 'henkel_pre': dict(title='BONDERITE M-NT E Technical Data Sheet', publisher='Henkel', date='2022-11', url='https://datasheets.tdx.henkel.com/BONDERITE-M-NT-E-en_GL.pdf', claim='무크롬 반응형 전환피막, 수세 및 욕 관리 요구', note='공식 TDS 직접 열람. 최신 거래용 TDS 확인 필요.'),
 'shepherd': dict(title='Arctic IR Reflective Pigment Technology', publisher='Shepherd Color', date='2025-06-30', url='https://www.shepherdcolor.com/shepherd-colors-arctic-ir-reflective-pigment-technology/', claim='유색 IR 반사 안료 기술 및 도료 응용', note='안료 기능과 완제품 함체의 내부온도 저감은 별도 검증 대상.'),
}

def cite(*keys):
    return '<span class="cite">근거: ' + ' · '.join('<a href="'+escape(sources[k]['url'],quote=True)+'">'+escape(sources[k]['publisher']+' '+sources[k]['title'])+'</a>' for k in keys) + '</span>'

parts=[]
def add(s): parts.append(s)

add('''<header class="hero"><div class="eyebrow">사업개발 검토 · 2026.09.07</div><h1>케미존의 기술로 접근할<br>다음 제조업 제품 시장</h1><p class="deck">세척제 · 산업용 코팅 · 표면처리<br>기술의 연속성과 고객 공정의 구매 이유를 기준으로 선별한 6개 후보</p><div class="meta">독자: 경영진·연구개발·기술영업 / 범위: 국내 제조업 고객 우선, 해외 경쟁 제품 비교</div></header>
<nav aria-label="보고서 목차"><a href="#overview">Overview · 추천</a><a href="#opportunities">사업 후보</a><a href="#competitors">Competitors · 경쟁</a><a href="#guidance">Guidance · 실행</a><a href="#sources">Sources · 출처</a></nav>
<main><section id="overview"><div class="eyebrow">Overview</div><h2>저온 세척과 핀재 코팅부터 검증하는 것이 합리적입니다.</h2><p class="lead">첫 검증 대상은 <strong>정밀 구동부품용 저온·유분리 세척제와 공정간 방청제</strong>, 그리고 <strong>히트펌프·공조 핀재용 내식 프라이머와 친수 상도</strong>입니다. ESS·전기차 알루미늄 냉각판 세척은 다음 성장 후보로 추천합니다.</p><p>이 순서는 시장규모나 예상 수익률 순위가 아닙니다. 제공된 카탈로그에서 확인한 기능·기재·적용 공정의 유사성, 신규 검증 부담, 고객 현장에서 구매 이유를 입증할 수 있는지를 비교한 사업개발 판단입니다. 신제품은 약품으로 제조·공급하고, 공정 지원은 채택을 돕는 부가 기능으로 두는 구상입니다.</p>
<div class="notice"><strong>판단의 전제</strong><p>현재 작업 폴더의 케미존을 사용자 회사로 보고 조사했습니다. 회사소개와 카탈로그는 확인했지만, 품목별 자체 제조 여부·처방 변경 권한·현재 생산량·납품 실적·시험장비·개발 예산은 확인하지 못했습니다. 따라서 아래의 ‘활용 기술’은 카탈로그상 연결 근거이며, 신규 용도의 양산 적합성 판정은 아닙니다.</p></div>'''+cite('catalog','company'))

add('''<h3>6개 후보의 우선순위</h3><div class="table-wrap"><table><thead><tr><th>순위</th><th>판매할 제품 / 첫 시장</th><th>기존 기술과 거리</th><th>가장 큰 관문</th><th>권장 판단</th></tr></thead><tbody>
<tr><td>1</td><td><a href="#opp1">저온·유분리 세척 + 방청</a><br>기어·샤프트·베어링·정밀감속기 부품</td><td>가까움</td><td>실제 가공유에서 세척·욕 수명·후공정 상용성</td><td>첫 현장 검증</td></tr>
<tr><td>2</td><td><a href="#opp2">내식 프라이머 + 친수 상도</a><br>히트펌프·공조·제습기 핀재</td><td>가장 가까운 코팅 분야</td><td>성형 후 내식성·장기 친수성·고객 라인 승인</td><td>첫 코팅 검증</td></tr>
<tr><td>3</td><td><a href="#opp3">알루미늄 저잔류 탈지제</a><br>ESS·EV 냉각판 / 배터리 외장부품</td><td>가까우나 청정도 검증 추가</td><td>비에칭·잔류·접합·유로/누설</td><td>공정 1개부터 공동 검증</td></tr>
<tr><td>4</td><td><a href="#opp4">광학유리 가공 후 세척제</a><br>산업용 센서 커버유리·광학 필터</td><td>LCD 세척과 인접</td><td>입자·헤이즈·코팅 밀착·재현성</td><td>LCD 실적 확인 후 확대</td></tr>
<tr><td>5</td><td><a href="#opp5">무크롬 도장 전처리제</a><br>일반 산업용 알루미늄 외함·브래킷</td><td>새 반응형 피막 역량 필요</td><td>전환피막 처방·욕 관리·도장 내구성</td><td>공동개발 조건부</td></tr>
<tr><td>6</td><td><a href="#opp6">유색 차열 상도 / 안료 분산체</a><br>옥외 제어함·설비 커버</td><td>안료 활용 가능, 완제품 역량 미확인</td><td>기존 도장 대비 실익·내후성·지불의사</td><td>소규모 틈새 실증</td></tr>
</tbody></table></div><p class="small">순위는 조사자의 정성 평가입니다. 기술 인접성을 가장 먼저 보고, 신규 설비·검증 부담과 고객 접근성을 다음으로 판단했습니다. 이미 동일 업종에 납품 중이라면 해당 후보는 신규 분야가 아닌 제품 등급 확대에 해당하므로 우선순위를 조정해야 합니다.</p>
<h3>실제로 차용할 수 있는 기술</h3><div class="table-wrap"><table><thead><tr><th>자료에서 확인한 자산</th><th>해당 제품</th><th>신규 분야에 가져갈 요소</th><th>확인하지 못한 부분</th></tr></thead><tbody>
<tr><td>수계 세척·저기포·유분 분리</td><td>BIOCLE-830LS, B52, 63SB, 7D</td><td>계면활성제 조합, 소재 적합성, 스프레이/침지 공정 적용</td><td>신규 오일별 세척력·탈유율·욕 수명</td></tr>
<tr><td>공정간 박막 방청</td><td>BIOCLE-87NR, 878NR</td><td>수계 방청, 건조 얼룩 억제, 세척 후 공정 연결</td><td>방청기간·그리스·접착·용접 상용성</td></tr>
<tr><td>저이온 LCD 유리 세정</td><td>BIOCLE-G200, LC350S</td><td>고순도 원료·저기포·입자 제거·린스 공정</td><td>현재 관리 이온 규격·분석능력·광학 기재 적합성</td></tr>
<tr><td>알루미늄 내식·친수 박막</td><td>BIOCOAT Primer-1080/2080/3733, Top-3080/3708</td><td>고분자 피막, 하도/상도 조합, 고온 롤코팅 적용</td><td>저온 후코팅·동결/제상 내구·신규 OEM 승인</td></tr>
<tr><td>기능성 안료 취급</td><td>IR 반사 안료, 금속복합산화물 안료 등</td><td>원료 선정과 색상 응용</td><td>자체 안료 합성·분산 제조·완성 도료 내구성</td></tr>
</tbody></table></div>'''+cite('catalog'))
add('''<p class="small">카탈로그의 B52 사용농도에는 ‘원액 사용’ 표기가 있고, Primer-2080 설명 일부에는 1080 품명이 섞여 있습니다. 신제품 배합·원가 계산 전에 현행 TDS로 정정 여부를 확인해야 합니다. 카탈로그의 ‘후공정 영향 없음’, ‘친환경’ 등 표현을 신규 용도나 현재 규제 적합성까지 확대하지 않았습니다.</p></section>''')

add('''<section id="opportunities"><div class="eyebrow">제품별 사업 기회</div><article id="opp1"><span class="rank">01 · 우선 검증</span><h2>정밀 구동부품용 저온·유분리 세척제</h2><p class="lead">로봇 감속기, 베어링, 기어·샤프트 가공사의 오일·미립자 제거와 공정간 녹 문제를 겨냥합니다.</p><p><strong>제안 제품:</strong> 스프레이용 저기포 수계 탈지제와 별도 박막 방청제. B52의 유분 분리, 830LS의 저온 적용, 87NR/878NR의 방청 기능을 출발점으로 삼습니다. 이는 기존 완제품을 단순 혼합하라는 제안이 아니라, 필요한 기능을 새 용도에 맞게 재설계하는 방향입니다.</p><p>SKF는 베어링 부품을 중요 공정 사이와 최종 조립 전에 여러 차례 세척한다고 설명합니다. 따라서 로봇이라는 최종 산업명보다 실제 부품의 가공·연삭 공정에 접근하는 것이 타당합니다. 먼저 기어·샤프트·베어링 링 가공사와 연삭 협력사를 검토하고, 정밀감속기 제조사를 승인 고객으로 연결하는 접근을 권합니다.</p>'''+cite('catalog','skf','spg')+'''
<div class="pair"><div><h3>고객이 구매할 이유</h3><p>현재보다 낮은 온도에서 같은 청정도를 얻고, 분리된 오일을 회수해 세척액 교환과 라인 정지를 줄일 수 있다면 구매 이유가 생깁니다. 반복 보충되는 세척제·방청제 공급을 기본 매출로 하고 농도·오염 관리 지원을 붙입니다.</p></div><div><h3>추가로 증명할 것</h3><p>실제 절삭·연삭유가 섞인 액에서 탈유성과 세척력이 함께 유지되는지 확인해야 합니다. 유분 분리는 스키머·코얼레서·여과 등 설비와 함께 평가하고, 저온 운전에서 미생물·냄새·거품 및 재오염을 살핍니다.</p></div></div>
<p><strong>경쟁:</strong> SurTec의 저온 세척·방청과 Master CLEAN 3011이 이미 존재합니다. ‘저온’, ‘세척+방청’ 자체는 차별점이 약합니다. 특정 가공유·소재·설비에서 부품당 총공정비가 낮아지는지를 보여줘야 합니다.</p>'''+cite('surtec_lt','master')+'''
<div class="gate"><strong>진입 관문</strong> 현행품 대비 잔류유·입자, 플래시 러스트, 건조 얼룩, 욕 수명과 폐액량을 비교합니다. 최종 그리스와 방청막의 상용성이 나쁘면 별도 린스를 두거나 최종 세척용 등급을 분리합니다. 박막 방청과 최종 무잔류 세척을 같은 요구로 취급하지 않습니다.</div></article>''')

add('''<article id="opp2"><span class="rank">02 · 가장 가까운 코팅 확장</span><h2>히트펌프·공조 핀재용 내식·친수 코팅</h2><p>판매 제품은 알루미늄 스트립용 프라이머와 친수 상도입니다. BIOCOAT의 기존 기재·박막·롤코팅 공정을 유지하면서, 히트펌프·제습기·상업용 공조기의 핀재 조건에 맞춘 등급을 만드는 방향입니다. 직접 구매자는 핀재 코팅업체·코일 가공업체·열교환기 제조사이고, 최종 공조 OEM이 규격 승인에 참여할 수 있습니다.</p>'''+cite('catalog')+'''
<p>Nippon Paint Surf Chemicals는 핀재 프리코팅과 완성 열교환기 후코팅을 별도로 판매하며, 친수 피막이 핀 사이 결로수 브리지를 억제하는 용도를 설명합니다. Daikin UK가 해안·오염 환경에 Blygold 후처리를 제공하는 사례도 내식성에 실제 구매 용도가 있음을 보여줍니다. 다만 영국의 후코팅 서비스 사례는 국내 핀재 약품 수요량의 증거가 아닙니다.</p>'''+cite('nippon','daikin')+'''
<div class="notice"><strong>기존 제품과 새 제품의 경계</strong><p>카탈로그의 건조조건은 PMT 240~250℃입니다. 조립된 열교환기에 적용하는 저온 후코팅은 별도 경화·도포·침투 설계가 필요합니다. Nippon의 Dry Temp 표기를 당사 PMT와 직접 비교해 절감률을 계산해서도 안 됩니다. ‘수계’라는 이유로 상온경화가 가능하다고 볼 수 없습니다.</p></div>
<h3>범용 친수 도료에서 한 단계 더 가려면</h3><p>고객의 실제 불량에 따라 성형 후 균열·밀착, 장기 습윤 후 친수성, 배수, 냄새, 반복 동결·제상 조건을 평가합니다. 친수성이 높다는 사실만으로 방빙·제상 성능이 좋아진다고 단정하지 말고, 실제 열교환기의 열성능·공기압력손실까지 확인합니다. 제습기용과 실외 히트펌프용 요구는 각각 정해야 합니다.</p>
<p><strong>수요 판단:</strong> LG는 2026년에도 히트펌프 활용 사업을 추진하고 있습니다. 반면 IEA에 따르면 2025년 세계 판매는 약 2% 감소했고 유럽은 11% 증가, 미국은 약 13% 감소했습니다. 기술적 인접성 때문에 추천하지만 ‘전 세계 급성장’을 근거로 재고나 생산능력을 먼저 늘리는 것은 권하지 않습니다.</p>'''+cite('lg','iea')+'''
<div class="gate"><strong>진입 관문</strong> 고객의 합금·두께·프레스유·라인 속도·경화조건을 확보하고, 성형 후 피막과 반복 습윤·부식·실기 성능을 현행품과 비교합니다. 카탈로그상 보증기간 3개월도 현행 여부를 확인해 재고·배송 조건에 반영합니다. 이미 같은 핀재 고객에게 판매 중이면 새로운 산업 진출보다 고성능 등급 확대 사업으로 정의합니다.</div></article>''')

add('''<article id="opp3"><span class="rank">03 · 고객 공정과 공동 개발</span><h2>ESS·전기차 냉각판용 알루미늄 저잔류 세척제</h2><p class="lead">첫 제품은 접합 전 가공유를 제거하는 비변색·저잔류 탈지제로 좁히는 것이 좋습니다.</p><p>BIOCLE-7D의 알루미늄 세척, B52의 탈유, G200/LC350S의 저이온 관리 기술을 검토 출발점으로 사용할 수 있습니다. 배터리 셀 내부나 전해액 제조용 약품으로 들어가는 구상이 아니라 냉각판·하우징 등 금속부품 생산 공정에 공급하는 사업입니다.</p>'''+cite('catalog')+'''
<p>SurTec는 자동차 배터리 열관리용 알루미늄 냉각판에 102 FL을 제시하며 린스 후 매우 낮은 세척제 잔류를 강조합니다. Henkel의 C-AK 14415는 알루미늄 배터리 하우징 등에 쓰이는 저에칭 세척 용도를 공개했습니다. 시장에 해당 약품 용도가 이미 존재하므로, 신규 화학 원리보다 합금·오염·설비별 최적화가 핵심입니다.</p>'''+cite('surtec_ev','surtec102','henkel_clean')+'''
<p><strong>국내 접근 예시:</strong> 한중엔시에스의 2025년 IR은 알루미늄 냉각판 제조기술과 EV/ESS Cooling Plate 브레이징 라인을 소개합니다. 이 회사 및 유사 냉각부품 가공·접합 업체는 공정 인터뷰 후보입니다. 자료에 기재된 EV 제품 개발을 2026년 양산 완료로 해석하지 않았으며, 현재 세척제 구매 의사는 미확인입니다.</p>'''+cite('hanjung')+'''
<h3>부품과 공정을 먼저 나눠야 합니다</h3><p>브레이징 전 탈지, 브레이징 후 플럭스 제거, 용접 전 접합부 세척, 유로 내부 최종 세척은 다른 작업입니다. 일반 유분 세척제로 산화막·플럭스·실리케이트를 모두 제거한다고 약속하면 안 됩니다. Ecoclean이 습식 외 레이저·플라즈마·스팀 등을 함께 제시하므로, 화학 세척이 적합한 공정인지부터 판단해야 합니다.</p>'''+cite('ecoclean')+'''
<div class="gate"><strong>진입 관문</strong> 실제 합금·클래드재의 변색/질량변화, 비휘발 잔류물·입자·필요 이온, 접합/접착 강도 및 누설·유로 성능을 확인합니다. 초기에는 외부 표면 탈지 1개 공정을 선택하고, 냉각액과 접촉하는 내부 최종 세척은 별도 승인 범위로 둡니다.</div></article>''')

add('''<article id="opp4"><span class="rank">04 · LCD 실적 확인 시 상향</span><h2>산업용 센서 커버유리·광학 필터 세척제</h2><p>G200/LC350S의 저이온·저기포 유리 세척 경험을 바탕으로, 가공 후 또는 코팅 전 맨유리에서 시작합니다. 판매 제품은 연마잔사·유분·입자 제거용 수계 농축액입니다. 완성 센서 모듈과 이미 코팅된 표면은 검증 항목이 늘어나므로 첫 제품 범위에서 분리합니다.</p>'''+cite('catalog')+'''
<p>Borer는 센서 커버유리의 가공 후·AR 코팅 전 세척을 설명하며, deconex OP 163을 중성·salt-free 정밀광학 세척액으로 분류합니다. 국내 옵트론텍은 BPF 제품과 전용 AVI 미세먼지·결함 검사를 공개하고 있어 광학 가공·코팅 업체라는 고객 유형을 확인할 수 있습니다. 이들의 구매처나 교체 계획은 확인하지 못했습니다.</p>'''+cite('borer','borer163','optron')+'''
<p><strong>진입 관문:</strong> 실제 유리의 투과율·헤이즈·미세 손상·입자·코팅 밀착을 린스수·초음파·여과·건조 조건과 함께 비교합니다. 케미존이 지금도 LCD 분야에 납품하며 이온·입자 데이터를 관리한다면 우선순위를 2~3위로 높일 수 있습니다. 카탈로그의 ‘저이온’ 문구만으로는 최종 광학 세척 적합성을 입증할 수 없습니다.</p></article>''')

add('''<article id="opp5"><span class="rank">05 · 새 반응형 피막 기술 필요</span><h2>일반 산업부품용 무크롬 도장 전처리제</h2><p>알루미늄 외함·브래킷·판금품의 분체/액체도장 전에 쓰는 반응형 전환피막 약품입니다. 기존 알루미늄 세척·내식 경험을 활용할 수 있지만, 고분자 프라이머를 그대로 전환피막 약품으로 볼 수는 없습니다. 처방과 욕 분석 기술을 확보할 공동개발 파트너가 있을 때 진행하는 편이 좋습니다.</p>
<p>Henkel M-NT E TDS는 무크롬 반응형 전처리와 탈지·수세·전환처리·건조, pH와 농도 관리 등을 제시합니다. 따라서 ‘무크롬’이라는 이름만으로 차별화하기보다 특정 도장라인의 밀착 불량·욕 수명·총공정비를 개선하는 제품이 필요합니다.</p>'''+cite('catalog','henkel_pre')+'''
<p><strong>추가 검증:</strong> 합금별 도장 밀착·습윤밀착·부식 및 욕 오염 내성을 평가합니다. 초기에 일반 산업부품 1개 소재·도장 조합을 선택하고, 자동차 구조체·항공 등 승인 부담이 큰 적용처는 이후로 둡니다. 최신 원료 정보와 고객 요구조건을 확인하기 전 환경적 무해성이나 폐수처리 불필요를 주장해서는 안 됩니다.</p></article>
<article id="opp6"><span class="rank">06 · 지정 색상 고객의 틈새</span><h2>옥외 산업장비 외함용 유색 차열 도료</h2><p>지정 회색·짙은 색상을 유지해야 하는 옥외 제어함과 설비 커버를 대상으로, 태양열 흡수를 줄이는 상도 또는 도료사에 공급할 안료 분산체를 검토합니다. 카탈로그의 IR 반사 안료 취급은 연결 근거이지만 자체 안료 합성이나 완성 도료 제조역량의 증거는 아닙니다.</p>'''+cite('catalog')+'''
<p>Shepherd의 Arctic 기술은 유색 안료의 IR 반사 응용을 설명합니다. 케미존은 시판 내후성 바인더와 배합하거나 도료사와 공동 개발하는 경로를 검토할 수 있습니다. 새 수지 합성을 전제할 필요는 없습니다.</p>'''+cite('shepherd')+'''
<p><strong>사업성을 가르는 시험:</strong> 같은 색상·광택·도막두께에서 태양반사율과 일사 가열을 비교하고, 실제 함체 내부온도까지 확인합니다. 내후성·부착·부식 시험도 필요합니다. 태양열 흡수 저감은 내부 발열 제거, 방열, 단열과 같은 개념이 아닙니다. 기존 흰색 도장이 충분하고 색상 제약도 없다면 추가 가격을 받을 이유가 약하므로 우선 고객에서 제외합니다.</p></article></section>''')

add('''<section id="competitors"><div class="eyebrow">Competitors</div><h2>기능 이름보다 고객 공정에서 비교해야 합니다.</h2><p>아래 5개사는 적용 분야별 벤치마크입니다. 공개 제품 설명에서 강점과 구매 이유를 읽었으며, 케미존 대비 승패·가격·국내 점유율을 판정하지 않았습니다. 국내에도 대체 공급사가 있을 수 있으므로 이 표를 국내 경쟁사 전체 목록으로 해석하면 안 됩니다.</p>
<div class="table-wrap"><table><thead><tr><th>비교 영역</th><th>케미존 자료상 출발점</th><th>판정</th><th>주요 경쟁 압력</th></tr></thead><tbody>
<tr><td>저온 세척·방청</td><td>830LS + B52 + 87NR/878NR 기능</td><td>성능 우열 미정</td><td>SurTec / Master의 상용 복합기능</td></tr>
<tr><td>핀재 내식·친수 코팅</td><td>BIOCOAT Primer / Top 시스템</td><td>기술 인접성 높음, 우열 미정</td><td>Nippon의 프리코팅·후코팅 분화</td></tr>
<tr><td>Al 냉각판·하우징 세척</td><td>7D와 저이온 세척 경험</td><td>신규 용도 검증 필요</td><td>SurTec / Henkel의 용도별 제품</td></tr>
<tr><td>광학 세척</td><td>G200 / LC350S</td><td>광학 승인 미확인</td><td>Borer의 광학 공정별 제품·지원</td></tr>
<tr><td>무크롬 전환피막</td><td>고분자 내식 코팅 경험</td><td>별도 기술 확보 필요</td><td>Henkel의 반응형 전처리와 욕 관리</td></tr>
</tbody></table></div>
<div class="competitor"><h3>SurTec</h3><p><strong>확인:</strong> 041 LT 등의 저온 세척·방청 포트폴리오와 102 FL 냉각판 세척 용도. <strong>구매 이유:</strong> 저온 운전, 오염 관리, 후공정 잔류 요구를 제품별로 설명합니다.</p><p><strong>경쟁 대응 가설:</strong> 특정 국내 가공유와 고객 설비에서 시험 데이터를 확보하고, 욕 수명·재오염·부품당 비용으로 비교합니다. 공개 자료에는 이 회사가 고객을 잃는 이유가 없습니다. 가격이 높다거나 대응이 느리다고 주장할 근거도 없습니다.</p>'''+cite('surtec_lt','surtec_ev')+'''</div>
<div class="competitor"><h3>Master Fluid Solutions</h3><p><strong>확인:</strong> CLEAN 3011은 실온 고압분사 조건의 저기포 세척과 얇은 방청막을 설명합니다. 한국어 제품 자료도 제공하므로 해외 제품이라는 이유만으로 고객 접근성이 낮다고 볼 수 없습니다.</p><p><strong>경쟁 대응:</strong> 단순 기능 수가 아니라 고객 현행품 대비 탈유·방청·욕 수명 결과를 제시합니다. ‘무잔류’라는 표제만 보고 유기성 방청막도 전혀 없다고 해석하지 않습니다.</p>'''+cite('master')+'''</div>
<div class="competitor"><h3>Nippon Paint Surf Chemicals</h3><p><strong>확인:</strong> SURFALCOAT 455 프라이머, 160·9300 친수 코팅과 pre/post 적용 구분. <strong>구매 이유:</strong> 핀재와 완성 열교환기 등 적용 조건별 선택지가 있습니다.</p><p><strong>경쟁 대응:</strong> 고객 핀재의 성형 후 내식·장기 배수 문제에 맞춘 등급을 입증합니다. ‘친수+내식’ 조합만으로 독자성이나 우위를 주장하지 않고, 건조온도와 PMT를 같은 조건으로 맞춘 후 비교합니다.</p>'''+cite('nippon')+'''</div>
<div class="competitor"><h3>Henkel</h3><p><strong>확인:</strong> C-AK 14415의 알루미늄 저에칭 세척과 M-NT E의 무크롬 반응형 전처리. 세척과 피막 공정 모두 비교 대상이 됩니다.</p><p><strong>경쟁 대응:</strong> 첫 알루미늄 합금·오염·도장 조합에 범위를 좁혀 총공정비와 품질을 검증합니다. 케미존이 같은 OEM 승인을 받았다거나, 무크롬이 새 독점 기술이라고 설명할 수 없습니다.</p>'''+cite('henkel_clean','henkel_pre')+'''</div>
<div class="competitor"><h3>Borer Chemie</h3><p><strong>확인:</strong> deconex OP의 광학 공정별 세척과 OP 163 중성·salt-free 제품. <strong>구매 이유:</strong> 세정액과 코팅 전 청정도·공정 지원을 함께 제공합니다.</p><p><strong>경쟁 대응:</strong> 케미존 LCD 실적의 이온·입자 데이터를 확보하고 맨유리 한 종류에서 재현성을 증명합니다. LCD 납품이 모든 렌즈·코팅 표면에 대한 적합성을 뜻하지는 않습니다.</p>'''+cite('borer','borer163')+'''</div>
<p class="small">경쟁사의 공개 주장과 제품 존재는 확인했지만 직접 비교시험·현재 고객 이탈 사유·국내 가격표는 확보하지 못했습니다. 국산이라는 이유만으로 저렴함, 빠른 납기, 성능 우위를 확정하지 않았습니다.</p></section>''')

add('''<section id="guidance"><div class="eyebrow">Guidance</div><h2>실제 고객 시료로 첫 제품 범위를 정하세요.</h2><p>‘국산 세척제입니다’보다 ‘현재 가공유와 부품을 받아, 합의한 청정도와 방청 조건을 유지하면서 부품당 공정비를 비교하겠습니다’라는 접근이 적합합니다. 아래는 연구·기술영업 검토용 제안이며 실제 고객 연락이나 샘플 발송을 수행한 것은 아닙니다.</p>
<h3>초기 접촉 대상과 확인할 내용</h3><div class="table-wrap"><table><thead><tr><th>분야 / 공개 확인 예시</th><th>찾을 담당 기능</th><th>첫 인터뷰에서 확인할 것</th></tr></thead><tbody>
<tr><td>정밀감속기·가공부품<br>SPG와 유사한 제조사</td><td>생산기술·품질, 기어/샤프트 가공 담당</td><td>실제 세척 공정의 위치, 가공유, 소재, 교환 주기, 부식과 잔류 허용범위</td></tr>
<tr><td>공조 핀재<br>핀재 코팅·열교환기 제조사</td><td>코팅공정·재료개발·품질 및 OEM 승인 기능</td><td>약품 직접 구매 여부, 현행 하도/상도, 프레스 불량, 배수·부식 규격, 경화 조건</td></tr>
<tr><td>ESS 냉각판<br>한중엔시에스와 유사한 제조사</td><td>성형·브레이징 생산기술, 품질, 구매</td><td>접합 전/후 세척 구분, 클래드/합금, 플럭스 유무, 내부 유로·잔류·누설 요구</td></tr>
<tr><td>광학 필터<br>옵트론텍과 유사한 가공·코팅사</td><td>세정공정·코팅공정·광학품질</td><td>유리 종류, 연마제, 코팅 전/후, 입자·헤이즈·코팅 밀착 규격</td></tr>
</tbody></table></div>'''+cite('spg','hanjung','optron')+'''
<p class="small">명시한 기업은 해당 제품 분야의 존재를 확인한 예시입니다. 케미존 고객, 유효 영업 리드, 신규 공급사 선정 중인 기업으로 확인한 것은 아닙니다. 기존 거래관계와 중복되는지도 확인이 필요합니다.</p>
<h3>90일 초기 검증안</h3><p class="small">아래 기간은 업무 배분을 위한 제안입니다. 개발 완료·인증·매출 발생 시점을 약속하는 일정이 아니며, 고객 승인과 장기 내구시험은 더 오래 걸릴 수 있습니다.</p>
<div class="timeline"><div><b>1~2주 · 기반 확인</b><p>현행 세척/방청 제품 1계열과 코팅 1계열의 자체 제조 여부, 처방 권한, TDS·SDS·원가·시험설비를 확인합니다. 실제 양산 중인 제품을 출발점으로 확정합니다.</p></div><div><b>3~4주 · 고객 공정 선택</b><p>업종별 공정 인터뷰를 진행하고, 시험 가능한 고객의 실물 부품·오염유·현행품·합격 기준을 확보합니다. 첫 세척 공정과 첫 핀재 조합을 각각 1개로 제한합니다.</p></div><div><b>5~8주 · 비교시험</b><p>현행품 대조군을 포함해 오염·온도·시간·농도·수질 조건을 기록합니다. 반복 시료에서 청정도·부식/친수성·후공정 품질을 비교하고, 비용 계산에 쓸 보충량과 소요량을 측정합니다.</p></div><div><b>9~13주 · 현장 진행 판단</b><p>고객과 합의한 기준을 통과한 것만 라인시험·견적 협의로 진행합니다. 실제 현장 결과와 수익성으로 확대·보완·중단을 결정합니다. 통과하지 않은 분야는 성능 주장이나 과잉 재고를 만들지 않습니다.</p></div></div>
<h3>수익성은 시장 성장률보다 사용량에서 계산합니다.</h3><div class="formula"><p><strong>세척제 연간 매출</strong> = 고객별 연간 보충량·교환량·건욕량에서 구한 원액 kg × 계약 원/kg의 합계</p><p><strong>코팅제 연간 원액 수요</strong> = 실제 도포면적 m² × 건조 도막중량 g/m² ÷ 1,000 ÷ 고형분 질량분율 ÷ 도착효율 + 별도로 확인한 폐기·손실량</p><p><strong>공헌이익</strong> = 매출 − 원료·제조변동비 − 포장·운송 − 직접 시험/현장지원·반품 등 증분비용</p></div>
<p>코팅은 하도·상도와 양면 도포를 각각 계산하고, 면적과 효율에 중복 손실을 넣지 않아야 합니다. 부품당 고객 비용에는 약품 외 에너지·물·폐액처리·가동중단·불량을 함께 넣습니다. 현재 kg 단가·사용량·원가·전환 고객 수가 없어 매출액과 투자회수기간은 산출하지 않았습니다.</p>
<h3>초기 포트폴리오에서 뒤로 둘 분야</h3><p>반도체 전공정 초고순도 약품, 배터리 셀 내부 기능성 코팅, 의료·항공 부품의 최종 승인용 세정제는 이번 자료만으로 기술의 연속성을 입증하기 어렵습니다. 난연제 취급을 근거로 배터리 열폭주 방지 코팅 제조역량을 가정하는 것도 무리입니다. 우선 선택한 금속·유리 공정의 재료 적합성을 검증하는 데 개발 자원을 집중하는 편이 낫습니다.</p>
<div class="notice"><strong>추천을 가장 크게 바꿀 사내 정보</strong><p>품목별 자체 제조/유통 구분, 현재 매출 상위 업종, 현행 납품 TDS와 고객 시험성적, 시험장비·개발 인력, 기존 고객의 반복 불량 요청입니다. 특히 BIOCOAT가 실제 주력 제조 품목이면 핀재 코팅을 1순위로, G200/LC350S에 현행 양산 데이터가 충분하면 광학 세척을 상위권으로 조정할 수 있습니다.</p></div></section>''')

add('''<section id="sources"><div class="eyebrow">Sources</div><h2>근거와 남은 정보 공백</h2><p>열람 기준일은 2026년 9월 7일입니다. 경쟁사 공식 자료는 ‘그 회사가 해당 제품·용도를 공개한다’는 근거이며 독립 성능 인증으로 취급하지 않았습니다. 국내 제조사 자료는 제조 분야의 존재를 확인하는 데 사용했습니다.</p><p><strong>사용한 자료:</strong> 작업 폴더의 회사소개·카탈로그, 공식 제품/TDS, 제조사 IR, IEA 보고서. <strong>미확보:</strong> 케미존의 현행 제조·원가·품질 자료와 고객 구매량/교체 의사. <strong>이번 범위에 사용하지 않은 자료:</strong> CRM, 내부 메시지·회의 기록, 유료 영업정보. 특정 거래의 상태를 판정하는 요청이 아니므로 연결된 다른 업무 공간까지 검색하지 않았습니다.</p><p>케미존 공식 웹사이트 본문은 조회 오류가 있어 회사 기반은 제공된 카탈로그를 우선 사용했습니다. 전체 시장 규모·국내 점유율·현재 거래단가·OEM 승인 상태는 공개 근거가 부족해 제시하지 않았습니다. 권장 사업의 방향에는 근거가 있지만, 상용화 가능성과 순위는 사내 데이터 및 고객 시료 검증으로 확정해야 합니다.</p><div class="source-list">''')
for k,s in sources.items():
    add('<div class="source"><h3><a href="'+escape(s['url'],quote=True)+'">'+escape(s['title'])+'</a></h3><p class="small">'+escape(s['publisher']+' · '+s['date']+' · 열람 2026-09-07')+'</p><p>'+escape(s['claim'])+'</p><p class="small">'+escape(s['note'])+'</p></div>')
add('''</div><p class="small">문서의 출처 링크는 원문으로 연결됩니다. 제공된 사내 자료 2개의 링크는 원래 작업 폴더를 기준으로 하므로 보고서만 다른 위치로 옮기면 연결이 끊길 수 있습니다. 원문 자료를 보고서에 첨부·복제한 것은 아닙니다.</p></section></main><footer>케미존 인접 제조업 제품 사업 검토 · 2026.09.07<br>사업개발 가설과 검증 계획 / 실제 제품 승인·고객 구매 의사와 구분</footer>''')

body='\n'.join(parts)
(ROOT/'report-source.md').write_text(body,encoding='utf-8')
ledger=[]
for key,s in sources.items():
    ledger.append(dict(id=key,**s,accessed='2026-09-07',confidence='제공 자료 또는 1차 출처의 해당 기재 확인; 신규 용도 적합성은 미검증'))
(ROOT/'claim-source-ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')

style='''
:root{--ink:#232a32;--muted:#56616c;--paper:#fff;--page:#f3f4f5;--line:#d8dde2;--accent:#315c6d;--soft:#edf3f5}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:76px}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.8 "Malgun Gothic","Segoe UI",sans-serif;word-break:keep-all;overflow-wrap:anywhere}a{color:#214f72;text-underline-offset:3px}a:hover{color:#102b3d}a:focus-visible{outline:3px solid #a55e14;outline-offset:4px}.hero{max-width:1100px;margin:auto;padding:76px 64px 54px;background:#253440;color:#fff;border-top:10px solid #698693}.eyebrow{font-size:13px;letter-spacing:.12em;text-transform:uppercase;font-weight:700;margin-bottom:16px;color:var(--accent)}.hero .eyebrow{color:#c6d7df}h1{font-size:42px;line-height:1.4;margin:0 0 22px;letter-spacing:-1.5px}.deck{font-size:19px;color:#e6edf1;max-width:760px}.meta{font-size:13px;color:#cbd6dd;margin-top:32px}nav{max-width:1100px;margin:auto;padding:16px 28px;display:flex;gap:20px;flex-wrap:wrap;background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:2;box-shadow:0 2px 5px #00000008}nav a{font-size:13px;font-weight:700;text-decoration:none}main{max-width:1100px;margin:auto;background:var(--paper);padding:0 64px}section{padding:54px 0;border-bottom:1px solid var(--line)}h2{font-size:28px;line-height:1.5;letter-spacing:-.8px;margin:0 0 24px}h3{font-size:19px;line-height:1.6;margin:28px 0 10px}p{margin:12px 0}.lead{font-size:19px;line-height:1.9}.small{font-size:13px;color:var(--muted);line-height:1.8}.notice{padding:22px 24px;background:#f7f4ec;border-left:4px solid #9e865b;margin:24px 0}.notice p{margin:6px 0 0}.table-wrap{overflow-x:auto;margin:24px 0;border:1px solid var(--line);border-radius:5px}table{border-collapse:collapse;width:100%;min-width:730px;font-size:14px;line-height:1.75;text-align:left}th{background:#edf1f4;padding:15px;font-size:13px;vertical-align:top}td{padding:16px 15px;vertical-align:top;border-top:1px solid var(--line)}tbody tr:nth-child(even){background:#fafbfc}th:first-child,td:first-child{font-weight:700}.cite{display:block;font-size:12px;color:var(--muted);line-height:1.8;margin:14px 0 22px}.cite a{margin-right:5px}.rank{display:inline-block;padding:5px 13px;background:var(--soft);color:#305365;border-radius:3px;font-size:12px;font-weight:700;margin-bottom:18px}article{padding:32px 0 44px;border-bottom:1px solid var(--line)}article:last-child{border:0;padding-bottom:0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:28px}.pair>div{padding:0 20px 18px;background:#f6f8f9}.gate{margin-top:24px;background:var(--soft);padding:20px 22px;font-size:15px}.gate strong{display:block;margin-bottom:8px}.competitor{border-left:3px solid #c7d4db;padding:1px 0 2px 22px;margin:24px 0 36px}.competitor h3{margin-top:8px}.timeline{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:24px 0}.timeline>div{padding:22px;border:1px solid var(--line)}.timeline p{font-size:14px}.formula{background:#f4f6f7;padding:18px 24px;margin:20px 0;font-size:15px}.formula p{padding:10px 0;border-bottom:1px solid var(--line)}.formula p:last-child{border:0}.source-list{display:grid;grid-template-columns:1fr 1fr;gap:12px 28px}.source{padding:12px 0 24px;border-bottom:1px solid var(--line)}.source h3{font-size:15px;margin-top:12px}.source p{font-size:13px;margin:5px 0}footer{max-width:1100px;margin:auto;padding:28px 64px 42px;font-size:12px;color:var(--muted)}
@media(max-width:760px){.hero{padding:42px 24px 34px}h1{font-size:30px;letter-spacing:-1px}h2{font-size:24px}.deck{font-size:16px}.meta{font-size:12px}nav{position:static;padding:16px 24px;gap:10px 18px}main{padding:0 24px}section{padding:38px 0}.pair,.timeline,.source-list{grid-template-columns:1fr}.lead{font-size:17px}.notice{padding:18px}footer{padding:24px}body{font-size:15px}.table-wrap{margin-left:0;margin-right:0}}
@media print{body{background:#fff;font-size:10pt}nav{display:none}.hero{padding:30px;background:#fff;color:#222;border-top:5px solid #333}.hero .eyebrow,.deck,.meta{color:#333}h1{font-size:27pt}main{padding:0 20px}section{padding:25px 0}h2,h3,.rank{break-after:avoid}p,td{orphans:3;widows:3}table{min-width:0;font-size:9pt}.table-wrap{overflow:visible}.pair,.timeline,.source-list{display:block}.notice,.gate,.competitor,.source{break-inside:avoid}.cite{font-size:8pt}footer{padding:20px}}
'''
OUT.write_text('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>케미존 신규 제조업 제품 사업 검토 | 2026.09.07</title><meta name="description" content="케미존 기존 기술 기반 세척제·산업용 코팅·표면처리 신규 사업 후보와 경쟁 제품 및 검증 계획"><style>'+style+'</style></head><body>'+ (ROOT/'report-source.md').read_text(encoding='utf-8') +'</body></html>',encoding='utf-8')
print(json.dumps({'report':str(OUT),'bytes':OUT.stat().st_size,'sources':len(sources)},ensure_ascii=False))
