// Catalog state belongs to the URL; product details are fetched only on demand.
globalThis.initProductCatalog = function initProductCatalog() {
    const grid = document.getElementById('products-grid');

    if (!grid) return;
    const search = document.getElementById('product-search');
    const suggestions = document.getElementById('product-suggestions');
    const pagination = document.getElementById('catalog-pagination');
    const count = document.getElementById('catalog-result-count');
    const notice = document.getElementById('catalog-notice');
    const clearButton = document.getElementById('catalog-reset');
    const records = CatalogSearch.prepare(PRODUCTS_DATA, catalogCategories);
    const productMap = new Map(records.map((product) => [product.id, product]));
    const filters = [...document.querySelectorAll('.filter-btn')];
    const surface = catalogCategories.find((item) => item.id === 'surface');
    const children = document.getElementById('surface-subcategories');
    const toggle = document.getElementById('surface-toggle');
    const tags = document.getElementById('catalog-tags');

    const DETAIL_LINK_CONTENT =
        '<span class="product-detail-label">사양 보기</span><span class="icon icon-arrow" aria-hidden="true"></span>';

    let state,
        composing = false,
        candidates = [],
        selected = -1;

    let shownProduct = '',
        requestSequence = 0,
        detailsPromise;

    const allTags = [...new Set(records.flatMap((product) => product.tags || []))].sort();
    search.setAttribute('role', 'combobox');
    search.setAttribute('aria-autocomplete', 'list');
    search.setAttribute('aria-controls', 'product-suggestions');
    search.setAttribute('aria-expanded', 'false');
    search.setAttribute('autocomplete', 'off');

    function readState() {
        const params = new URLSearchParams(location.search);

        return {
            q: params.get('q') || '',
            category: resolveCategory(params),
            tag: params.get('tag') || '',
            page: /^\d+$/.test(params.get('page') || '') ? Number(params.get('page')) : 1,
            product: params.get('product') || ''
        };
    }

    function urlFor(next) {
        const url = new URL(location.href);

        for (const key of ['q', 'category', 'subcategory', 'tag', 'page', 'product']) url.searchParams.delete(key);

        if (next.q.trim()) url.searchParams.set('q', next.q);
        const child = surface.children.find((item) => item.id === next.category);

        if (next.category !== 'all') url.searchParams.set('category', child ? 'surface' : next.category);

        if (child) url.searchParams.set('subcategory', child.slug);

        if (next.tag) url.searchParams.set('tag', next.tag);

        if (next.page > 1) url.searchParams.set('page', String(next.page));

        if (next.product) url.searchParams.set('product', next.product);

        return url;
    }

    function writeState(next, method = 'replace', modalEntry = false) {
        const url = urlFor(next);
        const draft = Boolean(history.state?.catalogDraft);
        const metadata = { ...history.state, catalogModal: modalEntry, catalogDraft: method === 'edit' };

        // Keep the last committed search before editing; subsequent keystrokes replace one draft.
        const append =
            method === 'edit' ? !draft : method === 'push' && (modalEntry || !draft) && url.href !== location.href;

        if (append) history.pushState(metadata, '', url);
        else history.replaceState(metadata, '', url);
        render();
    }

    function closeSuggestions() {
        suggestions.hidden = true;
        search.setAttribute('aria-expanded', 'false');
        search.removeAttribute('aria-activedescendant');
        selected = -1;
    }

    function showSuggestions() {
        candidates = CatalogSearch.suggest(records, state, catalogCategories);
        selected = -1;
        suggestions.replaceChildren();
        search.removeAttribute('aria-activedescendant');
        candidates.forEach((product, index) => {
            const option = document.createElement('li');
            option.id = 'product-option-' + index;
            option.setAttribute('role', 'option');
            option.setAttribute('aria-selected', 'false');
            option.dataset.index = index;
            const title = document.createElement('strong');
            title.textContent = product.grade;
            const info = document.createElement('span');
            info.textContent = [CATEGORY_NAMES[product.category], product.casNo && 'CAS ' + product.casNo]
                .filter(Boolean)
                .join(' · ');
            option.append(title, info);
            suggestions.append(option);
        });
        suggestions.hidden = !candidates.length;
        search.setAttribute('aria-expanded', String(Boolean(candidates.length)));
    }

    function choose(index) {
        const product = candidates[index];

        if (!product) return;
        closeSuggestions();
        writeState({ ...state, q: product.grade, page: 1, product: '' }, 'push');
        search.focus();
    }

    suggestions.addEventListener('pointerdown', (event) => event.preventDefault());
    suggestions.addEventListener('click', (event) => {
        const option = event.target.closest('[data-index]');

        if (option) choose(Number(option.dataset.index));
    });
    search.addEventListener('compositionstart', () => {
        composing = true;
        closeSuggestions();
    });
    search.addEventListener('compositionend', () => {
        composing = false;
        updateSearch();
    });

    function updateSearch() {
        if (composing) return;
        writeState({ ...state, q: search.value, page: 1, product: '' }, 'edit');
        showSuggestions();
    }

    search.addEventListener('input', updateSearch);
    search.addEventListener('focus', () => {
        if (!composing) showSuggestions();
    });
    search.addEventListener('blur', closeSuggestions);
    search.addEventListener('keydown', (event) => {
        if (composing || event.isComposing) return;

        if (event.key === 'Escape') {
            event.preventDefault();
            closeSuggestions();

            return;
        }

        if (event.key === 'Enter') {
            event.preventDefault();

            if (!suggestions.hidden && selected >= 0) choose(selected);
            else {
                closeSuggestions();
                writeState({ ...state, q: search.value, page: 1, product: '' }, 'push');
            }

            return;
        }

        if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) {
            selected = -1;
            search.removeAttribute('aria-activedescendant');
            [...suggestions.children].forEach((option) => option.setAttribute('aria-selected', 'false'));

            return;
        }

        if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;

        if (suggestions.hidden) showSuggestions();

        if (!candidates.length) return;
        event.preventDefault();
        selected =
            selected < 0
                ? event.key === 'ArrowDown'
                    ? 0
                    : candidates.length - 1
                : Math.max(0, Math.min(candidates.length - 1, selected + (event.key === 'ArrowDown' ? 1 : -1)));
        [...suggestions.children].forEach((option, index) =>
            option.setAttribute('aria-selected', String(index === selected))
        );
        const option = suggestions.children[selected];
        search.setAttribute('aria-activedescendant', option.id);
        option.scrollIntoView({ block: 'nearest' });
    });
    document.addEventListener('click', (event) => {
        if (!event.target.closest('.catalog-search-wrap')) closeSuggestions();
    });

    function setExpanded(open) {
        children.hidden = !open;
        document.getElementById('surface-category').classList.toggle('expanded', open);
        toggle.setAttribute('aria-expanded', String(open));
        toggle.setAttribute('aria-label', '표면처리제 하위 항목 ' + (open ? '접기' : '펼치기'));
    }

    toggle.addEventListener('click', () => setExpanded(children.hidden));
    filters.forEach((button) =>
        button.addEventListener('click', () => {
            closeSuggestions();
            writeState({ ...state, category: button.dataset.category, page: 1, product: '' }, 'push');
        })
    );

    // On narrow screens the categories scroll sideways; keep the selected one inside the row.
    function revealActiveFilter() {
        const active = filters.find((button) => button.classList.contains('active'));
        const row = active?.closest('.filter-list');

        if (!row || row.scrollWidth <= row.clientWidth) return;
        const box = active.getBoundingClientRect();
        const frame = row.getBoundingClientRect();

        if (box.left < frame.left || box.right > frame.right) row.scrollLeft += box.left - frame.left - 24;
    }

    function reset() {
        closeSuggestions();
        notice.textContent = '';
        writeState({ q: '', category: 'all', tag: '', page: 1, product: '' }, 'push');
        search.focus();
    }

    clearButton.addEventListener('click', reset);
    tags.hidden = !allTags.length;

    for (const tag of ['', ...allTags]) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'content-tag';
        button.textContent = tag ? '#' + tag : '모든 태그';
        button.dataset.tag = tag;
        button.addEventListener('click', () => writeState({ ...state, tag, page: 1, product: '' }, 'push'));
        tags.append(button);
    }

    function renderCards(items) {
        const ids = items.map((product) => product.id).join('|');

        if (grid.dataset.renderedIds === ids) {
            for (const link of grid.querySelectorAll('.product-detail-btn')) {
                link.href = urlFor({ ...state, product: link.closest('[data-id]').dataset.id });
            }

            return;
        }

        // Enhance the first static page once rather than create its cards twice.
        const existing = [...grid.querySelectorAll(':scope > .product-card')];

        if (existing.map((card) => card.dataset.id).join('|') === ids && existing.length) {
            for (const card of existing) {
                const link = card.querySelector('.product-detail-btn');
                link.href = urlFor({ ...state, product: card.dataset.id });
                link.setAttribute('aria-label', productMap.get(card.dataset.id).grade + ' 사양 보기');
                link.innerHTML = DETAIL_LINK_CONTENT;
            }
        } else {
            const fragment = document.createDocumentFragment();

            for (const product of items) {
                const card = document.createElement('article');
                card.className = 'product-card';
                card.dataset.id = product.id;
                card.innerHTML =
                    '<div class="product-header"><span class="product-tag">' +
                    escapeHTML(CATEGORY_NAMES[product.category]) +
                    '</span></div>' +
                    '<h3 class="product-grade">' +
                    escapeHTML(product.grade) +
                    '</h3>' +
                    (product.name && !product.searchText.startsWith(product.name)
                        ? '<div class="product-name">' + escapeHTML(product.name) + '</div>'
                        : '') +
                    (product.summary ? '<p class="product-summary">' + escapeHTML(product.summary) + '</p>' : '') +
                    (product.casNo
                        ? '<div class="product-meta-row"><strong>CAS No: </strong>' +
                          escapeHTML(product.casNo) +
                          '</div>'
                        : '') +
                    (product.tags?.length ? productTags(product) : '') +
                    '<a class="product-detail-btn" aria-label="' +
                    escapeHTML(product.grade) +
                    ' 사양 보기" href="' +
                    escapeHTML(urlFor({ ...state, product: product.id }).href) +
                    '">' +
                    DETAIL_LINK_CONTENT +
                    '</a>';
                fragment.append(card);
            }

            if (!items.length) {
                const empty = document.createElement('div');
                empty.className = 'no-results';
                empty.innerHTML =
                    '<h3>검색 결과가 없습니다.</h3><p>검색어 또는 필터를 바꾸어 보세요.</p><button class="btn btn-primary" type="button" data-reset>검색·필터 모두 초기화</button> <a class="text-link" href="contact.html?type=technical">제품 찾기 문의</a>';
                empty.querySelector('[data-reset]').addEventListener('click', reset);
                fragment.append(empty);
            }

            grid.replaceChildren(fragment);
        }

        grid.dataset.renderedIds = ids;
    }

    // The whole card opens the details; other links inside it (tags) keep their own targets.
    grid.addEventListener('click', (event) => {
        const card = event.target.closest('.product-card');
        const ownTarget = event.target.closest('a, button');
        const link = ownTarget ? ownTarget.closest('.product-detail-btn') : card?.querySelector('.product-detail-btn');

        if (!ownTarget && getSelection().toString()) return;

        if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        closeSuggestions();
        writeState({ ...state, product: link.closest('[data-id]').dataset.id }, 'push', true);
    });

    function renderPagination(paged) {
        pagination.replaceChildren();
        pagination.hidden = paged.total <= 1;

        const numbers = new Set(
            [1, paged.total, paged.number - 1, paged.number, paged.number + 1].filter((n) => n >= 1 && n <= paged.total)
        );

        function add(label, number, disabled = false) {
            const button = document.createElement('button');
            button.type = 'button';
            button.textContent = label;
            button.disabled = disabled;
            button.setAttribute('aria-label', /^\d+$/.test(label) ? label + ' 페이지' : label + ' 페이지');

            if (number === paged.number && /^\d+$/.test(label)) button.setAttribute('aria-current', 'page');
            button.addEventListener('click', () => {
                closeSuggestions();
                writeState({ ...state, page: number, product: '' }, 'push');
                count.focus({ preventScroll: true });
                grid.scrollIntoView({ block: 'start' });
            });
            pagination.append(button);
        }

        add('이전', paged.number - 1, paged.number === 1);
        let last = 0;

        for (const number of [...numbers].sort((a, b) => a - b)) {
            if (last && number - last > 1) {
                const dots = document.createElement('span');
                dots.textContent = '…';
                dots.setAttribute('aria-hidden', 'true');
                pagination.append(dots);
            }

            add(String(number), number);
            last = number;
        }

        add('다음', paged.number + 1, paged.number === paged.total);
    }

    function closeProduct() {
        if (!state.product) return;
        ++requestSequence;

        if (history.state?.catalogModal) history.back();
        else writeState({ ...state, product: '' });
    }

    function messageDialog(product, error = false) {
        let overlay = document.getElementById('product-modal');

        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'product-modal';
            overlay.className = 'modal-overlay';
            document.body.append(overlay);
        }

        overlay._closeDialog?.(false);
        overlay.innerHTML =
            '<div class="modal-container" role="dialog" aria-modal="true" aria-labelledby="product-modal-title" tabindex="-1">' +
            '<button class="modal-close-btn" data-close-modal aria-label="제품 상세 닫기"><span class="icon icon-close" aria-hidden="true"></span></button>' +
            '<h3 id="product-modal-title">' +
            escapeHTML(product.grade) +
            '</h3><p role="status">' +
            (error ? '제품 자료를 불러오지 못했습니다. 다시 시도해 주세요.' : '제품 자료를 불러오는 중입니다.') +
            '</p>' +
            (error ? '<button type="button" class="btn btn-primary" data-retry>다시 시도</button>' : '') +
            '</div>';
        showDialog(overlay, { onClose: closeProduct });
        overlay.querySelector('[data-retry]')?.addEventListener('click', () => loadProduct(product));
    }

    function getDetails() {
        if (!detailsPromise)
            detailsPromise = fetch(PRODUCT_DETAILS_URL)
                .then((response) => {
                    if (!response.ok) throw new Error('Detail request failed');

                    return response.json();
                })
                .catch((error) => {
                    detailsPromise = undefined;
                    throw error;
                });

        return detailsPromise;
    }

    async function loadProduct(product) {
        const sequence = ++requestSequence;
        messageDialog(product);

        try {
            const data = await getDetails();

            if (sequence !== requestSequence || state.product !== product.id) return;
            const detail = Array.isArray(data) ? undefined : data?.[product.id];

            if (!detail || detail.id !== product.id || !detail.specs) {
                detailsPromise = undefined;
                throw new Error('Missing product detail');
            }

            renderProductModal(detail, { onClose: closeProduct });
            const overlay = document.getElementById('product-modal');
            overlay.querySelector('[data-copy-product]').addEventListener('click', async () => {
                const status = overlay.querySelector('[data-copy-status]');
                const link = urlFor(state).href;

                try {
                    await navigator.clipboard.writeText(link);
                    status.textContent = '제품 링크를 복사했습니다.';
                } catch {
                    status.textContent = '아래 주소를 선택해 복사해 주세요.';
                    let input = overlay.querySelector('[data-copy-fallback]');

                    if (!input) {
                        input = document.createElement('input');
                        input.readOnly = true;
                        input.dataset.copyFallback = '';
                        input.setAttribute('aria-label', '복사할 제품 주소');
                        status.after(input);
                    }

                    input.value = link;
                    input.focus();
                    input.select();
                }
            });
        } catch {
            if (sequence === requestSequence && state.product === product.id) messageDialog(product, true);
        }
    }

    function render() {
        state = readState();
        const filtered = CatalogSearch.filter(records, state, catalogCategories);
        const paged = CatalogSearch.page(filtered, state.page);
        state.page = paged.number;

        if (state.product && !productMap.has(state.product)) {
            notice.textContent = '요청한 제품을 찾을 수 없습니다. 목록에서 다시 선택해 주세요.';
            state.product = '';
        }

        const canonical = urlFor(state);

        if (canonical.href !== location.href) history.replaceState(history.state, '', canonical);

        if (search.value !== state.q) search.value = state.q;
        filters.forEach((button) => {
            const active = button.dataset.category === state.category;
            button.classList.toggle('active', active);
            button.setAttribute('aria-pressed', String(active));
        });
        setExpanded(state.category === 'surface' || surface.children.some((child) => child.id === state.category));
        revealActiveFilter();
        tags.querySelectorAll('button').forEach((button) =>
            button.setAttribute('aria-pressed', String(button.dataset.tag === state.tag))
        );
        count.textContent =
            (CATEGORY_NAMES[state.category] || '전체 제품') +
            ' · ' +
            filtered.length +
            '개' +
            (filtered.length ? ' · ' + paged.start + '–' + paged.end + ' 표시' : '');
        clearButton.hidden = !state.q && state.category === 'all' && !state.tag;
        renderCards(paged.items);
        renderPagination(paged);

        if (state.product !== shownProduct) {
            shownProduct = state.product;
            ++requestSequence;
            document.getElementById('product-modal')?._closeDialog?.(false);

            if (shownProduct) loadProduct(productMap.get(shownProduct));
        }
    }

    window.addEventListener('popstate', () => {
        closeSuggestions();
        render();
    });
    history.replaceState({ ...history.state, catalogDraft: false }, '', location.href);
    render();
};
