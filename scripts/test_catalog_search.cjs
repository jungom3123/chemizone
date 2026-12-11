const assert = require('node:assert/strict');

const fs = require('node:fs');

const path = require('node:path');

const root = path.resolve(__dirname, '..');

const file = path.join(root, 'web_build/js/catalog-search.js');

assert.ok(fs.existsSync(file), 'Pure catalog search module must exist');

const search = require(file);

const products = JSON.parse(fs.readFileSync(path.join(root, 'content/catalog/products.json'), 'utf8'));

const categories = JSON.parse(fs.readFileSync(path.join(root, 'content/catalog/categories.json'), 'utf8'));

const records = search.prepare(products, categories);

for (const query of ['BIOCLE341', 'BIOCLE 341', 'BIOCLE-341', 'ＢＩＯＣＬＥ－３４１', 'biocle – 341']) {
    const result = search.filter(records, { q: query, category: 'all', tag: '' }, categories);
    assert.ok(
        result.some((x) => x.id === 'biocle-341'),
        query
    );
}

const cas = records.find((p) => p.casNo);

assert.ok(search.filter(records, { q: cas.casNo, category: 'all' }, categories).some((p) => p.id === cas.id));

assert.equal(search.suggest(records, { q: '-', category: 'all' }, categories).length, 0);

assert.equal(search.suggest(records, { q: '', category: 'all' }, categories).length, 0);

assert.ok(search.suggest(records, { q: 'a', category: 'all' }, categories).length <= 8);

const exact = search.suggest(records, { q: 'BIOCLE 341', category: 'all' }, categories);

assert.equal(exact[0].id, 'biocle-341');

assert.equal(search.filter(records, { q: 'BIOCLE341', category: 'dye' }, categories).length, 0);

assert.equal(search.filter(records, { q: 'BIOCLE341', category: 'all', tag: 'missing' }, categories).length, 0);

assert.equal(search.page(records, 1).items.length, 24);

assert.equal(search.page(records, 9999).number, Math.ceil(records.length / 24));

assert.equal(search.page(records, 9999).items.length, records.length - 24 * (Math.ceil(records.length / 24) - 1));

assert.equal(search.page([], 2).number, 1);

assert.equal(search.page(records, -1).number, 1);

assert.equal(search.page(records, 1.5).number, 1);

const duplicate = [
    { id: 'a', grade: 'DUP', category: 'dye' },
    { id: 'b', grade: 'DUP', category: 'dye' }
];

assert.equal(
    search.suggest(search.prepare(duplicate, categories), { q: 'DUP', category: 'all' }, categories).length,
    2
);

const ranked = search.prepare(
    [
        { id: 'partial', grade: 'ZABCZ', category: 'dye', tags: ['sample'] },
        { id: 'prefix', grade: 'ABCZ', category: 'dye', tags: ['sample'] },
        { id: 'exact', grade: 'ABC', category: 'dye', tags: ['sample'] },
        { id: 'excluded', grade: 'ABC', category: 'inorganic', tags: ['sample'] },
        { id: 'untagged', grade: 'ABC', category: 'dye' }
    ],
    categories
);

assert.deepEqual(
    search.suggest(ranked, { q: 'ABC', category: 'dye', tag: 'sample' }, categories).map((p) => p.id),
    ['exact', 'prefix', 'partial']
);

assert.equal(search.filter(ranked, { q: 'ABC', category: 'dye', tag: 'sample' }, categories).length, 3);

// Product-field filters (color, series, process) are counted straight from the source records.
const countOf = (rule) => products.filter(rule).length;

assert.equal(
    search.filter(records, { category: 'coating', process: '2coat-rtr' }, categories).length,
    countOf((p) => p.category === 'coating' && (p.process || []).includes('2coat-rtr'))
);

assert.equal(
    search.filter(records, { category: 'inorganic', color: 'red', series: 'iron-oxide' }, categories).length,
    countOf(
        (p) => p.category === 'inorganic' && (p.color || []).includes('red') && (p.series || []).includes('iron-oxide')
    )
);

// The last filter level may hold several values; a product matches when it has any of them.
assert.equal(
    search.filter(records, { category: 'inorganic', color: 'red', series: ['iron-oxide', 'hybrid'] }, categories)
        .length,
    countOf(
        (p) =>
            p.category === 'inorganic' &&
            (p.color || []).includes('red') &&
            ['iron-oxide', 'hybrid'].some((value) => (p.series || []).includes(value))
    )
);

for (const process of ['spray', 'ultrasonic', 'immersion']) {
    assert.ok(
        search.filter(records, { category: 'cleaner', process }, categories).some((p) => p.id === 'biocle-44sb'),
        process
    );
}

assert.equal(
    search.filter(records, { category: 'inorganic' }, categories).length,
    search.filter(records, { category: 'inorganic', color: '', series: '', process: '' }, categories).length
);

const reds = search.suggest(records, { q: 'a', category: 'inorganic', color: 'red' }, categories);

assert.ok(reds.length > 0 && reds.every((p) => p.color.includes('red')));

console.log(
    'PASS: spelling variants, NFKC, CAS, ranking, filters, filter fields, duplicate identities, 24-item page boundaries'
);
