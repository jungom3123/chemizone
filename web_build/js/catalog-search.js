/* Pure catalog matching shared by the browser and regression tests. */
(function (root) {
    const normalize = (value) =>
        String(value ?? '')
            .normalize('NFKC')
            .toLowerCase()
            .replace(/[\s\-\u2010-\u2015\u2212]/gu, '');

    function inCategory(product, category, categories) {
        if (!category || category === 'all') return true;
        const parent = categories.find((item) => item.id === category);

        return parent?.children
            ? parent.children.some((child) => child.id === product.category)
            : product.category === category;
    }

    function prepare(products, categories) {
        const labels = Object.fromEntries(
            categories.flatMap((parent) => [parent, ...(parent.children || [])].map((item) => [item.id, item.label]))
        );

        return products.map((product, order) => {
            const fields = [product.grade, product.name, product.casNo, product.chemicalName].map(normalize);
            const text = product.searchText ?? product.summary ?? (product.description || '').replace(/<[^>]*>/g, ' ');

            return {
                ...product,
                _order: order,
                _fields: fields,
                _search: [
                    ...fields,
                    normalize(text),
                    normalize(labels[product.category]),
                    ...(product.tags || []).map(normalize)
                ]
            };
        });
    }

    function eligible(product, state, categories) {
        return (
            inCategory(product, state.category, categories) &&
            (!state.tag || (product.tags || []).includes(state.tag)) &&
            // A filter holds one value or, for the last level, a list where any value matches.
            ['color', 'series', 'process'].every((key) => {
                const wanted = [state[key] || []].flat();

                return !wanted.length || wanted.some((value) => (product[key] || []).includes(value));
            })
        );
    }

    function filter(records, state, categories) {
        const query = normalize(state.q);

        if (String(state.q || '').trim() && !query) return [];

        return records.filter(
            (product) =>
                eligible(product, state, categories) &&
                (!query || product._search.some((field) => field.includes(query)))
        );
    }

    function suggest(records, state, categories) {
        const query = normalize(state.q);

        if (!query) return [];

        return records
            .filter((product) => eligible(product, state, categories))
            .map((product) => ({
                product,
                rank: product._fields.includes(query)
                    ? 0
                    : product._fields.some((field) => field.startsWith(query))
                      ? 1
                      : product._fields.some((field) => field.includes(query))
                        ? 2
                        : 3
            }))
            .filter((item) => item.rank < 3)
            .sort((a, b) => a.rank - b.rank || a.product._order - b.product._order)
            .slice(0, 8)
            .map((item) => item.product);
    }

    function page(records, requested) {
        const total = Math.max(1, Math.ceil(records.length / 24));
        const value = Number(requested);
        const number = Math.min(total, Number.isSafeInteger(value) && value > 0 ? value : 1);

        return {
            number,
            total,
            items: records.slice((number - 1) * 24, number * 24),
            start: records.length ? (number - 1) * 24 + 1 : 0,
            end: Math.min(number * 24, records.length)
        };
    }

    const api = { normalize, prepare, filter, suggest, page };

    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else root.CatalogSearch = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
