// Data-level regression tests; no browser or DOM implementation required.
const assert = require('node:assert/strict');

const fs = require('node:fs');

const path = require('node:path');

const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');

const source = JSON.parse(read('content/catalog/products.json'));

const tree = JSON.parse(read('content/catalog/categories.json'));

const context = vm.createContext({ URLSearchParams });

// The pure category helpers precede the DOM-dependent product description cache.
const categoryHelpers = read('web_build/js/app.js').split('// Fallback check')[0];

vm.runInContext(read('web_build/js/products_data.js') + '\n' + categoryHelpers, context);

const filter = (category) =>
    vm.runInContext(
        `PRODUCTS_DATA.filter(p => matchesCategory(p, ${JSON.stringify(category)})).map(p => p.id)`,
        context
    );

const resolve = (query) => vm.runInContext(`resolveCategory(new URLSearchParams(${JSON.stringify(query)}))`, context);

assert.equal(tree.length, 7);

assert.deepEqual(Object.values(JSON.parse(read('web_build/js/products-details.json'))), source);

assert.deepEqual(
    JSON.parse(
        vm.runInContext('JSON.stringify(PRODUCTS_DATA.map(({id,grade,category})=>({id,grade,category})))', context)
    ),
    source.map(({ id, grade, category }) => ({ id, grade, category }))
);

const all = Array.from(filter('all'));

const groups = tree.map((item) => Array.from(filter(item.id)));

assert.equal(all.length, 432);

assert.equal(new Set(all).size, all.length);

assert.deepEqual(groups.flat().sort(), [...all].sort(), 'Top-level categories must partition the catalog');

assert.equal(filter('surface').length, 30);

assert.equal(filter('cleaner').length, 18);

assert.equal(filter('coating').length, 12);

assert.equal(filter('paper').length, 2);

assert.equal(filter('battery').length, 2);

assert.equal(filter('flame').length, 15);

assert.deepEqual(Array.from(filter('surface')).sort(), [...filter('cleaner'), ...filter('coating')].sort());

for (const [query, expected] of [
    ['', 'all'],
    ['category=surface', 'surface'],
    ['category=surface&subcategory=biocle', 'cleaner'],
    ['category=surface&subcategory=biocoat', 'coating'],
    ['category=cleaner', 'cleaner'],
    ['category=coating', 'coating'],
    ['category=surface&subcategory=unknown', 'surface'],
    ['category=unknown', 'all'],
    ['category=coating&product=biocoat-top-3080', 'coating'],
    ...tree.filter((item) => !item.children).map((item) => ['category=' + item.id, item.id])
])
    assert.equal(resolve(query), expected, query);

// Product descriptions, specifications and unique IDs must not change during grouping.
assert.equal(vm.runInContext('CATEGORY_NAMES.cleaner', context), '표면처리제 / Biocle');

assert.equal(vm.runInContext('CATEGORY_NAMES.coating', context), '표면처리제 / Biocoat');

console.log(
    'PASS: unchanged 432 product records; 7 disjoint top-level groups; 30 = 18 + 12 surface products; 2 paper, 2 battery, 15 flame; legacy/new/deep/invalid links; category labels.'
);
