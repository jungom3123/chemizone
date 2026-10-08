"""Local-only content manager. Run: python scripts/admin_server.py"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit, unquote
from datetime import datetime
from bs4 import BeautifulSoup, Comment
import argparse, hashlib, hmac, json, mimetypes, os, re, secrets, shutil, threading, time
import build_blog as blog
import build_product_catalog as catalog
import build_research as research
from site_transaction import project_lock, recover_publication, BuildBusyError

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web_build'
ADMIN = ROOT / 'admin'
LOCK = threading.RLock()
SESSIONS = {}
FAILURES = []
PASSWORD = os.environ.get('CHEMIZONE_ADMIN_PASSWORD', '0000')
ALLOWED_TAGS = set('p br h2 h3 h4 h5 h6 strong b em i u s ul ol li blockquote table thead tbody tfoot tr th td a div span sup sub img hr'.split())


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def clean_html(value):
    soup = BeautifulSoup(value, 'html.parser')
    for wrapper in soup.select('div.table-scroll'):
        wrapper.unwrap()
    for comment in soup.find_all(string=lambda x: isinstance(x, Comment)):
        comment.extract()
    for tag in list(soup.find_all(True)):
        if tag.name is None:
            continue
        if tag.name in {'script', 'style', 'iframe', 'object', 'embed', 'svg', 'math', 'form', 'input', 'button'}:
            tag.decompose()
            continue
        if tag.name not in ALLOWED_TAGS:
            tag.unwrap()
            continue
        attrs = {}
        if tag.name == 'a':
            href = str(tag.get('href', '')).strip()
            if re.match(r'^(https?://|mailto:|#|products\.html\?|blog\.html\?)', href, re.I):
                attrs['href'] = href
        if tag.name == 'img':
            src = str(tag.get('src', ''))
            if src.startswith('https://') or re.fullmatch(r'assets/[\w ./()-]+', src) and '..' not in src:
                attrs = {'src': src, 'alt': str(tag.get('alt', ''))}
            else:
                tag.decompose()
                continue
        if tag.name in {'th', 'td'}:
            for key in ('colspan', 'rowspan'):
                if str(tag.get(key, '')).isdigit() and 1 <= int(tag[key]) <= 30:
                    attrs[key] = tag[key]
            if tag.name == 'th':
                attrs['scope'] = 'col'
        tag.attrs = attrs
    for table in soup.find_all('table'):
        wrapper = soup.new_tag('div', attrs={'class': 'table-scroll', 'tabindex': '0', 'role': 'region', 'aria-label': '표 (좌우로 스크롤)'})
        table.wrap(wrapper)
    return str(soup)


def read_state():
    return {'posts': [json.loads(p.read_text(encoding='utf-8')) for p in sorted(blog.CONTENT.glob('blog-*.json'))],
            'products': catalog.load_products(), 'research': research.load(),
            'researchStages': research.STAGES, 'researchLimits': research.LIMITS, 'revision': revision()}


def revision():
    digest = hashlib.sha256()
    for p in [catalog.SOURCE, research.SOURCE, *sorted(blog.CONTENT.glob('blog-*.json'))]:
        digest.update(p.name.encode())
        digest.update(p.read_bytes())
    return digest.hexdigest()


def text_field(record, key, required=False, limit=2000):
    value = record.get(key, '')
    if value is None and not required:
        value = ''
    if not isinstance(value, str) or len(value) > limit or required and not value.strip():
        raise Problem(f'{key}: 필수 입력 또는 글자 수 제한({limit})을 확인해 주세요.')
    return value.strip()


def tags(value):
    if not isinstance(value, list) or len(value) > 30 or any(not isinstance(x, str) or not x.strip() or len(x) > 80 for x in value):
        raise Problem('태그는 80자 이내, 최대 30개로 입력해 주세요.')
    return list(dict.fromkeys(x.strip() for x in value))


def validate(kind, data, old=None):
    if not isinstance(data, dict):
        raise Problem('입력 형식을 확인해 주세요.')
    item = dict(old or {})
    if kind == 'research':
        item = dict(data, id='research')
        projects = item.get('projects')
        if not isinstance(projects, list):
            raise Problem('개발 부문 목록을 확인해 주세요.')
        item['projects'] = []
        known_ids = {project['id'] for project in old['projects']}
        for project in projects:
            if not isinstance(project, dict):
                raise Problem('개발 부문의 입력 형식을 확인해 주세요.')
            project = dict(project)
            if not project.get('id'):
                project['id'] = 'project-' + secrets.token_hex(6)
            elif project['id'] not in known_ids:
                raise Problem('개발 부문 ID는 변경할 수 없습니다.')
            item['projects'].append(project)
        return research.validate(item)
    if kind == 'posts':
        for key in ['title', 'description', 'category', 'excerpt', 'homeExcerpt', 'publishedAt']:
            item[key] = text_field(data, key, key in {'title', 'description', 'category', 'excerpt', 'publishedAt'})
        for key in ['bodyHtml', 'citationsHtml']:
            item[key] = clean_html(text_field(data, key, key == 'bodyHtml', 200000))
        item['keywords'] = tags(data.get('keywords', []))
        item['draft'] = data.get('draft', False)
        item['relatedProducts'] = data.get('relatedProducts', [])
        if not isinstance(item['relatedProducts'], list) or len(item['relatedProducts']) > 30:
            raise Problem('관련 품목은 최대 30개입니다.')
        for link in item['relatedProducts']:
            if not isinstance(link, dict) or not re.fullmatch(r'products\.html\?category=(cleaner|coating|flame|inorganic|organic|dye)', str(link.get('href', ''))):
                raise Problem('관련 품목의 분류를 확인해 주세요.')
        item['slug'] = old['slug'] if old else 'blog-' + secrets.token_hex(6)
        blog.validate_post(item)
        if not BeautifulSoup(item['bodyHtml'], 'html.parser').get_text(strip=True):
            raise Problem('본문 내용을 입력해 주세요.')
    else:
        for key in ['grade', 'name', 'category', 'chemicalName', 'casNo', 'formula', 'molWeight', 'image']:
            item[key] = text_field(data, key, key in {'grade', 'category'})
        if item['category'] not in catalog.CATEGORIES:
            raise Problem('제품 분류를 선택해 주세요.')
        item['description'] = clean_html(text_field(data, 'description', False, 200000))
        item['specs'] = data.get('specs', {})
        if not isinstance(item['specs'], dict) or len(item['specs']) > 100:
            raise Problem('제품 사양은 최대 100행입니다.')
        for k, v in item['specs'].items():
            if not isinstance(k, str) or not k.strip() or len(k) > 200 or not isinstance(v, str) or len(v) > 5000:
                raise Problem('사양 항목명과 값의 형식을 확인해 주세요.')
        item['tags'] = tags(data.get('tags', []))
        if item['image'] and (Path(item['image']).name != item['image'] or '/' in item['image'] or '\\' in item['image'] or not (WEB / 'assets/catalog_image' / item['image']).is_file()):
            raise Problem('사용 가능한 제품 이미지 파일을 선택해 주세요.')
        item['hasStructure'] = bool(item['image'])
        item['recordType'] = 'product'
        item['id'] = old['id'] if old else 'product-' + secrets.token_hex(6)
    return item


def mutate(kind, identifier, payload, delete=False):
    with LOCK, project_lock(ROOT):
        recover_publication(ROOT)
        if payload.get('revision') != revision():
            raise Problem('다른 창에서 내용이 변경되었습니다. 목록을 새로 불러온 후 다시 편집해 주세요.', 409)
        state = read_state()
        key = 'slug' if kind == 'posts' else 'id'
        if kind == 'research':
            if delete or identifier != 'research':
                raise Problem('연구개발 페이지는 수정만 할 수 있습니다.')
            old = state['research']
        else:
            old = next((x for x in state[kind] if x[key] == identifier), None)
        if identifier and not old:
            raise Problem('항목을 찾을 수 없습니다.', 404)
        item = None if delete else validate(kind, payload.get('item'), old)
        backup = ROOT / 'production_artifacts/admin-backups' / (datetime.now().strftime('%Y%m%d-%H%M%S-') + secrets.token_hex(4))
        backup.mkdir(parents=True)
        for folder in ('content', 'web_build'):
            shutil.copytree(ROOT / folder, backup / folder)
        try:
            if kind == 'research':
                research.SOURCE.write_text(json.dumps(item, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            elif kind == 'posts':
                if delete:
                    (blog.CONTENT / (identifier + '.json')).unlink()
                else:
                    (blog.CONTENT / (item['slug'] + '.json')).write_text(json.dumps(item, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            else:
                records = [item if x['id'] == identifier and not delete else x for x in state['products'] if not (delete and x['id'] == identifier)]
                if not identifier:
                    records.append(item)
                catalog.SOURCE.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            blog.build()
        except Exception:
            for folder in ('content', 'web_build'):
                target = (ROOT / folder).resolve()
                assert target.parent == ROOT.resolve() and folder in ('content', 'web_build')
                shutil.rmtree(target)
                shutil.copytree(backup / folder, target)
            raise
        return {'item': item, 'revision': revision(), 'message': '삭제했습니다.' if delete else '저장하고 사이트에 반영했습니다.'}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        super().end_headers()

    def respond(self, data, status=200, cookie=None):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get('Cookie', ''))
        except Exception:
            return None, None
        token = cookies['cz_session'].value if 'cz_session' in cookies else ''
        session = SESSIONS.get(token)
        if session and session['expires'] > time.time():
            return token, session
        SESSIONS.pop(token, None)
        return None, None

    def guard_host(self):
        port = self.server.server_port
        if self.headers.get('Host') not in {f'127.0.0.1:{port}', f'localhost:{port}'}:
            raise Problem('허용되지 않은 접속 주소입니다.', 403)

    def do_GET(self):
        try:
            self.guard_host()
            path = unquote(urlsplit(self.path).path)
            if path.startswith('/api/'):
                _, session = self.session()
                if not session:
                    raise Problem('로그인이 필요합니다.', 401)
                if path == '/api/session':
                    return self.respond({'csrf': session['csrf'], 'username': 'admin'})
                if path == '/api/content':
                    with LOCK:
                        state = read_state()
                        state['images'] = sorted(p.name for p in (WEB / 'assets/catalog_image').glob('*') if p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'})
                        return self.respond(state)
                raise Problem('경로를 찾을 수 없습니다.', 404)
            if path in {'/admin', '/admin/'}:
                target = ADMIN / 'index.html'
            elif path in {'/admin/admin.js', '/admin/admin.css'}:
                target = ADMIN / path.rsplit('/', 1)[1]
            else:
                target = (WEB / (path.lstrip('/') or 'index.html')).resolve()
                if not target.is_relative_to(WEB.resolve()):
                    raise Problem('경로를 찾을 수 없습니다.', 404)
            if not target.is_file():
                raise Problem('경로를 찾을 수 없습니다.', 404)
            with LOCK:
                body = target.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', (mimetypes.guess_type(target)[0] or 'application/octet-stream') + ('; charset=utf-8' if target.suffix in {'.html', '.css', '.js', '.txt', '.md'} else ''))
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except BuildBusyError as error:
            self.respond({'error': str(error)}, 409)
        except Problem as error:
            self.respond({'error': str(error)}, error.status)

    def do_HEAD(self):
        self.send_error(405)

    def do_POST(self):
        try:
            self.guard_host()
            expected = 'http://' + self.headers['Host']
            if self.headers.get('Origin') != expected:
                raise Problem('동일한 관리 화면에서 요청해 주세요.', 403)
            if self.headers.get_content_type() != 'application/json':
                raise Problem('JSON 요청만 허용됩니다.', 415)
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 500000:
                raise Problem('입력 크기 제한을 초과했습니다.', 413)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise Problem('잘못된 입력 형식입니다.')
            path = urlsplit(self.path).path
            if path == '/api/login':
                with LOCK:
                    FAILURES[:] = [t for t in FAILURES if t > time.time() - 60]
                    if len(FAILURES) >= 10:
                        raise Problem('로그인 시도가 많습니다. 1분 후 다시 시도해 주세요.', 429)
                    if payload.get('username') != 'admin' or not isinstance(payload.get('password'), str) or not hmac.compare_digest(payload['password'].encode(), PASSWORD.encode()):
                        FAILURES.append(time.time())
                        raise Problem('아이디 또는 비밀번호가 올바르지 않습니다.', 401)
                    old_token, _ = self.session()
                    SESSIONS.pop(old_token, None)
                    token = secrets.token_urlsafe(32)
                    session = {'csrf': secrets.token_urlsafe(32), 'expires': time.time() + 8 * 3600}
                    SESSIONS[token] = session
                return self.respond({'csrf': session['csrf']}, cookie=f'cz_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800')
            token, session = self.session()
            if not session:
                raise Problem('로그인이 만료되었습니다. 다시 로그인해 주세요.', 401)
            if not hmac.compare_digest(self.headers.get('X-CSRF-Token', ''), session['csrf']):
                raise Problem('인증 토큰을 확인해 주세요.', 403)
            if path == '/api/logout':
                SESSIONS.pop(token, None)
                return self.respond({'ok': True}, cookie='cz_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
            if path == '/api/sanitize':
                return self.respond({'html': clean_html(text_field(payload, 'html', limit=200000))})
            match = re.fullmatch(r'/api/(posts|products|research)/(save|delete)', path)
            if not match:
                raise Problem('경로를 찾을 수 없습니다.', 404)
            kind, action = match.groups()
            identifier = payload.get('id', '')
            if not isinstance(identifier, str) or len(identifier) > 200 or identifier and not re.fullmatch(r'[\w()-]+', identifier):
                raise Problem('잘못된 항목 ID입니다.')
            if action == 'delete' and not identifier:
                raise Problem('삭제할 항목이 필요합니다.')
            return self.respond(mutate(kind, identifier, payload, action == 'delete'))
        except BuildBusyError as error:
            self.respond({'error': str(error)}, 409)
        except Problem as error:
            self.respond({'error': str(error)}, error.status)
        except (ValueError, TypeError, KeyError) as error:
            self.respond({'error': '입력값을 확인해 주세요. ' + str(error)}, 400)
        except Exception:
            import traceback
            traceback.print_exc()
            self.respond({'error': '저장 중 오류가 발생했습니다. 이전 내용을 복구했습니다. 서버 기록을 확인해 주세요.'}, 500)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--open', action='store_true', help='Open the manager in your default browser')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'Chemizone manager: http://127.0.0.1:{args.port}/admin', flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(f'http://127.0.0.1:{args.port}/admin')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
