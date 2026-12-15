/* Pure catalog matching shared by the browser and regression tests. */
(function (root) {
    const normalize = (value) =>
        String(value ?? '')
            .normalize('NFKC')
            .toLowerCase()
            .replace(/[\s.\-‐-―−]/gu, '');

    // Korean spellings of English grade words, and British/American spellings, are searched as either form.
    const SYNONYMS = [
        ['바이오클', 'biocle'],
        ['바이오코트', 'biocoat'],
        ['울트라마린', 'ultramarine'],
        ['블루', 'blue'],
        ['레드', 'red'],
        ['옐로우', 'yellow'],
        ['옐로', 'yellow'],
        ['그린', 'green'],
        ['블랙', 'black'],
        ['바이올렛', 'violet'],
        ['오렌지', 'orange'],
        ['브라운', 'brown'],
        ['패스트', 'fast'],
        ['플라스트', 'plast'],
        ['솔벤트', 'solvent'],
        ['sulfamate', 'sulphamate'],
        ['sulfate', 'sulphate'],
        ['sulfur', 'sulphur'],
        ['aluminium', 'aluminum'],
        ['colour', 'color'],
        ['grey', 'gray'],
        // Colour Index generic names: Pigment Blue 15:3 is written P.B. 15:3 (dots are ignored).
        ['pigmentyellow', 'py'],
        ['pigmentorange', 'po'],
        ['pigmentred', 'pr'],
        ['pigmentviolet', 'pv'],
        ['pigmentblue', 'pb'],
        ['pigmentgreen', 'pg'],
        ['pigmentbrown', 'pbr'],
        ['pigmentblack', 'pbk']
    ];

    function variants(text) {
        const forms = new Set([text]);

        for (const [a, b] of SYNONYMS) {
            for (const form of Array.from(forms)) {
                if (form.includes(a)) forms.add(form.split(a).join(b));

                if (form.includes(b)) forms.add(form.split(b).join(a));
            }
        }

        return [...forms];
    }

    function inCategory(product, category, categories) {
        if (!category || category === 'all') return true;
        const parent = categories.find((item) => item.id === category);

        return parent?.children
            ? parent.children.some((child) => child.id === product.category)
            : product.category === category;
    }

    function optionLabels(categories) {
        const labels = {};

        for (const parent of categories) {
            for (const item of [parent, ...(parent.children || [])]) {
                for (const group of item.filters || []) {
                    for (const option of group.options) labels[item.id + ':' + option.id] = option.label;
                }
            }
        }

        return labels;
    }

    function prepare(products, categories) {
        const labels = Object.fromEntries(
            categories.flatMap((parent) => [parent, ...(parent.children || [])].map((item) => [item.id, item.label]))
        );

        const options = optionLabels(categories);

        return products.map((product, order) => {
            // Names a visitor types: the grade, its short form before brackets, chemical names and known aliases.
            const keys = [
                product.grade,
                String(product.grade || '').split(' (')[0],
                product.name,
                product.casNo,
                product.chemicalName,
                product.ciName,
                ...(product.aliases || [])
            ].flatMap((value) => normalize(value) || []);

            const text = product.searchText ?? product.summary ?? (product.description || '').replace(/<[^>]*>/g, ' ');

            const facets = ['color', 'series', 'process'].flatMap((field) =>
                [product[field] || []].flat().map((value) => options[product.category + ':' + value])
            );

            return {
                ...product,
                _order: order,
                _fields: keys,
                _search: [
                    ...keys,
                    normalize(text),
                    normalize(product.application),
                    normalize(labels[product.category]),
                    ...facets.map(normalize),
                    ...(product.tags || []).map(normalize)
                ].filter(Boolean)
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

    function parse(value) {
        const tokens = String(value ?? '')
            .split(/\s+/u)
            .map(normalize)
            .filter(Boolean);

        return { forms: variants(normalize(value)), tokens: tokens.length > 1 ? tokens.map(variants) : [] };
    }

    const within = (fields, forms) => forms.some((form) => fields.some((field) => field.includes(form)));

    // Lower tiers come first: 0 a name equals the query, 1 a name starts with it, 2 a name contains it,
    // 3 every word is in the names, 4 the text contains the query, 5 every word is somewhere. -1 means no match.
    function tierOf(product, { forms, tokens }) {
        const names = product._fields;

        if (forms.some((form) => names.includes(form))) return 0;

        if (forms.some((form) => names.some((field) => field.startsWith(form)))) return 1;

        if (within(names, forms)) return 2;

        if (tokens.length && tokens.every((word) => within(names, word))) return 3;

        if (within(product._search, forms)) return 4;

        if (tokens.length && tokens.every((word) => within(product._search, word))) return 5;

        return -1;
    }

    function ranked(records, state, categories) {
        const query = parse(state.q);

        return records
            .filter((product) => eligible(product, state, categories))
            .map((product) => ({
                product,
                tier: tierOf(product, query),
                // Among equal tiers, more query words found in the names rank higher.
                names: query.tokens.filter((word) => within(product._fields, word)).length
            }))
            .filter((item) => item.tier >= 0)
            .sort((a, b) => a.tier - b.tier || b.names - a.names || a.product._order - b.product._order);
    }

    // With a query the best matches come first; without one the catalog keeps its own order.
    function filter(records, state, categories) {
        if (String(state.q || '').trim() && !normalize(state.q)) return [];

        if (!normalize(state.q)) return records.filter((product) => eligible(product, state, categories));

        return ranked(records, state, categories).map((item) => item.product);
    }

    function suggest(records, state, categories) {
        if (!normalize(state.q)) return [];

        const matches = ranked(records, state, categories);
        // Suggest names that contain the typed text; fall back to names holding every typed word.
        const close = matches.filter((item) => item.tier <= 2);
        const list = close.length ? close : matches.filter((item) => item.tier === 3);

        return list.slice(0, 8).map((item) => item.product);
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
