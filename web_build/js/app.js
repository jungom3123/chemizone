// --- Chemizone Web Interaction & Product Catalog Engine ---

// Generated hierarchy preserves the original product category IDs and deep links.
const catalogCategories = typeof PRODUCT_CATEGORIES !== 'undefined' ? PRODUCT_CATEGORIES : [];
const CATEGORY_NAMES = Object.fromEntries(catalogCategories.flatMap(parent => [
    [parent.id, parent.label],
    ...(parent.children || []).map(child => [child.id, `${parent.label} / ${child.label}`])
]));

function matchesCategory(product, category) {
    if (category === 'all') return true;
    const parent = catalogCategories.find(item => item.id === category);
    return parent?.children ? parent.children.some(child => child.id === product.category) : product.category === category;
}

function resolveCategory(params) {
    const requested = params.get('category');
    const parent = catalogCategories.find(item => item.id === requested);
    if (parent?.children) {
        const child = parent.children.find(item => item.slug === params.get('subcategory'));
        return child?.id || parent.id;
    }
    return Object.hasOwn(CATEGORY_NAMES, requested) ? requested : 'all';
}

// Fallback check to avoid ReferenceErrors on pages without product lists
const productsList = typeof PRODUCTS_DATA !== 'undefined'
    ? PRODUCTS_DATA.map(product => ({ ...product, summary: productDescriptionText(product.description) })) : [];

// --- Initialization & Document Ready ---
document.addEventListener("DOMContentLoaded", () => {
    initMobileNav();
    initProductCatalog();
    initContactForm();
    initBlogTags();
});

// 2. Mobile Nav Toggle
function initMobileNav() {
    const navToggle = document.querySelector(".nav-toggle");
    const navMenu = document.querySelector(".nav-menu");

    if (!navToggle || !navMenu) return;

    const setOpen = (open) => {
        navMenu.classList.toggle("is-open", open);
        navToggle.setAttribute("aria-expanded", String(open));
        navToggle.setAttribute("aria-label", open ? "메뉴 닫기" : "메뉴 열기");
    };
    navToggle.addEventListener("click", () => setOpen(!navMenu.classList.contains("is-open")));
    navMenu.addEventListener("click", (event) => {
        if (event.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && navMenu.classList.contains("is-open")) {
            setOpen(false);
            navToggle.focus();
        }
    });
    document.addEventListener("click", (event) => {
        if (!event.target.closest(".header")) setOpen(false);
    });
    window.matchMedia("(max-width: 850px)").addEventListener("change", () => setOpen(false));
}

// 3. Product Catalog Engine (Search & Filtering)
function initProductCatalog() {
    const productsGrid = document.getElementById("products-grid");
    const filterButtons = document.querySelectorAll(".filter-btn");
    const searchInput = document.getElementById("product-search");
    
    if (!productsGrid) return; // Not on the catalog page

    let currentCategory = resolveCategory(new URLSearchParams(window.location.search));
    const surfaceGroup = document.getElementById('surface-category');
    const surfaceToggle = document.getElementById('surface-toggle');
    const surfaceChildren = document.getElementById('surface-subcategories');
    const surface = catalogCategories.find(item => item.id === 'surface');
    const isSurface = () => currentCategory === 'surface' || surface.children.some(child => child.id === currentCategory);
    const childIndicator = document.createElement('small');
    childIndicator.className = 'filter-current-child';
    surfaceGroup.querySelector('.filter-label').append(childIndicator);
    const setExpanded = (expanded) => {
        surfaceChildren.hidden = !expanded;
        surfaceToggle.setAttribute('aria-expanded', String(expanded));
        surfaceToggle.setAttribute('aria-label', `표면처리제 하위 항목 ${expanded ? '접기' : '펼치기'}`);
        surfaceGroup.classList.toggle('expanded', expanded);
    };
    const syncSelection = () => {
        filterButtons.forEach(button => {
            const selected = button.dataset.category === currentCategory;
            button.classList.toggle('active', selected);
            button.setAttribute('aria-pressed', String(selected));
        });
        const child = surface.children.find(item => item.id === currentCategory);
        childIndicator.hidden = !child;
        childIndicator.textContent = child ? `${child.label} 선택됨` : '';
        surfaceGroup.classList.toggle('has-selected-child', Boolean(child));
    };
    surfaceToggle.addEventListener('click', () => setExpanded(surfaceChildren.hidden));
    let searchQuery = "";
    let selectedTag = new URLSearchParams(window.location.search).get('tag') || '';
    const tagBar = document.createElement('div');
    tagBar.className = 'content-tags catalog-tags';
    tagBar.setAttribute('aria-label', '제품 태그 필터');
    const allTags = [...new Set(productsList.flatMap(p => p.tags || []))].sort();
    if (allTags.length || selectedTag) {
        productsGrid.before(tagBar);
        for (const tag of ['', ...allTags]) {
            const button = document.createElement('button');
            button.className = 'content-tag';
            button.textContent = tag ? '#' + tag : '모든 태그';
            button.dataset.tag = tag;
            button.addEventListener('click', () => { selectedTag = tag; const url = new URL(location.href); tag ? url.searchParams.set('tag', tag) : url.searchParams.delete('tag'); url.searchParams.delete('product'); history.replaceState(null, '', url); applyFilters(); });
            tagBar.append(button);
        }
    }

    // Counter rendering for sidebar filter tabs
    updateFilterCounts();

    // Render initial product cards
    syncSelection();
    setExpanded(isSurface());
    applyFilters();
    const requestedProduct = new URLSearchParams(window.location.search).get('product');
    const deepProduct = productsList.find(p => p.id === requestedProduct);
    if (deepProduct) openProductModal(deepProduct);

    // Sidebar Category Tabs Event
    filterButtons.forEach(button => {
        button.addEventListener("click", () => {
            currentCategory = button.getAttribute("data-category");
            syncSelection();
            setExpanded(isSurface());
            const url = new URL(location.href);
            const child = surface.children.find(item => item.id === currentCategory);
            url.searchParams.delete('product');
            url.searchParams.delete('subcategory');
            if (currentCategory === 'all') url.searchParams.delete('category');
            else url.searchParams.set('category', child ? 'surface' : currentCategory);
            if (child) url.searchParams.set('subcategory', child.slug);
            history.pushState(null, '', url);
            applyFilters();
        });
    });
    window.addEventListener('popstate', () => {
        const params = new URLSearchParams(location.search);
        currentCategory = resolveCategory(params);
        selectedTag = params.get('tag') || '';
        syncSelection();
        setExpanded(isSurface());
        applyFilters();
    });

    // Real-time Search Event
    if (searchInput) {
        searchInput.addEventListener("input", (e) => {
            searchQuery = e.target.value.toLowerCase().trim();
            applyFilters();
        });
    }

    // Filter Logic Application
    function applyFilters() {
        const normalizedQuery = searchQuery.replace(/\s+/g, "");
        const includesQuery = (value) => String(value || "").toLowerCase().replace(/\s+/g, "").includes(normalizedQuery);
        const filtered = productsList.filter(item => {
            const matchesSearch = [item.grade, item.name, item.summary, item.chemicalName, item.casNo, CATEGORY_NAMES[item.category], ...(item.tags || [])].some(includesQuery);
            return matchesCategory(item, currentCategory) && matchesSearch && (!selectedTag || (item.tags || []).includes(selectedTag));
        });
        tagBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tag === selectedTag)));
        renderProducts(filtered);
    }

    // Render Cards in DOM
    function renderProducts(products) {
        productsGrid.innerHTML = "";
        document.getElementById("catalog-result-count").textContent = `${CATEGORY_NAMES[currentCategory] || '전체 제품'} · ${products.length}개`;

        if (products.length === 0) {
            productsGrid.innerHTML = `
                <div class="no-results">
                    <h3>검색 결과가 없습니다.</h3>
                    <p>다시 검색하거나 다른 카테고리를 선택해 주세요.</p>
                </div>
            `;
            return;
        }

        products.forEach(prod => {
            const card = document.createElement("article");
            card.className = "product-card";
            card.setAttribute("data-id", prod.id);

            // Formulate simple parameters for catalog summary
            const casStr = prod.casNo ? `<span><strong>CAS No:</strong> ${escapeHTML(prod.casNo)}</span>` : "";

            card.innerHTML = `
                <div class="product-header">
                    <span class="product-tag">${CATEGORY_NAMES[prod.category]}</span>
                </div>
                <h3 class="product-grade">${escapeHTML(prod.grade)}</h3>
                ${prod.summary.startsWith(prod.name) ? "" : `<div class="product-name">${escapeHTML(prod.name)}</div>`}
                ${prod.summary ? `<p class="product-summary">${escapeHTML(truncateText(prod.summary, 100))}</p>` : ""}
                ${casStr ? `<div class="product-meta-row">${casStr}</div>` : ""}
                ${productTags(prod)}
                <button type="button" class="product-detail-btn" aria-label="${escapeHTML(prod.grade)} 상세 보기">상세 사양 보기 →</button>
            `;

            // Modal Trigger Event
            card.addEventListener("click", (event) => {
                if (event.target.closest('.content-tag')) return;
                openProductModal(prod);
            });

            productsGrid.appendChild(card);
        });
    }

    // Count updates for category indicators
    function updateFilterCounts() {
        filterButtons.forEach(button => {
            const cat = button.getAttribute("data-category");
            const countSpan = button.querySelector(".filter-count");
            if (countSpan) {
                if (cat === "all") {
                    countSpan.textContent = productsList.length;
                } else {
                    const count = productsList.filter(p => matchesCategory(p, cat)).length;
                    countSpan.textContent = count;
                }
            }
        });
    }
}

// 4. Modal Engine for Product Detail View
function openProductModal(product) {
    // Create Modal overlays on-demand or use existing placeholders
    let modalOverlay = document.getElementById("product-modal");
    
    if (!modalOverlay) {
        modalOverlay = document.createElement("div");
        modalOverlay.id = "product-modal";
        modalOverlay.className = "modal-overlay";
        document.body.appendChild(modalOverlay);
    }

    // Create dynamic specifications table rows
    let specRows = "";
    for (const [key, val] of Object.entries(product.specs)) {
        if (["", "-", "\\-"].includes(String(val).trim())) continue;
        specRows += `
            <tr>
                <th>${escapeHTML(key)}</th>
                <td>${escapeHTML(val)}</td>
            </tr>
        `;
    }

    // Detail information header properties
    const chemRow = product.chemicalName ? `<tr><th>Chemical Name</th><td>${escapeHTML(product.chemicalName)}</td></tr>` : "";
    const casRow = product.casNo ? `<tr><th>CAS No.</th><td>${escapeHTML(product.casNo)}</td></tr>` : "";
    const formulaRow = product.formula ? `<tr><th>분자식 (Formula)</th><td>${escapeHTML(product.formula)}</td></tr>` : "";
    const weightRow = product.molWeight ? `<tr><th>분자량 (M.W.)</th><td>${escapeHTML(product.molWeight)}</td></tr>` : "";

    // Structural image path setup
    let structureImgTag = "";
    if (product.hasStructure) {
        const imgPath = `assets/catalog_image/${product.image ? product.image : (product.id + '.png')}`;
        const imgTitle = product.category === 'dye' ? '색상 견본 (Color Swatch)' : '화학 구조식 (Chemical Structure)';
        structureImgTag = `
            <div class="modal-section">
                <h4 class="modal-section-title">${imgTitle}</h4>
                <img src="${escapeHTML(imgPath)}" alt="${escapeHTML(product.grade)} Sample Visual" class="modal-structure-img" onerror="this.style.display='none';">
            </div>
        `;
    }

    modalOverlay.innerHTML = `
        <div class="modal-container" role="dialog" aria-modal="true" aria-labelledby="product-modal-title" tabindex="-1">
            <button class="modal-close-btn" id="modal-close-btn" aria-label="제품 상세 닫기" data-close-modal>&times;</button>
            <div class="modal-title-wrap">
                <span class="modal-category-tag">${CATEGORY_NAMES[product.category]}</span>
                <h3 class="modal-grade" id="product-modal-title">${escapeHTML(product.grade)}</h3>
                <div class="modal-subtitle">${escapeHTML(product.name)}</div>
                ${productTags(product)}
            </div>
            
            ${productDescriptionText(product.description) ? `<div class="modal-section">
                <h4 class="modal-section-title">제품 소개 (Description)</h4>
                <div class="modal-description">${formatProductDescription(product.description)}</div>
            </div>` : ""}

            ${(chemRow || casRow || formulaRow || weightRow) ? `
            <div class="modal-section">
                <h4 class="modal-section-title">화학적 정보 (Chemical Properties)</h4>
                <table class="modal-table">
                    ${chemRow}
                    ${casRow}
                    ${formulaRow}
                    ${weightRow}
                </table>
            </div>
            ` : ""}

            ${specRows ? `<div class="modal-section">
                <h4 class="modal-section-title">제품 세부 스펙 (Specifications)</h4>
                <table class="modal-table">
                    ${specRows}
                </table>
            </div>` : ""}

            ${structureImgTag}

            <div class="modal-actions">
                <a href="contact.html?product=${encodeURIComponent(product.grade)}" class="btn btn-primary">제품 견적/기술 문의</a>
            </div>
        </div>
    `;

    showDialog(modalOverlay);
}

// 5. Contact Page Form Handler
function initContactForm() {
    const contactForm = document.getElementById("chem-inquiry-form");
    if (!contactForm) return;

    const typeGroup = document.getElementById("inquiry-type");
    const typeRadios = [...typeGroup.querySelectorAll('input[type="radio"]')];
    const selectedType = () => typeRadios.find(radio => radio.checked)?.value || '';
    const typeError = document.getElementById('inquiry-type-error');
    const privacyError = document.getElementById('inquiry-privacy-error');
    const privacyConsent = document.getElementById("inquiry-privacy-consent");
    const messageInput = document.getElementById("inquiry-message");
    const typeFields = contactForm.querySelectorAll("[data-inquiry-type]");
    const messagePlaceholders = {
        quote: "포장 단위, 반복 발주 여부 등 견적 검토에 필요한 추가 내용을 입력해 주세요.",
        sample: "필요한 샘플량, 시험 방법, 희망 일정 등 추가 요청 사항을 입력해 주세요.",
        technical: "현재 발생하는 문제, 목표 성능, 검토한 제품 등을 입력해 주세요.",
        development: "개발하려는 제품이나 적용 분야, 협력 목표, 희망 일정 등을 입력해 주세요."
    };
    const updateTypeFields = () => {
        typeFields.forEach(fields => {
            const active = fields.dataset.inquiryType === selectedType();
            fields.hidden = !active;
            // Inactive fields retain drafts but cannot block validation or enter the preview.
            fields.disabled = !active;
        });
        messageInput.placeholder = messagePlaceholders[selectedType()]
            || "추가 요청 사항이나 확인이 필요한 내용을 입력해 주세요.";
        typeError.hidden = true;
        typeGroup.removeAttribute('aria-invalid');
        typeRadios.forEach(radio => radio.removeAttribute('aria-invalid'));
    };
    typeGroup.addEventListener("change", updateTypeFields);
    updateTypeFields();

    // Select only a known inquiry type from the link, without accepting consent.
    const urlParams = new URLSearchParams(window.location.search);
    const requestedType = urlParams.get("type");
    const requestedRadio = typeRadios.find(radio => radio.value === requestedType);
    if (requestedRadio) {
        requestedRadio.checked = true;
        updateTypeFields();
    }

    // Fill query parameters into product name input automatically
    const selectedProduct = urlParams.get("product");
    const productInput = document.getElementById("inquiry-product");
    if (selectedProduct && productInput) {
        productInput.value = selectedProduct;
    }

    // Check consent before native field validation so both button and Enter show the notice.
    contactForm.noValidate = true;
    const textFields = [...contactForm.querySelectorAll('.form-control')];
    const fieldErrors = new Map();
    const fieldLabel = field => field.labels[0].textContent.replace(/\s*\*\s*$/, '').trim();
    textFields.forEach(field => {
        const error = document.createElement('p');
        error.id = field.id + '-error';
        error.className = 'field-error';
        error.hidden = true;
        error.setAttribute('role', 'alert');
        error.innerHTML = '<span class="icon icon-alert" aria-hidden="true"></span><span></span>';
        field.parentElement.append(error);
        field.setAttribute('aria-describedby', [field.getAttribute('aria-describedby'), error.id].filter(Boolean).join(' '));
        fieldErrors.set(field, error);
    });
    contactForm.addEventListener("input", (event) => {
        const field = event.target;
        if (typeof field.setCustomValidity === "function") field.setCustomValidity('');
        if (fieldErrors.has(field)) {
            fieldErrors.get(field).hidden = true;
            field.removeAttribute('aria-invalid');
        }
    });
    privacyConsent.setAttribute('aria-describedby', 'inquiry-privacy-notice inquiry-privacy-error');
    privacyConsent.addEventListener("change", () => {
        privacyConsent.removeAttribute('aria-invalid');
        privacyError.hidden = true;
    });
    contactForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const missingType = !selectedType();
        typeError.hidden = !missingType;
        if (missingType) {
            typeGroup.setAttribute('aria-invalid', 'true');
            typeRadios.forEach(radio => radio.setAttribute('aria-invalid', 'true'));
        }
        if (!privacyConsent.checked) {
            privacyConsent.setAttribute("aria-invalid", "true");
            privacyError.hidden = false;
            privacyConsent.focus();
            showPrivacyConsentModal();
            return;
        }
        if (missingType) {
            typeRadios[0].focus();
            return;
        }

        const activeFields = textFields.filter(field => !field.matches(':disabled'));
        let firstInvalid;
        activeFields.forEach(field => {
            let message = '';
            if (field.required && !field.value.trim()) message = `${fieldLabel(field)} 항목을 입력해 주세요. 공백만 입력할 수 없습니다.`;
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
            {label: '문의 유형', value: typeRadios.find(radio => radio.checked).labels[0].textContent.trim()},
            ...activeFields.map(field => ({label: fieldLabel(field), value: field.value.trim() || '미입력'}))
        ];
        summary.push({ label: "개인정보 수집·이용 동의", value: "동의함" });
        // This static website has no delivery endpoint. Keep user input and state this clearly.
        showInquiryPreviewModal(summary);
    });
    document.getElementById("inquiry-submit-btn").disabled = false;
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
    let previewOverlay = document.getElementById("inquiry-preview-modal");
    if (!previewOverlay) {
        previewOverlay = document.createElement("div");
        previewOverlay.id = "inquiry-preview-modal";
        previewOverlay.className = "modal-overlay";
        document.body.appendChild(previewOverlay);
    }

    previewOverlay.innerHTML = `
        <div class="modal-container inquiry-preview-dialog" role="dialog" aria-modal="true" aria-labelledby="inquiry-preview-title" tabindex="-1">
            <h3 id="inquiry-preview-title" tabindex="-1" data-initial-focus>문의 내용 확인</h3>
            <p>
                이 양식은 실제로 전송되지 않습니다. 문의 접수는 대표 이메일 또는 전화로 연락해 주세요.
            </p>
            <dl class="inquiry-summary">${summary.map(field => `
                <div><dt>${escapeHTML(field.label)}</dt><dd>${escapeHTML(field.value)}</dd></div>
            `).join("")}</dl>
            <p><a href="mailto:cz@chemizone.co.kr">cz@chemizone.co.kr</a><br><a href="tel:0312118550">031-211-8550</a></p>
            <button class="btn btn-primary form-submit" type="button" data-close-modal>작성 내용으로 돌아가기</button>
        </div>
    `;

    showDialog(previewOverlay);
}

// Shared focus management for product details and inquiry preview.
function showDialog(overlay) {
    const returnFocus = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    const background = [...document.body.children].filter(element => element !== overlay && element.tagName !== "SCRIPT");
    const previousInert = background.map(element => element.inert);
    background.forEach(element => { element.inert = true; });
    document.body.style.overflow = "hidden";
    overlay.classList.add("active");
    const dialog = overlay.querySelector('[role="dialog"], [role="alertdialog"]');
    const controls = () => [...dialog.querySelectorAll('a[href], button:not([disabled]), input, textarea, [tabindex="0"]')];
    (dialog.querySelector('[data-initial-focus]') || dialog.querySelector('[data-close-modal]') || dialog).focus();
    const onKey = (event) => {
        if (event.key === "Escape") { event.preventDefault(); close(); }
        if (event.key !== "Tab") return;
        const elements = controls();
        const first = elements[0], last = elements[elements.length - 1];
        if (!first) { event.preventDefault(); dialog.focus(); }
        else if (!elements.includes(document.activeElement)) { event.preventDefault(); (event.shiftKey ? last : first).focus(); }
        else if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    };
    const onClick = (event) => {
        if (event.target === overlay || event.target.closest('[data-close-modal]')) close();
    };
    function close() {
        overlay.classList.remove("active");
        document.body.style.overflow = previousOverflow;
        background.forEach((element, index) => { element.inert = previousInert[index]; });
        overlay.removeEventListener("click", onClick);
        document.removeEventListener("keydown", onKey);
        if (returnFocus?.isConnected) returnFocus.focus();
    }
    overlay.addEventListener("click", onClick);
    document.addEventListener("keydown", onKey);
}

// Helper: Escape HTML strings (XSS prevention)
function productDescriptionText(html) {
    const template = document.createElement("template");
    template.innerHTML = html;
    return template.content.textContent.replace(/\s+/g, " ").trim();
}

// Catalog data contains legacy inline presentation. Render it through shared styles.
function formatProductDescription(html) {
    const template = document.createElement("template");
    template.innerHTML = html;
    template.content.querySelectorAll("[style]").forEach(element => element.removeAttribute("style"));
    template.content.querySelectorAll("table").forEach(table => {
        const wrapper = document.createElement("div");
        wrapper.className = "table-scroll";
        wrapper.tabIndex = 0;
        wrapper.setAttribute("role", "region");
        wrapper.setAttribute("aria-label", "제품 상세 표 (좌우로 스크롤)");
        table.replaceWith(wrapper);
        wrapper.append(table);
    });
    return template.innerHTML;
}

function escapeHTML(str) {
    if (!str) return '';
    return String(str).replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

function productTags(product) {
    return '<div class="content-tags">' + (product.tags || []).map(tag => '<a class="content-tag" href="products.html?tag=' + encodeURIComponent(tag) + '">#' + escapeHTML(tag) + '</a>').join('') + '</div>';
}

function initBlogTags() {
    const grid = document.querySelector('.blog-grid');
    if (!grid) return;
    const cards = [...grid.querySelectorAll('.blog-card')];
    const tags = [...new Set(cards.flatMap(card => JSON.parse(card.dataset.tags || '[]')))];
    let selected = new URLSearchParams(location.search).get('tag') || '';
    const bar = document.createElement('div');
    bar.className = 'content-tags blog-tag-filters';
    bar.setAttribute('aria-label', '블로그 태그 필터');
    const count = document.createElement('p');
    count.className = 'blog-tag-count'; count.setAttribute('role', 'status');
    grid.before(bar, count);
    const empty = document.createElement('p'); empty.textContent = '해당 태그의 글이 없습니다.'; empty.hidden = true;
    grid.after(empty);
    function apply() {
        let total = 0;
        cards.forEach(card => { card.hidden = !!selected && !JSON.parse(card.dataset.tags || '[]').includes(selected); if (!card.hidden) total++; });
        bar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tag === selected)));
        count.textContent = (selected ? '#' + selected + ' · ' : '') + '글 ' + total + '개';
        empty.hidden = total > 0 || !selected;
    }
    for (const tag of ['', ...tags]) {
        const button = document.createElement('button'); button.className = 'content-tag'; button.textContent = tag ? '#' + tag : '모든 태그'; button.dataset.tag = tag;
        button.addEventListener('click', () => { selected = tag; const url = new URL(location.href); tag ? url.searchParams.set('tag', tag) : url.searchParams.delete('tag'); history.replaceState(null, '', url); apply(); });
        bar.append(button);
    }
    apply();
}

// Helper: Truncate strings
function truncateText(str, maxLen) {
    if (str.length <= maxLen) return str;
    return str.substring(0, maxLen) + "...";
}
