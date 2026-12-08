"""Validate links, browser resources and removal of dynamic services in the public output."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import re

ROOT=Path(__file__).resolve().parents[1]/'_site'
BASE='/ehemproject'
errors=[]
class Check(HTMLParser):
    def __init__(self,file):
        super().__init__();self.file=file
    def handle_starttag(self,tag,attributes):
        attrs=dict(attributes)
        if tag=='form':errors.append(f'{self.file}: unexpected form')
        refs=[(key,attrs[key]) for key in ('href','src','poster','data-thumbnail') if key in attrs]
        if 'srcset' in attrs:
            refs.extend(('srcset',part.strip().split()[0]) for part in attrs['srcset'].split(',') if part.strip())
        for key,url in refs:
            parsed=urlparse(url)
            if url.startswith(BASE):
                target=ROOT/unquote(parsed.path.removeprefix(BASE)).lstrip('/')
                if target.is_dir():target=target/'index.html'
                if not target.is_file():errors.append(f'{self.file}: missing {url}')
            elif key!='href' and parsed.scheme in ('http','https'):
                errors.append(f'{self.file}: external browser resource {url}')
            elif tag=='link' and attrs.get('rel')=='stylesheet' and parsed.scheme:
                errors.append(f'{self.file}: external stylesheet {url}')
pages=list(ROOT.rglob('*.html'))
for file in pages:
    text=file.read_text(encoding='utf-8')
    Check(file.relative_to(ROOT)).feed(text)
    if re.search(r'googletagmanager|google-analytics|complianz|admin-ajax\.php|wp-json|(?:https?:)?(?:\\?/){2}ehemproject\.eu|127\.0\.0\.1:8097',text,re.I):
        errors.append(f'{file.relative_to(ROOT)}: obsolete service or origin URL')
for file in ROOT.rglob('*'):
    if file.is_file() and file.suffix.lower() in ('.php','.sql','.gz','.zip','.ini','.log'):
        errors.append(f'Unexpected private/runtime file: {file.relative_to(ROOT)}')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'Validated {len(pages)} HTML pages: local references exist; no forms, remote browser resources, obsolete endpoints or private runtime files.')
