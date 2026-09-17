// --- Chemizone Web Interaction & Product Catalog Engine ---

// Product Categories Mapping
const CATEGORY_NAMES = {
    cleaner: "산업용 세척제 방청제",
    coating: "비철금속 내식 친수 도료",
    flame: "난연제 & 방염제",
    inorganic: "무기안료 (Inorganic Pigments)",
    organic: "유기안료 (Organic Pigments)",
    dye: "염료 (Dyes)"
};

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

    const requestedCategory = new URLSearchParams(window.location.search).get("category");
    let currentCategory = Object.hasOwn(CATEGORY_NAMES, requestedCategory) ? requestedCategory : "all";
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
    filterButtons.forEach(button => {
        const selected = button.dataset.category === currentCategory;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-pressed", String(selected));
    });
    applyFilters();
    const requestedProduct = new URLSearchParams(window.location.search).get('product');
    const deepProduct = productsList.find(p => p.id === requestedProduct);
    if (deepProduct) openProductModal(deepProduct);

    // Sidebar Category Tabs Event
    filterButtons.forEach(button => {
        button.addEventListener("click", () => {
            filterButtons.forEach(btn => {
                btn.classList.remove("active");
                btn.setAttribute("aria-pressed", "false");
            });
            button.classList.add("active");
            button.setAttribute("aria-pressed", "true");

            currentCategory = button.getAttribute("data-category");
            applyFilters();
        });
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
            const matchesCategory = (currentCategory === "all" || item.category === currentCategory);
            const matchesSearch = [item.grade, item.name, item.summary, item.chemicalName, item.casNo, ...(item.tags || [])].some(includesQuery);
            return matchesCategory && matchesSearch && (!selectedTag || (item.tags || []).includes(selectedTag));
        });
        tagBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tag === selectedTag)));
        renderProducts(filtered);
    }

    // Render Cards in DOM
    function renderProducts(products) {
        productsGrid.innerHTML = "";
        document.getElementById("catalog-result-count").textContent = `제품 ${products.length}개`;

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
                    const count = productsList.filter(p => p.category === cat).length;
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

    const typeSelect = document.getElementById("inquiry-type");
    const privacyConsent = document.getElementById("inquiry-privacy-consent");
    const messageInput = document.getElementById("inquiry-message");
    const typeFields = contactForm.querySelectorAll("[data-inquiry-type]");
    const messagePlaceholders = {
        quote: "포장 단위, 반복 발주 여부 등 견적 검토에 필요한 추가 내용을 입력해 주세요.",
        sample: "필요한 샘플량, 시험 방법, 희망 일정 등 추가 요청 사항을 입력해 주세요.",
        technical: "현재 발생하는 문제, 목표 성능, 검토한 제품 등을 입력해 주세요."
    };
    const updateTypeFields = () => {
        typeFields.forEach(fields => {
            const active = fields.dataset.inquiryType === typeSelect.value;
            fields.hidden = !active;
            // Inactive fields retain drafts but cannot block validation or enter the preview.
            fields.disabled = !active;
        });
        messageInput.placeholder = messagePlaceholders[typeSelect.value]
            || "추가 요청 사항이나 확인이 필요한 내용을 입력해 주세요.";
    };
    typeSelect.addEventListener("change", updateTypeFields);
    updateTypeFields();

    // Fill query parameters into product name input automatically
    const urlParams = new URLSearchParams(window.location.search);
    const selectedProduct = urlParams.get("product");
    const productInput = document.getElementById("inquiry-product");
    if (selectedProduct && productInput) {
        productInput.value = selectedProduct;
    }

    // Check consent before native field validation so both button and Enter show the notice.
    contactForm.noValidate = true;
    contactForm.addEventListener("input", (event) => {
        if (typeof event.target.setCustomValidity === "function") event.target.setCustomValidity("");
    });
    privacyConsent.addEventListener("change", () => privacyConsent.removeAttribute("aria-invalid"));
    contactForm.addEventListener("submit", (event) => {
        event.preventDefault();
        if (!privacyConsent.checked) {
            privacyConsent.setAttribute("aria-invalid", "true");
            alert("개인정보 수집·이용 동의에 체크해야 문의를 진행할 수 있습니다.");
            privacyConsent.focus();
            return;
        }

        const activeFields = [...contactForm.elements].filter(field =>
            field.matches('input:not([type="checkbox"]), select, textarea') && !field.matches(":disabled")
        );
        activeFields.forEach(field => {
            field.setCustomValidity(field.required && !field.value.trim() ? "필수 항목을 입력해 주세요. 공백만 입력할 수 없습니다." : "");
        });
        if (!contactForm.reportValidity()) return;

        const summary = activeFields.map(field => ({
            label: field.labels[0].textContent.replace(/\s*\*\s*$/, "").trim(),
            value: (field.tagName === "SELECT" ? field.selectedOptions[0].textContent : field.value).trim() || "미입력"
        }));
        summary.push({ label: "개인정보 수집·이용 동의", value: "동의함" });
        // This static website has no delivery endpoint. Keep user input and state this clearly.
        showInquiryPreviewModal(summary);
    });
    document.getElementById("inquiry-submit-btn").disabled = false;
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
    const dialog = overlay.querySelector('[role="dialog"]');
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
