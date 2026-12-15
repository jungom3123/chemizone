"""Authorless technical-blog publishing. Sources: content/blog/*.json.
Create a draft: python scripts/build_blog.py new blog-your-topic --title "Title"
Publish sources: python scripts/build_blog.py build
"""
from pathlib import Path
from string import Template
from datetime import datetime,date
from urllib.parse import urljoin, quote
from html import escape
from bs4 import BeautifulSoup
import argparse,json,re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web_build'
CONTENT=ROOT/'content/blog'
SCHEMA=CONTENT/'post.schema.json'
TEMPLATE=ROOT/'templates/blog-post.html'


def validate_post(post):
    schema=json.loads(SCHEMA.read_text(encoding='utf-8'))
    if not isinstance(post,dict): raise ValueError('Post must be an object')
    extra=set(post)-set(schema['properties'])
    missing=set(schema['required'])-set(post)
    if extra or missing: raise ValueError(f'Unsupported fields: {sorted(extra)}; missing fields: {sorted(missing)}')
    for key,rule in schema['properties'].items():
        expected={'string':str,'boolean':bool,'array':list}[rule['type']]
        if not isinstance(post[key],expected):raise ValueError(f'{key}: expected {rule["type"]}')
    if not re.fullmatch(r'blog-[a-z0-9]+(?:-[a-z0-9]+)*',post['slug']):raise ValueError('Invalid blog slug')
    datetime.fromisoformat(post['publishedAt'])
    if re.search(r'(?:background_catalog|production_artifacts|web_build)[/\\]|file://|(?<![A-Za-z])[A-Za-z]:[/\\]',post['citationsHtml']):
        raise ValueError('Citations must use public source names or URLs, not internal file locations')
    if not all(isinstance(x,str) for x in post['keywords']):raise ValueError('Keywords must be strings')
    validate_footnotes(post)
    for related in post['relatedProducts']:
        if not isinstance(related,dict) or set(related)!={'label','href'}:raise ValueError('Related product allows label and href only')
        if not all(isinstance(v,str) and v.strip() for v in related.values()):raise ValueError('Empty related product')
        if not related['href'].startswith('products.html?category='):raise ValueError('Related link must point to the local catalog')
    if not post['draft']:
        for key in ['title','description','category','excerpt','bodyHtml']:
            if not post[key].strip():raise ValueError(f'{key} is required before publishing')
    return post


def validate_footnotes(post):
    """External sources appear in the body only as <sup><a href="#source-N">N</a></sup>, N being the Nth item of the
    citations list, which must carry the public URL. Photo credits in figcaption are exempt."""
    sources=BeautifulSoup(post['citationsHtml'],'html.parser').select('ol > li')
    expected=1
    for link in BeautifulSoup(post['bodyHtml'],'html.parser').find_all('a',href=True):
        if link.find_parent('figcaption'):continue
        href=link['href'].strip()
        if re.match(r'(?i)https?:|//',href):
            raise ValueError(f'{post["slug"]}: cite external sources as footnotes, not body links: {href}')
        match=re.fullmatch(r'#source-(\d+)',href)
        if not match:continue
        number=int(match[1])
        if link.parent.name!='sup' or link.get_text(strip=True)!=str(number):
            raise ValueError(f'{post["slug"]}: footnote {number} must be <sup><a href="#source-{number}">{number}</a></sup>')
        if not 0<number<=len(sources) or not sources[number-1].find('a',href=re.compile(r'^https?://')):
            raise ValueError(f'{post["slug"]}: footnote {number} needs citation item {number} with a public URL link')
        if number>expected:raise ValueError(f'{post["slug"]}: footnote {number} is used before footnote {expected}')
        if number==expected:expected+=1


def save_draft(slug,title,published_at):
    post={
        'slug':slug,'draft':True,'title':title,'description':'','keywords':[],
        'publishedAt':published_at,'category':'','excerpt':'','homeExcerpt':'',
        'bodyHtml':'','citationsHtml':'','relatedProducts':[]
    }
    validate_post(post)
    path=CONTENT/(slug+'.json')
    with path.open('x',encoding='utf-8') as stream:
        stream.write(json.dumps(post,ensure_ascii=False,indent=2)+'\n')
    return path


def korean_date(value):
    day=date.fromisoformat(value[:10])
    return f'{day.year}년 {day.month}월 {day.day}일'


def render_post(post,origin,template=None):
    url=urljoin(origin+'/',post['slug']+'.html')
    structured={
        '@context':'https://schema.org','@type':'BlogPosting',
        'headline':post['title'],'description':post['description'],
        'datePublished':post['publishedAt'],'articleSection':post['category'],'inLanguage':'ko',
        'mainEntityOfPage':{'@type':'WebPage','@id':url}
    }
    related=''.join('<li class="widget-post-item"><a href="'+escape(item['href'],quote=True)+'"><span class="widget-post-title">'+escape(item['label'])+'</span></a></li>' for item in post['relatedProducts'])
    rendered=Template((template or TEMPLATE).read_text(encoding='utf-8')).substitute(
        title=escape(post['title']),description=escape(post['description'],quote=True),
        keywords=escape(', '.join(post['keywords']),quote=True),canonical=escape(url,quote=True),
        slug=post['slug'],category=escape(post['category']),published_at=escape(post['publishedAt'],quote=True),
        date_label=korean_date(post['publishedAt']),body_html=post['bodyHtml'],citations_html=post['citationsHtml'],
        related_products=related,structured_data=json.dumps(structured,ensure_ascii=False,indent=2).replace('<','\\u003c')
    )
    soup=BeautifulSoup(rendered,'html.parser')
    soup.select_one('.post-header').append(BeautifulSoup(tag_links(post),'html.parser'))
    summary = soup.new_tag('p', attrs={'class': 'post-summary'})
    summary.string = post['excerpt']
    soup.select_one('.post-header .blog-meta').insert_before(summary)
    headings = soup.select('.post-content h2')
    if headings:
        toc = soup.new_tag('nav', attrs={'class': 'post-toc', 'aria-label': '글 목차'})
        title = soup.new_tag('h2'); title.string = '이 글에서'; toc.append(title)
        links = soup.new_tag('ol')
        used_ids = {node['id'] for node in soup.select('[id]')}
        for index, heading in enumerate(headings, 1):
            if not heading.get('id'):
                identifier = f'article-section-{index}'
                while identifier in used_ids: identifier += '-section'
                heading['id'] = identifier; used_ids.add(identifier)
            item = soup.new_tag('li')
            link = soup.new_tag('a', href='#'+heading['id'])
            link.string = re.sub(r'^\d+\.\s*', '', heading.get_text(' ', strip=True))
            item.append(link); links.append(item)
        toc.append(links)
        soup.select_one('.post-content').insert_before(toc)
    for index,item in enumerate(soup.select('.post-citations ol > li'),1):item['id']=f'source-{index}'
    if not post['citationsHtml'].strip():soup.select_one('.post-citations').decompose()
    if not related:soup.select_one('.sidebar-widget').decompose()
    return str(soup).strip()+'\n'


def tag_links(post):
    return '<div class="content-tags" aria-label="글 태그">'+''.join('<a class="content-tag" href="blog.html?tag='+quote(tag,safe='')+'">#'+escape(tag)+'</a>' for tag in post['keywords'])+'</div>'


# Same markup app.js builds for the blog search; app.js swaps this copy for the working one.
BLOG_SEARCH=('<div class="catalog-search-wrap blog-search"><label class="search-label" for="blog-search">글 검색</label><div class="search-input-wrap">'
    '<span aria-hidden="true" class="search-icon icon icon-search"></span>'
    '<input aria-autocomplete="list" aria-controls="blog-suggestions" aria-expanded="false" autocomplete="off" class="search-input"'
    ' id="blog-search" placeholder="제목·내용·태그로 검색" role="combobox" type="search"/></div>'
    '<ul aria-label="추천 검색어" hidden="" id="blog-suggestions" role="listbox"></ul></div>')


def category_list(posts):
    names=['',*dict.fromkeys(post['category'] for post in posts)]
    items=''.join(
        f'<li><button aria-pressed="{str(not name).lower()}" class="filter-btn{" active" if not name else ""}" data-category="{escape(name,quote=True)}" type="button">'
        f'<span class="filter-label">{escape(name or "분류 전체보기")}</span>'
        f'<span class="filter-count">{sum(1 for post in posts if post["category"]==name) if name else len(posts)}</span></button></li>'
        for name in names)
    return f'<ul class="filter-list blog-categories">{items}</ul>'


def card(post,home=False):
    tag='h3' if home else 'h2'
    href=post['slug']+'.html'
    summary=(post['homeExcerpt'] or post['excerpt']) if home else post['excerpt']
    return f'''<article class="blog-card" data-tags="{escape(json.dumps(post['keywords'],ensure_ascii=False),quote=True)}" data-category="{escape(post['category'],quote=True)}"><div class="blog-card-body">
<div class="blog-meta"><time datetime="{escape(post['publishedAt'])}">{korean_date(post['publishedAt'])}</time><span>{escape(post['category'])}</span></div>
<{tag} class="blog-title"><a href="{href}">{escape(post['title'])}</a></{tag}>
<p class="blog-excerpt">{escape(summary)}</p>
</div></article>'''


def render(root, web, origin):
    WEB = web
    CONTENT = root/'content/blog'
    TEMPLATE = root/'templates/blog-post.html'
    posts=[]
    for path in sorted(CONTENT.glob('blog-*.json')):
        post=validate_post(json.loads(path.read_text(encoding='utf-8')))
        if path.stem!=post['slug']:raise ValueError(f'{path.name}: filename does not match slug')
        if post['draft']:continue
        posts.append(post)
    posts.sort(key=lambda item:(item['publishedAt'][:10],item['slug']),reverse=True)
    # Validate and render all records before writing any output.
    rendered={post['slug']:render_post(post,origin,TEMPLATE) for post in posts}
    # Remove obsolete generated pages for deleted or unpublished sources.
    for path in WEB.glob('blog-*.html'):
        if path.stem not in rendered:
            path.unlink()
            path.with_suffix('.html.md').unlink(missing_ok=True)
    changed=[]
    for slug,html in rendered.items():
        path=WEB/(slug+'.html')
        if not path.exists() or path.read_text(encoding='utf-8').strip()!=html.strip():changed.append(path.name)
        path.write_text(html,encoding='utf-8',newline='\n')
    for filename,selector,home in [('blog.html','.blog-grid',False),('index.html','.home-blog-grid',True)]:
        path=WEB/filename
        old=path.read_text(encoding='utf-8')
        soup=BeautifulSoup(old,'html.parser')
        container=soup.select_one(selector);container.clear()
        for post in (posts[:3] if home else posts):
            container.append(BeautifulSoup(card(post,home),'html.parser'))
        if not posts:
            container.append(BeautifulSoup('<p class="blog-empty">등록된 글이 없습니다.</p>','html.parser'))
        if not home and soup.select_one('.blog-categories'):
            # Render the category list app.js would build, so the page does not move when the script runs.
            soup.select_one('.blog-categories').replace_with(BeautifulSoup(category_list(posts),'html.parser'))
            for node in soup.select('.blog-content > .blog-search, noscript[data-blog-search]'):
                node.decompose()
            container.insert_before(BeautifulSoup(BLOG_SEARCH,'html.parser'))
            # The search box only works with JavaScript, so it is hidden without it.
            soup.head.append(BeautifulSoup('<noscript data-blog-search=""><style>.blog-search{display:none}</style></noscript>','html.parser'))
        html=str(soup).strip()+'\n'
        if old.strip()!=html.strip():changed.append(filename)
        path.write_text(html,encoding='utf-8',newline='\n')
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('',ns)
    sitemap=ET.parse(WEB/'sitemap.xml')
    for node in list(sitemap.getroot()):
        filename=node.find('{'+ns+'}loc').text.rsplit('/',1)[-1]
        if filename.startswith('blog-') and filename.removesuffix('.html') not in rendered:
            sitemap.getroot().remove(node)
    existing={node.find('{'+ns+'}loc').text.rsplit('/',1)[-1]:node for node in sitemap.getroot()}
    for post in posts:
        filename=post['slug']+'.html'
        if filename not in existing:
            node=ET.SubElement(sitemap.getroot(),'{'+ns+'}url')
            ET.SubElement(node,'{'+ns+'}loc').text=origin+'/'+filename
            ET.SubElement(node,'{'+ns+'}lastmod').text=date.today().isoformat()
            existing[filename]=node
    for filename in changed:
        existing[filename].find('{'+ns+'}lastmod').text=date.today().isoformat()
    ET.indent(sitemap,space='  ')
    # A binary stream makes ElementTree write LF on every platform.
    with (WEB/'sitemap.xml').open('wb') as stream:
        sitemap.write(stream,encoding='utf-8',xml_declaration=True)
    print(f'Published {len(posts)} posts; rebuilt home, blog list, sitemap and LLM documents.')


def build():
    from build_site import build_site
    return build_site(ROOT)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    new=commands.add_parser('new',help='Create a draft using the approved content fields only')
    new.add_argument('slug');new.add_argument('--title',required=True)
    new.add_argument('--date',default=date.today().isoformat())
    commands.add_parser('build',help='Validate and publish all completed records')
    args=parser.parse_args()
    try:
        if args.command=='new':print(save_draft(args.slug,args.title,args.date))
        else:build()
    except (ValueError,FileExistsError) as error:parser.error(str(error))
