'use strict';

const $ = (id) => document.getElementById(id);

const esc = (v) =>
    String(v ?? '').replace(
        /[&<>"']/g,
        (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]
    );

const categories = {
    cleaner: '산업용 세척제 및 방청제',
    coating: '비철금속 내식·친수 도료',
    flame: '난연제 및 방염제',
    inorganic: '무기안료',
    organic: '유기안료',
    dye: '염료'
};

let csrf = '',
    state = { posts: [], products: [], images: [] },
    kind = 'posts',
    current = null,
    dirty = false,
    busy = false;

function message(text, error = false) {
    $('status').textContent = text;
    $('status').classList.toggle('error', error);
}

function markDirty() {
    dirty = true;
    $('dirty-state').textContent = '저장하지 않은 변경 사항';
}

async function mayLeave() {
    if (!dirty) return true;

    return new Promise((resolve) => {
        const dialog = $('discard-dialog');
        dialog.returnValue = 'cancel';
        dialog.addEventListener('close', () => resolve(dialog.returnValue === 'discard'), { once: true });
        dialog.showModal();
    });
}

async function api(path, data) {
    const response = await fetch('/api/' + path, {
        method: data ? 'POST' : 'GET',
        headers: data ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {},
        body: data ? JSON.stringify(data) : undefined
    });

    const result = await response.json();

    if (!response.ok) {
        if (response.status === 401 && path !== 'login') {
            $('login-panel').hidden = false;
            $('workspace').hidden = true;
            $('logout').hidden = true;
        }

        throw new Error(result.error || '요청을 처리하지 못했습니다.');
    }

    return result;
}

function lock(value) {
    busy = value;
    document.querySelectorAll('button, input, textarea, select').forEach((b) => (b.disabled = value));
    document.querySelectorAll('.rich').forEach((e) => (e.contentEditable = String(!value)));
}

async function refresh() {
    state = await api('content');
    renderList();
}

function showWorkspace() {
    $('login-panel').hidden = true;
    $('workspace').hidden = false;
    $('logout').hidden = false;
}

$('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const credentials = Object.fromEntries(new FormData(e.target));
    lock(true);

    try {
        const result = await api('login', credentials);
        csrf = result.csrf;
        await refresh();
        showWorkspace();
        e.target.reset();
        message('로그인했습니다. 관리할 콘텐츠를 선택하세요.');
    } catch (error) {
        message(error.message, true);
    } finally {
        lock(false);
    }
});

$('logout').onclick = async () => {
    if (!(await mayLeave())) return;

    try {
        await api('logout', {});
        dirty = false;
        current = null;
        $('fields').innerHTML = '';
        $('editor-form').hidden = true;
        $('empty-editor').hidden = false;
        $('workspace').hidden = true;
        $('login-panel').hidden = false;
        $('logout').hidden = true;
        message('로그아웃했습니다.');
    } catch (error) {
        message(error.message, true);
    }
};

function options(selected) {
    return Object.entries(categories)
        .map(([k, v]) => `<option value="${k}" ${k === selected ? 'selected' : ''}>${v}</option>`)
        .join('');
}

function input(key, label, value = '', required = false, type = 'text', wide = false) {
    return `<label class="${wide ? 'wide' : ''}">${label}${required ? ' *' : ''}<input id="f-${key}" value="${esc(value)}" type="${type}" ${required ? 'required' : ''} maxlength="2000"></label>`;
}

function area(key, label, value = '', required = false) {
    return `<label class="wide">${label}${required ? ' *' : ''}<textarea id="f-${key}" ${required ? 'required' : ''} maxlength="2000">${esc(value)}</textarea></label>`;
}

function rich(key, label) {
    return `<div class="wide"><p class="rich-label">${label}</p><div class="toolbar" data-editor="${key}"><button type="button" data-command="bold">굵게</button><button type="button" data-command="italic">기울임</button><button type="button" data-command="formatBlock" data-value="h2">제목</button><button type="button" data-command="formatBlock" data-value="p">문단</button><button type="button" data-command="insertUnorderedList">목록</button><button type="button" data-command="formatBlock" data-value="blockquote">인용</button><button type="button" data-command="table">표 추가</button><button type="button" data-command="link">링크</button><button type="button" data-command="source">HTML 편집</button></div><div id="rich-${key}" class="rich" role="textbox" aria-label="${label}" aria-multiline="true" contenteditable="true"></div><textarea id="source-${key}" class="html-source" aria-label="${label} HTML" hidden></textarea><p class="hint">일반 문서처럼 입력할 수 있습니다. 제목·표·목록은 사이트의 공통 서식으로 표시됩니다.</p></div>`;
}

function renderList() {
    $('search').closest('label').hidden = kind === 'research';

    if (kind === 'research') {
        $('count').textContent = `개발 부문 ${state.research.projects.length}개`;
        $('items').innerHTML =
            '<button type="button" class="item selected" data-id="research">연구개발 페이지<small>소개 문구 · 개발 부문 · 진행 단계</small></button>';

        return;
    }

    const query = $('search').value.trim().toLowerCase();

    const list = state[kind].filter((x) =>
        [x.title, x.grade, x.name, x.category, ...(x.tags || x.keywords || [])].join(' ').toLowerCase().includes(query)
    );

    $('count').textContent =
        `${kind === 'posts' ? '블로그 글' : '제품'} ${list.length}개 / 전체 ${state[kind].length}개`;
    $('items').innerHTML =
        list
            .map(
                (x) =>
                    `<button type="button" class="item ${current && (current.slug || current.id) === (x.slug || x.id) ? 'selected' : ''}" data-id="${esc(x.slug || x.id)}">${esc(x.title || x.grade)}<small>${esc(categories[x.category] || x.category)}${kind === 'posts' ? ' · ' + (x.draft ? '초안' : '공개') : ''}</small><small>${esc((x.keywords || x.tags || []).map((t) => '#' + t).join(' '))}</small></button>`
            )
            .join('') || '<p class="muted">검색 결과가 없습니다.</p>';
}

$('items').onclick = async (e) => {
    const b = e.target.closest('[data-id]');

    if (b && (await mayLeave()))
        openEditor(kind === 'research' ? state.research : state[kind].find((x) => (x.slug || x.id) === b.dataset.id));
};

$('search').oninput = renderList;

for (const name of ['posts', 'products', 'research'])
    $('tab-' + name).onclick = async () => {
        if (busy || !(await mayLeave())) return;
        kind = name;
        current = null;
        dirty = false;
        $('search').value = '';
        $('editor-form').hidden = true;
        $('empty-editor').hidden = false;

        for (const k of ['posts', 'products', 'research'])
            $('tab-' + k).setAttribute('aria-pressed', String(k === kind));
        $('new-item').hidden = kind === 'research';
        $('new-item').textContent = kind === 'posts' ? '새 글 작성' : '새 제품 등록';
        renderList();

        if (kind === 'research') openEditor(state.research);
    };

$('new-item').onclick = async () => {
    if (await mayLeave()) openEditor(null);
};

$('reload').onclick = async () => {
    if (!(await mayLeave())) return;

    try {
        await refresh();
        current = null;
        dirty = false;
        $('editor-form').hidden = true;
        $('empty-editor').hidden = false;

        if (kind === 'research') openEditor(state.research);
        message('최신 목록을 불러왔습니다.');
    } catch (error) {
        message(error.message, true);
    }
};

function row(type, left = '', right = '') {
    const div = document.createElement('div');
    div.className = 'repeat-row';
    div.innerHTML = `<input aria-label="${type === 'specs' ? '사양 항목' : '관련 품목 이름'}" placeholder="${type === 'specs' ? '예: 외관' : '예: APP'}" value="${esc(left)}">${type === 'specs' ? `<input aria-label="사양 값" placeholder="예: 백색 분말" value="${esc(right)}">` : `<select aria-label="관련 품목 분류">${options(right || 'flame')}</select>`}<button type="button" aria-label="행 삭제">삭제</button>`;
    div.querySelector('button').onclick = () => {
        div.remove();
        markDirty();
    };

    $(type + '-rows').append(div);
}

function openEditor(item) {
    if (kind === 'research') {
        openResearchEditor(item || state.research);

        return;
    }

    current = item ? structuredClone(item) : null;
    const p = current || {};
    dirty = false;
    $('editor-form').hidden = false;
    $('empty-editor').hidden = true;
    $('dirty-state').textContent = '';
    $('editor-title').textContent =
        kind === 'posts' ? (item ? '블로그 글 수정' : '새 글 작성') : item ? '제품 수정' : '새 제품 등록';
    let html = '<div class="field-grid">';

    if (kind === 'posts') {
        html +=
            input('title', '글 제목', p.title, true, 'text', true) +
            input('category', '분류', p.category, true) +
            input('publishedAt', '등록일', (p.publishedAt || new Date().toISOString()).slice(0, 10), true, 'date');
        html +=
            area('description', '검색 설명', p.description, true) +
            area('excerpt', '목록 요약', p.excerpt, true) +
            area('homeExcerpt', '홈 요약 (비우면 목록 요약 사용)', p.homeExcerpt);
        html += input('keywords', '태그 (쉼표로 구분)', (p.keywords || []).join(', '), false, 'text', true);
        html +=
            '<label class="wide"><input id="f-draft" type="checkbox" ' +
            (p.draft ? 'checked' : '') +
            '>초안으로 보관 (공개 사이트에서 숨김)</label>';
        html += rich('bodyHtml', '글 본문') + rich('citationsHtml', '참고 자료');
        html +=
            '</div><div class="repeat-block"><h3>관련 취급 품목</h3><div id="related-rows"></div><button type="button" id="add-related">관련 품목 추가</button></div>';
    } else {
        html +=
            input('grade', '제품명 / 등급', p.grade, true) +
            `<label>분류 *<select id="f-category">${options(p.category || 'flame')}</select></label>`;
        html +=
            input('name', '제품 설명명', p.name, false, 'text', true) +
            input('tags', '태그 (쉼표로 구분)', (p.tags || []).join(', '), false, 'text', true);

        for (const [key, label] of [
            ['chemicalName', '화학명'],
            ['casNo', 'CAS No.'],
            ['formula', '분자식'],
            ['molWeight', '분자량']
        ])
            html += input(key, label, p[key]);
        html += `<label class="wide">제품 구조식 / 색상 이미지<select id="f-image"><option value="">사용 안 함</option>${state.images.map((x) => `<option value="${esc(x)}" ${x === (p.image || (p.hasStructure ? p.id + '.png' : '')) ? 'selected' : ''}>${esc(x)}</option>`).join('')}</select></label>`;
        html +=
            rich('description', '제품 소개') +
            '</div><div class="repeat-block"><h3>제품 세부 사양</h3><div id="specs-rows"></div><button type="button" id="add-spec">사양 행 추가</button></div>';
    }

    $('fields').innerHTML = html;

    for (const key of kind === 'posts' ? ['bodyHtml', 'citationsHtml'] : ['description']) {
        $('rich-' + key).innerHTML = p[key] || '';
        $('rich-' + key).addEventListener('paste', (e) => {
            e.preventDefault();
            document.execCommand('insertText', false, e.clipboardData.getData('text/plain'));
            markDirty();
        });
        $('rich-' + key).addEventListener('drop', (e) => e.preventDefault());
    }

    if (kind === 'posts') {
        for (const link of p.relatedProducts || [])
            row('related', link.label, new URLSearchParams(link.href.split('?')[1]).get('category'));
        $('add-related').onclick = () => {
            row('related');
            markDirty();
        };
    } else {
        for (const [k, v] of Object.entries(p.specs || {})) row('specs', k, v);
        $('add-spec').onclick = () => {
            row('specs');
            markDirty();
        };
    }

    $('delete').hidden = !item;
    $('preview').hidden = !item || (kind === 'posts' && p.draft);
    $('preview').href =
        kind === 'posts'
            ? '/' + p.slug + '.html'
            : '/products.html?category=' + p.category + '&product=' + encodeURIComponent(p.id);
    renderList();
}

function researchProject(project = {}) {
    const card = document.createElement('section');
    card.className = 'research-project-editor';
    card.dataset.id = project.id || '';
    card.innerHTML = `<div class="research-project-tools"><h3>개발 부문 <span class="research-project-number"></span></h3><div class="actions"><button type="button" data-move="up" aria-label="개발 부문 위로 이동">위로</button><button type="button" data-move="down" aria-label="개발 부문 아래로 이동">아래로</button><button type="button" class="danger" data-remove>부문 삭제</button></div></div><div class="field-grid"><label>개발 부문명 *<input data-field="name" required maxlength="80" value="${esc(project.name || '')}"></label><label>개발 단계 *<select data-field="stage">${state.researchStages.map((label, index) => `<option value="${index + 1}" ${index + 1 === (project.stage || 1) ? 'selected' : ''}>${String(index + 1).padStart(2, '0')} ${esc(label)}</option>`).join('')}</select></label><label class="wide">개발 부문 설명 *<textarea data-field="description" required maxlength="6000">${esc(project.description || '')}</textarea><span class="hint">빈 줄로 문단을 나눕니다. 단계 배지와 파이프라인은 자동 갱신됩니다. 설명에 적은 단계는 함께 수정해 주세요.</span></label></div>`;
    card.onclick = (e) => {
        const button = e.target.closest('button');

        if (!button) return;

        if (button.hasAttribute('data-remove')) card.remove();
        else if (button.dataset.move === 'up' && card.previousElementSibling) card.previousElementSibling.before(card);
        else if (button.dataset.move === 'down' && card.nextElementSibling) card.nextElementSibling.after(card);
        else return;
        numberResearchProjects();
        markDirty();
    };

    $('research-projects').append(card);
    numberResearchProjects();
}

function numberResearchProjects() {
    [...$('research-projects').children].forEach(
        (card, i) => (card.querySelector('.research-project-number').textContent = i + 1)
    );
}

function openResearchEditor(item) {
    current = structuredClone(item);
    dirty = false;
    $('editor-form').hidden = false;
    $('empty-editor').hidden = true;
    $('dirty-state').textContent = '';
    $('editor-title').textContent = '연구개발 페이지 수정';
    const p = current;

    let html =
        '<p class="muted">저장하면 본문, 단계 배지, PC·모바일 파이프라인과 검색용 문서가 함께 갱신됩니다.</p><h3>페이지 소개</h3><div class="field-grid">';

    html += input('title', '페이지 제목', p.title, true) + input('eyebrow', '상단 영문 문구', p.eyebrow);
    html +=
        area('intro', '페이지 소개 문구 (비우면 숨김)', p.intro) +
        area('description', '검색 설명', p.description, true);
    html += input('pipelineTitle', '파이프라인 제목 (비우면 숨김)', p.pipelineTitle, false, 'text', true);
    html += '</div><h3>개발 부문 소개</h3><div class="field-grid">';
    html += input('projectsEyebrow', '개발 부문 영문 문구', p.projectsEyebrow, false, 'text', true);
    html +=
        area('projectsTitle', '개발 부문 제목 (줄바꿈 가능, 비우면 숨김)', p.projectsTitle) +
        area('projectsIntro', '개발 부문 소개 문구 (비우면 숨김)', p.projectsIntro);
    html +=
        '</div><div id="research-projects"></div><button type="button" id="add-research-project">개발 부문 추가</button><p class="hint">최대 12개. 추가·삭제·순서 변경은 저장 후 반영됩니다. 전체 부문을 삭제하면 빈 목록 안내가 표시됩니다.</p><h3>개발 협력 문의 안내</h3><div class="field-grid">';
    html +=
        input('contactTitle', '문의 영역 제목', p.contactTitle, true, 'text', true) +
        area('contactDescription', '문의 안내 문구', p.contactDescription, true) +
        input('contactButton', '문의 버튼 문구', p.contactButton, true, 'text', true);
    html += '</div><p class="hint">문의 버튼은 개발 협력 유형이 선택된 고객 문의 페이지로 연결됩니다.</p>';
    $('fields').innerHTML = html;

    for (const [key, limit] of Object.entries(state.researchLimits)) $('f-' + key).maxLength = limit;

    for (const project of p.projects) researchProject(project);
    $('add-research-project').onclick = () => {
        if ($('research-projects').children.length >= 12) {
            message('개발 부문은 최대 12개까지 등록할 수 있습니다.', true);

            return;
        }

        researchProject();
        markDirty();
    };

    $('delete').hidden = true;
    $('preview').hidden = false;
    $('preview').href = '/rnd.html';
    renderList();
}

function htmlValue(key) {
    return $('source-' + key).hidden ? $('rich-' + key).innerHTML : $('source-' + key).value;
}

// Source HTML is not inserted into the DOM until the server has sanitized it.
$('fields').addEventListener('mousedown', (e) => {
    if (e.target.closest('[data-command]')) e.preventDefault();
});

$('fields').addEventListener('click', async (e) => {
    const button = e.target.closest('[data-command]');

    if (!button) return;

    const key = button.closest('[data-editor]').dataset.editor,
        edit = $('rich-' + key),
        source = $('source-' + key),
        command = button.dataset.command;

    if (command === 'source') {
        if (source.hidden) {
            source.value = edit.innerHTML;
            source.hidden = false;
            edit.hidden = true;
            button.textContent = '서식 편집으로 돌아가기';
        } else {
            lock(true);

            try {
                const result = await api('sanitize', { html: source.value });
                edit.innerHTML = result.html;
                source.hidden = true;
                edit.hidden = false;
                button.textContent = 'HTML 편집';
            } catch (error) {
                message(error.message, true);
            } finally {
                lock(false);
            }
        }

        return;
    }

    if (!source.hidden) {
        message('HTML 편집 내용을 저장한 뒤 서식 도구를 사용해 주세요.');

        return;
    }

    edit.focus();

    if (command === 'table')
        document.execCommand(
            'insertHTML',
            false,
            '<table><thead><tr><th>항목</th><th>내용</th></tr></thead><tbody><tr><td>항목 입력</td><td>내용 입력</td></tr></tbody></table><p><br></p>'
        );
    else if (command === 'link') {
        const selection = window.getSelection();
        const range = selection.rangeCount ? selection.getRangeAt(0).cloneRange() : null;

        const url = await new Promise((resolve) => {
            const dialog = $('link-dialog');
            $('link-url').value = '';
            dialog.returnValue = 'cancel';
            dialog.addEventListener(
                'close',
                () => resolve(dialog.returnValue === 'insert' ? $('link-url').value : ''),
                { once: true }
            );
            dialog.showModal();
        });

        edit.focus();

        if (range) {
            selection.removeAllRanges();
            selection.addRange(range);
        }

        if (url && /^https?:\/\//i.test(url)) document.execCommand('createLink', false, url);
    } else document.execCommand(command, false, button.dataset.value || null);
    markDirty();
});

$('editor-form').addEventListener('input', markDirty);

$('editor-form').addEventListener('change', markDirty);

function collect() {
    const item = {};

    for (const el of $('fields').querySelectorAll('[id^="f-"]'))
        item[el.id.slice(2)] = el.type === 'checkbox' ? el.checked : el.value;

    if (kind === 'research') {
        item.id = 'research';
        item.projects = [...$('research-projects').children].map((card) => ({
            id: card.dataset.id,
            name: card.querySelector('[data-field="name"]').value,
            stage: Number(card.querySelector('[data-field="stage"]').value),
            description: card.querySelector('[data-field="description"]').value
        }));

        return item;
    }

    const key = kind === 'posts' ? 'keywords' : 'tags';
    item[key] = [
        ...new Set(
            item[key]
                .split(',')
                .map((t) => t.trim())
                .filter(Boolean)
        )
    ];

    if (kind === 'posts') {
        if (current && current.publishedAt.slice(0, 10) === item.publishedAt) item.publishedAt = current.publishedAt;
        item.bodyHtml = htmlValue('bodyHtml');
        item.citationsHtml = htmlValue('citationsHtml');
        item.relatedProducts = [...$('related-rows').children].map((r) => ({
            label: r.querySelector('input').value.trim(),
            href: 'products.html?category=' + r.querySelector('select').value
        }));
    } else {
        item.description = htmlValue('description');
        item.specs = {};

        for (const r of $('specs-rows').children) {
            const [k, v] = [...r.querySelectorAll('input')].map((x) => x.value.trim());

            if (!k) throw new Error('사양 항목명을 입력하거나 빈 행을 삭제해 주세요.');

            if (Object.hasOwn(item.specs, k)) throw new Error('중복된 사양 항목명입니다: ' + k);
            Object.defineProperty(item.specs, k, { value: v, enumerable: true, configurable: true });
        }
    }

    return item;
}

$('editor-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    if (busy) return;
    lock(true);
    message('저장하고 사이트를 갱신하고 있습니다…');

    try {
        const result = await api(kind + '/save', {
            id: current?.slug || current?.id || '',
            item: collect(),
            revision: state.revision
        });

        dirty = false;
        await refresh();
        openEditor(result.item);
        message(result.message);
    } catch (error) {
        message(error.message, true);
    } finally {
        lock(false);
    }
});

$('delete').onclick = () => {
    $('delete-name').textContent = current.title || current.grade;
    $('delete-dialog').showModal();
};

$('cancel-delete').onclick = () => $('delete-dialog').close();

$('confirm-delete').onclick = async () => {
    lock(true);

    try {
        const result = await api(kind + '/delete', { id: current.slug || current.id, revision: state.revision });
        dirty = false;
        current = null;
        await refresh();
        $('editor-form').hidden = true;
        $('empty-editor').hidden = false;
        $('delete-dialog').close();
        message(result.message);
    } catch (error) {
        $('delete-dialog').close();
        message(error.message, true);
    } finally {
        lock(false);
    }
};

window.addEventListener('beforeunload', (e) => {
    if (dirty || busy) {
        e.preventDefault();
        e.returnValue = '';
    }
});

(async () => {
    try {
        const result = await api('session');
        csrf = result.csrf;
        await refresh();
        showWorkspace();
    } catch (error) {
        if (error.message !== '로그인이 필요합니다.') message(error.message, true);
    }
})();
