// Renders one area of a real Chemizone page as AS-IS or TO-BE.
// The same function runs in the lab (inside a same-origin iframe) and in capture.py (inside Playwright).
(function () {
    const HIDDEN = 'data-lab-hidden';

    const BASE_CSS = [
        `[${HIDDEN}]{display:none!important}`,
        'html{scroll-behavior:auto!important}',
        'body{min-height:0!important}',
        '*,*::before,*::after{transition-duration:0s!important;animation-play-state:paused!important}',
        '.lab-motion *,.lab-motion *::before,.lab-motion *::after{transition-duration:revert!important;animation-play-state:running!important}'
    ].join('\n');

    function addStyle(doc, id, css) {
        const style = doc.createElement('style');
        style.id = id;
        style.textContent = css;
        doc.head.appendChild(style);
    }

    function waitFor(doc, selector, timeoutMs) {
        return new Promise((resolve) => {
            const started = Date.now();

            const tick = () => {
                const found = doc.querySelector(selector);

                if (found || Date.now() - started > timeoutMs) {
                    resolve(found);

                    return;
                }

                doc.defaultView.requestAnimationFrame(tick);
            };

            tick();
        });
    }

    // Hide every sibling along the path from the target to <body>, so only the target area remains
    // with its real CSS context (container widths, media queries, page body class).
    function isolate(doc, target, keepSelectors) {
        const keep = keepSelectors.flatMap((selector) => Array.from(doc.querySelectorAll(selector)));
        let node = target;

        while (node && node !== doc.body) {
            for (const sibling of Array.from(node.parentElement.children)) {
                const kept = keep.some((element) => element === sibling || sibling.contains(element));

                if (sibling !== node && !kept && sibling.tagName !== 'SCRIPT' && sibling.tagName !== 'STYLE') {
                    sibling.setAttribute(HIDDEN, '');
                }
            }

            node = node.parentElement;
        }
    }

    async function render(doc, item, variant) {
        addStyle(doc, 'lab-base', BASE_CSS);

        if (item.motion) {
            doc.documentElement.classList.add('lab-motion');
        }

        const target = await waitFor(doc, item.target, 4000);

        if (!target) {
            return { ok: false, message: `선택자를 찾지 못했습니다: ${item.target}` };
        }

        if (item.ready) {
            await waitFor(doc, item.ready, 4000);
        }

        if (item.setup) {
            await item.setup(doc);
        }

        const change = variant === 'after' ? item.after : item.before;

        if (change && change.css) {
            addStyle(doc, 'lab-variant', change.css);
        }

        if (change && change.js) {
            await change.js(doc);
        }

        isolate(doc, doc.querySelector(item.target) || target, item.keep || []);
        doc.defaultView.scrollTo(0, 0);

        return { ok: true, message: '' };
    }

    function find(id) {
        return globalThis.LAB_ITEMS.find((item) => item.id === id);
    }

    globalThis.LabSpecimen = { render, find };
})();
