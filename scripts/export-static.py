"""Export the locally restored EHEM snapshot without publishing WordPress or its database.

Requires lxml. Inputs are private, ignored files in .work/raw and .work/wordpress.
Run only after capturing the original public pages. No network access is used here.
"""
from __future__ import annotations
import base64
import html as entities
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlparse, urljoin, quote
from lxml import html, etree

ROOT = Path(__file__).resolve().parents[1]
WP = ROOT / '.work/wordpress'
FALLBACK = Path(os.environ.get('EHEM_FTP_ROOT', str(WP)))
BASE = '/ehemproject'
SITE = 'https://upc-virvig.github.io' + BASE
NOTICE = ('The EHEM project has concluded. This website is preserved as an archive of its '
          'activities and results. The news section will no longer be updated.')
records = json.loads((ROOT/'.work/source-records.json').read_text(encoding='utf-8'))
published = [r for r in records if r['type'] in ('page','post') and r['status']=='publish'
             and r['slug'] not in ('contact','privacy-policy','cookie-policy-eu')]
routes = {r['id']: '/' if r['id']==351 else '/' + r['slug'] + '/' for r in published}
ORIGINS = ['https://ehemproject.eu','http://ehemproject.eu','https://www.ehemproject.eu',
           'http://www.ehemproject.eu','http://127.0.0.1:8097']
copied: set[str] = set()
missing: set[str] = set()

def normalize(text):
    for origin in ORIGINS:
        text=text.replace(origin.replace('/', r'\/'), BASE.replace('/', r'\/'))
        text=text.replace(origin, BASE)
    return text

def local_file(url):
    url=entities.unescape(url).strip().split('#')[0].split('?')[0]
    path=urlparse(url).path
    if path.startswith(BASE + '/'):
        path=path[len(BASE):]
    if path.startswith('/wp-content/') or path.startswith('/wp-includes/'):
        return unquote(path.lstrip('/'))
    return None

def copy_asset(rel):
    rel=rel.replace('\\','/')
    target=(ROOT/rel).resolve()
    if not target.is_relative_to(ROOT) or target.suffix.lower() not in {
        '.css','.js','.json','.png','.jpg','.jpeg','.gif','.webp','.avif','.svg','.ico',
        '.woff','.woff2','.ttf','.eot','.otf','.mp4','.webm','.ogv','.pdf','.txt'}:
        raise ValueError(f'Unexpected public asset: {rel}')
    if rel in copied: return
    source=WP/rel
    if not source.is_file(): source=FALLBACK/rel
    if not source.is_file():
        missing.add(rel)
        return
    copied.add(rel)
    target.parent.mkdir(parents=True,exist_ok=True)
    if source.suffix.lower() in ('.css','.js','.svg','.json'):
        text=normalize(source.read_text(encoding='utf-8-sig'))
        target.write_text(text,encoding='utf-8')
        if source.suffix.lower()=='.css':
            for match in re.finditer(r'url\(\s*[\'"]?([^\)\'"\s]+)',text):
                ref=match[1]
                if ref.startswith(('data:','#')): continue
                dependency=local_file(ref)
                if dependency: copy_asset(dependency)
                elif not urlparse(ref).scheme and not ref.startswith('//'):
                    resolved=urljoin('/'+rel,ref)
                    if dep:=local_file(resolved): copy_asset(dep)
    else: shutil.copyfile(source,target)

def hasclass(name):
    return f'contains(concat(" ",normalize-space(@class)," ")," {name} ")'

def remove(element):
    parent=element.getparent()
    if parent is not None: parent.remove(element)

def transform(source,route,record=None):
    doc=html.fromstring(normalize(source.decode('utf-8-sig')))
    head=doc.find('head'); body=doc.find('body')
    # Strip services and unused WordPress discovery endpoints.
    for element in doc.xpath('//link'):
        rel=element.get('rel',''); href=element.get('href','')
        if rel in ('profile','alternate','EditURI','shortlink','preconnect','dns-prefetch','https://api.w.org/'):
            remove(element)
        elif 'fonts.googleapis.com' in href:
            element.set('href',BASE+'/assets/fonts/fonts.css')
        elif rel=='canonical':
            element.set('href',SITE+route)
    if not head.xpath('link[@rel="canonical"]'):
        etree.SubElement(head,'link',rel='canonical',href=SITE+route)
    for element in doc.xpath('//meta[@name="generator"] | //meta[@name="robots"]'):
        remove(element)
    etree.SubElement(head,'meta',name='robots',content='index, follow')
    etree.SubElement(head,'link',rel='stylesheet',href=BASE+'/assets/archive.css')
    if record:
        description=record['meta'].get('rank_math_description','')
        if description: etree.SubElement(head,'meta',name='description',content=description)
    for element in doc.xpath('//*[@class]'):
        classes=element.get('class','').split()
        if any(c in classes for c in ('elementor-widget-search-form','elementor-widget-form')):
            remove(element)
        elif 'elementor-invisible' in classes:
            element.set('class',' '.join(c for c in classes if c!='elementor-invisible'))
    for element in list(doc.xpath('//a[@href]')):
        href=element.get('href','')
        if re.search(r'/contact/?(?:[#?]|$)',href):
            li=next((a for a in element.iterancestors() if a.tag=='li'),None)
            remove(li if li is not None else element)
        elif re.search(r'/(?:privacy-policy|cookie-policy-eu)/?',href): remove(element)
        elif re.fullmatch(re.escape(BASE)+r'/\d{4}/\d{2}/\d{2}/',href):
            element.drop_tag()  # Keep the original date without a dead dynamic archive link.
        elif element.get('target')=='_blank': element.set('rel','noopener noreferrer')
    # The snapshot contains cached menu markup from an earlier Elementor release.
    # Its current presentation runtime requires this marker on ordinary links.
    for title in doc.xpath('//*['+hasclass('e-n-menu-title')+']'):
        if not title.xpath('.//*['+hasclass('e-n-menu-dropdown-icon')+']'):
            title.set('class',title.get('class','')+' link-only')
    for menu in doc.xpath('//*[@data-widget_type="mega-menu.default"]'):
        settings=json.loads(menu.get('data-settings','{}'))
        settings['menu_items']=[item for item in settings.get('menu_items',[])
                                if item.get('item_title','').lower()!='contact']
        menu.set('data-settings',json.dumps(settings,ensure_ascii=False))
    for script in list(doc.xpath('//script')):
        src=script.get('src','')
        text=script.text or ''
        if src:
            if not local_file(src): remove(script)
        elif '_wpemojiSettings' in text or script.get('type')=='application/ld+json':
            remove(script)
        elif 'ElementorProFrontendConfig' in text or 'elementorFrontendConfig' in text:
            # Keep presentation settings; disable all backend endpoints and discard request nonces.
            text=re.sub(r'"(?:ajaxurl|ajax_url|rest)":"[^"]*"',lambda m:m[0].split(':',1)[0]+':"'+BASE+r'\/404.html"',text)
            text=re.sub(r'"nonce":"[^"]*"','"nonce":""',text)
            text=re.sub(r'"nonces":\{[^}]*\}','"nonces":{}',text)
            script.text=text
        elif 'var settings = ' in text and 'imageMapPro' in text:
            match=re.search(r'var settings = (\{.*?\});',text,re.S)
            settings=json.loads(match[1])
            for spot in settings.get('spots',[]):
                # The original map used the same obsolete /monuments#quirze link for all spots.
                # Recover each correct destination from that spot's original tooltip button.
                serialized=json.dumps(spot)
                link=re.search(r'"link_to":\s*"([^"]+)"',serialized)
                if link: spot.setdefault('actions',{})['link']=link[1]
            for map_root in doc.xpath('//*[@id="image-map-pro-571"]'):
                map_root.set('data-archive-spots',json.dumps([
                    {'id':spot['id'],'title':spot['title'],'url':spot['actions']['link']}
                    for spot in settings.get('spots',[])],ensure_ascii=False))
            script.text=text[:match.start(1)]+json.dumps(settings,ensure_ascii=False)+text[match.end(1):]
    # The action hashes contain base64-encoded copies of image URLs as well.
    for video in doc.xpath('//video[@src]'):
        src=video.get('src')
        if src.endswith('/Ehem_sites.mp4'):
            del video.attrib['src']
            etree.SubElement(video,'source',src=src,type='video/mp4; codecs="avc1.4D4028, mp4a.40.2"')
            etree.SubElement(video,'source',src=src.removesuffix('.mp4')+'.webm',type='video/webm')
    for element in doc.xpath('//*[@data-e-action-hash]'):
        value=unquote(element.get('data-e-action-hash'))
        match=re.search(r'settings=([^&]+)',value)
        if match:
            raw=base64.b64decode(match[1]).decode('utf-8')
            replacement=base64.b64encode(normalize(raw).encode('utf-8')).decode()
            value=value[:match.start(1)]+replacement+value[match.end(1):]
            element.set('data-e-action-hash','#'+quote(value.lstrip('#'),safe=''))
    # Preserve the news archive; provide the same approved notice at both entry points.
    if route in ('/','/newsroom/','/newsroom/2/'):
        banner=html.fragment_fromstring('<aside class="archive-notice" aria-label="Project archive"><p>'+NOTICE+'</p></aside>')
        header=doc.xpath('//*[@data-elementor-type="header"]')
        if header: header[0].addnext(banner)
        else: body.insert(0,banner)
    etree.SubElement(body,'script',src=BASE+'/assets/archive.js',defer='defer')
    output=html.tostring(doc,encoding='unicode',doctype='<!doctype html>')
    for match in re.finditer(r'(?:/ehemproject)?/(?:wp-content|wp-includes)/[^\s"\'<>\)\\]+',output):
        url=match[0]
        if rel:=local_file(url): copy_asset(rel)
    target=ROOT/('index.html' if route=='/' else unquote(route.lstrip('/'))+'index.html')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(output,encoding='utf-8')
    return target

for record in published:
    path=ROOT/'.work/raw'/f"{record['id']}.html"
    transform(path.read_bytes(),routes[record['id']],record)
transform((ROOT/'.work/raw/newsroom-2.html').read_bytes(),'/newsroom/2/')

# Elementor's presentation runtime uses lazy-loaded JS/CSS chunks. Copy public browser
# assets only, never plugin PHP, configuration, SQL, submissions, logs or admin data.
for plugin in ('elementor','elementor-pro'):
    assets=WP/'wp-content/plugins'/plugin/'assets'
    for source in assets.rglob('*'):
        if not source.is_file(): continue
        if source.suffix.lower() in ('.css','.js','.svg','.woff','.woff2','.ttf','.eot','.png','.gif','.jpg','.jpeg'):
            if '/js/packages/' in source.as_posix() or '/js/editor' in source.as_posix(): continue
            if source.suffix.lower()=='.js' and not source.name.endswith('.min.js'): continue
            if source.suffix.lower()=='.js' and source.name.startswith(('ai','admin','notes','onboarding','import-export','kit-library')): continue
            copy_asset(source.relative_to(WP).as_posix())

if missing:
    raise RuntimeError('Missing public resources: '+json.dumps(sorted(missing),indent=2))
for directory in ('wp-content','wp-includes'):
    for previous in (ROOT/directory).rglob('*'):
        if previous.is_file() and previous.relative_to(ROOT).as_posix() not in copied:
            if not previous.resolve().is_relative_to(ROOT.resolve()): raise RuntimeError('Unsafe asset path')
            previous.unlink()
pages=[SITE+route for route in [*routes.values(),'/newsroom/2/']]
(ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+entities.escape(url)+'</loc></url>\n' for url in pages)+'</urlset>\n',encoding='utf-8')
(ROOT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+SITE+'/sitemap.xml\n',encoding='utf-8')
(ROOT/'.nojekyll').touch()
print(f'Exported {len(pages)} pages and {len(copied)} public resources.')
