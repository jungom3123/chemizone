// Data-level regression tests; no browser or DOM implementation required.
const assert = require('node:assert/strict');

const fs = require('node:fs');

const path = require('node:path');

const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');

const source = JSON.parse(read('content/catalog/products.json'));

const tree = JSON.parse(read('content/catalog/categories.json'));

const aliases = JSON.parse(read('content/catalog/product-aliases.json'));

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

assert.deepEqual(
    tree.map((item) => item.id),
    ['cleaner', 'coating', 'inorganic', 'organic', 'dye', 'paper', 'battery', 'flame']
);

assert.ok(
    tree.every((item) => !item.children),
    'Categories must not have children'
);

assert.deepEqual(Object.values(JSON.parse(read('web_build/js/products-details.json'))), source);

assert.deepEqual(
    JSON.parse(
        vm.runInContext('JSON.stringify(PRODUCTS_DATA.map(({id,grade,category})=>({id,grade,category})))', context)
    ),
    source.map(({ id, grade, category }) => ({ id, grade, category }))
);

const all = Array.from(filter('all'));

const groups = tree.map((item) => Array.from(filter(item.id)));

assert.equal(all.length, 413);

assert.equal(new Set(all).size, all.length);

assert.deepEqual(groups.flat().sort(), [...all].sort(), 'Top-level categories must partition the catalog');

assert.deepEqual(Object.fromEntries(tree.map((item, index) => [item.id, groups[index].length])), {
    cleaner: 18,
    coating: 12,
    inorganic: 128,
    organic: 102,
    dye: 128,
    paper: 2,
    battery: 8,
    flame: 15
});

for (const [query, expected] of [
    ['', 'all'],
    ['category=surface', 'all'],
    ['category=surface&subcategory=biocle', 'cleaner'],
    ['category=surface&subcategory=biocoat', 'coating'],
    ['category=surface&subcategory=unknown', 'all'],
    ['category=cleaner', 'cleaner'],
    ['category=coating', 'coating'],
    ['category=unknown', 'all'],
    ['category=coating&product=biocoat-top-3080', 'coating'],
    ...tree.map((item) => ['category=' + item.id, item.id])
])
    assert.equal(resolve(query), expected, query);

assert.equal(vm.runInContext('CATEGORY_NAMES.cleaner', context), 'Biocle');

assert.equal(vm.runInContext('CATEGORY_NAMES.coating', context), 'Biocoat');

// Filter definitions.
const FIELDS = ['color', 'series', 'process'];

for (const item of tree) {
    const filters = item.filters || [];

    assert.ok(filters.length <= 2, item.id + ': at most 2 filters');

    assert.equal(new Set(filters.map((f) => f.field)).size, filters.length, item.id + ': duplicate field');

    for (const f of filters) {
        assert.ok(FIELDS.includes(f.field), item.id + ': unknown field ' + f.field);

        assert.ok(f.options.length >= 1, item.id + ': empty options');

        assert.ok(
            f.options.every((o) => /^[a-z0-9-]+$/.test(o.id)),
            item.id + ': option id'
        );

        assert.equal(new Set(f.options.map((o) => o.id)).size, f.options.length, item.id + ': duplicate option id');
    }
}

// No unclassified product, and every filter value is used.
const categoryOf = Object.fromEntries(tree.map((item) => [item.id, item]));

const counts = {};

for (const p of source) {
    const category = categoryOf[p.category];

    counts[p.category] = (counts[p.category] || 0) + 1;

    for (const f of category.filters || []) {
        const values = p[f.field];
        const ids = f.options.map((o) => o.id);

        assert.ok(Array.isArray(values) && values.length >= 1, p.id + ': ' + f.field + ' is empty');

        assert.ok(
            values.every((v) => ids.includes(v)),
            p.id + ': ' + f.field + ' value not in options'
        );

        assert.equal(new Set(values).size, values.length, p.id + ': duplicate ' + f.field);

        if (f.field !== 'process') assert.equal(values.length, 1, p.id + ': ' + f.field + ' must have one value');

        for (const v of values)
            counts[`${p.category}.${f.field}.${v}`] = (counts[`${p.category}.${f.field}.${v}`] || 0) + 1;
    }
}

for (const item of tree)
    for (const f of item.filters || [])
        for (const o of f.options)
            assert.ok(counts[`${item.id}.${f.field}.${o.id}`] >= 1, 'Empty filter value ' + o.id);

// Expected counts after merging (category, field and filter value).
const EXPECTED_COUNTS = {
    cleaner: 18,
    'cleaner.process.spray': 10,
    'cleaner.process.ultrasonic': 8,
    'cleaner.process.immersion': 5,
    coating: 12,
    'coating.process.2coat-rtr': 9,
    'coating.process.1coat-rtr': 1,
    'coating.process.1coat-dipping': 2,
    inorganic: 128,
    'inorganic.color.blue': 40,
    'inorganic.series.ultramarine': 41,
    'inorganic.color.yellow': 14,
    'inorganic.series.complex-oxide': 27,
    'inorganic.color.green': 5,
    'inorganic.color.brown': 10,
    'inorganic.color.black': 17,
    'inorganic.color.violet': 8,
    'inorganic.series.hybrid': 7,
    'inorganic.color.orange': 4,
    'inorganic.color.red': 30,
    'inorganic.series.iron-oxide': 51,
    'inorganic.series.chrome-oxide': 2,
    organic: 102,
    'organic.color.yellow': 19,
    'organic.series.china': 56,
    'organic.color.red': 58,
    'organic.color.orange': 8,
    'organic.color.blue': 7,
    'organic.color.green': 3,
    'organic.color.violet': 7,
    'organic.series.india': 46,
    dye: 128,
    'dye.color.yellow': 23,
    'dye.series.solvent': 83,
    'dye.color.orange': 11,
    'dye.color.red': 43,
    'dye.color.blue': 27,
    'dye.color.green': 6,
    'dye.series.disperse': 20,
    'dye.series.mixed': 3,
    'dye.color.violet': 9,
    'dye.color.black': 7,
    'dye.series.vat': 7,
    'dye.series.pigment': 15,
    'dye.color.brown': 2,
    paper: 2,
    battery: 8,
    flame: 15,
    'flame.series.brominated': 6,
    'flame.series.non-brominated': 5,
    'flame.series.inorganic': 4
};

assert.deepEqual(counts, EXPECTED_COUNTS);

// Application text, swatches, former grades.
const isText = (value) => Object.prototype.toString.call(value) === '[object String]';

const withApplication = source.filter((p) => 'application' in p);

assert.equal(withApplication.length, 52);

assert.ok(
    withApplication.every((p) => isText(p.application) && p.application.length >= 1 && p.application.length <= 200)
);

const withSwatches = source.filter((p) => 'swatches' in p);

assert.equal(withSwatches.length, 175);

for (const p of withSwatches) {
    assert.ok(
        Array.isArray(p.swatches) && p.swatches.length >= 1 && p.swatches.length <= 4,
        p.id + ': swatches length'
    );

    for (const s of p.swatches) {
        assert.ok(isText(s.label) && s.label.length >= 1 && s.label.length <= 40, p.id + ': swatch label');

        assert.match(s.hex, /^#[0-9A-F]{6}$/, p.id + ': swatch hex');
    }
}

// Aliases and former grades.
const idSet = new Set(source.map((p) => p.id));

assert.ok(Object.prototype.toString.call(aliases) === '[object Object]');

assert.equal(Object.keys(aliases).length, 25);

assert.ok(Object.keys(aliases).every((k) => !idSet.has(k)));

assert.ok(Object.values(aliases).every((v) => idSet.has(v)));

assert.equal(new Set(Object.values(aliases)).size, 18);

for (const p of source.filter((item) => 'formerGrades' in item)) {
    assert.ok(Array.isArray(p.formerGrades) && p.formerGrades.length >= 1, p.id + ': formerGrades');

    assert.ok(p.formerGrades.every((g) => isText(g) && g.trim() !== '' && g !== p.grade));

    assert.equal(new Set(p.formerGrades).size, p.formerGrades.length);

    assert.ok(Object.values(aliases).includes(p.id), p.id + ': formerGrades without alias');
}

// Confirmed composition (Co-Al-Ni-Ti was a typo).
const green2024 = source.find((p) => p.id === 'green-2024');

assert.equal(green2024.specs.Composition, 'Co-Zn-Ni-Ti');

assert.equal(green2024.name, 'inorganic 안료 등급: Co-Zn-Ni-Ti');

console.log(
    'PASS: 413 products in 8 flat categories; legacy/new/deep/invalid links; filters complete with no empty value; 52 applications, 175 swatch products; 25 aliases to 18 merged products.'
);
