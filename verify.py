"""Check the generated public reference. Run after python3 build.py."""
from build import articles, assets, count, db, out, public, root, repo, ver
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter
import json, re, html, sys, xml.etree.ElementTree as ET

def check():
    pages={'/', '/404.html', '/about/', '/browse/', '/contribute/', '/saved/', '/search/'}
    pages.update('/'+t+'/' for t in db)
    pages.update(articles)
    fail=[]
    symbols=set(re.findall(r'\bid="([^"]+)"',(public/'symbols.svg').read_text('utf8')))
    resources={'/'+f.relative_to(public).as_posix() for f in public.rglob('*') if f.is_file()}
    assert resources and pages and len(set(articles))==count
    for src in resources:
        if not (out/src[1:]).is_file():fail.append('Unbuilt asset '+src)
    refs=set();linked=set();checks=0;images=0
    tag=re.compile(r'\b(?:href|src|action)="([^"]*)"|url\((/[^)" ]+)\)')
    path_id=re.compile(r'\sid="([^"]+)"')
    for url in sorted(pages):
        location=out/url[1:]
        f=location/'index.html' if url.endswith('/') else location
        if not f.is_file():
            fail.append('Missing page '+url)
            continue
        page=f.read_text('utf8')
        if not page.startswith('<!doctype html>') or page.count('<h1')!=1 or '<title>' not in page or 'href="'+root+url+'"' not in page:
            fail.append('Invalid page title or canonical URL '+url)
        ids=path_id.findall(page)
        if len(ids)!=len(set(ids)):fail.append('Duplicate IDs '+url+' '+str([k for k,n in Counter(ids).items() if n>1][:4]))
        if re.search(r'(?i)file://|[a-z]:[\\/]+users[\\/]|private.key|\\AppData\\|codex-clipboard-|<iframe|<object|javascript:|<script\s*>|\son(?:click|error|load)\s*=',page):
            fail.append('Check markup '+url)
        if url in articles:
            o=articles[url]
            if not o['intro'].strip() or not o['body'].strip():fail.append('Missing summary or body '+url)
            if 'href="/contribute/?page='+url+'"' not in page:fail.append('Missing suggestion link '+url)
            if o['section']=='classes':
                if page.count('class="talent"')<35 or page.count('data-branch="')!=3 or 'src="'+assets['planner.js']+'"' not in page:fail.append('Bad planner '+url)
        for group in re.findall(r'srcset="([^"]+)"',page):
            for entry in group.split(','):
                checks+=1
                if entry.strip().split(' ')[0] not in resources:fail.append('Missing image source '+entry)
        for ref,res in tag.findall(page):
            checks+=1
            href=html.unescape(ref or res)
            if href.startswith('#'):
                if href[1:] not in ids:fail.append('Missing fragment '+url+href)
                continue
            if href in refs:continue
            refs.add(href)
            if href.startswith(root+'/'):href=href[len(root):]
            loc=urlsplit(href)
            if loc.netloc:
                if loc.scheme!='https' or loc.netloc not in ['github.com','steamcommunity.com']:fail.append('Check destination '+href)
                continue
            if loc.path in pages:
                linked.add(loc.path)
            elif loc.path not in resources:fail.append('Unresolved '+url+' -> '+href)
            else:images+=1
            if loc.path=='/symbols.svg' and loc.fragment not in symbols:fail.append('No symbol '+href)
    lookup=json.loads((out/'lookup.json').read_text('utf8'))
    assert set(lookup['names'])==set(db) and len(lookup['items'])==count
    assert {row[0] for row in lookup['items']}==set(articles)
    for k,v in db.items():
        a=out/'sections'/(k+'.json')
        if k!='realms':
            assert a.is_file(), k
            listed=json.loads(a.read_text())
            assert listed['names']=={k:lookup['names'][k]}
            assert sorted(listed['items'])==sorted(row for row in lookup['items'] if row[0].startswith('/'+k+'/')),k
    site_map=ET.parse(out/'sitemap.xml')
    assert {n.text for n in site_map.iterfind('.//{*}loc')}=={root+u for u in pages if u not in {'/404.html','/contribute/','/saved/','/search/'}}
    for u in sorted(set(articles)-linked):fail.append('Orphan '+u)
    for err in fail[:20]:print(err)
    print(f'{ver} | {len(pages)} pages | {count} articles | {checks} link and asset references | {len(resources)} public assets | {len(fail)} failures')
    return int(bool(fail))
if __name__=='__main__':sys.exit(check())

