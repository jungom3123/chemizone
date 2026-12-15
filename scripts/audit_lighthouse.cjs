// Item 8: Lighthouse mobile scores (performance, accessibility, best practices, SEO) for the main pages.
// Usage: node scripts/audit_lighthouse.cjs [--chrome PATH] [page.html ...]
const { spawn } = require('node:child_process');

const fs = require('node:fs');

const http = require('node:http');

const path = require('node:path');

const root = path.resolve(__dirname, '..');

const web = path.join(root, 'web_build');

const reports = path.join(root, 'production_artifacts/quality');

const args = process.argv.slice(2);

const chromeAt = args.indexOf('--chrome');

const chrome = chromeAt >= 0 ? args.splice(chromeAt, 2)[1] : process.env.CHROME_PATH;

const MAIN = ['index.html', 'about.html', 'business.html', 'products.html', 'rnd.html', 'blog.html', 'contact.html'];

const extra = ['blog-coating-methods.html', 'product-biocoat-5608g.html'].filter((name) =>
    fs.existsSync(path.join(web, name))
);

const targets = args.length ? args : [...MAIN, ...extra];

const TYPES = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css',
    '.js': 'text/javascript',
    '.json': 'application/json',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.webp': 'image/webp',
    '.woff2': 'font/woff2',
    '.ico': 'image/x-icon'
};

// Pages hosts compress text and send long cache headers for fingerprinted files; the local server does the same.
const server = http.createServer((request, response) => {
    const url = new URL(request.url, 'http://localhost');
    const file = path.join(web, decodeURIComponent(url.pathname === '/' ? '/index.html' : url.pathname));

    if (!file.startsWith(web) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
        response.writeHead(404);
        response.end();

        return;
    }

    const type = TYPES[path.extname(file)] || 'application/octet-stream';
    let body = fs.readFileSync(file);

    const headers = {
        'Content-Type': type,
        'Cache-Control': url.search ? 'public, max-age=31536000' : 'public, max-age=3600'
    };

    if (/text|javascript|json|svg/.test(type) && /gzip/.test(request.headers['accept-encoding'] || '')) {
        body = require('node:zlib').gzipSync(body);
        headers['Content-Encoding'] = 'gzip';
    }

    response.writeHead(200, headers);
    response.end(body);
});

server.listen(0, '127.0.0.1', async () => {
    const origin = 'http://127.0.0.1:' + server.address().port;
    const results = [];

    fs.mkdirSync(reports, { recursive: true });

    for (const name of targets) {
        const output = path.join(reports, 'lighthouse-' + name.replace(/\.html$/, '') + '.json');
        const cli = path.join(root, 'node_modules/lighthouse/cli/index.js');

        const flags = [
            cli,
            origin + '/' + name,
            '--quiet',
            '--output=json',
            '--output-path=' + output,
            '--only-categories=performance,accessibility,best-practices,seo',
            '--chrome-flags=--headless=new --no-sandbox'
        ];

        const env = { ...process.env };

        if (chrome) env.CHROME_PATH = chrome;

        await new Promise((resolve) => {
            const child = spawn(process.execPath, flags, { env, stdio: 'inherit' });

            child.on('exit', resolve);
        });
        const report = JSON.parse(fs.readFileSync(output, 'utf8'));
        const score = (id) => Math.round(report.categories[id].score * 100);

        const row = {
            page: name,
            performance: score('performance'),
            accessibility: score('accessibility'),
            bestPractices: score('best-practices'),
            seo: score('seo')
        };

        results.push(row);
        console.log(name, row.performance, row.accessibility, row.bestPractices, row.seo);
    }

    server.close();

    const failing = results.filter(
        (row) => Math.min(row.performance, row.accessibility, row.bestPractices, row.seo) < 95
    );

    fs.writeFileSync(
        path.join(reports, 'lighthouse.json'),
        JSON.stringify({ results, failing: failing.length }, null, 2) + '\n'
    );
    console.log('lighthouse: ' + failing.length + ' of ' + results.length + ' pages below 95 in some category');
    process.exitCode = failing.length ? 1 : 0;
});
