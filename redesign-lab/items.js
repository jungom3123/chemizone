// Redesign proposals. Each item renders a real page area twice: `before` (as built today) and `after`.
// `after.css` / `after.js` are throwaway prototypes for comparison; the prompt asks Claude to implement
// the change properly in templates/, content/ and web_build/css|js sources.
(function () {
    const AREAS = [
        { id: 'common', label: '공통 (헤더·푸터)' },
        { id: 'home', label: '홈' },
        { id: 'products', label: '제품 찾기' },
        { id: 'about', label: '회사 소개' },
        { id: 'rnd', label: '연구개발' },
        { id: 'blog', label: '기술 블로그' },
        { id: 'contact', label: '고객 문의' },
        { id: 'etc', label: '404·개인정보' },
        { id: 'motion', label: '모션' },
        { id: 'design', label: 'DESIGN.md 규칙' }
    ];

    const REFS = {
        basfHeader: {
            name: 'BASF',
            url: 'https://www.basf.com/global/en',
            note: '상단 오른쪽에 연락 동작을 늘 고정해 둡니다.'
        },
        stripeHeader: {
            name: 'Stripe',
            url: 'https://stripe.com/',
            note: '메뉴와 분리된 오른쪽 문의 버튼 한 개로 다음 행동을 알려 줍니다.'
        },
        appleMenu: {
            name: 'Apple 코리아',
            url: 'https://www.apple.com/kr/',
            note: '모바일 메뉴가 화면 전체를 덮고 큰 글자 행으로 열립니다.'
        },
        govukMobileNav: {
            name: 'GOV.UK Design System - Service navigation',
            url: 'https://design-system.service.gov.uk/components/service-navigation/',
            note: '모바일 메뉴 행 높이와 현재 위치 표시 기준을 참고합니다.'
        },
        evonikFooter: {
            name: 'Evonik',
            url: 'https://www.evonik.com/en.html',
            note: '푸터에 사이트맵 열과 연락처를 나눠 배치합니다.'
        },
        sigmaSearch: {
            name: 'Sigma-Aldrich',
            url: 'https://www.sigmaaldrich.com/KR/ko',
            note: '첫 화면 중앙에 제품명·CAS 번호 검색창을 둡니다.'
        },
        basfFinder: {
            name: 'BASF Product Finder',
            url: 'https://www.basf.com/global/en/products',
            note: '제품군 목록에 제품 수와 바로가기를 함께 보여 줍니다.'
        },
        lanxessPigments: {
            name: 'LANXESS Bayferrox',
            url: 'https://lanxess.com/en/products/brands/bayferrox',
            note: '무기안료 브랜드 안에서 대표 제품과 적용 분야를 짧게 묶어 보여 줍니다.'
        },
        stripeBlog: {
            name: 'Stripe Blog',
            url: 'https://stripe.com/blog',
            note: '최신 글 하나를 크게, 나머지는 같은 크기 열로 보여 줍니다.'
        },
        covestroContact: {
            name: 'Covestro',
            url: 'https://www.covestro.com/en/contact',
            note: '문의 안내 영역에 전화·이메일을 크게 바로 노출합니다.'
        },
        sigmaProduct: {
            name: 'Sigma-Aldrich 제품 상세',
            url: 'https://www.sigmaaldrich.com/KR/ko',
            note: '제품 하나를 열어 보면 사양 표가 먼저 나오고 주문 영역이 고정되어 있습니다.'
        },
        evonikProducts: {
            name: 'Evonik 제품',
            url: 'https://www.evonik.com/en/products.html',
            note: '검색 결과 수와 적용된 필터를 목록 위에 한 줄로 보여 줍니다.'
        },
        algoliaAutocomplete: {
            name: 'Algolia Autocomplete',
            url: 'https://www.algolia.com/doc/ui-libraries/autocomplete/introduction/what-is-autocomplete/',
            note: '검색 중 결과 수와 추천어를 함께 보여 주는 기준입니다.'
        },
        govukPagination: {
            name: 'GOV.UK Design System - Pagination',
            url: 'https://design-system.service.gov.uk/components/pagination/',
            note: '모바일에서 가로 스크롤 대신 짧은 선택지를 씁니다.'
        },
        basfAbout: {
            name: 'BASF 회사 소개',
            url: 'https://www.basf.com/global/en/who-we-are',
            note: '회사 소개 첫머리에 핵심 숫자를 한 줄로 보여 줍니다.'
        },
        lanxessLocations: {
            name: 'LANXESS 사업장',
            url: 'https://lanxess.com/en/company/organization/locations/locations-worldwide',
            note: '사업장마다 주소와 지도 바로가기를 함께 둡니다.'
        },
        linearChangelog: {
            name: 'Linear',
            url: 'https://linear.app/changelog',
            note: '진행 단계를 선과 점의 위치로 바로 읽게 합니다.'
        },
        stripeDocs: {
            name: 'Stripe Docs',
            url: 'https://docs.stripe.com/payments/accept-a-payment',
            note: '긴 문서 오른쪽에 따라오는 목차와 현재 위치 강조를 씁니다.'
        },
        mdnArticle: {
            name: 'MDN Web Docs',
            url: 'https://developer.mozilla.org/ko/docs/Web/CSS',
            note: '본문 한 줄 길이를 읽기 좋은 폭으로 제한합니다.'
        },
        govukRadios: {
            name: 'GOV.UK Design System - Radios',
            url: 'https://design-system.service.gov.uk/components/radios/',
            note: '선택지마다 짧은 도움말을 붙여 고르기 쉽게 합니다.'
        },
        govukStepByStep: {
            name: 'GOV.UK Design System - Question pages',
            url: 'https://design-system.service.gov.uk/patterns/question-pages/',
            note: '긴 양식에서 지금 어디쯤인지 알려 주는 기준입니다.'
        },
        govukDetails: {
            name: 'GOV.UK Design System - Accordion',
            url: 'https://design-system.service.gov.uk/components/accordion/',
            note: '열고 닫는 질문 목록에 +/− 표시를 명확히 둡니다.'
        },
        govuk404: {
            name: 'GOV.UK Design System - Page not found',
            url: 'https://design-system.service.gov.uk/patterns/page-not-found-pages/',
            note: '404 화면에서 바로 다시 찾을 수 있는 경로를 줍니다.'
        },
        googlePrivacy: {
            name: 'Google 개인정보처리방침',
            url: 'https://policies.google.com/privacy?hl=ko',
            note: '긴 방침 첫머리에 항목 바로가기를 둡니다.'
        },
        motionReference: {
            name: 'Motion Reference',
            url: 'https://motion-reference.takayustudio.jp/',
            note: '짧은 위로 떠오르기·순차 등장 같은 기본 동작의 속도와 감속을 비교합니다.'
        },
        stripeMotion: {
            name: 'Stripe',
            url: 'https://stripe.com/',
            note: '스크롤 시 내용이 짧게 떠오르며 순서대로 나타납니다.'
        },
        materialMotion: {
            name: 'Material Design - Easing and duration',
            url: 'https://m3.material.io/styles/motion/easing-and-duration/tokens-specs',
            note: '동작 시간과 감속 곡선을 토큰으로 정하는 기준입니다.'
        },
        nngReducedMotion: {
            name: 'web.dev - prefers-reduced-motion',
            url: 'https://web.dev/articles/prefers-reduced-motion',
            note: '움직임을 줄이기 원하는 사용자 설정을 존중합니다.'
        }
    };

    const CATEGORIES = [
        ['surface', '표면처리제', 22, ['BIOCLE - 341', 'Biocoat Primer-1080']],
        ['flame', '난연제 / 방염제', 17, ['BDDP', 'DBDPE']],
        ['inorganic', '무기안료', 153, ['Co Blue 1199', 'Co Blue 1024']],
        ['organic', '유기안료', 102, ['Fast Yellow G', 'Red RB']],
        ['dye', '염료', 128, ['Oil Yellow 5001', 'Oil Red 5303']]
    ];

    function html(doc, selector, position, markup) {
        const element = doc.querySelector(selector);

        if (element) {
            element.insertAdjacentHTML(position, markup);
        }

        return element;
    }

    const ITEMS = [
        {
            id: 'common-header-cta',
            focus: [760, 520],
            area: 'common',
            title: '헤더 오른쪽에 문의 버튼 고정',
            impact: '높음',
            effort: '작음',
            page: 'index.html',
            target: 'header.header',
            summary: '어느 페이지에서든 오른쪽 위에서 바로 문의할 수 있게 합니다.',
            problem: [
                '"고객 문의"가 6개 메뉴 중 하나로 섞여 있어 문의가 이 사이트의 최종 목적이라는 신호가 약합니다.',
                '전화번호가 푸터에만 있어 급한 방문자가 스크롤을 끝까지 내려야 합니다.'
            ],
            change: [
                '메뉴는 5개(홈·회사 소개·제품 찾기·연구개발·기술 블로그)로 두고, "문의하기"를 오른쪽 끝 테두리 버튼으로 분리합니다.',
                '버튼 옆에 대표 전화번호를 작게 둡니다. 채워진 버튼이 아니라 테두리 버튼이라 "채워진 주 버튼은 1개" 규칙과 충돌하지 않습니다.'
            ],
            diff: [
                ['문의 입구', '메뉴 6번째 글자', '오른쪽 끝 테두리 버튼'],
                ['전화번호', '푸터에만 있음', '헤더에 항상 보임'],
                ['메뉴 수', '6개', '5개 + 버튼']
            ],
            refs: ['stripeHeader', 'basfHeader'],
            files: [
                'templates/partials/header.html',
                'web_build/css/style.css',
                'scripts/build_site.py(현재 메뉴 표시 로직)'
            ],
            done: [
                '모든 공개 페이지 헤더 오른쪽에 문의 버튼과 전화번호가 보인다.',
                '고객 문의 페이지에서는 버튼이 현재 위치로 표시된다.',
                '850px 이하에서는 전화번호를 숨기고 버튼만 남는다.'
            ],
            after: {
                css: `
.nav-container{gap:16px}
.nav{margin-left:auto}
.nav-item:has(#nav-contact){display:none}
.lab-header-actions{display:flex;align-items:center;gap:16px;flex-shrink:0}
.lab-header-tel{font-size:14px;font-weight:600;color:var(--color-text-muted);white-space:nowrap}
.lab-header-cta{display:inline-flex;align-items:center;min-height:40px;padding:8px 16px;border:1px solid var(--color-brand);border-radius:var(--radius-action);color:var(--color-brand);font-size:14px;font-weight:700;white-space:nowrap}
.lab-header-cta:hover{background:var(--color-brand-soft)}
@media(max-width:850px){.lab-header-tel{display:none}.lab-header-actions{margin-left:auto}}`,
                js(doc) {
                    html(
                        doc,
                        '.nav',
                        'afterend',
                        '<div class="lab-header-actions"><a class="lab-header-tel" href="tel:0312118550">031-211-8550</a><a class="lab-header-cta" href="contact.html">문의하기</a></div>'
                    );
                }
            }
        },
        {
            id: 'common-mobile-menu',
            area: 'common',
            title: '모바일 메뉴를 전체 화면 시트로',
            impact: '보통',
            effort: '작음',
            page: 'index.html',
            target: 'header.header',
            viewport: 'mobile',
            screenHeight: 700,
            summary: '휴대폰에서 메뉴를 열면 화면 전체를 쓰고 연락처까지 함께 보여 줍니다.',
            async setup(doc) {
                doc.getElementById('menu-toggle-btn').click();
            },
            problem: [
                '메뉴를 열면 본문 위에 짧은 목록만 겹쳐 내려와, 뒤 내용과 섞여 보입니다.',
                '메뉴 글자가 14px로 작고, 메뉴 안에 전화·이메일이 없어 다시 닫고 푸터로 가야 합니다.'
            ],
            change: [
                '메뉴가 헤더 아래 화면 전체를 덮고, 행 높이 60px·글자 20px로 커집니다.',
                '메뉴 아래에 전화·이메일을 두어 메뉴 안에서 바로 연락할 수 있습니다.'
            ],
            diff: [
                ['열린 모양', '본문 위 짧은 목록', '화면 전체 시트'],
                ['행 크기', '52px · 14px', '60px · 20px'],
                ['연락처', '없음', '메뉴 하단에 전화·이메일']
            ],
            refs: ['appleMenu', 'govukMobileNav'],
            files: [
                'web_build/css/style.css(850px 이하 .nav-menu)',
                'templates/partials/header.html',
                'web_build/js/app.js(메뉴 열림 시 본문 스크롤 잠금)'
            ],
            done: [
                '390·320px에서 메뉴가 화면 전체를 덮고 뒤 본문이 스크롤되지 않는다.',
                'Esc와 닫기 버튼으로 닫히고 포커스가 메뉴 버튼으로 돌아온다.'
            ],
            after: {
                css: `
@media(max-width:850px){
.nav-menu.is-open{position:fixed;top:72px;left:0;right:0;bottom:0;padding:8px 24px 32px;overflow:auto;border:0}
.nav-menu.is-open .nav-item a{height:60px;font-size:20px;font-weight:700;border-bottom:1px solid var(--border-color);padding-inline:4px}
.nav-menu.is-open .nav-item.active a::after{left:4px;bottom:10px}
.lab-menu-contact{list-style:none;margin-top:28px;display:grid;gap:10px;font-size:15px;color:var(--color-text-muted)}
.lab-menu-contact a{font-size:18px;font-weight:700;color:var(--color-primary)}}`,
                js(doc) {
                    html(
                        doc,
                        '.nav-menu',
                        'beforeend',
                        '<li class="lab-menu-contact"><span>대표 전화</span><a href="tel:0312118550">031-211-8550</a><span>이메일</span><a href="mailto:cz@chemizone.co.kr">cz@chemizone.co.kr</a></li>'
                    );
                }
            }
        },
        {
            id: 'common-mobile-cta',
            area: 'common',
            title: '모바일 하단 막대에 전화 걸기 추가',
            impact: '보통',
            effort: '작음',
            page: 'index.html',
            target: '.home-products',
            viewport: 'mobile',
            screenHeight: 640,
            keep: ['.mobile-cta'],
            summary: '휴대폰 방문자가 가장 많이 하는 연락 방법인 전화를 한 번에 걸 수 있게 합니다.',
            async setup(doc) {
                doc.body.appendChild(doc.querySelector('.mobile-cta'));
            },
            problem: [
                '휴대폰 하단 고정 막대에 "제품 문의하기" 하나만 있어, 전화를 걸려면 푸터까지 내려가 번호를 찾아야 합니다.',
                '문의하기를 누르면 긴 양식 화면으로 가는데, 양식은 자동 전송되지 않아 결국 전화나 이메일로 다시 보내야 합니다.'
            ],
            change: [
                '막대를 "전화"(대표번호 바로 걸기)와 "제품 문의하기" 두 칸으로 나눕니다.',
                '지금처럼 본문 아래 여백(65px)을 유지해 막대가 마지막 내용을 가리지 않게 합니다.'
            ],
            diff: [
                ['동작', '문의 1개', '전화 + 문의 2개'],
                ['전화 걸기', '푸터에서 번호 찾기', '막대에서 바로'],
                ['본문 가림', '없음 (여백 65px)', '없음 (유지)']
            ],
            refs: ['appleMenu', 'covestroContact'],
            files: ['templates/partials/footer.html', 'web_build/css/style.css(.mobile-cta)'],
            done: [
                '390·320px에서 두 버튼이 한 줄에 들어가고 글자가 잘리지 않는다.',
                '고객 문의 페이지에서는 지금처럼 막대가 숨겨진다.',
                '페이지 끝까지 내렸을 때 마지막 줄이 막대에 가리지 않는다.'
            ],
            after: {
                css: `
@media(max-width:850px){
body:not(.page-contact) .mobile-cta{display:grid;grid-template-columns:1fr 1.4fr;gap:8px}
.lab-cta-tel{display:inline-flex;align-items:center;justify-content:center;min-height:48px;border:1px solid var(--border-color);border-radius:var(--radius-action);font-weight:700;font-size:15px}}`,
                js(doc) {
                    html(doc, '.mobile-cta', 'afterbegin', '<a class="lab-cta-tel" href="tel:0312118550">전화</a>');
                }
            }
        },
        {
            id: 'common-footer',
            area: 'common',
            title: '푸터에 사이트맵과 정리된 연락처',
            impact: '보통',
            effort: '작음',
            page: 'index.html',
            target: 'footer.footer',
            summary: '푸터에서 다른 페이지로 이동할 수 있게 하고 같은 연락처 반복을 줄입니다.',
            problem: [
                '푸터에 페이지 링크가 없어, 글을 다 읽은 방문자가 다음으로 갈 곳이 없습니다.',
                '같은 이메일과 팩스 번호가 본사·공장 두 열에 반복됩니다.',
                '로고가 실제 로고 이미지가 아니라 "CHEMIZONE" 글자입니다.'
            ],
            change: [
                '왼쪽에 실제 로고, 가운데에 페이지 바로가기 열, 오른쪽에 본사·공장 주소와 전화를 둡니다.',
                '이메일·팩스는 공통 한 줄로 합칩니다.'
            ],
            diff: [
                ['페이지 링크', '없음', '6개 바로가기'],
                ['이메일 표기', '2번 반복', '1번'],
                ['로고', '텍스트', '로고 이미지']
            ],
            refs: ['evonikFooter', 'stripeHeader'],
            files: ['templates/partials/footer.html', 'web_build/css/style.css(.footer-grid)'],
            done: [
                '모든 페이지 푸터에 6개 페이지 링크가 있다.',
                '주소·전화·이메일·팩스 정보는 줄지 않고 중복만 사라진다.'
            ],
            after: {
                css: `
.footer-grid{grid-template-columns:1fr .8fr 1.2fr 1.2fr}
.lab-footer-logo{width:140px;height:auto;margin-bottom:16px}
.lab-footer-links{list-style:none;display:grid;gap:10px;font-size:14px}
.lab-footer-links a:hover{text-decoration:underline}
.lab-footer-common{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:8px 24px;font-size:13px;color:var(--color-text-muted);padding-top:20px;border-top:1px solid var(--border-color)}
@media(max-width:850px){.footer-grid{grid-template-columns:1fr 1fr}}`,
                js(doc) {
                    const logo = doc.querySelector('.footer-logo');
                    logo.outerHTML =
                        '<img class="lab-footer-logo" src="assets/chemizone_logo.png" alt="주식회사 케미존" width="185" height="52">';
                    const columns = doc.querySelectorAll('.footer-grid > div');
                    columns[0].insertAdjacentHTML(
                        'afterend',
                        '<div><h3 class="footer-title">바로가기</h3><ul class="lab-footer-links"><li><a href="products.html">제품 찾기</a></li><li><a href="blog.html">기술 블로그</a></li><li><a href="rnd.html">연구개발</a></li><li><a href="about.html">회사 소개</a></li><li><a href="contact.html">고객 문의</a></li><li><a href="privacy.html">개인정보 처리방침</a></li></ul></div>'
                    );

                    for (const column of Array.from(columns).slice(1)) {
                        const paragraphs = column.querySelectorAll('p');
                        paragraphs[2].remove();
                        paragraphs[3].remove();
                    }

                    html(
                        doc,
                        '.footer-grid',
                        'beforeend',
                        '<p class="lab-footer-common"><span>공통 FAX 031-211-8557</span><a href="mailto:cz@chemizone.co.kr">cz@chemizone.co.kr</a></p>'
                    );
                }
            }
        },
        {
            id: 'home-hero-search',
            conflict:
                '2026-11-05에 홈의 "제품 찾기" 버튼을 바로 아래 제품군 목록과 겹친다는 이유로 뺐습니다(CHANGELOG). 검색창은 누르지 않고 바로 입력할 수 있다는 점이 다르지만, 제품군 바로가기는 아래 목록과 겹칩니다.',
            area: 'home',
            title: '첫 화면에 제품 검색창과 제품군 바로가기',
            impact: '높음',
            effort: '중간',
            page: 'index.html',
            target: '.hero',
            summary: '"찾으세요"라는 제목 바로 아래에서 실제로 찾을 수 있게 합니다.',
            problem: [
                '제목은 "화학 제품을 찾으세요"인데 첫 화면에 검색창도 버튼도 없어, 무엇을 눌러야 할지 모릅니다.',
                '건물 사진을 30% 흐리게 깔아 사진도 글자도 또렷하지 않습니다.'
            ],
            change: [
                '제목 아래에 제품명·CAS 번호 검색창(제품 찾기 화면의 검색으로 연결)과 5개 제품군 바로가기를 둡니다.',
                '사진은 선명하게 두고 왼쪽에서 흰색으로 부드럽게 덮어 글자 영역만 밝게 만듭니다.'
            ],
            diff: [
                ['첫 행동', '없음 (스크롤 필요)', '검색 또는 제품군 선택'],
                ['사진', '전체 30% 흐림', '선명 + 왼쪽 흰 그라데이션'],
                ['높이', '약 320px', '약 420px']
            ],
            refs: ['sigmaSearch', 'basfFinder'],
            files: [
                'templates/pages/index.html',
                'web_build/css/style.css(.hero)',
                'web_build/js/catalog.js(?q= 초기 검색어 처리 확인)'
            ],
            done: [
                '홈 검색창에 "1309-64-4"를 넣으면 제품 찾기 화면이 그 검색 결과로 열린다.',
                '320px에서 검색 버튼과 입력창이 한 줄에 겹치지 않는다.',
                '홈의 채워진 주 버튼은 검색 버튼 1개뿐이다.'
            ],
            after: {
                css: `
.hero{padding-block:64px}
.hero-layout{min-height:420px}
.hero-content{max-width:600px}
.hero-visual img{opacity:1}
.hero-visual::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,#fff 0,#fff 34%,rgb(255 255 255 / 70%) 55%,rgb(255 255 255 / 0%) 80%)}
.lab-hero-search{display:flex;gap:8px;margin-top:28px;max-width:560px;position:relative}
.lab-hero-search .icon{position:absolute;left:18px;top:17px;color:var(--color-text-muted)}
.lab-hero-search input{flex:1;min-width:0;min-height:52px;padding:12px 16px 12px 48px;border:1px solid #888;border-radius:var(--radius-action);font-size:16px;background:#fff}
.lab-hero-chips{list-style:none;display:flex;flex-wrap:wrap;gap:8px 20px;margin-top:20px;font-size:15px;font-weight:600}
.lab-hero-chips a{border-bottom:1px solid currentColor;padding-bottom:2px}
.lab-hero-chips a:hover{color:var(--color-brand)}
@media(max-width:850px){.hero-visual::after{background:linear-gradient(180deg,rgb(255 255 255 / 92%) 0,rgb(255 255 255 / 85%) 60%,rgb(255 255 255 / 55%) 100%)}.hero-title{font-size:32px}}`,
                js(doc) {
                    const chips = CATEGORIES.map(
                        ([id, label]) => `<li><a href="products.html?category=${id}">${label}</a></li>`
                    ).join('');

                    html(
                        doc,
                        '.hero-content',
                        'beforeend',
                        `<form class="lab-hero-search" action="products.html"><span class="icon icon-search" aria-hidden="true"></span><label class="sr-only" for="lab-hero-q">제품 검색</label><input id="lab-hero-q" name="q" type="search" placeholder="제품명·CAS 번호 (예: BIOCLE 341, 1309-64-4)"><button class="btn btn-primary" type="submit">검색</button></form><ul class="lab-hero-chips">${chips}</ul>`
                    );
                }
            }
        },
        {
            id: 'home-categories-count',
            area: 'home',
            title: '제품군 목록에 제품 수와 대표 제품',
            impact: '보통',
            effort: '작음',
            page: 'index.html',
            target: '.home-products',
            summary: '각 제품군에 무엇이 몇 개 있는지 클릭 전에 알 수 있게 합니다.',
            problem: [
                '제품군마다 짧은 설명만 있어, 찾는 제품이 그 안에 있는지 눌러 봐야 압니다.',
                '"제품 보기" 링크가 다섯 줄 모두 같은 글자로 반복됩니다.'
            ],
            change: [
                '줄 전체를 하나의 링크로 만들고, 오른쪽에 제품 수(예: 무기안료 153)를 크게 둡니다.',
                '설명 아래에 대표 제품 2개를 작게 보여 줍니다. 반복되는 "제품 보기" 글자는 화살표만 남깁니다.'
            ],
            diff: [
                ['정보', '설명 한 줄', '설명 + 대표 제품 + 제품 수'],
                ['누르는 곳', '"제품 보기" 글자', '줄 전체'],
                ['반복 문구', '"제품 보기" 5번', '화살표']
            ],
            refs: ['basfFinder', 'lanxessPigments'],
            files: [
                'templates/pages/index.html',
                'scripts/build_site.py 또는 build_product_catalog.py(제품 수·대표 제품을 categories.json/products.json에서 계산)',
                'web_build/css/style.css(.category-body)'
            ],
            done: [
                '제품 수가 손으로 쓴 숫자가 아니라 빌드 때 products.json에서 계산된다.',
                '줄 어디를 눌러도 해당 제품군 목록이 열린다.'
            ],
            after: {
                css: `
.category-card{position:relative}
.category-card:hover{background:var(--color-bg-surface)}
.category-body{grid-template-columns:minmax(180px,1fr) 1.6fr 96px 24px;padding-inline:8px}
.lab-cat-picks{display:block;margin-top:6px;font-size:13px;color:var(--color-text-secondary)}
.lab-cat-count{font-size:28px;font-weight:800;text-align:right;letter-spacing:-.02em}
.lab-cat-count small{display:block;font-size:12px;font-weight:500;color:var(--color-text-muted)}
.category-link{font-size:0;gap:0}
.category-link::before{content:'';position:absolute;inset:0}
.category-link .icon{width:22px;height:22px}
@media(max-width:850px){.category-body{grid-template-columns:1fr auto 24px;gap:8px 16px}.category-desc{grid-column:1/2;grid-row:2}.lab-cat-count{grid-row:1/3;grid-column:2}}`,
                js(doc) {
                    doc.querySelectorAll('.category-card').forEach((card, index) => {
                        const [, , count, picks] = CATEGORIES[index];
                        card.querySelector('.category-desc').insertAdjacentHTML(
                            'beforeend',
                            `<span class="lab-cat-picks">${picks.join(' · ')} 등</span>`
                        );
                        card.querySelector('.category-link').insertAdjacentHTML(
                            'beforebegin',
                            `<span class="lab-cat-count">${count}<small>개 제품</small></span>`
                        );
                    });
                }
            }
        },
        {
            id: 'home-guide-columns',
            area: 'home',
            title: '제품 선택 가이드를 3열로',
            impact: '낮음',
            effort: '작음',
            page: 'index.html',
            target: '.home-products + .section',
            summary: '블로그 목록과 똑같이 보이는 홈 가이드를 한눈에 비교되는 3열로 바꿉니다.',
            problem: [
                '홈의 "제품 선택 가이드"가 기술 블로그 목록과 같은 세로 목록이라, 홈에서 새로 얻는 정보가 없어 보입니다.',
                '세 글의 날짜(2026-09-21)가 모두 같아 날짜가 줄마다 반복됩니다.'
            ],
            change: [
                '세 글을 세로 구분선으로 나눈 3열로 배치해 한 화면에 나란히 비교합니다.',
                '날짜는 빼고 분류만 남깁니다. 날짜는 블로그 목록과 글 화면에서 계속 보입니다.'
            ],
            diff: [
                ['배치', '세로 목록 (약 300px)', '3열 (약 180px)'],
                ['날짜', '줄마다 반복', '홈에서는 생략'],
                ['카드 그림자', '없음', '없음 (구분선만)']
            ],
            refs: ['stripeBlog'],
            files: ['web_build/css/style.css(.home-blog-grid)', 'scripts/build_blog.py(홈 최신 글 마크업)'],
            done: ['1440px에서 3열, 850px 이하에서 1열로 바뀐다.', '분리된 카드·그림자 없이 구분선으로만 묶인다.'],
            after: {
                css: `
.home-blog-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:1px solid var(--border-color)}
.home-blog-grid .blog-card{border-top:0;padding-inline:0 24px}
.home-blog-grid .blog-card + .blog-card{border-left:1px solid var(--border-color);padding-left:24px}
.home-blog-grid .blog-meta time{display:none}
.home-blog-grid .blog-meta{justify-content:flex-start}
.home-blog-grid .blog-title{font-size:20px}
@media(max-width:850px){.home-blog-grid{grid-template-columns:1fr}.home-blog-grid .blog-card + .blog-card{border-left:0;padding-left:0;border-top:1px solid var(--border-color)}}`
            }
        },
        {
            id: 'home-cta-channels',
            area: 'home',
            title: '하단 문의 띠에 전화·이메일 바로 노출',
            impact: '보통',
            effort: '작음',
            page: 'index.html',
            target: '.cta-section',
            summary: '"문의하기" 글자 링크 하나뿐인 하단 띠를 실제 연락 수단으로 채웁니다.',
            problem: [
                '하단 띠의 행동이 작은 "문의하기" 글자 링크 하나라 눈에 잘 띄지 않습니다.',
                '전화·이메일이 바로 옆에 없어 한 번 더 이동해야 합니다.'
            ],
            change: [
                '왼쪽에 질문과 안내, 오른쪽에 전화번호·이메일을 크게 두고 "문의 내용 정리하기" 버튼을 둡니다.',
                '홈에는 다른 채워진 버튼이 없도록 맞춥니다(히어로 검색안과 함께 고르면 이 버튼은 테두리 버튼으로).'
            ],
            diff: [
                ['행동', '글자 링크 1개', '버튼 + 전화 + 이메일'],
                ['배치', '왼쪽 한 줄', '좌우 2열']
            ],
            refs: ['covestroContact', 'stripeHeader'],
            files: ['templates/pages/index.html', 'web_build/css/style.css(.cta-section)'],
            done: ['전화번호를 누르면 tel: 링크로 걸린다.', '홈 전체에서 채워진 주 버튼은 1개를 넘지 않는다.'],
            after: {
                css: `
.cta-section .container{display:grid;grid-template-columns:1fr auto;gap:24px 64px;align-items:center}
.cta-section .text-link{display:none}
.lab-cta-channels{display:grid;gap:6px;text-align:right}
.lab-cta-channels a.lab-tel{font-size:30px;font-weight:800;letter-spacing:-.02em}
.lab-cta-channels .btn{margin-top:12px;justify-self:end}
@media(max-width:850px){.cta-section .container{grid-template-columns:1fr}.lab-cta-channels{text-align:left}.lab-cta-channels .btn{justify-self:stretch}}`,
                js(doc) {
                    const container = doc.querySelector('.cta-section .container');
                    const intro = doc.createElement('div');
                    intro.append(...Array.from(container.querySelectorAll('h2, p')));
                    container.prepend(intro);
                    container.insertAdjacentHTML(
                        'beforeend',
                        '<div class="lab-cta-channels"><a class="lab-tel" href="tel:0312118550">031-211-8550</a><a href="mailto:cz@chemizone.co.kr">cz@chemizone.co.kr</a><a class="btn btn-secondary" href="contact.html">문의 내용 정리하기</a></div>'
                    );
                }
            }
        },
        {
            id: 'products-card',
            area: 'products',
            title: '제품 카드를 3열·카드 전체 클릭으로',
            impact: '높음',
            effort: '중간',
            page: 'products.html',
            target: '.catalog-section',
            ready: '.product-card',
            screenHeight: 900,
            summary: '같은 글자 반복을 줄이고 한 화면에 더 많은 제품을 비교하게 합니다.',
            problem: [
                '카드마다 "사양 보기" 링크와 "표면처리제 / Biocle" 분류가 똑같이 반복되어 눈이 제품명에 머물기 어렵습니다.',
                '2열이라 1440px 화면에서도 한 번에 6~8개만 보입니다. 설명은 문장 중간에서 잘립니다.'
            ],
            change: [
                '카드 전체를 누르면 사양이 열리게 하고, "사양 보기" 글자는 마우스를 올릴 때만 화살표로 보입니다.',
                '1440px에서 3열로 바꾸고 설명은 2줄까지만 깔끔하게 자릅니다. 분류 글자는 작게 줄입니다.'
            ],
            diff: [
                ['열 수 (1440px)', '2열', '3열'],
                ['누르는 곳', '"사양 보기" 링크', '카드 전체'],
                ['설명', '글자 수로 자름 (…)', '2줄로 자름']
            ],
            refs: ['evonikProducts', 'sigmaSearch'],
            files: [
                'web_build/js/catalog.js(카드 마크업)',
                'web_build/css/style.css(.products-grid, .product-card)',
                'scripts/build_product_catalog.py(정적 카드 422개)'
            ],
            done: [
                '정적 카드 422개와 JS 카드가 같은 마크업이다.',
                '키보드 Tab으로 카드마다 한 번씩 포커스가 가고 Enter로 상세가 열린다.',
                '제품 ID·사양 값은 바뀌지 않는다.'
            ],
            after: {
                css: `
.products-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:0 24px}
.product-card{position:relative;padding:20px 0}
.product-card:hover .product-grade{color:var(--color-brand)}
.product-header{font-size:12px;margin-bottom:6px}
.product-grade{font-size:20px}
.product-summary{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:14px;line-height:1.6;margin-bottom:0}
.product-detail-btn{position:static;min-height:0;font-size:0}
.product-detail-btn::before{content:'';position:absolute;inset:0}
.product-detail-btn .icon{position:absolute;top:22px;right:0;opacity:0;transition:opacity .15s}
.product-card:hover .product-detail-btn .icon{opacity:1}
@media(max-width:1100px){.products-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.products-grid{grid-template-columns:1fr}}`
            }
        },
        {
            id: 'products-result-bar',
            conflict:
                '2026-11-05에 결과 수 문구를 일부러 화면에서 빼고 스크린리더용으로만 남겼습니다(CHANGELOG). 이 항목을 고르면 그 결정을 되돌립니다.',
            area: 'products',
            title: '검색 결과 수와 선택한 조건을 목록 위에 표시',
            impact: '보통',
            effort: '작음',
            page: 'products.html?category=inorganic',
            target: '.catalog-section',
            ready: '.product-card',
            screenHeight: 520,
            summary: '지금 몇 개의 제품을 어떤 조건으로 보고 있는지 바로 알 수 있게 합니다.',
            problem: [
                '결과 수("제품 422개")가 화면 읽기 프로그램용 숨김 글자라, 눈으로는 몇 개가 나왔는지 모릅니다.',
                '왼쪽에서 제품군을 골라도 목록 위에 지금 조건이 표시되지 않아, 필터가 걸린 줄 모르고 "제품이 적다"고 느낄 수 있습니다.'
            ],
            change: [
                '검색창 아래에 "무기안료 · 153개"처럼 결과 수와 선택한 조건을 한 줄로 보여 줍니다.',
                '조건 옆에 "조건 지우기" 글자 링크를 둡니다.'
            ],
            diff: [
                ['결과 수', '숨김 (화면 읽기용)', '목록 위에 보임'],
                ['현재 조건', '왼쪽 메뉴에서만 확인', '목록 위 한 줄'],
                ['초기화', '왼쪽 상단 버튼', '조건 옆 글자 링크']
            ],
            refs: ['evonikProducts', 'algoliaAutocomplete'],
            files: [
                'web_build/js/catalog.js(#catalog-result-count 갱신)',
                'web_build/css/style.css',
                'templates/pages/products.html'
            ],
            done: [
                '검색어·제품군·태그를 바꿀 때마다 결과 수 줄이 즉시 바뀐다.',
                '결과 수 갱신이 aria-live로 한 번만 읽힌다.'
            ],
            after: {
                css: `
.lab-result-bar{display:flex;align-items:baseline;gap:12px;margin:-8px 0 16px;font-size:15px}
.lab-result-bar strong{font-size:18px}
.lab-result-bar a{font-size:14px;color:var(--color-text-muted);text-decoration:underline;text-underline-offset:4px}`,
                js(doc) {
                    const count = doc.getElementById('catalog-result-count').textContent;

                    html(
                        doc,
                        '.catalog-search-wrap',
                        'afterend',
                        `<p class="lab-result-bar"><strong>${count}</strong><a href="products.html">조건 지우기</a></p>`
                    );
                }
            }
        },
        {
            id: 'products-mobile-filter',
            area: 'products',
            title: '모바일 제품군 필터를 가로 한 줄로',
            impact: '보통',
            effort: '작음',
            page: 'products.html',
            target: '.catalog-section',
            ready: '.filter-btn',
            viewport: 'mobile',
            screenHeight: 700,
            summary: '휴대폰에서 필터가 화면 절반을 차지해 제품이 아래로 밀리는 문제를 줄입니다.',
            problem: ['390px에서 제품군 버튼 6개가 여러 줄로 감겨 검색창과 첫 제품이 화면 아래로 밀립니다.'],
            change: [
                '제품군을 가로로 밀어 보는 한 줄로 바꾸고, 선택한 항목은 빨간 밑줄로 표시합니다.',
                '검색창과 첫 제품이 첫 화면 안에 들어옵니다.'
            ],
            diff: [
                ['필터 높이 (390px)', '여러 줄', '한 줄 (약 48px)'],
                ['첫 제품 위치', '화면 아래', '첫 화면 안']
            ],
            refs: ['evonikProducts', 'govukPagination'],
            files: [
                'web_build/css/style.css(850px 이하 .filter-list)',
                'web_build/js/catalog.js(선택 항목 자동 스크롤)'
            ],
            done: [
                '320px에서도 필터 줄이 한 줄이고 가로 스크롤로 모든 항목에 닿는다.',
                '선택한 제품군이 줄 안에서 보이도록 자동으로 스크롤된다.'
            ],
            after: {
                css: `
@media(max-width:850px){
.catalog-sidebar .sidebar-head{display:none}
.filter-list{flex-wrap:nowrap;overflow-x:auto;gap:0;border-bottom:1px solid var(--border-color);scrollbar-width:none;margin-inline:-16px;padding-inline:16px}
.filter-list > li{flex:0 0 auto}
.filter-list .filter-btn{border:0;border-bottom:3px solid transparent;min-height:48px;padding:10px 12px;white-space:nowrap}
.filter-list .filter-btn.active{border-bottom-color:var(--color-brand);border-left:0}
.filter-toggle,.filter-children{display:none}}`
            }
        },
        {
            id: 'products-modal',
            area: 'products',
            title: '제품 상세: 사양 표를 먼저, 문의 버튼은 항상 보이게',
            impact: '높음',
            effort: '중간',
            page: 'products.html?product=biocle-341',
            target: '#product-modal',
            ready: '#product-modal.active .modal-table',
            screenHeight: 820,
            summary: '사양을 보러 온 방문자가 스크롤 없이 사양과 문의 버튼을 만나게 합니다.',
            problem: [
                '상세창 첫머리의 요약 문장이 바로 아래 "제품 설명" 첫 문장과 똑같이 반복됩니다.',
                '방문자가 가장 궁금한 "제품 사양" 표가 긴 설명 아래에 있어 스크롤해야 보입니다.',
                '"이 제품 문의하기" 버튼이 맨 아래라 스크롤을 끝까지 내려야 보입니다.'
            ],
            change: [
                '반복되는 요약 문장을 빼고, 사양 표를 제목 바로 아래로 올립니다.',
                '문의 버튼과 링크 복사를 상세창 하단에 고정해 스크롤 중에도 항상 보이게 합니다.'
            ],
            diff: [
                ['첫 내용', '요약(설명과 중복)', '사양 표'],
                ['문의 버튼', '맨 아래', '하단 고정'],
                ['설명', '사양 위', '사양 아래']
            ],
            refs: ['sigmaProduct', 'evonikProducts'],
            files: [
                'web_build/js/catalog.js(상세창 마크업 순서)',
                'web_build/css/style.css(.modal-container, .modal-actions)'
            ],
            done: [
                '빈 사양 표는 여전히 출력하지 않는다.',
                '1440·390px에서 상세창을 열자마자 문의 버튼이 보인다.',
                '사양 값·CAS 표기는 바뀌지 않는다.'
            ],
            after: {
                css: `
.modal-container{padding-bottom:0}
.modal-subtitle{display:none}
.modal-actions{position:sticky;bottom:0;margin:24px -48px 0;padding:16px 48px;background:#fff;border-top:1px solid var(--border-color);display:flex;justify-content:flex-end;align-items:center;gap:16px}
@media(max-width:560px){.modal-actions{margin-inline:-20px;padding-inline:20px}}`,
                js(doc) {
                    const sections = Array.from(doc.querySelectorAll('#product-modal .modal-section'));
                    const spec = sections.find((section) => section.querySelector('.modal-table'));
                    doc.querySelector('#product-modal .modal-title-wrap').after(spec);
                }
            }
        },
        {
            id: 'about-facts',
            conflict:
                '2026-11-05에 대표이사 인사말을 토글 없이 바로 보이게 바꿨습니다(CHANGELOG). 숫자 띠만 원하면 프롬프트에서 "인사말 펼치기" 부분을 지우고 요청하세요.',
            area: 'about',
            title: '회사 소개 첫머리에 핵심 숫자',
            impact: '보통',
            effort: '작음',
            page: 'about.html',
            target: '.intro-block',
            summary: '긴 인사말을 읽기 전에 회사 규모와 강점을 숫자로 보여 줍니다.',
            problem: [
                '회사 소개가 긴 문단과 대표 인사말로 시작해, 무엇을 얼마나 다루는 회사인지 빨리 파악하기 어렵습니다.',
                '"주요 취급 라인업"이 14px 작은 목록이라 강점이 묻힙니다.'
            ],
            change: [
                '맨 위에 숫자 띠(취급 제품 422종 · 제품군 5개 · 본사·공장 2곳 · 자체 연구소)를 둡니다.',
                '대표 인사말은 첫 문단만 보이고 "인사말 전체 보기"로 펼칩니다. 원문은 그대로 보존합니다.'
            ],
            diff: [
                ['첫 정보', '긴 문단', '숫자 4개'],
                ['인사말', '전체 노출', '첫 문단 + 펼치기'],
                ['원문', '-', '삭제 없음']
            ],
            refs: ['basfAbout'],
            files: ['templates/pages/about.html', 'web_build/css/style.css(.intro-block)'],
            done: ['제품 수는 빌드 때 products.json에서 계산된다.', '인사말 원문 문장은 하나도 삭제되지 않는다.'],
            after: {
                css: `
.lab-facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:2px solid var(--color-primary);border-bottom:1px solid var(--border-color)}
.lab-facts div{padding:20px 16px 20px 0}
.lab-facts div + div{border-left:1px solid var(--border-color);padding-left:20px}
.lab-facts strong{display:block;font-size:34px;font-weight:800;letter-spacing:-.03em}
.lab-facts span{font-size:14px;color:var(--color-text-muted)}
.lab-greeting summary{cursor:pointer;font-weight:700;color:var(--color-brand);margin-top:8px;list-style:none}
.lab-greeting[open] summary{display:none}
@media(max-width:850px){.lab-facts{grid-template-columns:1fr 1fr}.lab-facts div:nth-child(3){border-left:0;padding-left:0}}`,
                js(doc) {
                    html(
                        doc,
                        '.intro-block',
                        'afterbegin',
                        '<div class="lab-facts"><div><strong>422</strong><span>취급 제품</span></div><div><strong>5</strong><span>제품군</span></div><div><strong>2</strong><span>본사 · 공장</span></div><div><strong>R&amp;D</strong><span>용인 자체 연구소</span></div></div>'
                    );
                    const message = doc.querySelector('.intro-message');
                    const rest = Array.from(message.querySelectorAll('p')).slice(1);
                    const details = doc.createElement('details');
                    details.className = 'lab-greeting';
                    details.innerHTML = '<summary>인사말 전체 보기</summary>';
                    details.append(...rest);
                    message.append(details);
                }
            }
        },
        {
            id: 'about-lineup-links',
            area: 'about',
            title: '주요 취급 라인업을 제품 목록 링크로',
            impact: '낮음',
            effort: '작음',
            page: 'about.html',
            target: '.lineup',
            summary: '라인업 글자를 눌러 바로 해당 제품을 볼 수 있게 합니다.',
            problem: [
                '라인업 6개가 작은 글자 목록일 뿐이라, 관심 있는 품목을 보려면 다시 제품 찾기로 가서 검색해야 합니다.'
            ],
            change: ['6개를 2열 링크 목록으로 바꾸고, 각각 해당 제품군·검색어로 연결합니다.'],
            diff: [
                ['글자 크기', '14px', '16px'],
                ['이동', '없음', '제품 목록으로 바로']
            ],
            refs: ['basfFinder'],
            files: ['templates/pages/about.html', 'web_build/css/style.css(.lineup)'],
            done: ['6개 링크가 모두 결과가 1개 이상인 목록으로 열린다.'],
            after: {
                css: `
.lineup ul{grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px;font-size:16px}
.lineup li{border-top:1px solid var(--border-color)}
.lineup li a{display:flex;justify-content:space-between;align-items:center;min-height:52px;color:var(--color-primary);font-weight:600}
.lineup li a:hover{color:var(--color-brand)}
@media(max-width:560px){.lineup ul{grid-template-columns:1fr}}`,
                js(doc) {
                    const links = [
                        'products.html?category=flame',
                        'products.html?category=flame',
                        'products.html?category=coating',
                        'products.html?category=cleaner',
                        'products.html?category=cleaner',
                        'products.html?category=inorganic'
                    ];

                    doc.querySelectorAll('.lineup li').forEach((item, index) => {
                        item.innerHTML = `<a href="${links[index]}">${item.textContent.trim()}<span class="icon icon-arrow" aria-hidden="true"></span></a>`;
                    });
                }
            }
        },
        {
            id: 'about-locations',
            area: 'about',
            title: '오시는 길에 네이버·카카오 지도와 주소 복사',
            impact: '보통',
            effort: '작음',
            page: 'about.html',
            target: '.map-grid',
            summary: '국내 방문객이 실제로 쓰는 지도 앱으로 바로 길찾기를 할 수 있게 합니다.',
            problem: [
                '길찾기 링크가 Google 지도뿐이라 네이버·카카오 지도를 주로 쓰는 국내 방문객은 주소를 다시 입력해야 합니다.',
                '주소를 복사하는 버튼이 없어 휴대폰에서 길게 눌러 선택해야 합니다.'
            ],
            change: [
                '각 사업장 아래에 "네이버 지도 · 카카오맵 · Google 지도" 링크와 "주소 복사" 버튼을 한 줄로 둡니다.'
            ],
            diff: [
                ['지도 앱', 'Google 1개', '네이버·카카오·Google'],
                ['주소 복사', '없음', '버튼 1번']
            ],
            refs: ['lanxessLocations'],
            files: ['templates/pages/about.html', 'web_build/js/app.js(주소 복사)', 'web_build/css/style.css'],
            done: [
                '주소 복사 후 "복사됨" 상태가 화면 읽기 프로그램에도 전달된다.',
                '외부 지도 링크는 새 창으로 열리고 rel="noopener"를 가진다.'
            ],
            after: {
                css: `
.lab-map-links{display:flex;flex-wrap:wrap;gap:8px 20px;margin-top:16px;font-size:15px;font-weight:600}
.lab-map-links a,.lab-map-links button{color:var(--color-brand);background:none;border:0;padding:0;font:inherit;border-bottom:1px solid currentColor}
.map-grid .contact-info-card > .category-link{display:none}`,
                js(doc) {
                    doc.querySelectorAll('.map-grid .contact-info-card').forEach((card) => {
                        const address = card
                            .querySelector('.contact-details li span')
                            .textContent.replace(/^\(우\)\d+,\s*/, '');

                        const query = encodeURIComponent(address);
                        card.insertAdjacentHTML(
                            'beforeend',
                            `<p class="lab-map-links"><a href="https://map.naver.com/p/search/${query}">네이버 지도</a><a href="https://map.kakao.com/?q=${query}">카카오맵</a><a href="https://www.google.com/maps/search/?api=1&query=${query}">Google 지도</a><button type="button">주소 복사</button></p>`
                        );
                    });
                }
            }
        },
        {
            id: 'rnd-progress',
            area: 'rnd',
            title: '개발 과제마다 6단계 진행 막대',
            impact: '낮음',
            effort: '작음',
            page: 'rnd.html',
            target: '.rnd-projects',
            summary: '"04 Pilot" 같은 글자 대신 몇 단계 중 어디인지 막대로 보여 줍니다.',
            problem: ['과제 오른쪽의 "04 Pilot"만으로는 전체 6단계 중 어디쯤인지 위 그림과 다시 맞춰 봐야 압니다.'],
            change: [
                '각 과제 제목 아래에 6칸 막대를 두고 지난 단계는 빨강, 남은 단계는 회색으로 칠합니다. 단계 이름은 그대로 둡니다.'
            ],
            diff: [
                ['진행 표시', '숫자 + 단계명', '6칸 막대 + 단계명'],
                ['위 그림과 대조', '필요', '불필요']
            ],
            refs: ['linearChangelog'],
            files: ['content/research/page.json', 'scripts/build_research.py', 'web_build/css/style.css(.rnd-project)'],
            done: [
                '막대 칸 수와 칠해진 칸이 page.json의 단계에서 생성된다.',
                '막대에 "6단계 중 4단계" 같은 대체 텍스트가 있다.'
            ],
            after: {
                css: `
.lab-steps{display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin:0 0 20px;max-width:520px}
.lab-steps i{height:6px;background:var(--border-color)}
.lab-steps i.on{background:var(--color-brand)}
.lab-steps-label{display:flex;justify-content:space-between;max-width:520px;font-size:12px;color:var(--color-text-muted);margin:-14px 0 20px}`,
                js(doc) {
                    doc.querySelectorAll('.rnd-project').forEach((project) => {
                        const step = Number.parseInt(project.querySelector('.rnd-stage span').textContent, 10);

                        const cells = [1, 2, 3, 4, 5, 6]
                            .map((index) => `<i class="${index <= step ? 'on' : ''}"></i>`)
                            .join('');

                        project
                            .querySelector('.rnd-project-heading')
                            .insertAdjacentHTML(
                                'afterend',
                                `<div class="lab-steps" role="img" aria-label="6단계 중 ${step}단계">${cells}</div><div class="lab-steps-label"><span>요구사항</span><span>양산</span></div>`
                            );
                    });
                }
            }
        },
        {
            id: 'blog-featured',
            area: 'blog',
            title: '블로그 목록 맨 위에 최신 글 크게',
            impact: '낮음',
            effort: '작음',
            page: 'blog.html',
            target: '.blog-index-layout',
            ready: '.blog-card',
            screenHeight: 760,
            summary: '모든 글이 같은 크기로 늘어선 목록에 시작점을 만들어 줍니다.',
            problem: ['7개 글이 같은 크기·같은 모양으로 반복되어, 무엇부터 읽을지 단서가 없습니다.'],
            change: ['가장 최근 글 하나를 큰 제목과 요약으로 맨 위에 두고, 나머지는 지금처럼 목록으로 둡니다.'],
            diff: [
                ['첫 글', '다른 글과 같은 크기', '큰 제목 + 요약'],
                ['나머지', '목록', '목록 (변화 없음)']
            ],
            refs: ['stripeBlog'],
            files: [
                'scripts/build_blog.py(목록 첫 글 마크업)',
                'web_build/css/style.css(.blog-grid)',
                'web_build/js/app.js(분류 필터 시 강조 유지 여부)'
            ],
            done: ['분류를 바꾸면 그 분류의 최신 글이 크게 보인다.', '검색 중에는 강조 없이 같은 목록으로 보인다.'],
            after: {
                css: `
.blog-grid .blog-card:first-child{border-top:2px solid var(--color-primary)}
.blog-grid .blog-card:first-child .blog-card-body{padding-block:32px 36px}
.blog-grid .blog-card:first-child .blog-title{font-size:34px;line-height:1.3}
.blog-grid .blog-card:first-child .blog-excerpt{font-size:18px}`
            }
        },
        {
            id: 'blog-toc-sticky',
            area: 'blog',
            title: '긴 글의 목차를 오른쪽에 따라오게',
            impact: '보통',
            effort: '중간',
            page: 'blog-coating-methods.html',
            target: '.blog-layout',
            screenHeight: 860,
            summary: '긴 기술 글에서 지금 어디를 읽는지 알고 원하는 절로 바로 이동하게 합니다.',
            problem: [
                '목차가 글 첫머리에만 있어, 스크롤을 내리면 다른 절로 이동하려면 맨 위로 돌아가야 합니다.',
                '오른쪽 "관련 취급 품목" 칸이 짧아 글 대부분의 구간에서 오른쪽이 비어 있습니다.'
            ],
            change: [
                '목차를 오른쪽 칸 맨 위로 옮기고 스크롤해도 따라오게 고정합니다. 지금 읽는 절은 빨간 선으로 표시합니다.',
                '850px 이하에서는 지금처럼 글 첫머리에 둡니다.'
            ],
            diff: [
                ['목차 위치', '글 첫머리', '오른쪽 고정'],
                ['현재 절 표시', '없음', '빨간 세로선'],
                ['모바일', '글 첫머리', '글 첫머리 (유지)']
            ],
            refs: ['stripeDocs', 'mdnArticle'],
            files: [
                'templates/blog-post.html',
                'scripts/build_blog.py',
                'web_build/js/app.js(현재 절 강조, IntersectionObserver)',
                'web_build/css/style.css(.blog-layout aside)'
            ],
            done: [
                '7개 글 모두에서 목차가 오른쪽에 따라오고, 짧은 화면에서도 목차가 잘리지 않는다.',
                '850px 이하에서 목차가 본문 앞에 한 번만 나온다.'
            ],
            after: {
                css: `
.blog-layout{grid-template-columns:minmax(0,1fr) 280px}
.blog-layout > aside{position:sticky;top:104px}
.blog-layout > aside .post-toc{border-top:2px solid var(--color-primary);padding-top:16px;margin-bottom:24px}
.blog-layout > aside .post-toc h2{font-size:15px;margin-bottom:12px}
.blog-layout > aside .post-toc ol{list-style:none;padding:0;margin:0;font-size:14px;line-height:1.5}
.blog-layout > aside .post-toc li{border-left:2px solid var(--border-color);padding:6px 0 6px 12px;margin:0}
.blog-layout > aside .post-toc li:first-child{border-left-color:var(--color-brand);font-weight:700;color:var(--color-brand)}
.blog-layout > aside .post-toc a{text-decoration:none}`,
                js(doc) {
                    doc.querySelector('.blog-layout > aside').prepend(doc.querySelector('.post-toc'));
                }
            }
        },
        {
            id: 'blog-reading-width',
            area: 'blog',
            title: '본문 한 줄 길이를 읽기 좋은 폭으로',
            impact: '보통',
            effort: '작음',
            page: 'blog-coating-methods.html',
            target: '.post-content',
            screenHeight: 760,
            summary: '한 줄이 너무 길어 다음 줄 시작을 놓치는 문제를 줄입니다.',
            problem: [
                '1440px에서 본문 한 줄이 약 60자 이상(약 860px)으로 길어, 긴 기술 글에서 다음 줄 첫머리를 찾기 어렵습니다.'
            ],
            change: [
                '본문 폭을 약 720px로 제한하고 글자를 16→17px, 줄 간격을 1.8→1.85로 조정합니다. 표는 지금처럼 전체 폭을 씁니다.'
            ],
            diff: [
                ['본문 폭', '약 860px', '약 720px'],
                ['글자 크기', '16px', '17px'],
                ['표 폭', '전체', '전체 (유지)']
            ],
            refs: ['mdnArticle', 'stripeDocs'],
            files: ['web_build/css/style.css(.post-content)'],
            done: [
                '본문 문단·목록은 720px 이하, 표와 그림은 칼럼 전체 폭을 쓴다.',
                '320px에서 가로 스크롤이 생기지 않는다.'
            ],
            after: {
                css: `
.post-content > p,.post-content > ul,.post-content > ol,.post-content > h2,.post-content > h3,.post-content > blockquote{max-width:720px}
.post-content p,.post-content li{font-size:17px;line-height:1.85}`
            }
        },
        {
            id: 'contact-type-options',
            area: 'contact',
            title: '문의 유형에 짧은 안내를 붙인 선택지',
            impact: '보통',
            effort: '작음',
            page: 'contact.html',
            target: '.inquiry-type-group',
            summary: '어떤 유형을 골라야 할지 망설이지 않도록 각 선택지에 한 줄 안내를 붙입니다.',
            problem: [
                '"견적 문의 / 샘플 신청 / 기술 문의 / 개발 협력" 이름만 있어, 처음 오는 방문자는 차이를 알기 어렵습니다.',
                '선택 후 어떤 칸이 더 나오는지 미리 알 수 없습니다.'
            ],
            change: [
                '선택지마다 한 줄 안내를 붙입니다. 예: 견적 문의 - 수량·희망 납기를 함께 받습니다.',
                '선택지를 테두리가 있는 넓은 행으로 바꿔 누르는 영역을 키웁니다. 선택하면 빨간 테두리와 체크로 표시합니다.'
            ],
            diff: [
                ['안내', '없음', '선택지마다 한 줄'],
                ['누르는 영역', '글자 줄 (52px)', '넓은 행 (약 72px)'],
                ['선택 표시', '빨간 글자', '빨간 테두리 + 체크']
            ],
            refs: ['govukRadios'],
            files: ['templates/pages/contact.html', 'web_build/css/style.css(.inquiry-type-option)'],
            done: [
                '안내 문구가 각 라디오의 aria-describedby로 연결된다.',
                '320px에서 행이 한 열로 쌓이고 글자가 잘리지 않는다.'
            ],
            after: {
                css: `
.inquiry-type-options{gap:10px;border-top:0}
.inquiry-type-option{flex-wrap:wrap;align-items:flex-start;padding:14px 16px;border:1px solid var(--border-color);border-radius:var(--radius-action)}
.inquiry-type-option input{margin-top:3px}
.inquiry-type-option:has(input:checked){border-color:var(--color-brand);box-shadow:inset 0 0 0 1px var(--color-brand)}
.lab-option-help{flex-basis:100%;padding-left:26px;font-size:13px;font-weight:400;color:var(--color-text-muted)}
@media(max-width:560px){.inquiry-type-options{grid-template-columns:1fr}}`,
                js(doc) {
                    const help = {
                        quote: '수량·희망 납기를 함께 받습니다.',
                        sample: '적용 소재와 시험 목적을 받습니다.',
                        technical: '사용 조건과 문제 상황을 받습니다.',
                        development: '목표 성능과 일정을 받습니다.'
                    };

                    doc.querySelectorAll('.inquiry-type-option').forEach((option) => {
                        option.insertAdjacentHTML(
                            'beforeend',
                            `<span class="lab-option-help">${help[option.querySelector('input').value]}</span>`
                        );
                    });
                    doc.getElementById('inquiry-type-quote').checked = true;
                }
            }
        },
        {
            id: 'contact-steps',
            area: 'contact',
            title: '긴 문의 양식에 진행 단계 표시',
            impact: '낮음',
            effort: '중간',
            page: 'contact.html',
            target: '.contact-grid',
            screenHeight: 820,
            summary: '양식이 얼마나 남았는지 보여 주고 연락처 칸을 따라오게 합니다.',
            problem: [
                '입력칸이 10개 이상 이어져 얼마나 남았는지 알 수 없습니다.',
                '왼쪽 연락처 칸이 짧아 양식을 내려가면 왼쪽이 비고 전화번호가 사라집니다.'
            ],
            change: [
                '양식 위에 "1 유형 · 2 연락처 · 3 내용 · 4 확인" 단계 줄을 둡니다(한 화면 양식은 그대로, 위치만 안내).',
                '왼쪽 연락처 칸을 스크롤해도 따라오게 고정합니다.'
            ],
            diff: [
                ['진행 안내', '없음', '4단계 줄'],
                ['왼쪽 연락처', '위에만 있음', '따라옴']
            ],
            refs: ['govukStepByStep'],
            files: [
                'templates/pages/contact.html',
                'web_build/css/style.css(.contact-grid)',
                'web_build/js/app.js(현재 단계 강조)'
            ],
            done: [
                '"자동 전송되지 않습니다" 안내는 여전히 입력칸보다 먼저 보인다.',
                '850px 이하에서는 고정하지 않는다.'
            ],
            after: {
                css: `
.contact-info-wrap{position:sticky;top:104px}
.lab-steps-bar{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);margin:0 0 24px;counter-reset:step;font-size:13px;font-weight:600;color:var(--color-text-muted)}
.lab-steps-bar li{counter-increment:step;padding-top:10px;border-top:3px solid var(--border-color)}
.lab-steps-bar li::before{content:counter(step) ' '}
.lab-steps-bar li:first-child{border-top-color:var(--color-brand);color:var(--color-brand)}`,
                js(doc) {
                    html(
                        doc,
                        '#chem-inquiry-form',
                        'beforebegin',
                        '<ol class="lab-steps-bar"><li>유형</li><li>연락처</li><li>내용</li><li>확인</li></ol>'
                    );
                }
            }
        },
        {
            id: 'contact-faq',
            area: 'contact',
            title: '자주 묻는 질문에 열기/닫기 표시',
            impact: '낮음',
            effort: '작음',
            page: 'contact.html',
            target: '.faq-section',
            summary: '질문을 누르면 열린다는 것을 표시로 알려 줍니다.',
            problem: [
                '질문 줄에 펼침 표시가 기본 작은 삼각형뿐이라 누를 수 있는 줄인지 알아보기 어렵습니다.',
                '목록 폭이 화면 절반 정도라 오른쪽이 비어 보입니다.'
            ],
            change: ['질문 줄 오른쪽에 +/− 표시를 두고 줄 높이를 키웁니다. 목록은 본문 폭 전체를 씁니다.'],
            diff: [
                ['펼침 표시', '작은 삼각형', '오른쪽 +/−'],
                ['줄 높이', '약 40px', '56px']
            ],
            refs: ['govukDetails'],
            files: ['web_build/css/style.css(.faq-list)'],
            done: ['열림 상태가 details의 open 속성으로만 결정된다(추가 JS 없음).'],
            after: {
                css: `
.faq-list{max-width:none}
.faq-list details{border-top:1px solid var(--border-color)}
.faq-list summary{display:flex;justify-content:space-between;align-items:center;min-height:56px;font-size:17px;font-weight:600;cursor:pointer;list-style:none}
.faq-list summary::-webkit-details-marker{display:none}
.faq-list summary::after{content:'+';font-size:24px;font-weight:400;color:var(--color-brand)}
.faq-list details[open] summary::after{content:'−'}
.faq-list details p{padding-bottom:20px}`,
                js(doc) {
                    doc.querySelector('.faq-list details').open = true;
                }
            }
        },
        {
            id: 'etc-404-search',
            area: 'etc',
            title: '404 화면에 검색창과 제품군 바로가기',
            impact: '낮음',
            effort: '작음',
            page: '404.html',
            target: 'main',
            summary: '주소를 잘못 들어온 방문자가 바로 다시 찾을 수 있게 합니다.',
            problem: [
                '404 화면에 제목과 링크 3개만 있어, 찾던 제품으로 돌아가려면 제품 찾기에서 다시 시작해야 합니다.'
            ],
            change: ['제목 아래에 제품 검색창과 5개 제품군 링크를 두고, 홈·문의 링크는 그 아래에 둡니다.'],
            diff: [
                ['다시 찾기', '제품 찾기 버튼', '검색창 + 제품군 5개'],
                ['안내 문장', '없음', '한 줄 안내']
            ],
            refs: ['govuk404'],
            files: ['templates/pages/404.html', 'web_build/css/style.css(.not-found-actions)'],
            done: ['검색창 제출 시 products.html?q= 로 이동한다.', '404 화면의 채워진 주 버튼은 1개다.'],
            after: {
                css: `
.not-found-actions{display:grid;gap:20px;justify-items:start}
.lab-404-search{display:flex;gap:8px;width:min(640px,100%)}
.lab-404-search input{flex:1;min-width:0;min-height:52px;padding:12px 16px;border:1px solid #888;border-radius:var(--radius-action);font-size:16px}
.lab-404-cats{display:flex;flex-wrap:wrap;gap:8px 20px;font-weight:600}
.lab-404-cats a{border-bottom:1px solid currentColor}
.not-found-actions > .btn{display:none}`,
                js(doc) {
                    const cats = CATEGORIES.map(
                        ([id, label]) => `<a href="products.html?category=${id}">${label}</a>`
                    ).join('');

                    html(
                        doc,
                        '.not-found-actions',
                        'afterbegin',
                        `<p>주소가 바뀌었거나 삭제된 페이지입니다. 제품명이나 CAS 번호로 다시 찾아보세요.</p><form class="lab-404-search" action="products.html"><label class="sr-only" for="lab-404-q">제품 검색</label><input id="lab-404-q" name="q" type="search" placeholder="예: BIOCLE 341, APP"><button class="btn btn-primary" type="submit">검색</button></form><div class="lab-404-cats">${cats}</div>`
                    );
                }
            }
        },
        {
            id: 'etc-privacy-index',
            area: 'etc',
            title: '개인정보 처리방침 첫머리에 항목 바로가기',
            impact: '낮음',
            effort: '작음',
            page: 'privacy.html',
            target: '.policy-content',
            screenHeight: 640,
            summary: '8개 항목 중 원하는 항목으로 바로 이동하게 합니다.',
            problem: ['8개 항목이 한 줄로 길게 이어져, "보유 기간"처럼 특정 항목을 찾으려면 끝까지 훑어야 합니다.'],
            change: [
                '맨 위에 8개 항목 바로가기를 2열로 두고, 각 제목에 이동용 앵커를 붙입니다. 방침 문구는 바꾸지 않습니다.'
            ],
            diff: [
                ['항목 찾기', '훑어 내리기', '바로가기 클릭'],
                ['문구', '-', '변경 없음']
            ],
            refs: ['googlePrivacy'],
            files: ['templates/pages/privacy.html', 'web_build/css/style.css(.policy-content)'],
            done: ['개인정보 안내 문장은 한 글자도 줄지 않는다.', '바로가기 8개가 각 제목으로 이동한다.'],
            after: {
                css: `
.lab-policy-index{list-style:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px;margin:0 0 40px;padding:16px 0;border-top:2px solid var(--color-primary);border-bottom:1px solid var(--border-color)}
.lab-policy-index a{display:block;padding:8px 0;font-weight:600}
.lab-policy-index a:hover{color:var(--color-brand)}`,
                js(doc) {
                    const headings = Array.from(doc.querySelectorAll('.policy-content h2'));

                    const links = headings.map((heading, index) => {
                        heading.id = `policy-${index + 1}`;

                        return `<li><a href="#policy-${index + 1}">${heading.textContent}</a></li>`;
                    });

                    html(doc, '.policy-content', 'afterbegin', `<ol class="lab-policy-index">${links.join('')}</ol>`);
                }
            }
        },
        {
            id: 'motion-reveal',
            area: 'motion',
            title: '스크롤 시 내용이 짧게 떠오르며 순서대로 등장',
            impact: '보통',
            effort: '중간',
            page: 'index.html',
            target: '.home-products',
            motion: true,
            summary: '정적인 페이지에 "다음 내용이 있다"는 리듬을 줍니다. 상세 창에서 다시 재생해 보세요.',
            problem: [
                '페이지 전체에 움직임이 전혀 없어, 스크롤해도 화면이 바뀌는 느낌이 약하고 어디까지 읽었는지 감이 덜 옵니다.'
            ],
            change: [
                '섹션 제목과 각 줄이 화면에 들어올 때 12px 아래에서 0.4초 동안 떠오르며, 줄마다 0.06초씩 늦게 나타납니다(Motion Reference의 Fade Up + Stagger).',
                '움직임 줄이기 설정을 켠 사용자에게는 움직임 없이 바로 보입니다.'
            ],
            diff: [
                ['등장', '즉시', '0.4초 떠오르기'],
                ['순서', '동시', '줄마다 0.06초 간격'],
                ['움직임 줄이기 설정', '-', '움직임 없음']
            ],
            refs: ['motionReference', 'stripeMotion', 'nngReducedMotion'],
            files: [
                'web_build/css/style.css(@keyframes, prefers-reduced-motion)',
                'web_build/js/app.js(IntersectionObserver로 화면에 들어올 때 클래스 추가)'
            ],
            done: [
                'JS가 꺼져도 모든 내용이 보인다(숨김은 JS가 붙인 클래스에서만).',
                'prefers-reduced-motion: reduce에서 애니메이션이 없다.',
                '한 번 나타난 요소는 다시 숨지 않는다.'
            ],
            after: {
                css: `
@keyframes lab-rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
.lab-reveal .section-title,.lab-reveal .category-card{animation:lab-rise .4s cubic-bezier(.2,.7,.2,1) both}
.lab-reveal .category-card:nth-child(1){animation-delay:.08s}
.lab-reveal .category-card:nth-child(2){animation-delay:.14s}
.lab-reveal .category-card:nth-child(3){animation-delay:.2s}
.lab-reveal .category-card:nth-child(4){animation-delay:.26s}
.lab-reveal .category-card:nth-child(5){animation-delay:.32s}
@media(prefers-reduced-motion:reduce){.lab-reveal *{animation:none!important}}`,
                js(doc) {
                    doc.querySelector('.home-products').classList.add('lab-reveal');
                }
            }
        },
        {
            id: 'motion-hover',
            area: 'motion',
            title: '링크 줄에 마우스를 올리면 화살표가 밀리는 반응',
            impact: '낮음',
            effort: '작음',
            page: 'index.html',
            target: '.home-products',
            motion: true,
            summary: '눌러도 되는 줄이라는 것을 짧은 반응으로 알려 줍니다. 두 번째 줄이 마우스를 올린 상태입니다.',
            problem: [
                '제품군 줄과 제품 카드에 마우스를 올려도 글자 밑줄 외에 반응이 없어, 줄 전체를 누를 수 있는지 알기 어렵습니다.'
            ],
            change: [
                '마우스를 올리면 줄 배경이 연회색으로 바뀌고 화살표가 4px 오른쪽으로 0.15초 동안 밀립니다(Motion Reference의 Nudge).',
                '키보드 포커스에도 같은 반응을 줍니다.'
            ],
            diff: [
                ['반응', '밑줄', '배경 + 화살표 이동'],
                ['시간', '-', '0.15초'],
                ['키보드', '테두리만', '같은 반응']
            ],
            refs: ['motionReference', 'materialMotion'],
            files: ['web_build/css/style.css(.category-card, .product-card :hover/:focus-within)'],
            done: [':hover와 :focus-within 모두 같은 반응이다.', '움직임 줄이기 설정에서는 화살표가 움직이지 않는다.'],
            after: {
                css: `
.category-card{transition:background-color .15s ease}
.category-card .icon{transition:transform .15s cubic-bezier(.2,.7,.2,1)}
.category-card:hover,.category-card:focus-within,.category-card.lab-hover{background:var(--color-bg-surface)}
.category-card:hover .icon,.category-card:focus-within .icon,.category-card.lab-hover .icon{transform:translateX(4px)}
.category-body{padding-inline:8px}
@media(prefers-reduced-motion:reduce){.category-card .icon{transition:none}}`,
                js(doc) {
                    doc.querySelectorAll('.category-card')[1].classList.add('lab-hover');
                }
            }
        },
        {
            id: 'design-routes',
            area: 'design',
            kind: 'doc',
            title: '검증 대상 경로 수와 고정 요소 규칙 바로잡기',
            impact: '높음',
            effort: '작음',
            summary:
                'DESIGN.md의 "13개 경로"가 실제(공개 14개 + 404)와 다르고, 고정 요소가 본문을 가리면 안 된다는 규칙이 없습니다.',
            problem: [
                'DESIGN.md는 "13개 공개 경로"를 검증하라고 하지만 CLAUDE.md와 verify_ui.py는 공개 14개 + 404를 검사합니다.',
                '모바일 하단 막대가 본문을 가리지 않는 것은 지금 body 아래 여백(65px)으로 지키고 있지만 규칙으로 적혀 있지 않아, 막대 높이를 바꾸면 깨질 수 있습니다.'
            ],
            change: [
                '경로 수를 "공개 14개 + 404"로 고치고, 고정·떠 있는 요소는 본문을 가리지 않도록 여백을 확보한다는 규칙을 추가합니다.'
            ],
            diff: [
                ['경로 수', '13', '공개 14 + 404'],
                ['고정 요소 규칙', '없음', '본문 가림 금지 + 하단 여백']
            ],
            refs: ['govukMobileNav'],
            files: ['DESIGN.md'],
            done: ['DESIGN.md·CLAUDE.md·verify_ui.py의 경로 수가 일치한다.'],
            before: {
                text: '- Validate all 13 public routes at 1440, 390 and 320px, plus search, dialogs, inquiry validation and content editing. Source templates and generators must reproduce the same UI on rebuild.'
            },
            after: {
                text: '- Validate all 14 public routes and the 404 page at 1440, 390 and 320px, plus search, dialogs, inquiry validation and content editing. Source templates and generators must reproduce the same UI on rebuild.\n- Fixed or floating elements (sticky header, mobile contact bar, dialogs) must never cover page content. Reserve their height with padding so the last line of every page stays visible above the mobile contact bar.'
            }
        },
        {
            id: 'design-header-action',
            area: 'design',
            kind: 'doc',
            title: '헤더 문의 버튼과 첫 화면 검색 규칙 추가',
            impact: '보통',
            effort: '작음',
            summary: '헤더 문의 버튼·홈 검색창을 고를 경우, 그 결정을 규칙으로 남겨 다음 작업에서도 유지되게 합니다.',
            problem: [
                '현재 규칙은 "로고 왼쪽 + 현재 위치 표시"만 정해, 헤더의 상시 문의 동작이 규칙인지 예외인지 알 수 없습니다.',
                '홈 첫 화면에서 무엇을 먼저 하게 할지(검색) 정해 두지 않았습니다.'
            ],
            change: [
                '헤더 오른쪽 테두리 "문의하기" 버튼(채워진 주 버튼 수에 세지 않음)과 홈 첫 화면 검색창을 규칙으로 적습니다.'
            ],
            diff: [
                ['헤더 동작', '규칙 없음', '오른쪽 테두리 버튼 1개'],
                ['홈 첫 행동', '규칙 없음', '제품명·CAS 검색']
            ],
            refs: ['stripeHeader', 'sigmaSearch'],
            files: ['DESIGN.md'],
            done: ['헤더 문의 버튼·홈 검색 항목을 함께 고른 경우에만 이 규칙을 넣는다.'],
            before: {
                text: '- Keep conventional logo-left navigation and a clear current-page indicator. Use Korean task labels such as 제품 찾기, 사양 보기 and 문의 내용 확인.'
            },
            after: {
                text: '- Keep conventional logo-left navigation and a clear current-page indicator. Use Korean task labels such as 제품 찾기, 사양 보기 and 문의 내용 확인.\n- The header ends with one outlined 문의하기 action and the main phone number (hidden at 850px and below). It is a secondary action and does not count toward the one filled primary action per page.\n- The home hero leads with a product search field (grade, name or CAS number) and links to the five public categories.'
            }
        },
        {
            id: 'design-motion',
            area: 'design',
            kind: 'doc',
            title: '모션 규칙 새로 정하기',
            impact: '보통',
            effort: '작음',
            summary:
                '모션 항목을 고를 경우, 속도·감속·적용 범위를 규칙으로 정해 페이지마다 제각각 움직이지 않게 합니다.',
            problem: [
                'DESIGN.md에 움직임에 대한 규칙이 없어, 모션을 추가하면 페이지마다 속도와 방식이 달라질 수 있습니다.'
            ],
            change: [
                '시간 토큰(빠름 150ms·기본 250ms·등장 400ms), 감속 곡선 1개, 적용 대상, 움직임 줄이기 설정 존중을 규칙으로 추가합니다.'
            ],
            diff: [
                ['시간', '규칙 없음', '150 / 250 / 400ms'],
                ['감속', '규칙 없음', 'cubic-bezier(.2,.7,.2,1) 1개'],
                ['움직임 줄이기', '규칙 없음', '모든 애니메이션 끔']
            ],
            refs: ['materialMotion', 'nngReducedMotion', 'motionReference'],
            files: ['DESIGN.md', 'web_build/css/style.css(:root 모션 토큰)'],
            done: [
                'style.css에 --motion-fast, --motion-base, --motion-enter, --ease-out 토큰이 있고 모든 transition이 이것만 쓴다.'
            ],
            before: { text: '(모션 규칙 없음)' },
            after: {
                text: '## Motion\n\n- Motion only confirms an action or reveals the next content. Never animate product IDs, specifications or form errors.\n- Durations come from three tokens: --motion-fast 150ms (hover, focus), --motion-base 250ms (menus, dialogs), --motion-enter 400ms (content entering the viewport). One easing token: --ease-out cubic-bezier(.2,.7,.2,1).\n- Entering content moves at most 12px and staggers by 60ms per item, five items at most.\n- Respect prefers-reduced-motion: reduce by removing every animation and transition. Content must be fully visible without JavaScript.'
            }
        },
        {
            id: 'design-tokens',
            area: 'design',
            kind: 'doc',
            title: '간격·글자 크기를 이름 붙은 토큰 표로',
            impact: '낮음',
            effort: '작음',
            summary: '문장 속 숫자로 흩어진 간격 규칙을 style.css 변수와 같은 이름의 표로 정리합니다.',
            problem: [
                '간격 규칙이 "32px top / 28px bottom … 24px on mobile" 같은 긴 문장 안에 숫자로만 있어, style.css의 어떤 변수와 같은지 알기 어렵습니다.',
                '그 결과 style.css에 토큰을 쓰지 않은 숫자(48px, 56px, 64px 등)가 섞여 있습니다.'
            ],
            change: [
                'style.css :root 변수 이름 그대로 토큰 표를 만들고, "새 값이 필요하면 표에 먼저 추가한다"는 규칙을 붙입니다.'
            ],
            diff: [
                ['형식', '문장 속 숫자', '토큰 이름 표'],
                ['새 값 추가', '규칙 없음', '표에 먼저 추가']
            ],
            refs: ['materialMotion'],
            files: ['DESIGN.md', 'web_build/css/style.css(:root)'],
            done: ['표의 토큰 이름이 style.css :root 변수와 1:1로 같다.'],
            before: {
                text: 'Shared page spacing uses 32px top / 28px bottom for desktop introductions and 24px on mobile; the following content starts after 32px / 24px respectively.'
            },
            after: {
                text: '## Tokens\n\n| Token | Desktop | 850px and below | Use |\n|---|---|---|---|\n| --space-page-top | 32px | 24px | Page introduction top |\n| --space-page-bottom | 28px | 24px | Page introduction bottom |\n| --space-content-start | 32px | 24px | First content after the introduction |\n| --space-section | 72px | 64px | Between sections |\n| --size-display | 42px | 36px | Page h1 |\n| --size-heading | 32px | 32px | Section h2 |\n| --size-card | 24px | 24px | Item titles |\n| --radius-action | 3px | 3px | Buttons and fields |\n\nAdd a token to this table before using a new spacing, size or radius value in screen CSS.'
            }
        }
    ];

    globalThis.LAB_AREAS = AREAS;
    globalThis.LAB_REFS = REFS;
    globalThis.LAB_ITEMS = ITEMS;
})();
