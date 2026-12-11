// Compares content/catalog/products.json with an earlier git revision: usage `node scripts/compare_catalog_source.cjs <git ref>`.
const { execFileSync } = require('node:child_process');

const fs = require('node:fs');

const path = require('node:path');

const root = path.resolve(__dirname, '..');

// Value conflicts the merge is expected to resolve ("<product id> <spec key>").
const EXPECTED_CONFLICTS = ['green-2024 Composition'];

const NEW_FIELDS = ['color', 'series', 'process', 'application', 'swatches', 'formerGrades'];

const ref = process.argv[2];

if (!ref) {
    console.log('Usage: node scripts/compare_catalog_source.cjs <git ref>');

    process.exit(1);
}

const base = JSON.parse(
    execFileSync('git', ['show', `${ref}:content/catalog/products.json`], {
        cwd: root,
        encoding: 'utf8',
        maxBuffer: 1 << 28
    })
);

const current = JSON.parse(fs.readFileSync(path.join(root, 'content/catalog/products.json'), 'utf8'));

const aliases = JSON.parse(fs.readFileSync(path.join(root, 'content/catalog/product-aliases.json'), 'utf8'));

const baseById = new Map(base.map((p) => [p.id, p]));

const without = (record, keys) =>
    JSON.stringify(Object.fromEntries(Object.entries(record).filter(([k]) => !keys.includes(k))));

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const stripSuffix = (grade) => grade.replace(/\s*\((Cr Free|IRR|IRR\/Cr Free)\)\s*$/i, '');

const problems = [];

const fail = (id, what) => problems.push(`${id}: ${what}`);

// 1-3: ids and order.
const currentIds = current.map((p) => p.id);

for (const id of currentIds) if (!baseById.has(id)) fail(id, 'not in the base revision');

const currentSet = new Set(currentIds);

const goneIds = base.map((p) => p.id).filter((id) => !currentSet.has(id));

if (!same([...goneIds].sort(), Object.keys(aliases).sort()))
    fail('aliases', 'keys differ from the ids only in the base');

if (
    !same(
        currentIds,
        base.map((p) => p.id).filter((id) => currentSet.has(id))
    )
)
    fail('order', 'differs from the base');

const mergedIds = new Set(Object.values(aliases));

const foundConflicts = [];

for (const cur of current) {
    const own = baseById.get(cur.id);

    if (!own) continue;

    if (!mergedIds.has(cur.id)) {
        // 4: untouched products keep every field and key order.
        if (without(cur, NEW_FIELDS) !== without(own, NEW_FIELDS)) fail(cur.id, 'existing fields differ');

        continue;
    }

    // 5: merged product.
    const group = [
        own,
        ...Object.keys(aliases)
            .filter((k) => aliases[k] === cur.id)
            .map((k) => baseById.get(k))
    ];

    if (group.some((r) => !r)) {
        fail(cur.id, 'alias key missing from the base');

        continue;
    }

    const skip = [...NEW_FIELDS, 'grade', 'name', 'specs'];

    if (without(cur, skip) !== without(own, skip)) fail(cur.id, 'fields other than grade, name, specs differ');

    for (const r of group)
        if (stripSuffix(r.grade) !== cur.grade) fail(cur.id, `grade differs from ${r.id} without suffix`);

    for (const r of group)
        if (r.grade !== cur.grade && !(cur.formerGrades || []).includes(r.grade))
            fail(cur.id, `formerGrades lacks "${r.grade}"`);

    for (const r of group) {
        for (const [key, value] of Object.entries(r.specs)) {
            if (!Object.hasOwn(cur.specs, key)) fail(cur.id, `specs lacks "${key}" of ${r.id}`);
            else if (!same(cur.specs[key], value))
                foundConflicts.push({ id: cur.id, key, kept: cur.specs[key], dropped: value, from: r.id });
        }
    }

    for (const [key, value] of Object.entries(cur.specs)) {
        const owners = group.filter((r) => Object.hasOwn(r.specs, key));

        if (!owners.some((r) => same(r.specs[key], value)))
            fail(cur.id, `specs "${key}" has a value no base record has`);
    }

    const ownKeys = Object.keys(own.specs);

    if (!same(Object.keys(cur.specs).slice(0, ownKeys.length), ownKeys))
        fail(cur.id, 'specs key order does not start with its own');

    if (!group.some((r) => r.name === cur.name)) fail(cur.id, 'name is none of the base names');

    for (const r of group.slice(1))
        if (r.casNo != null && r.casNo !== '' && r.casNo !== cur.casNo) fail(r.id, `casNo differs from ${cur.id}`);
}

// 6: conflicts equal the expected list.
const foundKeys = [...new Set(foundConflicts.map((c) => `${c.id} ${c.key}`))].sort();

if (!same(foundKeys, [...EXPECTED_CONFLICTS].sort()))
    fail('conflicts', `found ${JSON.stringify(foundKeys)}, expected ${JSON.stringify(EXPECTED_CONFLICTS)}`);

if (problems.length) {
    console.log('FAIL');

    for (const line of problems) console.log('  ' + line);

    process.exit(1);
}

console.log(
    `PASS: ${current.length} products keep their base fields, ${goneIds.length} removed records' specs kept in ${mergedIds.size} merged products`
);

for (const c of foundConflicts) console.log(`  ${c.id} ${c.key}: kept "${c.kept}", dropped "${c.dropped}" (${c.from})`);

for (const [from, to] of Object.entries(aliases)) console.log(`  ${from} -> ${to}`);
