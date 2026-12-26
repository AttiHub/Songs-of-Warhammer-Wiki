"""Build the public Songs of Warhammer player wiki using the standard library."""
import base64, collections, difflib, hashlib, html, itertools, json, os, re, shutil, sys, unicodedata, urllib.parse
from pathlib import Path
from html.parser import HTMLParser
here=Path(__file__).resolve().parent
source=here/'articles'
public=here/'public'
out=here/'site'
if out.is_symlink():raise RuntimeError('Build into a regular directory')
ver=(source/'version.txt').read_text('utf8').strip()
root='https://songs-of-warhammer.onrender.com'
repo='https://github.com/AttiHub/Songs-of-Warhammer-Wiki'
forum='https://steamcommunity.com/sharedfiles/filedetails/?id=3488511597'
categories={
 'guides':('Player guides','Step-by-step answers, from your first settlement to the campaign map.','book'),
 'realms':('Playable realms','Meet the fifteen founding cultures. Choose a realm for its ruler classes, heroes, buildings and research.','crown'),
 'peoples':('Other peoples','Meet the other peoples you may encounter in the Old World.','people'),
 'buildings':('Buildings','Find a room, its ingredients, products, furnishings and construction unlocks.','castle'),
 'goods':('Goods & recipes','Trace supplies from the producer to the workshop that needs them.','crate'),
 'schools':('Research trees','Browse each tree, the studies it contains and the branches that open up.','tree'),
 'research':('Technologies','Find the cost, unlocks and prerequisite ranks of an individual study.','scroll'),
 'classes':('Ruler classes','Pick a class to plan, check and share a build with up to 51 talent points.','tree'),
 'heroes':('Hero Hall','Compare hire fees, combat abilities and specializations across all fifteen peoples.','shield'),
 'traits':('Character traits','Check point costs, modifiers, availability and inheritance at character creation.','people'),
 'dungeons':('Dungeons','Choose a difficulty and open a site to reveal the expanded floor plan, encounters and treasure.','arch'),
 'relics':('Relics','Find where a relic drops, who can equip it and what it costs to use.','gem'),
 'faiths':('Faiths','Gods, worship, temple offerings and shrines of the Old World.','star'),
 'bestiary':('Bestiary','Wildlife and mounts, from the Deepwood Hound to the Great Spirit Longma.','beast'),
 'crimes':('Crimes','Match each charge to the best investigation methods, officers and local facilities.','scroll'),
 'cases':('Court inquiries','Evidence, decisions and consequences in the casebooks of the court.','scroll'),
 'venues':('Wanderer venues','Browse the services a wandering founder can offer your city.','castle'),
 'companies':('Rival companies','The patrons, trades and estates of the fifteen founding cultures.','shield'),
 'defences':('City defences','Compare cultural defences and what each one does during a siege.','shield'),
 'events':('Campaign events','Look up a choice or find the events tied to a particular campaign.','scroll'),
 'districts':('Provincial buildings','Consider local workforce, deliveries and the benefits of conquest.','castle'),
 'spells':('Spells','Compare magical effects, target conditions and limitations.','star'),
 'units':('Regiments','Military schools and their specializations.','shield'),
 'visitors':('Wanderers','Travellers, their home cultures and the services they bring.','people'),
}
menus=[('Realms',['realms','peoples','faiths','bestiary']),('Cities',['buildings','goods','research','schools','venues','defences']),('Characters',['classes','heroes','traits','visitors']),('Campaign',['dungeons','relics','crimes','cases','companies','events','districts','units','spells'])]
def e(t):return html.escape(str(t),quote=True)
def nfmt(n):return f'{n:,}'
def norm(s):
 return ' '.join(re.sub(r'[^\w ]',' ',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).split())
def write(rel,s):
 path=out/rel
 if out not in path.parents or '..' in path.parts:raise ValueError(str(rel))
 payload=s.encode('utf-8')
 if path.exists() and path.read_bytes()==payload:return
 path.parent.mkdir(exist_ok=True,parents=True)
 path.write_bytes(payload)
def compact(o):return json.dumps(o,separators=(',',':'),ensure_ascii=False)
def urlname(key):return '/'+key+'/'
def title(key):return categories[key][0]
def versioned(name):
 return '/'+name+'?v='+hashlib.sha256((public/name).read_bytes()).hexdigest()[:12]
assets={k:versioned(k)for k in ('wiki.css','wiki.js','planner.js','crest.svg')}
db={}; articles={}; search=[];searchBy={}
for kind in categories:
 f=source/(kind+'.json')
 if not f.exists():continue
 db[kind]=json.loads(f.read_text(encoding='utf8'))
 for item in db[kind]:
  page=item['url']; assert item['section']==kind and re.fullmatch('/[a-z]+/[a-z0-9-]+/',page)and page not in articles,page
  assert item['name'] and item['body'] and not any(s in item['body'].lower() for s in ('<script','<iframe','javascript:','onerror=','onclick=','<form','<object','<embed','file://','c:\\users','/documents/codex/')),page
  if item['img']:assert item['img'].startswith(('/icons/','/images/')) and (public/item['img'][1:]).is_file()
  articles[page]=item
  searchBy[page]=len(search)
  search.append([page,item['name'],item['group'],item['img'],' '.join(dict.fromkeys(item['find']))])
count=len(articles)
def ico(key):
 return '<svg class="ic" aria-hidden="true" width="20" height="20"><use href="/symbols.svg#'+key+'"/></svg>'
def photo(res,priority=False):
 if res and res.startswith('/'):
  img='<img alt="" '+('fetchpriority="high" 'if priority else 'loading="lazy" ')+('class="portrait" ' if res.startswith('/images/')else '')+'src="'+e(res)+'">'
  if res.startswith('/images/') and res.endswith('.webp'):
   name=e(res[:-5])
   return '<picture><source type="image/avif" srcset="'+name+'.avif 1x, '+name+'-retina.avif 2x">'+img+'</picture>'
  return img
 return ''
def emblem(obj):
 return photo(obj['img']) or ico(categories[obj['section']][2])
def titlelink(path):return '<a href="'+e(path)+'">'+e(articles[path]['name'])+'</a>'
def mark():return '<a class="brand" href="/"><img src="'+assets['crest.svg']+'" width="46" height="46" alt=""><span>Old World Codex</span></a>'
def menu(label,options):
 live=[k for k in options if k in db]
 return '<details class="menu"><summary>'+e(label)+ico('down')+'</summary><div class="menu-box">'+''.join('<a href="/'+s+'/">'+ico(categories[s][2])+e(title(s))+'</a>'for s in live)+'</div></details>'
markUp=mark()
topbar='<a href="#main" class="skip">Skip to content</a><header id="mast"><div class="wrap mast-wrap">'+markUp+'<nav id="nav" aria-label="Main menu"><a href="/guides/">Guides</a>'+''.join(menu(*opt)for opt in menus)+'<a class="mobile-only" href="/browse/">Browse all</a></nav><div class="actions"><a href="/search/" class="icon-link" data-open-search aria-label="Search the wiki" title="Search the wiki (/)">'+ico('lens')+'</a><a href="/saved/" aria-label="Saved articles" title="Saved articles" class="icon-link">'+ico('bookmark')+'</a><a class="edit-action" aria-label="Suggest an edit" href="/contribute/">'+ico('pen')+'<span>Suggest an edit</span></a><button type="button" class="icon-link" id="burger" aria-controls="nav" aria-expanded="false" aria-label="Open navigation">'+ico('menu')+'</button></div></div></header>'
def searchbar(home=False):
 return '<form method="get" class="searchbox" action="/search/" role="search"><div class="query">'+ico('lens')+'<input autocomplete="off" spellcheck="false" name="q" type="search" placeholder="Search '+nfmt(count)+' articles…" aria-label="Search the wiki" aria-controls="found" aria-autocomplete="list" aria-expanded="false" role="combobox"><kbd>/</kbd><button class="submit" aria-label="Show all results">'+ico('arrow')+'</button></div><div class="search-drop" hidden><div class="hits" id="found" role="listbox"></div></div></form>'
footer='<footer><div class="wrap">'+markUp+'<p>A player wiki for the Songs of Warhammer mod for Songs of Syx.<br>Independent fan project. All trademarks belong to their owners.</p><div class="footlinks"><a href="/about/">About the wiki</a><a href="/browse/">All topics</a><a href="/contribute/">Contribute</a><a href="'+forum+'">Steam Workshop '+ico('out')+'</a></div></div></footer>'
def secondBar():
 return '<div class="find-panel" hidden><div class="wrap">'+searchbar()+'<button type="button" class="close-search icon-link" aria-label="Close search">'+ico('close')+'</button></div></div>'
pages=set()
def layout(url,name,desc,main,css='',hideFind=False,noIndex=False,plan=False,image=''):
 assert url not in pages and url.startswith('/')and(url.endswith('/')or url=='/404.html'),url
 pages.add(url)
 canonical=root+url
 resource=''.join('<script defer src="'+assets[j]+'"></script>'for j in (['wiki.js','planner.js'] if plan else ['wiki.js']))
 fulltitle=e((name+' · Songs of Warhammer Wiki')if url!='/' else 'Songs of Warhammer Wiki · Old World Codex')
 summary=e(desc[:230])
 page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#0d171b"><meta name="referrer" content="strict-origin-when-cross-origin"><meta http-equiv="Content-Security-Policy" content="default-src 'self'; base-uri 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; connect-src 'self'; script-src 'self'; form-action 'self'; frame-src 'none'">'''+('<meta name="robots" content="noindex">'if noIndex else '')+'<title>'+fulltitle+'</title><meta name="description" content="'+summary+'"><meta property="og:type" content="website"><meta property="og:image" content="'+root+'/images/altdorf.webp"><meta property="og:title" content="'+fulltitle+'"><meta property="og:description" content="'+summary+'"><link rel="canonical" href="'+canonical+'"><link rel="icon" href="'+assets['crest.svg']+'" type="image/svg+xml"><link rel="preload" as="font" href="/type/CodexCapitals.woff2" type="font/woff2" crossorigin><link rel="stylesheet" href="'+assets['wiki.css']+'">'+resource+'</head><body data-version="'+e(ver)+'" class="'+css+'">'+topbar+('' if hideFind else secondBar())+'<main id="main" tabindex="-1">'+main+'</main>'+footer+'<div id="toast" hidden role="status"></div></body></html>'
 write(url[1:]+('index.html' if url.endswith('/')else ''),page)
def articleCard(x):
 return '<a class="entry" href="'+x['url']+'"><div class="thumb">'+emblem(x)+'</div><div><strong>'+e(x['name'])+'</strong><small>'+e(x['group']or title(x['section']))+'</small></div>'+ico('next')+'</a>'
def portrait(x,idx):
 return '<a class="realm-card" href="'+x['url']+'">'+photo(x['img'],idx<2)+'<span>'+e(x['name'])+'</span></a>'
def cards(rows,portraits=False):
 if portraits:return '<div class="realms-grid">'+''.join(portrait(x,i)for i,x in enumerate(rows))+'</div>'
 return '<div class="entries">'+''.join(articleCard(x)for x in rows)+'</div>'
def bar(label,link='',action='View all',extra=''):
 return '<div class="section-title"><h2>'+e(label)+'</h2><div class="hair"></div>'+('<a href="'+link+'">'+e(action)+ico('next')+'</a>' if link else '')+extra+'</div>'
def heading(label,link=None):
 return '<div class="crumb"><a href="/">Home</a>'+ico('next')+('<a href="'+link+'">'+e(label)+'</a>' if link else e(label))+'</div>'
def feature(path):
 x=articles[path]
 return '<a class="feature" href="'+path+'"><div class="thumb">'+emblem(x)+'</div><div><div class="info">'+e(x['group'])+'</div><h3>'+e(x['name'])+'</h3><p>'+e(x['intro'])+'</p></div>'+ico('next')+'</a>'
def listTopics():
 return '<div class="topics">'+''.join('<a href="/'+k+'/">'+ico(categories[k][2])+'<strong>'+e(title(k))+'</strong><span>'+nfmt(len(db[k]))+'</span></a>' for k in db)+'</div>'

def home():
 lead='<div class="banner"><div class="wrap"><div class="cover"><div class="kicker"><i></i>Songs of Syx <span>◆</span> Mod Wiki</div><h1><span>Songs <em>of</em></span>Warhammer</h1>'
 lead+=searchbar(True)+'<div class="popular"><strong>Popular</strong>'+''.join(titlelink(u)for u in ['/guides/start/','/goods/holy-wards/','/guides/dungeons/'])+'</div></div>'
 lead+='<a class="release" href="/about/"><span></span>V71 <b>·</b> '+e(ver)+'</a></div></div>'
 buttons='<div class="slides"><button type="button" data-shift="-1" aria-label="Previous realms">'+ico('prev')+'</button><button type="button" data-shift="1" aria-label="Next realms">'+ico('next')+'</button></div>'
 regions=bar('Playable realms','/realms/','View all 15',buttons)+'<div class="realm-row" tabindex="0" aria-label="Playable realms">'+''.join(portrait(x,i)for i,x in enumerate(db['realms']))+'</div>'
 sections=bar('Player guides','/guides/','All guides')+'<div class="features">'+''.join(feature('/guides/'+x+'/')for x in ('start','leveling','pools','research','justice','relics'))+'</div>'
 sections+=bar('Explore the codex','/browse/','Browse all')+listTopics()
 sections+='<div class="callout contribute"><div><h3>Found something different in your game?</h3><p>Send a correction with the game version and the steps you took. Changes are reviewed before publication.</p></div><a class="btn" href="/contribute/">'+ico('pen')+'Suggest an edit</a></div>'
 layout('/','Old World Codex','Explore the Songs of Warhammer mod for Songs of Syx. Search all fifteen realms, study technology costs and production chains, compare heroes and plan dungeon runs.',lead+'<div class="wrap home">'+regions+sections+'</div>','landing',True)
def index(k):
 name,lead,icon=categories[k]
 objects=db[k]
 body='<div class="wrap inner">'+heading(name)+'<div class="index-head"><div class="info">'+ico(icon)+' '+nfmt(len(objects))+' entries</div><h1>'+e(name)+'</h1><p>'+e(lead)+'</p></div>'
 if k=='realms':
  body+=cards(objects,True)+bar('Other peoples')+cards(db['peoples'])
 else:
  if k=='dungeons':
   sort={'Easy':1,'Medium':2,'Hard':3,'Extreme':4,'Legendary':5}
   objects=sorted(objects,key=lambda x:sort[x['group']])
  elif k not in ('guides','heroes','classes'):objects=sorted(objects,key=lambda x:norm(x['name']))
  groups=list(dict.fromkeys(x['group']for x in objects if x['group']))
  if k not in ('dungeons','guides','heroes','classes'):groups.sort(key=norm)
  filters='<div class="filter-bar"><label>'+ico('lens')+'<input type="search" id="filter" aria-label="Filter entries" placeholder="Filter '+e(name.lower())+'…" autocomplete="off"></label>'
  if len(groups)>1:
   filters+='<select id="group" aria-label="Group"><option value="">All groups</option>'+''.join('<option>'+e(g)+'</option>'for g in groups)+'</select>'
  filters+='<select aria-label="Sort entries" id="order"><option value="">Default order</option><option value="up">A to Z</option><option value="down">Z to A</option></select></div>'
  body+=filters+'<p role="status" id="counter" class="muted"></p>'
  if len(objects)<=72:
   body+='<div id="listed" data-key="'+k+'">'+cards(objects)+'</div>'
  else:
   body+='<div id="listed" data-key="'+k+'">'+cards(objects[:60])+'</div><noscript>'+cards(objects[60:])+'</noscript>'
  body+='<div id="paginate"></div>'
  write('lists/'+k+'.json',compact([searchBy[x['url']] for x in objects]))
  write('sections/'+k+'.json',compact({'names':{k:title(k)},'items':[search[searchBy[x['url']]] for x in objects]}))
 layout('/'+k+'/',name,lead,body+'</div>','listing')
def internalHead(name,desc):
 return '<div class="wrap inner">'+heading(name)+'<div class="index-head"><h1>'+e(name)+'</h1><p>'+e(desc)+'</p></div>'
def staticPages():
 layout('/browse/','Browse the codex','All topics in the Old World Codex.',internalHead('Browse the codex',nfmt(count)+' articles on the Songs of Warhammer mod for Songs of Syx.')+listTopics()+'</div>')
 layout('/search/','Search','Search the Old World Codex.',internalHead('Search','Look up a building, recipe, study, class, trait or encounter.')+searchbar()+'<p id="counter" role="status"></p><div id="results"></div><div id="paginate"></div></div>','results',True,True)
 layout('/saved/','Saved articles','Bookmarks saved in this browser.',internalHead('Saved articles','Saved on this browser only. Use the bookmark on any article to add or remove it.')+'<div id="bookmarks"><p>Open an article to save it.</p></div></div>','library',False,True)
 layout('/404.html','Article not found','Find another page in the wiki.',internalHead('We lost the trail','This page may have moved. Try searching its title or browse the topics below.')+searchbar()+listTopics()+'</div>','lost',True,True)
 form='<div class="guide-prose"><h2>Suggest a correction</h2><p>Describe what you saw in the game. A maintainer checks the evidence against the relevant release before changing an article. <a href="'+repo+'/issues">Read open suggestions '+ico('out')+'</a></p>'
 form+='<form id="suggest" autocomplete="off"><label>Article or topic<input name="article" maxlength="130" required placeholder="e.g. Holy Wards"></label><label>What should change?<textarea name="change" maxlength="600" rows="4" placeholder="Describe what is wrong or missing." required></textarea></label><label>How can we check it?<textarea name="evidence" maxlength="650" rows="4" placeholder="Include founder, campaign type and the steps you took to verify it." required></textarea></label><label>Mod version<input name="version" maxlength="40" required value="'+e(ver)+'"></label>'
 form+='<p>You will review the draft on GitHub before sending it. A GitHub account is required. Submitted issues and your username are public. Keep personal information and private saves out of the report.</p><button class="btn" type="submit">Review draft on GitHub '+ico('out')+'</button></form><noscript><a href="'+repo+'/issues/new">Open the issue form on GitHub</a></noscript></div>'
 layout('/contribute/','Suggest an edit','Submit a proposed correction for review.',internalHead('Contribute to the codex','Corrections, missing details and better explanations are welcome.')+form+'</div>','propose',False,True)
 about='<div class="guide-prose"><h2>The edition</h2><p>This edition includes updates through <strong>Songs of Warhammer '+e(ver)+'</strong> for Songs of Syx V71. Each article lists its own reference version. Articles from the earlier 1.44.25 edition may differ from current gameplay. The numbers on research, rooms, hero skills and relic pages come from the mod’s published data and runtime. Some requirements and final rates depend on the city, the campaign settings and the language selected in the game.</p>'
 about+='<h2>How to use the wiki</h2><p>Press <kbd>/</kbd> to search. Open the bookmark on any article to keep it on this device. Build links on class pages store the chosen level and ranks in the URL. The wiki never reads a game save.</p><h2>Corrections and privacy</h2><p>A <a href="/contribute/">suggested edit</a> opens a draft in a public GitHub repository. A maintainer checks it before publication. Bookmarks use this browser’s local storage. Search runs on this device. This site uses no third-party analytics, account system or advertising.</p>'
 about+='<h2>Credits</h2><p>A fan reference for <a href="'+forum+'">Songs of Warhammer</a> by Atticus, a mod for Songs of Syx by Gamatron. Warhammer belongs to Games Workshop. This is an independent project. Portraits and game icons are from the mod. The cover illustration was created for this wiki using image generation.</p><p>Codex Capitals and Codex Text are web subsets of Cinzel and Source Sans 3, respectively, used under the <a href="/type/Cinzel-OFL.txt">SIL Open Font License</a>. See also the <a href="/type/SourceSans3-OFL.txt">Source Sans 3 licence</a>.</p></div>'
 layout('/about/','About the wiki','About the content, versions, credits and privacy of the Old World Codex.',internalHead('About the wiki','A player’s reference to the Old World in Songs of Syx.')+about+'</div>')
def detail(x):
 k=x['section'];name=x['name'];body=x['body'];route=x['url'];items=[]
 def idFor(m):
  label=html.unescape(re.sub('<[^>]+>','',m.group(1)))
  nid='section-'+str(len(items)+1)
  items.append((label,nid))
  return '<h2 id="'+nid+'">'+m.group(1)+'</h2>'
 content=re.sub(r'<h2>(.*?)</h2>',idFor,body)
 toc=''
 if len(items)>=2:
  toc='<nav class="outline" aria-label="Contents"><div class="info">On this page</div>'+''.join('<a href="#'+nid+'">'+e(label)+'</a>' for label,nid in items)+'</nav>'
 save='<button class="bookmark-btn" type="button" aria-pressed="false">'+ico('bookmark')+'<span>Save</span></button>'
 contribute='<a class="suggest-link" href="/contribute/?page='+urllib.parse.quote(route)+'">'+ico('pen')+'Suggest an edit</a>'
 side='<aside class="sidebar"><div>'+toc+'<div class="edition"><span>Mod version '+e(x.get('version','1.44.25'))+'</span>'+contribute+'</div></div></aside>'
 text='<div class="article-top"><div class="thumb">'+emblem(x)+'</div><div><div class="info">'+e(x['group']or title(k))+'</div><h1>'+e(name)+'</h1></div>'+save+'</div>'
 text+=('<p class="intro">'+e(x['intro'])+'</p>' if x['intro']else '')
 text+='<div class="copy">'+content+'</div>'
 main='<div class="wrap inner">'+heading(title(k),urlname(k))+'<div class="reading"><article>'+text+'</article>'+side+'</div></div>'
 desc=x['intro']or(name+' · '+title(k)+' in Songs of Warhammer for Songs of Syx.')
 layout(route,name,desc,main,'article '+k,plan=k=='classes')

if __name__=='__main__':
 if not db or not ver:raise ValueError('Incomplete article folder')
 out.mkdir(exist_ok=True)
 for folder,dirs,files in os.walk(out):
  for leaf in dirs+files:
   path=Path(folder,leaf)
   if path.is_symlink() or (hasattr(path,'is_junction') and path.is_junction()):raise ValueError('Links are not permitted in the build directory')
 def copy_asset(src,dst):
  st=os.stat(src)
  if os.path.isfile(dst):
   old=os.stat(dst)
   if (st.st_size,st.st_mtime_ns)==(old.st_size,old.st_mtime_ns):return dst
  return shutil.copy2(src,dst)
 shutil.copytree(public,out,dirs_exist_ok=True,copy_function=copy_asset)
 write('lookup.json',compact({'names':{k:title(k)for k in db},'items':search}))
 home();staticPages()
 for k in db:index(k)
 if '--quick' in sys.argv:
  preview=['/guides/wards/','/guides/start/','/realms/the-empire/','/goods/holy-wards/','/classes/skryre-warlock-engineer/','/dungeons/tallow-drain/']
  for page in preview:
   if page in articles:detail(articles[page])
 else:
  for obj in articles.values():detail(obj)
  write('robots.txt','User-agent: *\nAllow: /\nSitemap: '+root+'/sitemap.xml\n')
  write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+root+url+'</loc></url>\n'for url in sorted(pages)if url not in ('/404.html','/contribute/','/saved/','/search/'))+'</urlset>')
 print('Built',len(pages),'pages for',ver)

