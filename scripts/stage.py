"""Stage only public static files for GitHub Pages; no third-party packages required."""
from pathlib import Path
import shutil
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'_site'
DEST.mkdir(exist_ok=True)
allowed={'.html','.css','.js','.json','.png','.jpg','.jpeg','.gif','.webp','.avif','.svg',
         '.ico','.woff','.woff2','.ttf','.eot','.otf','.mp4','.webm','.ogv','.pdf','.txt','.xml'}
files=[ROOT/name for name in ('index.html','404.html','robots.txt','sitemap.xml','.nojekyll')]
for loc in ET.parse(ROOT/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
    route=unquote(urlparse(loc.text).path.removeprefix('/ehemproject/'))
    files.append(ROOT/route/'index.html' if route else ROOT/'index.html')
for directory in ('assets','wp-content','wp-includes'):
    files.extend(p for p in (ROOT/directory).rglob('*') if p.is_file())
expected={p.relative_to(ROOT) for p in files}
if DEST.is_symlink() or not DEST.resolve().is_relative_to(ROOT.resolve()):
    raise RuntimeError('Unsafe staging destination')
for old in DEST.rglob('*'):
    if old.is_file() and old.relative_to(DEST) not in expected:
        if not old.resolve().is_relative_to(DEST.resolve()):
            raise RuntimeError('Unsafe file in staging destination')
        old.unlink()
for source in set(files):
    if source.name!='.nojekyll' and source.suffix.lower() not in allowed:
        raise RuntimeError(f'Unexpected file in static output: {source}')
    if not source.is_file(): raise RuntimeError(f'Missing public file: {source}')
    target=DEST/source.relative_to(ROOT)
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,target)
print(f'Staged {len(set(files))} public files in {DEST}')
