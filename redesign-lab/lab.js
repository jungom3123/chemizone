(function () {
    const ITEMS = globalThis.LAB_ITEMS;
    const AREAS = globalThis.LAB_AREAS;
    const REFS = globalThis.LAB_REFS;
    const STORE_KEY = 'redesign-lab:selected';
    const FRAME_WIDTH = { desktop: 1280, mobile: 390 };
    const IMPACTS = ['전체', '높음', '보통', '낮음'];

    const VIEW_TEXT = {
        all: [
            '전체',
            '홈페이지를 영역별로 나눈 변경 제안입니다. 카드를 눌러 AS-IS와 TO-BE를 비교하고, 마음에 드는 것만 선택하세요.'
        ],
        selected: ['선택함', '선택한 변경만 모았습니다. 아래 막대에서 요청 프롬프트를 만들 수 있습니다.']
    };

    const state = {
        view: 'all',
        query: '',
        impact: '전체',
        selected: new Set(readSelection()),
        visible: [],
        openId: '',
        mode: 'swipe',
        viewport: 'desktop',
        renderToken: 0
    };

    const $ = (id) => document.getElementById(id);
    const grid = $('card-grid');
    const detail = $('detail-dialog');
    const promptDialog = $('prompt-dialog');
    const compare = $('compare');

    function readSelection() {
        try {
            const saved = JSON.parse(localStorage.getItem(STORE_KEY) || '[]');

            return saved.filter((id) => ITEMS.some((item) => item.id === id));
        } catch {
            return [];
        }
    }

    function saveSelection() {
        localStorage.setItem(STORE_KEY, JSON.stringify(Array.from(state.selected)));
    }

    function escapeHtml(text) {
        return String(text)
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;');
    }

    function areaLabel(id) {
        return AREAS.find((area) => area.id === id).label;
    }

    function searchText(item) {
        return [
            item.title,
            item.summary,
            areaLabel(item.area),
            item.problem.join(' '),
            item.change.join(' '),
            item.files.join(' ')
        ]
            .join(' ')
            .toLowerCase();
    }

    function matches(item) {
        const inView =
            state.view === 'all' ||
            (state.view === 'selected' ? state.selected.has(item.id) : item.area === state.view);

        const inImpact = state.impact === '전체' || item.impact === state.impact;
        const inQuery = !state.query || searchText(item).includes(state.query);

        return inView && inImpact && inQuery;
    }

    function renderNav() {
        $('count-all').textContent = ITEMS.length;
        $('count-selected').textContent = state.selected.size;
        $('area-nav').innerHTML = AREAS.map((area) => {
            const count = ITEMS.filter((item) => item.area === area.id).length;

            return `<button class="side-link" type="button" data-view="${area.id}">${escapeHtml(area.label)}<b>${count}</b></button>`;
        }).join('');
        document.querySelectorAll('.side-link').forEach((link) => {
            link.classList.toggle('active', link.dataset.view === state.view);
        });

        const [title, description] = VIEW_TEXT[state.view] || [
            areaLabel(state.view),
            `${areaLabel(state.view)} 영역의 변경 제안입니다.`
        ];

        $('view-title').textContent = title;
        $('view-description').textContent = description;
    }

    function renderImpactFilters() {
        $('impact-filters').innerHTML = IMPACTS.map(
            (impact) =>
                `<button class="chip" type="button" data-impact="${impact}" aria-pressed="${impact === state.impact}">${impact}</button>`
        ).join('');
    }

    function stageMarkup(item) {
        if (item.kind === 'doc') {
            return `<div class="doc-stage"><div class="doc-before">${escapeHtml(item.before.text)}</div><div class="doc-after">${escapeHtml(item.after.text)}</div></div><span class="stage-label before">AS-IS</span><span class="stage-label after">TO-BE</span>`;
        }

        return `<img class="stage-after" src="shots/${item.id}-after.jpg" alt="" loading="lazy"><img class="stage-before" src="shots/${item.id}-before.jpg" alt="" loading="lazy"><span class="stage-label before">AS-IS</span><span class="stage-label after">TO-BE</span>`;
    }

    function cardMarkup(item, index) {
        const selected = state.selected.has(item.id);

        return `<article class="lab-card${selected ? ' is-selected' : ''}" data-id="${item.id}" style="--i:${index}">
<button class="card-open" type="button" data-open="${item.id}" aria-label="${escapeHtml(item.title)} 자세히 보기">
<div class="card-stage">${stageMarkup(item)}</div>
<div class="card-body"><p class="card-area">${escapeHtml(areaLabel(item.area))}</p><h2 class="card-title">${escapeHtml(item.title)}</h2>
<p class="card-meta"><span class="tag${item.impact === '높음' ? ' high' : ''}">영향 ${item.impact}</span><span class="tag">작업 ${item.effort}</span>${item.conflict ? '<span class="tag warn">기존 결정과 충돌</span>' : ''}</p></div>
</button>
<label class="card-select"><input type="checkbox" data-select="${item.id}"${selected ? ' checked' : ''}><span>선택</span></label>
</article>`;
    }

    function renderCards() {
        state.visible = ITEMS.filter(matches);
        grid.innerHTML = state.visible.map(cardMarkup).join('');
        $('result-count').textContent = state.visible.length;
        $('empty-state').hidden = state.visible.length > 0;
        grid.querySelectorAll('.card-stage img').forEach((image) => {
            image.addEventListener('error', () => {
                const stage = image.closest('.card-stage');

                if (!stage.querySelector('.stage-missing')) {
                    stage.insertAdjacentHTML(
                        'beforeend',
                        '<p class="stage-missing">미리보기 이미지가 없습니다.<br>capture.py를 실행하세요.</p>'
                    );
                }
            });
        });
    }

    function renderSelectionBar() {
        $('selection-bar').hidden = state.selected.size === 0;
        $('selection-count').textContent = state.selected.size;
    }

    function setSelected(id, on) {
        if (on) {
            state.selected.add(id);
        } else {
            state.selected.delete(id);
        }

        saveSelection();
        renderNav();
        renderSelectionBar();
        const card = grid.querySelector(`[data-id="${id}"]`);

        if (card) {
            card.classList.toggle('is-selected', on);
            card.querySelector('[data-select]').checked = on;
        }

        if (state.view === 'selected' && !on) {
            renderCards();
        }

        if (state.openId === id) {
            $('detail-select').checked = on;
        }
    }

    function render() {
        renderNav();
        renderCards();
        renderSelectionBar();
    }

    function list(values) {
        return `<ul>${values.map((value) => `<li>${escapeHtml(value)}</li>`).join('')}</ul>`;
    }

    function detailMarkup(item) {
        const diffRows = item.diff
            .map(
                ([label, before, after]) =>
                    `<tr><th scope="row">${escapeHtml(label)}</th><td>${escapeHtml(before)}</td><td>${escapeHtml(after)}</td></tr>`
            )
            .join('');

        const refs = item.refs
            .map((key) => REFS[key])
            .map(
                (ref) =>
                    `<li><a href="${ref.url}" target="_blank" rel="noopener noreferrer">${escapeHtml(ref.name)}</a><span>${escapeHtml(ref.note)}</span></li>`
            )
            .join('');

        const files = item.files.map((file) => `<li><code>${escapeHtml(file)}</code></li>`).join('');

        return `<div>
<div class="detail-block"><p class="lead">${escapeHtml(item.summary)}</p></div>
${item.conflict ? `<div class="detail-block conflict"><h3>기존 결정과 충돌</h3><p>${escapeHtml(item.conflict)}</p></div>` : ''}
<div class="detail-block"><h3>AS-IS 문제</h3>${list(item.problem)}</div>
<div class="detail-block"><h3>TO-BE 변경</h3>${list(item.change)}</div>
<div class="detail-block"><h3>차이점</h3><table class="diff-table"><thead><tr><th>구분</th><th>AS-IS</th><th>TO-BE</th></tr></thead><tbody>${diffRows}</tbody></table></div>
</div>
<div>
<div class="detail-block"><h3>참고 레퍼런스</h3><ul class="ref-list">${refs}</ul></div>
<div class="detail-block file-list"><h3>고칠 원본 파일</h3><ul>${files}</ul></div>
<div class="detail-block"><h3>완료 기준</h3>${list(item.done)}</div>
</div>
<div class="detail-block prompt-block"><div class="prompt-head"><h3>이 항목만 요청할 때 프롬프트</h3><button class="text-button" type="button" data-copy-item>복사</button></div><pre class="prompt-pre">${escapeHtml(buildPrompt([item]))}</pre></div>`;
    }

    function itemPrompt(item, number) {
        const lines = [`${number}. [${areaLabel(item.area)}] ${item.title} (redesign-lab id: ${item.id})`];
        lines.push(`- 지금 문제: ${item.problem.join(' ')}`);
        lines.push(`- 바꿀 내용: ${item.change.join(' ')}`);

        if (item.conflict) {
            lines.push(`- 주의(기존 결정과 충돌, 내가 알고 고른 항목): ${item.conflict}`);
        }

        lines.push(`- 차이: ${item.diff.map(([label, before, after]) => `${label} ${before} → ${after}`).join('; ')}`);

        if (item.kind === 'doc') {
            lines.push(
                '- DESIGN.md에서 아래 "변경 전" 문구를 "변경 후" 문구로 바꾼다. 문구가 없으면 알맞은 절에 추가한다.'
            );
            lines.push(`  변경 전:\n${indent(item.before.text)}`);
            lines.push(`  변경 후:\n${indent(item.after.text)}`);
        }

        lines.push(`- 참고: ${item.refs.map((key) => `${REFS[key].name} ${REFS[key].url}`).join(', ')}`);
        lines.push(`- 고칠 원본: ${item.files.join(', ')}`);
        lines.push(`- 완료 기준: ${item.done.join(' ')}`);

        return lines.join('\n');
    }

    function indent(text) {
        return text
            .split('\n')
            .map((line) => `    ${line}`)
            .join('\n');
    }

    function buildPrompt(chosen) {
        const header = [
            `케미존 홈페이지에 리디자인 랩(redesign-lab)에서 고른 변경 ${chosen.length}개만 적용해줘.`,
            '',
            '작업 방식',
            '- CLAUDE.md와 DESIGN.md를 먼저 읽고 그 규칙을 따른다.',
            '- web_build의 HTML은 생성 결과라 직접 고치지 않는다. templates/, content/, scripts/ 생성기, web_build/css/style.css, web_build/js/{app,catalog,catalog-search}.js 원본을 고친 뒤 python scripts/build_site.py로 빌드한다.',
            '- redesign-lab/items.js의 after.css·after.js는 비교용 시안이다. 그대로 붙여 넣지 말고 기존 클래스와 토큰 구조에 맞게 구현한다.',
            '- 항목마다 따로 커밋하고, 아래에 없는 변경은 하지 않는다. 의미 있는 변경은 CHANGELOG.md에 남긴다.',
            '- 끝나면 npm run verify를 통과시키고 1440·390·320px에서 바뀐 화면을 직접 확인한 뒤, 항목별 결과와 확인 방법을 알려준다.',
            '',
            '적용할 변경'
        ].join('\n');

        return [header, ...chosen.map((item, index) => itemPrompt(item, index + 1))].join('\n\n');
    }

    function openDetail(id) {
        const item = ITEMS.find((candidate) => candidate.id === id);
        state.openId = id;
        state.viewport = item.viewport || 'desktop';
        state.mode = item.kind === 'doc' ? 'side' : 'swipe';
        $('detail-area').textContent = areaLabel(item.area);
        $('detail-title').textContent = item.title;
        $('detail-tags').innerHTML =
            `<span class="tag${item.impact === '높음' ? ' high' : ''}">영향 ${item.impact}</span><span class="tag">작업 ${item.effort}</span>`;
        $('detail-select').checked = state.selected.has(id);
        $('detail-content').innerHTML = detailMarkup(item);
        $('replay').hidden = !item.motion;

        if (!detail.open) {
            detail.showModal();
        }

        detail.querySelector('.dialog-body').scrollTop = 0;
        renderCompare();
    }

    function stepDetail(offset) {
        const order = state.visible.length ? state.visible : ITEMS;
        const index = order.findIndex((item) => item.id === state.openId);
        const next = order[(index + offset + order.length) % order.length];
        openDetail(next.id);
    }

    function setSplit(percent) {
        compare.style.setProperty('--split', `${percent}%`);
        $('compare-range').value = percent;
    }

    function paneWidth() {
        return state.mode === 'side' ? (compare.clientWidth - 1) / 2 : compare.clientWidth;
    }

    function renderDocCompare(item) {
        $('pane-before').innerHTML = `<div class="doc-pane">${escapeHtml(item.before.text)}</div>`;
        $('pane-after').innerHTML = `<div class="doc-pane">${escapeHtml(item.after.text)}</div>`;
        const height = Math.max($('pane-before').scrollHeight, $('pane-after').scrollHeight);
        $('pane-before').style.height = `${height}px`;
        $('pane-after').style.height = `${height}px`;
        $('pane-before').style.width = '';
        $('pane-after').style.width = '';
        $('compare-status').textContent = 'DESIGN.md 문구 비교';
    }

    function loadFrame(item, variant, token) {
        return new Promise((resolve) => {
            const pane = $(variant === 'after' ? 'pane-after' : 'pane-before');
            const frame = document.createElement('iframe');
            const width = FRAME_WIDTH[state.viewport];
            frame.title = `${item.title} ${variant === 'after' ? 'TO-BE' : 'AS-IS'}`;
            frame.style.width = `${width}px`;
            frame.style.height = `${item.screenHeight || 900}px`;
            frame.addEventListener('load', async () => {
                if (token !== state.renderToken) {
                    resolve(0);

                    return;
                }

                const doc = frame.contentDocument;
                const result = await globalThis.LabSpecimen.render(doc, item, variant);
                await new Promise((done) => setTimeout(done, 300));
                const height = item.screenHeight || Math.min(doc.documentElement.scrollHeight, 3200);
                frame.style.height = `${height}px`;
                resolve(result.ok ? height : -1);
            });
            frame.src = `/${item.page}`;
            pane.replaceChildren(frame);
        });
    }

    async function renderCompare() {
        const item = ITEMS.find((candidate) => candidate.id === state.openId);
        state.renderToken += 1;
        const token = state.renderToken;
        compare.dataset.mode = state.mode;
        compare.classList.toggle('is-mobile', state.viewport === 'mobile');
        detail
            .querySelectorAll('[data-mode]')
            .forEach((button) => button.classList.toggle('active', button.dataset.mode === state.mode));
        detail.querySelectorAll('[data-viewport]').forEach((button) => {
            button.classList.toggle('active', button.dataset.viewport === state.viewport);
            button.disabled = item.kind === 'doc';
        });

        if (item.kind === 'doc') {
            renderDocCompare(item);

            return;
        }

        $('compare-status').textContent = '실제 페이지를 불러오는 중…';
        const width = FRAME_WIDTH[state.viewport];
        const scale = Math.min(1, paneWidth() / width);

        for (const id of ['pane-before', 'pane-after']) {
            $(id).style.width = `${width * scale}px`;
            $(id).style.height = `${(item.screenHeight || 600) * scale}px`;
        }

        const heights = await Promise.all([loadFrame(item, 'before', token), loadFrame(item, 'after', token)]);

        if (token !== state.renderToken) {
            return;
        }

        if (heights.includes(-1)) {
            $('compare-status').textContent =
                `미리보기 대상(${item.target})을 찾지 못했습니다. 사이트 구조가 바뀌었는지 확인하세요.`;
        } else {
            $('compare-status').textContent =
                `web_build/${item.page.split('?')[0]}의 실제 코드로 그린 화면 · ${width}px${scale < 1 ? ` · ${Math.round(scale * 100)}% 축소` : ''}`;
        }

        const height = Math.max(...heights, 200);
        compare.querySelectorAll('.pane-body').forEach((body) => {
            body.style.height = `${height * scale}px`;
            body.querySelector('iframe').style.transform = `scale(${scale})`;
        });
    }

    async function copyText(text, button) {
        await navigator.clipboard.writeText(text);
        const label = button.textContent;
        button.textContent = '복사됨';
        setTimeout(() => {
            button.textContent = label;
        }, 1500);
    }

    function openPrompt() {
        const chosen = ITEMS.filter((item) => state.selected.has(item.id));
        $('prompt-text').value = buildPrompt(chosen);
        promptDialog.showModal();
    }

    function toggleSidebar(open) {
        $('sidebar').classList.toggle('is-open', open);
        $('sidebar-scrim').classList.toggle('is-open', open);
        $('menu-button').setAttribute('aria-expanded', String(open));
    }

    document.addEventListener('click', (event) => {
        const viewButton = event.target.closest('[data-view]');
        const impactButton = event.target.closest('[data-impact]');
        const openButton = event.target.closest('[data-open]');

        if (viewButton) {
            state.view = viewButton.dataset.view;
            toggleSidebar(false);
            render();
        } else if (impactButton) {
            state.impact = impactButton.dataset.impact;
            renderImpactFilters();
            renderCards();
        } else if (openButton) {
            openDetail(openButton.dataset.open);
        }
    });

    grid.addEventListener('change', (event) => {
        if (event.target.matches('[data-select]')) {
            setSelected(event.target.dataset.select, event.target.checked);
        }
    });

    grid.addEventListener('pointermove', (event) => {
        const stage = event.target.closest('.card-stage');

        if (stage) {
            const box = stage.getBoundingClientRect();
            stage.style.setProperty('--split', `${Math.round(((event.clientX - box.left) / box.width) * 100)}%`);
        }
    });

    grid.addEventListener(
        'pointerleave',
        (event) => {
            if (event.target.matches('.card-stage')) {
                event.target.style.setProperty('--split', '50%');
            }
        },
        true
    );

    $('search-input').addEventListener('input', (event) => {
        state.query = event.target.value.trim().toLowerCase();
        renderCards();
    });

    document.addEventListener('keydown', (event) => {
        if (
            event.key === '/' &&
            document.activeElement.tagName !== 'INPUT' &&
            document.activeElement.tagName !== 'TEXTAREA' &&
            !detail.open
        ) {
            event.preventDefault();
            $('search-input').focus();
        }

        if (detail.open && !promptDialog.open && document.activeElement.id !== 'compare-range') {
            if (event.key === 'ArrowLeft') {
                stepDetail(-1);
            } else if (event.key === 'ArrowRight') {
                stepDetail(1);
            }
        }
    });

    $('detail-select').addEventListener('change', (event) => setSelected(state.openId, event.target.checked));
    $('detail-close').addEventListener('click', () => detail.close());
    $('detail-prev').addEventListener('click', () => stepDetail(-1));
    $('detail-next').addEventListener('click', () => stepDetail(1));
    $('replay').addEventListener('click', renderCompare);
    $('compare-range').addEventListener('input', (event) => setSplit(event.target.value));
    detail.addEventListener('close', () => {
        state.openId = '';
        state.renderToken += 1;
        $('pane-before').replaceChildren();
        $('pane-after').replaceChildren();
    });
    detail.addEventListener('click', (event) => {
        const modeButton = event.target.closest('[data-mode]');
        const viewportButton = event.target.closest('[data-viewport]');

        if (event.target === detail) {
            detail.close();
        } else if (modeButton) {
            state.mode = modeButton.dataset.mode;
            renderCompare();
        } else if (viewportButton) {
            state.viewport = viewportButton.dataset.viewport;
            renderCompare();
        } else if (event.target.matches('[data-copy-item]')) {
            copyText(detail.querySelector('.prompt-pre').textContent, event.target);
        }
    });

    $('open-prompt').addEventListener('click', openPrompt);
    $('clear-selection').addEventListener('click', () => {
        state.selected.clear();
        saveSelection();
        render();
    });
    $('copy-prompt').addEventListener('click', (event) => copyText($('prompt-text').value, event.currentTarget));
    $('prompt-close').addEventListener('click', () => promptDialog.close());
    promptDialog.addEventListener('click', (event) => {
        if (event.target === promptDialog) {
            promptDialog.close();
        }
    });
    $('menu-button').addEventListener('click', () => toggleSidebar(!$('sidebar').classList.contains('is-open')));
    $('sidebar-scrim').addEventListener('click', () => toggleSidebar(false));

    let resizeTimer = 0;
    window.addEventListener('resize', () => {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => {
            if (detail.open) {
                renderCompare();
            }
        }, 200);
    });

    renderImpactFilters();
    render();
})();
