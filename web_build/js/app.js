// --- Chemizone Web Interaction & Product Catalog Engine ---

// Generated hierarchy preserves the original product category IDs and deep links.
const catalogCategories = typeof PRODUCT_CATEGORIES !== 'undefined' ? PRODUCT_CATEGORIES : [];

const CATEGORY_NAMES = Object.fromEntries(
    catalogCategories.flatMap((parent) => [
        [parent.id, parent.label],
        ...(parent.children || []).map((child) => [child.id, `${parent.label} / ${child.label}`])
    ])
);

globalThis.matchesCategory = function matchesCategory(product, category) {
    if (category === 'all') return true;
    const parent = catalogCategories.find((item) => item.id === category);

    return parent?.children
        ? parent.children.some((child) => child.id === product.category)
        : product.category === category;
};

globalThis.resolveCategory = function resolveCategory(params) {
    const requested = params.get('category');

    // Links shared before Biocle and Biocoat became top-level categories: category=surface&subcategory=<slug>.
    if (requested === 'surface') {
        const legacy = catalogCategories.find((item) => item.slug && item.slug === params.get('subcategory'));

        return legacy ? legacy.id : 'all';
    }

    return Object.hasOwn(CATEGORY_NAMES, requested) ? requested : 'all';
};

// Fallback check: catalog behavior is loaded only on its page.

// --- Initialization & Document Ready ---
document.addEventListener('DOMContentLoaded', () => {
    initMobileNav();
    initHeroSlides();
    initBusinessTabs();

    if (typeof initProductCatalog !== 'undefined') initProductCatalog();
    initContactForm();
    initBlogTags();
    initReveal();
    initAddressCopy();
    initArticleToc();
    initAboutToc();
    initFootnotes();
});

// Each footnote gets a bookmark card for its citation, shown while the footnote is hovered or focused.
// Without JS the footnote still jumps to the citation list.
function initFootnotes() {
    const notes = document.querySelectorAll('.post-content sup > a[href^="#source-"]');

    for (const [index, note] of notes.entries()) {
        const source = document.querySelector(`${note.getAttribute('href')} a[href^="http"]`);

        if (!source) continue;
        // Citation link text is "Site — Page title"; a title may itself contain dashes, so cut at the first one only.
        const label = source.textContent;
        const cut = label.indexOf(' — ');
        const site = cut < 0 ? label : label.slice(0, cut);
        const title = cut < 0 ? '' : label.slice(cut + 3);
        const card = document.createElement('span');
        card.className = 'source-card';
        card.id = `source-card-${index + 1}`;
        card.setAttribute('role', 'tooltip');
        const siteLine = document.createElement('span');
        siteLine.className = 'source-card-site';
        siteLine.textContent = title ? site : '';
        const link = document.createElement('a');
        link.className = 'source-card-title';
        link.href = source.href;
        link.target = '_blank';
        link.rel = 'noopener';
        link.textContent = title || site;
        const host = document.createElement('span');
        host.className = 'source-card-host';
        host.textContent = new URL(source.href).hostname.replace(/^www\./, '');
        card.append(siteLine, link, host);
        note.after(card);
        note.setAttribute('aria-describedby', card.id);

        // Keep the card inside the viewport on narrow screens.
        const place = () => {
            card.style.left = '';
            const overflow = card.getBoundingClientRect().right - (document.documentElement.clientWidth - 16);

            if (overflow > 0) card.style.left = `${-overflow}px`;
        };

        note.parentElement.addEventListener('mouseenter', place);
        note.parentElement.addEventListener('focusin', place);
    }
}

// Home: three photos take turns behind the headline. A sideways swipe changes the photo; the button pauses (WCAG 2.2.2).
function initHeroSlides() {
    const root = document.querySelector('.hero-slides');

    if (!root) return;
    const slides = [...root.querySelectorAll('.hero-slide')];
    const dots = [...root.querySelectorAll('.hero-slides-dot')];
    const toggle = root.querySelector('.hero-slides-toggle');
    const time = (token) => parseFloat(getComputedStyle(root).getPropertyValue(token));
    let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    let timer = 0;
    let swipeFrom = null;

    // Forward: the new photo enters from the right. Back: it is first parked on the left, then enters from there.
    const go = (index, back) => {
        const current = Number(root.dataset.slide);

        if (index === current) return;

        if (back) {
            slides[index].dataset.state = 'before';
            slides[index].getBoundingClientRect();
        }

        slides.forEach((slide, i) => {
            if (i === index) slide.dataset.state = 'current';
            else if (i === current) slide.dataset.state = back ? 'returning' : 'leaving';
            else delete slide.dataset.state;
        });
        dots.forEach((dot, i) => dot.classList.toggle('is-current', i === index));
        root.dataset.slide = String(index);
    };

    const wait = (delay) => {
        clearTimeout(timer);
        timer = playing ? setTimeout(advance, delay) : 0;
    };

    function advance() {
        const next = (Number(root.dataset.slide) + 1) % slides.length;

        if (slides[next].querySelector('img').complete) go(next, false);
        wait(time('--motion-slide') + time('--motion-hold'));
    }

    for (const slide of slides) slide.querySelector('img').loading = 'eager';
    slides[0].dataset.state = 'current';
    root.classList.add('hero-slides-ready');
    root.querySelector('.hero-slides-controls').hidden = false;

    root.addEventListener('pointerdown', (event) => {
        swipeFrom = event.pointerType === 'mouse' ? null : event.clientX;
    });
    root.addEventListener('pointercancel', () => {
        swipeFrom = null;
    });
    root.addEventListener('pointerup', (event) => {
        const moved = swipeFrom === null ? 0 : event.clientX - swipeFrom;
        swipeFrom = null;

        // shortcut: 44px is the site's touch-size figure reused as the swipe threshold; make it a token if it needs tuning.
        if (Math.abs(moved) < 44) return;
        const step = moved < 0 ? 1 : slides.length - 1;
        go((Number(root.dataset.slide) + step) % slides.length, moved > 0);
        wait(time('--motion-slide') + time('--motion-hold'));
    });

    if (!playing) return;
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
        playing = !playing;
        toggle.textContent = playing ? '사진 멈춤' : '사진 재생';
        wait(time('--motion-hold'));
    });
    wait(time('--motion-hold'));
}

// Section titles and list rows rise into place once as they enter the viewport.
// The hidden start state comes only from this class, so content stays visible without JS or with reduced motion.
function initReveal() {
    if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const targets = document.querySelectorAll(
        'main .section-title-wrap, main .section-heading-row, .category-card, .blog-grid .blog-card, .home-blog-grid .blog-card, .rnd-project, .faq-list details'
    );

    const observer = new IntersectionObserver(
        (entries) => {
            for (const entry of entries) {
                if (!entry.isIntersecting) continue;
                entry.target.classList.add('is-revealed');
                observer.unobserve(entry.target);
            }
        },
        { rootMargin: '0px 0px -40px 0px' }
    );

    for (const target of targets) {
        const position = [...target.parentElement.children].indexOf(target);
        target.style.setProperty('--reveal-delay', Math.min(position, 4) * 60 + 'ms');
        target.classList.add('reveal');
        target.addEventListener('transitionend', function settle(event) {
            if (event.target !== target) return;
            target.classList.remove('reveal', 'is-revealed');
            target.style.removeProperty('--reveal-delay');
            target.removeEventListener('transitionend', settle);
        });
        observer.observe(target);
    }
}

// Location cards copy their address; the status line reports the result to screen readers too.
function initAddressCopy() {
    for (const button of document.querySelectorAll('[data-copy-address]')) {
        const status = button.nextElementSibling;
        button.addEventListener('click', async () => {
            try {
                await navigator.clipboard.writeText(button.dataset.copyAddress);
                status.textContent = '주소를 복사했습니다.';
            } catch {
                status.textContent = '복사하지 못했습니다. 주소를 길게 눌러 복사해 주세요.';
            }
        });
    }
}

// Wide screens move the contents list into the sticky sidebar and mark the section being read.
// Narrow screens keep it once, before the article body, where the generator placed it.
function initArticleToc() {
    const toc = document.querySelector('.post-toc');
    const sidebar = document.querySelector('.blog-layout > aside');

    if (!toc || !sidebar) return;
    const home = document.createComment('post-toc');
    toc.before(home);
    const wide = matchMedia('(min-width: 851px)');
    const place = () => (wide.matches ? sidebar.prepend(toc) : home.after(toc));

    wide.addEventListener('change', place);
    place();
    markReadingSection(toc);
}

// About page: the left contents list marks the section being read.
function initAboutToc() {
    const toc = document.querySelector('.about-toc');

    if (toc) markReadingSection(toc);
}

// Marks the contents links whose headings were passed last while scrolling.
function markReadingSection(toc) {
    const sections = [...toc.querySelectorAll('a')].map((link) => ({
        link,
        heading: document.getElementById(decodeURIComponent(link.hash.slice(1)))
    }));

    const bar = document.createElement('span');

    bar.className = 'toc-indicator';
    toc.append(bar);

    let frame = 0;

    const mark = () => {
        frame = 0;
        const tops = sections.map((section) => section.heading.getBoundingClientRect().top);
        // Headings placed side by side share a top, so all of them are marked together.
        const reading = Math.max(...tops.filter((top) => top < 140));

        const current = [];

        for (const [index, section] of sections.entries()) {
            if (tops[index] === reading) {
                section.link.setAttribute('aria-current', 'location');
                current.push(section.link);
            } else section.link.removeAttribute('aria-current');
        }

        // One bar covers every marked link; it slides because only its transform and height change.
        bar.hidden = current.length === 0;

        if (current.length === 0) return;
        const top = current[0].getBoundingClientRect().top;

        bar.style.transform = `translateY(${top - toc.getBoundingClientRect().top - toc.clientTop}px)`;
        bar.style.height = `${current.at(-1).getBoundingClientRect().bottom - top}px`;
    };

    const schedule = () => {
        frame ||= requestAnimationFrame(mark);
    };

    addEventListener('scroll', schedule);
    addEventListener('resize', schedule);
    mark();
}

// Business page: one division panel at a time, chosen by the address hash.
function initBusinessTabs() {
    const tabs = [...document.querySelectorAll('.business-tab')];
    const panels = tabs.flatMap((tab) => document.getElementById(tab.hash.slice(1)) ?? []);

    if (tabs.length < 2 || panels.length !== tabs.length) return;
    document.querySelector('.business-panels').classList.add('business-tabs-ready');

    const nav = document.querySelector('.business-tabs-nav');
    const indicator = document.createElement('span');

    indicator.className = 'business-tabs-indicator';
    nav.append(indicator);
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    let shown = -1;

    // The white box behind the selected tab; measured again whenever the tab row reflows.
    const place = () => {
        const tab = tabs[shown].getBoundingClientRect();
        const row = nav.getBoundingClientRect();

        indicator.style.transform = `translate(${tab.left - row.left}px, ${tab.top - row.top}px)`;
        indicator.style.width = `${tab.width}px`;
        indicator.style.height = `${tab.height}px`;
    };

    const show = (id, focus) => {
        const index = Math.max(
            0,
            panels.findIndex((panel) => panel.id === id)
        );

        const moved = shown >= 0 && index !== shown && !still.matches;

        panels.forEach((panel, i) => {
            panel.hidden = i !== index;
            delete panel.dataset.enter;
        });

        if (moved) panels[index].dataset.enter = index > shown ? 'next' : 'prev';
        tabs.forEach((tab, i) => {
            if (i === index) tab.setAttribute('aria-current', 'true');
            else tab.removeAttribute('aria-current');
        });
        shown = index;
        place();

        if (focus) {
            if (nav.getBoundingClientRect().top < 0 || nav.getBoundingClientRect().top > 120) {
                nav.scrollIntoView({ block: 'start' });
            }
        }
    };

    tabs.forEach((tab) =>
        tab.addEventListener('click', (event) => {
            event.preventDefault();
            history.replaceState(null, '', tab.hash);
            show(tab.hash.slice(1), true);
        })
    );

    addEventListener('hashchange', () => show(decodeURIComponent(location.hash.slice(1)), true));
    show(decodeURIComponent(location.hash.slice(1)), false);
    panels.forEach((panel) =>
        panel.addEventListener('animationend', () => {
            delete panel.dataset.enter;
        })
    );
    new ResizeObserver(place).observe(nav);

    // The hash also scrolls to the panel; start at the top of the page instead.
    if (location.hash) requestAnimationFrame(() => scrollTo(0, 0));
}

// 2. Mobile Nav Toggle
function initMobileNav() {
    const navToggle = document.querySelector('.nav-toggle');
    const navMenu = document.querySelector('.nav-menu');

    if (!navToggle || !navMenu) return;

    const setOpen = (open) => {
        navMenu.classList.toggle('is-open', open);
        navToggle.setAttribute('aria-expanded', String(open));
        navToggle.setAttribute('aria-label', open ? '메뉴 닫기' : '메뉴 열기');
    };

    navToggle.addEventListener('click', () => setOpen(!navMenu.classList.contains('is-open')));
    navMenu.addEventListener('click', (event) => {
        if (event.target.closest('a')) setOpen(false);
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && navMenu.classList.contains('is-open')) {
            setOpen(false);
            navToggle.focus();
        }
    });
    document.addEventListener('click', (event) => {
        if (!event.target.closest('.header')) setOpen(false);
    });
    window.matchMedia('(max-width: 850px)').addEventListener('change', () => setOpen(false));
}

// 4. Modal Engine for Product Detail View
globalThis.renderProductModal = function renderProductModal(product, options = {}) {
    // Create Modal overlays on-demand or use existing placeholders
    let modalOverlay = document.getElementById('product-modal');

    if (!modalOverlay) {
        modalOverlay = document.createElement('div');
        modalOverlay.id = 'product-modal';
        modalOverlay.className = 'modal-overlay';
        document.body.appendChild(modalOverlay);
    }

    modalOverlay._closeDialog?.(false);

    // Create dynamic specifications table rows
    let specRows = '';

    for (const [key, val] of Object.entries(product.specs)) {
        if (['', '-', '\\-'].includes(String(val).trim())) continue;
        specRows += `
            <tr>
                <th>${escapeHTML(key)}</th>
                <td>${escapeHTML(val)}</td>
            </tr>
        `;
    }

    // Detail information header properties
    const chemRow = product.chemicalName
        ? `<tr><th>Chemical Name</th><td>${escapeHTML(product.chemicalName)}</td></tr>`
        : '';

    const casRow = product.casNo ? `<tr><th>CAS No.</th><td>${escapeHTML(product.casNo)}</td></tr>` : '';
    const formulaRow = product.formula ? `<tr><th>분자식</th><td>${escapeHTML(product.formula)}</td></tr>` : '';
    const weightRow = product.molWeight ? `<tr><th>분자량</th><td>${escapeHTML(product.molWeight)}</td></tr>` : '';

    // Structural image path setup
    let structureImgTag = '';

    if (product.hasStructure) {
        const imgPath = `assets/catalog_image/${product.image ? product.image : product.id + '.png'}`;
        const imgTitle = product.category === 'dye' ? '색상 견본' : '화학 구조식';
        structureImgTag = `
            <div class="modal-section">
                <h4 class="modal-section-title">${imgTitle}</h4>
                <img src="${escapeHTML(imgPath)}" alt="${escapeHTML(product.grade)} Sample Visual" class="modal-structure-img" onerror="this.style.display='none';">
            </div>
        `;
    }

    const swatchItems = (Array.isArray(product.swatches) ? product.swatches : [])
        .filter((swatch) => /^#[0-9A-F]{6}$/.test(swatch.hex))
        .map(
            (swatch) =>
                `<li><span class="swatch" style="background-color:${swatch.hex}"></span>${escapeHTML(swatch.label)} ${swatch.hex}</li>`
        )
        .join('');

    // The name is often the first sentence of the description; show it only when it adds something.
    const descriptionText = productDescriptionText(product.description);

    const subtitle =
        product.name && !descriptionText.startsWith(product.name.trim())
            ? `<div class="modal-subtitle">${escapeHTML(product.name)}</div>`
            : '';

    // Specifications come first: they are what visitors open the dialog for.
    modalOverlay.innerHTML = `
        <div class="modal-container" role="dialog" aria-modal="true" aria-labelledby="product-modal-title" tabindex="-1">
            <button class="modal-close-btn" id="modal-close-btn" aria-label="제품 상세 닫기" data-close-modal><span class="icon icon-close" aria-hidden="true"></span></button>
            <div class="modal-title-wrap">
                <span class="modal-category-tag">${CATEGORY_NAMES[product.category]}</span>
                <h3 class="modal-grade" id="product-modal-title">${escapeHTML(product.grade)}</h3>
                ${subtitle}
                ${productTags(product)}
            </div>

            ${
                specRows
                    ? `<div class="modal-section">
                <h4 class="modal-section-title">제품 사양</h4>
                <table class="modal-table">
                    ${specRows}
                </table>
            </div>`
                    : ''
            }

            ${
                swatchItems
                    ? `<div class="modal-section">
                <h4 class="modal-section-title">색상 견본</h4>
                <ul class="modal-swatches swatch-list">${swatchItems}</ul>
            </div>`
                    : ''
            }

            ${
                chemRow || casRow || formulaRow || weightRow
                    ? `
            <div class="modal-section">
                <h4 class="modal-section-title">화학 정보</h4>
                <table class="modal-table">
                    ${chemRow}
                    ${casRow}
                    ${formulaRow}
                    ${weightRow}
                </table>
            </div>
            `
                    : ''
            }

            ${
                descriptionText
                    ? `<div class="modal-section">
                <h4 class="modal-section-title">제품 설명</h4>
                <div class="modal-description">${formatProductDescription(product.description)}</div>
            </div>`
                    : ''
            }

            ${structureImgTag}

            <div class="modal-actions">
                <button type="button" class="text-link" data-copy-product>제품 링크 복사</button>
                <span role="status" data-copy-status></span>
                <a href="contact.html?product=${encodeURIComponent(product.grade)}" class="btn btn-primary">이 제품 문의하기</a>
            </div>
        </div>
    `;

    showDialog(modalOverlay, options);
};

// 5. Contact Page Form Handler
function initContactForm() {
    const contactForm = document.getElementById('chem-inquiry-form');

    if (!contactForm) return;

    const typeGroup = document.getElementById('inquiry-type');
    const typeRadios = [...typeGroup.querySelectorAll('input[type="radio"]')];
    const selectedType = () => typeRadios.find((radio) => radio.checked)?.value || '';
    const typeError = document.getElementById('inquiry-type-error');
    const privacyError = document.getElementById('inquiry-privacy-error');
    const privacyConsent = document.getElementById('inquiry-privacy-consent');
    const messageInput = document.getElementById('inquiry-message');
    const typeFields = contactForm.querySelectorAll('[data-inquiry-type]');

    const messagePlaceholders = {
        quote: '포장 단위, 반복 발주 여부 등 견적 검토에 필요한 추가 내용을 입력해 주세요.',
        sample: '필요한 샘플량, 시험 방법, 희망 일정 등 추가 요청 사항을 입력해 주세요.',
        technical: '현재 발생하는 문제, 목표 성능, 검토한 제품 등을 입력해 주세요.',
        development: '개발하려는 제품이나 적용 분야, 협력 목표, 희망 일정 등을 입력해 주세요.'
    };

    const updateTypeFields = () => {
        typeFields.forEach((fields) => {
            const active = fields.dataset.inquiryType === selectedType();
            fields.hidden = !active;
            // Inactive fields retain drafts but cannot block validation or enter the preview.
            fields.disabled = !active;
        });
        messageInput.placeholder =
            messagePlaceholders[selectedType()] || '추가 요청 사항이나 확인이 필요한 내용을 입력해 주세요.';
        typeError.hidden = true;
        typeGroup.removeAttribute('aria-invalid');
        typeRadios.forEach((radio) => radio.removeAttribute('aria-invalid'));
    };

    typeGroup.addEventListener('change', updateTypeFields);

    // The step line only shows where the visitor is; the form itself stays on one page.
    const steps = [...document.querySelectorAll('.form-steps li')];

    const stepOf = (field) => {
        if (field.closest('#inquiry-type')) return 0;

        if (field.matches('#inquiry-company, #inquiry-name, #inquiry-email, #inquiry-phone')) return 1;

        return field.closest('.privacy-consent') || field.type === 'submit' ? 3 : 2;
    };

    contactForm.addEventListener('focusin', (event) => {
        const current = stepOf(event.target);
        steps.forEach((step, index) => {
            if (index === current) step.setAttribute('aria-current', 'step');
            else step.removeAttribute('aria-current');
        });
    });
    updateTypeFields();

    // Select only a known inquiry type from the link, without accepting consent.
    const urlParams = new URLSearchParams(window.location.search);
    const requestedType = urlParams.get('type');
    const requestedRadio = typeRadios.find((radio) => radio.value === requestedType);

    if (requestedRadio) {
        requestedRadio.checked = true;
        updateTypeFields();
    }

    // Fill query parameters into product name input automatically
    const selectedProduct = urlParams.get('product');
    const productInput = document.getElementById('inquiry-product');

    if (selectedProduct && productInput) {
        productInput.value = selectedProduct;
    }

    // Check consent before native field validation so both button and Enter show the notice.
    contactForm.noValidate = true;
    const textFields = [...contactForm.querySelectorAll('.form-control')];
    const fieldErrors = new Map();
    const fieldLabel = (field) => field.labels[0].textContent.replace(/\s*\*\s*$/, '').trim();
    textFields.forEach((field) => {
        const error = document.createElement('p');
        error.id = field.id + '-error';
        error.className = 'field-error';
        error.hidden = true;
        error.setAttribute('role', 'alert');
        error.innerHTML = '<span class="icon icon-alert" aria-hidden="true"></span><span></span>';
        field.parentElement.append(error);
        field.setAttribute(
            'aria-describedby',
            [field.getAttribute('aria-describedby'), error.id].filter(Boolean).join(' ')
        );
        fieldErrors.set(field, error);
    });
    contactForm.addEventListener('input', (event) => {
        const field = event.target;

        if (
            field instanceof HTMLInputElement ||
            field instanceof HTMLTextAreaElement ||
            field instanceof HTMLSelectElement
        ) {
            field.setCustomValidity('');
        }

        if (fieldErrors.has(field)) {
            fieldErrors.get(field).hidden = true;
            field.removeAttribute('aria-invalid');
        }
    });
    privacyConsent.setAttribute('aria-describedby', 'inquiry-privacy-notice inquiry-privacy-error');
    privacyConsent.addEventListener('change', () => {
        privacyConsent.removeAttribute('aria-invalid');
        privacyError.hidden = true;
    });
    contactForm.addEventListener('submit', (event) => {
        event.preventDefault();
        const missingType = !selectedType();
        typeError.hidden = !missingType;

        if (missingType) {
            typeGroup.setAttribute('aria-invalid', 'true');
            typeRadios.forEach((radio) => radio.setAttribute('aria-invalid', 'true'));
        }

        if (!privacyConsent.checked) {
            privacyConsent.setAttribute('aria-invalid', 'true');
            privacyError.hidden = false;
            privacyConsent.focus();
            showPrivacyConsentModal();

            return;
        }

        if (missingType) {
            typeRadios[0].focus();

            return;
        }

        const activeFields = textFields.filter((field) => !field.matches(':disabled'));
        let firstInvalid;
        activeFields.forEach((field) => {
            let message = '';

            if (field.required && !field.value.trim())
                message = `${fieldLabel(field)} 항목을 입력해 주세요. 공백만 입력할 수 없습니다.`;
            else if (field.validity.typeMismatch) message = '이메일 주소를 example@email.com 형식으로 입력해 주세요.';
            field.setCustomValidity(message);
            const error = fieldErrors.get(field);
            error.hidden = !message;
            error.lastElementChild.textContent = message;

            if (message) {
                field.setAttribute('aria-invalid', 'true');
                firstInvalid ||= field;
            } else field.removeAttribute('aria-invalid');
        });

        if (firstInvalid) {
            firstInvalid.focus();

            return;
        }

        const summary = [
            {
                label: '문의 유형',
                value: typeRadios
                    .find((radio) => radio.checked)
                    .labels[0].querySelector('.inquiry-type-name')
                    .textContent.trim()
            },
            ...activeFields.map((field) => ({ label: fieldLabel(field), value: field.value.trim() || '미입력' }))
        ];

        summary.push({ label: '개인정보 수집·이용 동의', value: '동의함' });
        // This static website has no delivery endpoint. Keep user input and state this clearly.
        showInquiryPreviewModal(summary);
    });
    document.getElementById('inquiry-submit-btn').disabled = false;
}

function showPrivacyConsentModal() {
    let overlay = document.getElementById('privacy-consent-modal');

    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'privacy-consent-modal';
        overlay.className = 'modal-overlay';
        overlay.innerHTML = `
            <div class="modal-container consent-dialog" role="alertdialog" aria-modal="true" aria-labelledby="privacy-dialog-title" aria-describedby="privacy-dialog-message" tabindex="-1">
                <h3 id="privacy-dialog-title"><span class="icon icon-alert" aria-hidden="true"></span> 개인정보 동의 확인</h3>
                <p id="privacy-dialog-message">개인정보 수집·이용 동의에 체크해야 문의를 진행할 수 있습니다.</p>
                <button type="button" class="btn btn-primary form-submit" data-close-modal>동의 항목 확인</button>
            </div>`;
        document.body.append(overlay);
    }

    showDialog(overlay);
}

function showInquiryPreviewModal(summary) {
    let previewOverlay = document.getElementById('inquiry-preview-modal');

    if (!previewOverlay) {
        previewOverlay = document.createElement('div');
        previewOverlay.id = 'inquiry-preview-modal';
        previewOverlay.className = 'modal-overlay';
        document.body.appendChild(previewOverlay);
    }

    previewOverlay.innerHTML = `
        <div class="modal-container inquiry-preview-dialog" role="dialog" aria-modal="true" aria-labelledby="inquiry-preview-title" tabindex="-1">
            <h3 id="inquiry-preview-title" tabindex="-1" data-initial-focus>문의 내용 확인</h3>
            <p>
                이 양식은 실제로 전송되지 않습니다. 문의 접수는 대표 이메일 또는 전화로 연락해 주세요.
            </p>
            <dl class="inquiry-summary">${summary
                .map(
                    (field) => `
                <div><dt>${escapeHTML(field.label)}</dt><dd>${escapeHTML(field.value)}</dd></div>
            `
                )
                .join('')}</dl>
            <p><a href="mailto:cz@chemizone.co.kr">cz@chemizone.co.kr</a><br><a href="tel:0312118550">031-211-8550</a></p>
            <button class="btn btn-primary form-submit" type="button" data-close-modal>내용 수정하기</button>
        </div>
    `;

    showDialog(previewOverlay);
}

// Shared focus management for product details and inquiry preview.
function showDialog(overlay, options = {}) {
    overlay._closeDialog?.(false);
    const returnFocus = document.activeElement;
    const previousOverflow = document.body.style.overflow;

    const background = [...document.body.children].filter(
        (element) => element !== overlay && element.tagName !== 'SCRIPT'
    );

    const previousInert = background.map((element) => element.inert);
    background.forEach((element) => {
        element.inert = true;
    });
    document.body.style.overflow = 'hidden';
    overlay.classList.add('active');
    const dialog = overlay.querySelector('[role="dialog"], [role="alertdialog"]');

    const controls = () => [
        ...dialog.querySelectorAll('a[href], button:not([disabled]), input, textarea, [tabindex="0"]')
    ];

    (dialog.querySelector('[data-initial-focus]') || dialog.querySelector('[data-close-modal]') || dialog).focus();

    const onKey = (event) => {
        if (event.key === 'Escape') {
            event.preventDefault();
            close();
        }

        if (event.key !== 'Tab') return;
        const elements = controls();

        const first = elements[0],
            last = elements[elements.length - 1];

        if (!first) {
            event.preventDefault();
            dialog.focus();
        } else if (!elements.includes(document.activeElement)) {
            event.preventDefault();
            (event.shiftKey ? last : first).focus();
        } else if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    };

    const onClick = (event) => {
        if (event.target === overlay || event.target.closest('[data-close-modal]')) close();
    };

    function close(notify = true) {
        if (!overlay.classList.contains('active')) return;
        overlay.classList.remove('active');
        document.body.style.overflow = previousOverflow;
        background.forEach((element, index) => {
            element.inert = previousInert[index];
        });
        overlay.removeEventListener('click', onClick);
        document.removeEventListener('keydown', onKey);
        delete overlay._closeDialog;

        if (returnFocus?.isConnected) returnFocus.focus();

        if (notify) options.onClose?.();
    }

    overlay._closeDialog = close;
    overlay.addEventListener('click', onClick);
    document.addEventListener('keydown', onKey);
}

// Helper: Escape HTML strings (XSS prevention)
function productDescriptionText(html) {
    const template = document.createElement('template');
    template.innerHTML = html;

    return template.content.textContent.replace(/\s+/g, ' ').trim();
}

// Catalog data contains legacy inline presentation. Render it through shared styles.
function formatProductDescription(html) {
    const template = document.createElement('template');
    template.innerHTML = html;
    template.content.querySelectorAll('[style]').forEach((element) => element.removeAttribute('style'));
    template.content.querySelectorAll('table').forEach((table) => {
        const wrapper = document.createElement('div');
        wrapper.className = 'table-scroll';
        wrapper.tabIndex = 0;
        wrapper.setAttribute('role', 'region');
        wrapper.setAttribute('aria-label', '제품 상세 표 (좌우로 스크롤)');
        table.replaceWith(wrapper);
        wrapper.append(table);
    });

    return template.innerHTML;
}

function escapeHTML(str) {
    if (!str) return '';

    return String(str).replace(
        /[&<>'"]/g,
        (tag) =>
            ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                "'": '&#39;',
                '"': '&quot;'
            })[tag] || tag
    );
}

function productTags(product) {
    return (
        '<div class="content-tags">' +
        (product.tags || [])
            .map(
                (tag) =>
                    '<a class="content-tag" href="products.html?tag=' +
                    encodeURIComponent(tag) +
                    '">#' +
                    escapeHTML(tag) +
                    '</a>'
            )
            .join('') +
        '</div>'
    );
}

function initBlogTags() {
    const grid = document.querySelector('.blog-grid');

    if (!grid) return;
    const fold = (text) => text.normalize('NFKC').toLowerCase().replace(/\s+/g, '');

    const posts = [...grid.querySelectorAll('.blog-card')].map((card) => {
        const link = card.querySelector('.blog-title a');
        const tags = JSON.parse(card.dataset.tags || '[]');
        const excerpt = card.querySelector('.blog-excerpt')?.textContent || '';

        return {
            card,
            tags,
            category: card.dataset.category || '',
            title: link.textContent.trim(),
            href: link.href,
            text: fold(link.textContent + excerpt + tags.join(''))
        };
    });

    const tags = [...new Set(posts.flatMap((post) => post.tags))];
    const categories = [...new Set(posts.map((post) => post.category))];
    const params = new URLSearchParams(location.search);
    let selected = tags.includes(params.get('tag')) ? params.get('tag') : '';
    let category = categories.includes(params.get('category')) ? params.get('category') : '';
    let candidates = [];
    let active = -1;
    let composing = false;

    const wrap = document.createElement('div');
    wrap.className = 'catalog-search-wrap blog-search';
    wrap.innerHTML =
        '<label class="search-label" for="blog-search">글 검색</label><div class="search-input-wrap">' +
        '<span aria-hidden="true" class="search-icon icon icon-search"></span>' +
        '<input class="search-input" id="blog-search" type="search" placeholder="제목·내용·태그로 검색" autocomplete="off"' +
        ' role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="blog-suggestions"></div>' +
        '<ul id="blog-suggestions" role="listbox" aria-label="추천 검색어" hidden></ul>';
    const search = wrap.querySelector('input');
    const list = wrap.querySelector('ul');
    const count = document.createElement('p');
    // Kept for screen readers only; the visible count was removed.
    count.className = 'sr-only blog-tag-count';
    count.setAttribute('role', 'status');
    grid.before(wrap, count);
    const empty = document.createElement('p');
    empty.textContent = '조건에 맞는 글이 없습니다.';
    empty.hidden = true;
    grid.after(empty);

    const filters = document.querySelector('.blog-categories');

    const buttons = ['', ...categories].map((name) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'filter-btn';
        button.dataset.category = name;
        const label = document.createElement('span');
        label.className = 'filter-label';
        label.textContent = name || '분류 전체보기';
        const total = document.createElement('span');
        total.className = 'filter-count';
        total.textContent = String(name ? posts.filter((post) => post.category === name).length : posts.length);
        button.append(label, total);
        button.addEventListener('click', () => {
            category = name;
            setParam('category', name);
            apply();
        });
        const item = document.createElement('li');
        item.append(button);
        filters?.append(item);

        return button;
    });

    function setParam(key, value) {
        const url = new URL(location.href);

        if (value) url.searchParams.set(key, value);
        else url.searchParams.delete(key);
        history.replaceState(null, '', url);
    }

    function apply() {
        const query = selected ? '' : fold(search.value.replace(/^#/, ''));
        let total = 0;
        posts.forEach((post) => {
            const matches = selected ? post.tags.includes(selected) : post.text.includes(query);
            post.card.hidden = !matches || (category !== '' && post.category !== category);

            if (!post.card.hidden) total++;
        });
        buttons.forEach((button) => {
            const on = button.dataset.category === category;
            button.classList.toggle('active', on);
            button.setAttribute('aria-pressed', String(on));
        });

        const filter = [
            category,
            selected ? '#' + selected : query ? '"' + search.value.trim() + '" 검색' : '',
            '글 ' + total + '개'
        ];

        count.textContent = filter.filter(Boolean).join(' · ');
        empty.hidden = total > 0;
    }

    function close() {
        list.hidden = true;
        search.setAttribute('aria-expanded', 'false');
        search.removeAttribute('aria-activedescendant');
        active = -1;
    }

    // Empty input lists every tag; typed text suggests matching tags first, then matching posts.
    function open() {
        const query = fold(search.value.replace(/^#/, ''));
        candidates = query
            ? [
                  ...tags.flatMap((tag) => (fold(tag).includes(query) ? [{ tag }] : [])),
                  ...posts.flatMap((post) => (post.text.includes(query) ? [{ post }] : []))
              ]
            : tags.map((tag) => ({ tag }));
        list.replaceChildren(
            ...candidates.map((item, index) => {
                const option = document.createElement('li');
                option.id = 'blog-option-' + index;
                option.dataset.index = index;
                option.setAttribute('role', 'option');
                option.setAttribute('aria-selected', 'false');
                const label = document.createElement('strong');
                label.textContent = item.tag ? '#' + item.tag : item.post.title;
                const kind = document.createElement('span');
                kind.textContent = item.tag ? '태그로 보기' : '글 읽기';
                option.append(label, kind);

                return option;
            })
        );
        active = -1;
        search.removeAttribute('aria-activedescendant');
        list.hidden = !candidates.length;
        search.setAttribute('aria-expanded', String(!list.hidden));
    }

    function choose(index) {
        const item = candidates[index];

        if (!item) return;

        if (item.post) {
            location.href = item.post.href;

            return;
        }

        search.value = '#' + item.tag;
        close();
        selected = item.tag;
        setParam('tag', selected);
        apply();
    }

    list.addEventListener('pointerdown', (event) => event.preventDefault());
    list.addEventListener('click', (event) => {
        const option = event.target.closest('[data-index]');

        if (option) choose(Number(option.dataset.index));
    });
    search.addEventListener('input', () => {
        selected = '';
        setParam('tag', '');
        apply();
        open();
    });
    search.addEventListener('focus', open);
    // Safari reports the IME-committing Enter with isComposing=false, so track composition explicitly.
    search.addEventListener('compositionstart', () => {
        composing = true;
    });
    search.addEventListener('compositionend', () => {
        composing = false;
    });
    search.addEventListener('blur', close);
    search.addEventListener('keydown', (event) => {
        if (composing || event.isComposing) return;

        if (event.key === 'Escape') {
            event.preventDefault();
            close();

            return;
        }

        if (event.key === 'Enter') {
            event.preventDefault();

            if (!list.hidden && active >= 0) choose(active);
            else close();

            return;
        }

        if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;

        if (list.hidden) open();

        if (!candidates.length) return;
        event.preventDefault();
        const step = event.key === 'ArrowDown' ? 1 : -1;
        active =
            active < 0
                ? step > 0
                    ? 0
                    : candidates.length - 1
                : Math.max(0, Math.min(candidates.length - 1, active + step));
        [...list.children].forEach((option, index) => option.setAttribute('aria-selected', String(index === active)));
        const option = list.children[active];
        search.setAttribute('aria-activedescendant', option.id);
        option.scrollIntoView({ block: 'nearest' });
    });

    if (selected) search.value = '#' + selected;
    apply();
}
