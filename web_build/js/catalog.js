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
    const filters = [...document.querySelectorAll('.filter-btn[data-category]')];
    const filterBox = document.getElementById('catalog-filters');
    const tableWrap = grid.closest('.table-scroll');
    const tags = document.getElementById('catalog-tags');
    const FILTER_KEYS = ['color', 'series', 'process'];
    const HEX = /^#[0-9A-F]{6}$/;
    // Mixtures (Biocle, Biocoat) have no single CAS No. or formula.
    const MIXTURE_CATEGORIES = new Set(['cleaner', 'coating']);

    const swatchCategories = new Set(
        records.flatMap((product) => (product.swatches?.length ? [product.category] : []))
    );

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

    const filtersOf = (category) => catalogCategories.find((item) => item.id === category)?.filters || [];
    const DEFAULT_CATEGORY = catalogCategories[0].id;
    const valuesOf = (value) => [value || []].flat();
    // The second of two filters is a checkbox list; every other level picks one value like a radio.
    const isMulti = (category, field) => filtersOf(category)[1]?.field === field;
    const narrow = matchMedia('(max-width: 850px)');
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    // Filter groups already on screen; only newly opened ones animate (none on the first render).
    let openGroups;

    function readState() {
        const params = new URLSearchParams(location.search);
        const requested = params.get('product') || '';
        const product = Object.hasOwn(PRODUCT_ALIASES, requested) ? PRODUCT_ALIASES[requested] : requested;
        const q = params.get('q') || '';
        const tag = params.get('tag') || '';
        const searching = Boolean(q.trim() || tag);
        // Search and tags look across every category; otherwise one category is always chosen.
        let category = searching ? 'all' : resolveCategory(params);

        if (category === 'all' && !searching) category = productMap.get(product)?.category || DEFAULT_CATEGORY;

        const next = {
            q,
            category,
            color: '',
            series: '',
            process: '',
            tag,
            page: /^\d+$/.test(params.get('page') || '') ? Number(params.get('page')) : 1,
            product
        };

        // A filter value counts only when it is one of that filter's options; the second needs the first.
        for (const filter of filtersOf(category)) {
            const valid = (value) => filter.options.some((option) => option.id === value);

            if (isMulti(category, filter.field)) {
                next[filter.field] = [...new Set(params.getAll(filter.field))].filter(valid);
                break;
            }

            const value = params.get(filter.field);

            if (!valid(value)) break;
            next[filter.field] = value;
        }

        return next;
    }

    function urlFor(next) {
        const url = new URL(location.href);

        for (const key of ['q', 'category', 'subcategory', ...FILTER_KEYS, 'tag', 'page', 'product']) {
            url.searchParams.delete(key);
        }

        if (next.q.trim()) url.searchParams.set('q', next.q);

        if (next.category !== 'all') url.searchParams.set('category', next.category);

        for (const filter of filtersOf(next.category)) {
            for (const value of valuesOf(next[filter.field])) url.searchParams.append(filter.field, value);
        }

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

    filters.forEach((button) =>
        button.addEventListener('click', () => {
            closeSuggestions();
            writeState(
                {
                    ...state,
                    q: '',
                    tag: '',
                    category: button.dataset.category,
                    color: '',
                    series: '',
                    process: '',
                    page: 1,
                    product: ''
                },
                'push'
            );
        })
    );
    filterBox.addEventListener('click', (event) => {
        const button = event.target.closest('.filter-option');

        if (!button) return;
        closeSuggestions();
        const { filter: field, value } = button.dataset;
        const current = valuesOf(state[field]);
        // With no "전체" option, pressing a chosen value again clears it; the last level keeps a list.
        const toggled = current.includes(value) ? current.filter((item) => item !== value) : [...current, value];

        const next = {
            ...state,
            [field]: isMulti(state.category, field) ? toggled : current.includes(value) ? '' : value,
            page: 1,
            product: ''
        };

        // Changing the first filter drops the second one.
        if (filtersOf(state.category)[0]?.field === button.dataset.filter) {
            const second = filtersOf(state.category)[1];

            if (second) next[second.field] = '';
        }

        writeState(next, 'push');
    });

    function countBy(items, field) {
        const counts = new Map();

        for (const product of items) for (const id of product[field] || []) counts.set(id, (counts.get(id) || 0) + 1);

        return counts;
    }

    // Counts come from the query, tag and category only; the second filter also honors the first.
    function renderFilters() {
        const focused = document.activeElement?.closest?.('#catalog-filters .filter-option')?.dataset;
        const cleared = { ...state, color: '', series: '', process: '' };
        let scope = CatalogSearch.filter(records, cleared, catalogCategories);
        let html = '';

        for (const [index, filter] of filtersOf(state.category).entries()) {
            if (index && !state[filtersOf(state.category)[0].field]) break;
            const counts = countBy(scope, filter.field);
            const chosen = valuesOf(state[filter.field]);

            const option = (value, label, number) =>
                '<li><button type="button" class="filter-option" data-filter="' +
                filter.field +
                '" data-value="' +
                escapeHTML(value) +
                '" aria-pressed="' +
                String(chosen.includes(value)) +
                '"><span class="filter-label">' +
                escapeHTML(label) +
                '</span><span class="filter-count">' +
                number +
                '</span></button></li>';

            html +=
                '<div class="filter-group' +
                (isMulti(state.category, filter.field) ? ' is-multi' : '') +
                '" data-filter="' +
                filter.field +
                '" data-key="' +
                escapeHTML(
                    state.category + ':' + filter.field + ':' + (index ? state[filtersOf(state.category)[0].field] : '')
                ) +
                '"><h4 class="filter-group-title" id="filter-title-' +
                filter.field +
                '">' +
                escapeHTML(filter.label) +
                '</h4><ul class="filter-options" aria-labelledby="filter-title-' +
                filter.field +
                '">' +
                filter.options
                    .filter((item) => counts.get(item.id) || chosen.includes(item.id))
                    .map((item) => option(item.id, item.label, counts.get(item.id) || 0))
                    .join('') +
                '</ul></div>';

            if (chosen.length) {
                scope = scope.filter((product) => chosen.some((value) => product[filter.field].includes(value)));
            }
        }

        filterBox.innerHTML = html;
        placeFilters();

        if (focused) {
            filterBox
                .querySelector('[data-filter="' + focused.filter + '"][data-value="' + focused.value + '"]')
                ?.focus();
        }
    }

    // Wide screens nest each level under the choice that opened it, like an accordion; narrow screens stack rows.
    function placeFilters() {
        const groups = [...filterBox.children];
        const anchor = !narrow.matches && filters.find((button) => button.dataset.category === state.category);

        if (anchor) {
            anchor.after(filterBox);
            groups
                .slice(1)
                .forEach((group, index) => groups[index].querySelector('[aria-pressed="true"]').after(group));
        } else filters[0].closest('.filter-list').after(filterBox);

        for (const group of groups) {
            if (!openGroups || openGroups.has(group.dataset.key) || reducedMotion.matches) continue;

            const restore = () => group.style.removeProperty('overflow');
            group.style.overflow = 'hidden';

            const opening = group.animate(
                [
                    { height: '0px', opacity: 0 },
                    { height: group.offsetHeight + 'px', opacity: 1 }
                ],
                { duration: 280, easing: 'cubic-bezier(0.2, 0, 0, 1)' }
            );

            opening.onfinish = restore;
            opening.oncancel = restore;
        }

        openGroups = new Set(groups.map((group) => group.dataset.key));
    }

    narrow.addEventListener('change', () => state && renderFilters());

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
        writeState(
            { q: '', category: DEFAULT_CATEGORY, color: '', series: '', process: '', tag: '', page: 1, product: '' },
            'push'
        );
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

    const cell = (value) => escapeHTML(value) || '-';

    function swatchCell(product) {
        const list = (product.swatches || [])
            .filter((swatch) => HEX.test(swatch.hex))
            .map((swatch) => {
                const text = escapeHTML(swatch.label + ' ' + swatch.hex);

                return (
                    '<span class="swatch" style="background-color:' +
                    swatch.hex +
                    '" title="' +
                    text +
                    '"><span class="sr-only">' +
                    text +
                    '</span></span>'
                );
            })
            .join('');

        return '<td class="swatch-cell">' + (list ? '<div class="swatch-list">' + list + '</div>' : '') + '</td>';
    }

    function rowHTML(product) {
        return (
            '<tr class="product-row" data-id="' +
            escapeHTML(product.id) +
            '"><th scope="row" class="product-grade"><a class="product-detail-btn" aria-label="' +
            escapeHTML(product.grade) +
            ' 사양 보기" href="' +
            escapeHTML(urlFor({ ...state, product: product.id }).href) +
            '">' +
            escapeHTML(product.grade) +
            '</a>' +
            (product.tags?.length ? productTags(product) : '') +
            '</th><td>' +
            cell(product.application) +
            '</td><td class="chemistry-cell">' +
            cell(product.casNo) +
            '</td><td class="chemistry-cell">' +
            cell(product.formula) +
            '</td><td>' +
            cell(product.packaging) +
            '</td>' +
            swatchCell(product) +
            '</tr>'
        );
    }

    function renderRows(items) {
        const ids = items.map((product) => product.id).join('|');
        // Enhance the first static page once rather than create its rows twice.
        const existing = [...grid.querySelectorAll(':scope > .product-row')];

        if (
            grid.dataset.renderedIds === ids ||
            (existing.length && existing.map((row) => row.dataset.id).join('|') === ids)
        ) {
            for (const row of existing) {
                const link = row.querySelector('.product-detail-btn');
                link.href = urlFor({ ...state, product: row.dataset.id });
                link.setAttribute('aria-label', productMap.get(row.dataset.id).grade + ' 사양 보기');
            }
        } else {
            const holder = document.createElement('tbody');
            holder.innerHTML = items.map(rowHTML).join('');
            grid.replaceChildren(...holder.children);
        }

        grid.dataset.renderedIds = ids;
        tableWrap.hidden = !items.length;
        const empty = tableWrap.parentNode.querySelector(':scope > .no-results');

        if (items.length) empty?.remove();
        else if (!empty) {
            const block = document.createElement('div');
            block.className = 'no-results';
            block.innerHTML =
                '<h3>검색 결과가 없습니다.</h3><p>검색어 또는 필터를 바꾸어 보세요.</p><button class="btn btn-primary" type="button" data-reset>검색·필터 모두 초기화</button> <a class="text-link" href="contact.html?type=technical">제품 찾기 문의</a>';
            block.querySelector('[data-reset]').addEventListener('click', reset);
            tableWrap.after(block);
        }
    }

    // The whole row opens the details; other links inside it (tags) keep their own targets.
    grid.addEventListener('click', (event) => {
        const row = event.target.closest('.product-row');
        const ownTarget = event.target.closest('a, button');
        const link = ownTarget ? ownTarget.closest('.product-detail-btn') : row?.querySelector('.product-detail-btn');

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
                tableWrap.scrollIntoView({ block: 'start' });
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
        revealActiveFilter();
        tags.querySelectorAll('button').forEach((button) =>
            button.setAttribute('aria-pressed', String(button.dataset.tag === state.tag))
        );

        const chosen = filtersOf(state.category).flatMap((filter) =>
            valuesOf(state[filter.field]).map((value) => filter.options.find((option) => option.id === value).label)
        );

        count.textContent = [
            CATEGORY_NAMES[state.category] || '모든 분류',
            ...(chosen.length ? [chosen.join(', ')] : []),
            filtered.length + '개' + (filtered.length ? ' · ' + paged.start + '–' + paged.end + ' 표시' : '')
        ].join(' · ');
        clearButton.hidden =
            !state.q &&
            state.category === DEFAULT_CATEGORY &&
            !state.tag &&
            FILTER_KEYS.every((key) => !valuesOf(state[key]).length);
        renderFilters();
        // Columns follow the categories in the results, so a search across categories keeps what any row needs.
        const shownCategories = [...new Set(filtered.map((product) => product.category))];
        tableWrap.firstElementChild.classList.toggle(
            'no-swatches',
            !shownCategories.some((category) => swatchCategories.has(category))
        );
        tableWrap.firstElementChild.classList.toggle(
            'no-chemistry',
            shownCategories.length > 0 && shownCategories.every((category) => MIXTURE_CATEGORIES.has(category))
        );
        renderRows(paged.items);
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
