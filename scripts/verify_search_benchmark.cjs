// Site search must put the expected product on the first result row for every benchmark question.
const assert = require('node:assert/strict');

const fs = require('node:fs');

const path = require('node:path');

const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

const web = path.join(root, 'web_build');

const context = { globalThis: {} };

context.globalThis = context;

vm.runInNewContext(fs.readFileSync(path.join(web, 'js/products_data.js'), 'utf8'), context);

const search = require(path.join(web, 'js/catalog-search.js'));

const categories = context.PRODUCT_CATEGORIES;

const records = search.prepare(context.PRODUCTS_DATA, categories);

const ids = new Set(records.map((product) => product.id));

const { queries } = JSON.parse(fs.readFileSync(path.join(__dirname, 'search_benchmark.json'), 'utf8'));

assert.equal(queries.length, 50, 'The benchmark holds 50 questions');

let failures = 0;

for (const { kind, q, expected } of queries) {
    assert.ok(ids.has(expected), 'Unknown expected product ' + expected);
    const rows = search.filter(records, { q, category: 'all', tag: '' }, categories);
    const first = rows[0]?.id || '(결과 없음)';

    if (first !== expected) {
        failures += 1;
        console.log('FAIL', kind, JSON.stringify(q), '→', first, '(정답 ' + expected + ', 결과 ' + rows.length + '개)');
    }
}

console.log('search benchmark: ' + (queries.length - failures) + '/' + queries.length + ' correct');

process.exitCode = failures ? 1 : 0;
