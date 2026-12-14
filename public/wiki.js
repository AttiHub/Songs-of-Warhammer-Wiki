'use strict';
(() => {
const $=(q,s=document)=>s.querySelector(q), $$=(q,s=document)=>Array.from(s.querySelectorAll(q))
const node=(tag,cls,t)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(t!=null)x.textContent=t;return x}
const query=new URLSearchParams(location.search), route=location.pathname
const mode=document.body.classList, small=window.matchMedia('(prefers-reduced-motion: reduce)')
const local=k=>{try{return localStorage.getItem(k)}catch{return null}}
const bookmarks=()=>{try{const a=JSON.parse(local('codex:saved'));return Array.isArray(a)?a.filter(s=>typeof s==='string'):[]}catch{return []}}
let timer
function notify(text){const toast=$('#toast');toast.textContent=text;toast.hidden=false;clearTimeout(timer);timer=setTimeout(()=>toast.hidden=true,3600)}
const safePath=t=>typeof t==='string'&&/^\/[a-z]+\/[a-z0-9-]+\/$/.test(t)
const fold=s=>String(s||'').normalize('NFKD').replace(/\p{M}+/gu,'').toLowerCase().replace(/['’]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const getJson=async p=>{const response=await fetch(p,{credentials:'omit'});if(!response.ok)throw Error(response.status);return response.json()}
let catalogue
function catalogueRows(data){
  const rows=data.items.map(([url,name,group,img,extra],i)=>{
   if(!safePath(url))throw Error('Bad entry')
   const section=url.split('/')[1],key=fold(name),tags=fold(group+' '+data.names[section])
   return {url,name,group,img,section,i,key,tags,kind:data.names[section],text:key+' '+tags+' '+fold(extra)}
  })
  return {rows,by:new Map(rows.map(r=>[r.url,r]))}
}
function lookup(){
 if(!catalogue)catalogue=getJson('/lookup.json').then(catalogueRows).catch(e=>{catalogue=null;throw e})
 return catalogue
}
const nav=$('#nav'), burger=$('#burger'), panel=$('.find-panel'), menus=$$('.menu')
function toggleNav(open){
 nav.classList.toggle('open',open)
 burger.setAttribute('aria-expanded',String(open))
 burger.setAttribute('aria-label',open?'Close navigation':'Open navigation')
 if(!open)menus.forEach(m=>m.open=false)
}
burger.addEventListener('click',()=>toggleNav(!nav.classList.contains('open')))
menus.forEach(x=>x.addEventListener('toggle',()=>{if(x.open)menus.forEach(y=>{if(y!==x)y.open=false})}))
document.addEventListener('click',e=>{
 if(!e.target.closest('.menu'))menus.forEach(x=>x.open=false)
 if(!e.target.closest('#mast'))toggleNav(false)
 if(!e.target.closest('.searchbox'))hideSuggestions()
 if(panel&&!e.target.closest('.find-panel,[data-open-search]'))panel.hidden=true
})
const row=$('.realm-row')
if(row){
 const back=$('[data-shift="-1"]'),next=$('[data-shift="1"]')
 function ends(){back.disabled=row.scrollLeft<2;next.disabled=row.scrollLeft>row.scrollWidth-row.clientWidth-2}
 function shift(direction){
  const pitch=row.children[1].offsetLeft-row.children[0].offsetLeft
  row.scrollBy({left:pitch*direction*Math.max(1,Math.floor((row.clientWidth+12)/pitch)-1),behavior:small.matches?'auto':'smooth'})
 }
 back.onclick=()=>shift(-1);next.onclick=()=>shift(1)
 row.addEventListener('scroll',ends,{passive:true});window.addEventListener('resize',ends);ends()
}
const pin=$('.bookmark-btn')
if(pin){
 function check(){
  const saved=bookmarks().includes(route)
  pin.setAttribute('aria-pressed',String(saved));$('span',pin).textContent=saved?'Saved':'Save'
  pin.title=saved?'Remove from saved articles':'Save article'
  pin.setAttribute('aria-label',pin.title)
 }
 check()
 pin.onclick=()=>{
  const all=new Set(bookmarks()),save=!all.has(route)
  if(save)all.add(route);else all.delete(route)
  try{localStorage.setItem('codex:saved',JSON.stringify([...all]));check();notify(save?'Saved in this browser':'Removed from saved articles')}
  catch{notify('This browser does not allow saving articles.')}
 }
 window.addEventListener('storage',check)
}
function rank(items,value,tag=''){
 const term=fold(value),words=term.split(' ').filter(Boolean).slice(0,12), scored=[]
 if(!term)return tag?items.filter(x=>x.group===tag):items
 for(const x of items){
  if(tag&&x.group!==tag)continue
  if(!words.every(w=>x.text.includes(w)))continue
  let points=x.key===term?1000:x.key.startsWith(term)?710:x.key.includes(term)?600:words.every(w=>x.key.includes(w))?480:x.text.includes(term)?290:160
  if(x.section==='guides')points+=32
  if(!x.tags.includes(term))points+=12
  if(x.key.includes(words[0]))points+=40
  scored.push({x,points})
 }
 return scored.sort((a,b)=>b.points-a.points||a.x.key.length-b.x.key.length||a.x.i-b.x.i).map(q=>q.x)
}
function img(x){
 const a=node('div','thumb')
 if(x.img){
  const realm=x.img.startsWith('/images/')&&x.img.endsWith('.webp'),pic=node('img',realm?'portrait':'')
  pic.alt='';pic.loading='lazy'
  if(realm){
   const box=node('picture'),source=node('source')
   source.type='image/avif';source.srcset=x.img.slice(0,-5)+'.avif'
   box.append(source,pic);a.append(box)
  }else a.append(pic)
  pic.src=x.img
 }
 else a.textContent=x.name[0]
 return a
}
function entry(x,simple=false){
 const a=node('a','entry'),inner=node('div')
 a.href=x.url
 inner.append(node('strong',null,x.name),node('small',null,[simple?'':x.kind,x.group].filter(Boolean).join(' · ')||x.kind))
 a.append(img(x),inner)
 return a
}
function entries(dest,list,simple=false,emptyText='No matching articles. Try a shorter name or a different group.'){
 dest.replaceChildren()
 if(!list.length){dest.append(node('p',null,emptyText));return}
 const wrap=node('div','entries')
 for(const x of list)wrap.append(entry(x,simple))
 dest.append(wrap)
}
const search=$('.searchbox'), searchOpen=$('[data-open-search]'), input=search&&$('input',search),drop=search&&$('.search-drop',search),hits=$('#found')
let active=-1,seq=0
function hideSuggestions(){
 seq++;active=-1;if(!drop)return
 drop.hidden=true;input.removeAttribute('aria-activedescendant');input.setAttribute('aria-expanded','false')
}
function focusSearch(){
 if(!input){location.assign('/search/');return}
 toggleNav(false)
 if(panel)panel.hidden=false
 if(panel)window.scrollTo(0,0)
 input.focus()
 if(input.value)input.select()
}
searchOpen.onclick=e=>{if(e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();focusSearch()}
if(panel)$('.close-search').onclick=()=>{panel.hidden=true;hideSuggestions();searchOpen.focus()}
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return
 if(e.key==='/'&&!e.target.matches('input,textarea,select,[contenteditable]')){e.preventDefault();focusSearch()}
 if(e.key==='Escape'){
  if(drop&&!drop.hidden){hideSuggestions();return}
  if(panel&&!panel.hidden){panel.hidden=true;searchOpen.focus()}
  toggleNav(false)
 }
})
const results=$('#results')
if(input){
 input.maxLength=160
 input.addEventListener('focus',()=>lookup().catch(()=>{}))
 async function suggest(){
  const req=++seq,value=input.value.trim()
  if(!value||results){hideSuggestions();return}
  try{
   const {rows}=await lookup()
   if(req!==seq)return
   const selected=rank(rows,value)
   hits.replaceChildren()
   selected.slice(0,6).forEach((x,i)=>{
    const a=node('a');a.href=x.url;a.setAttribute('role','option');a.id='choice'+i;a.setAttribute('aria-selected','false')
    if(x.img)a.append(img(x).firstChild)
    a.append(node('span',null,x.name),node('small',null,x.kind));hits.append(a)
   })
   if(!selected.length)hits.append(node('span',null,'No matches. Try fewer words.'))
   if(selected.length>6){
    const all=node('a',null,'See all '+selected.length+' results →')
    all.href='/search/?q='+encodeURIComponent(value);all.id='choice6';all.setAttribute('role','option');all.setAttribute('aria-selected','false');hits.append(all)
   }
   active=-1;input.removeAttribute('aria-activedescendant');input.setAttribute('aria-expanded','true');drop.hidden=false
  }catch{notify('Search could not load. Please check your connection and retry.')}
 }
 if(!results)input.addEventListener('input',suggest)
 input.addEventListener('keydown',ev=>{
  if(drop.hidden)return
  const opt=$$('a',hits)
  if(!opt.length)return
  if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){
   ev.preventDefault()
   active=(active+(ev.key==='ArrowDown'?1:active<0?0:-1)+opt.length)%opt.length
   opt.forEach((v,i)=>v.setAttribute('aria-selected',String(active===i)))
   input.setAttribute('aria-activedescendant',opt[active].id)
   opt[active].scrollIntoView({block:'nearest'})
  }else if(ev.key==='Enter'&&active>=0){ev.preventDefault();location.assign(opt[active].href)}
 })
 search.addEventListener('focusout',ev=>{if(ev.relatedTarget&&!search.contains(ev.relatedTarget))hideSuggestions()})
}


async function cataloguePage(){
 const saved=$('#bookmarks'),listed=$('#listed'),counter=$('#counter'),pages=$('#paginate')
 if(!results&&!saved&&!listed)return
 const {rows,by}=listed?catalogueRows(await getJson('/sections/'+listed.dataset.key+'.json')):await lookup()
 if(saved){
  const redraw=()=>entries(saved,bookmarks().reverse().map(url=>by.get(url)).filter(Boolean),false,'No saved articles yet. Use the bookmark on an article to keep it here.')
  window.addEventListener('pageshow',redraw);window.addEventListener('storage',redraw);redraw();return
 }
 const subset=rows
 const searcher=listed?$('#filter'):input,group=$('#group'),order=$('#order')
 searcher.value=(query.get('q')||'').slice(0,160)
 if(group&&Array.from(group.options).some(x=>x.value===query.get('group')))group.value=query.get('group')
 if(order&&['up','down'].includes(query.get('sort')))order.value=query.get('sort')
 let page=Math.max(1,parseInt(query.get('p'),10)||1),limit=60
 function update(scroll=false){
  const text=searcher.value.trim(),selection=group?.value||'',dir=order?.value||''
  const hits=rank(subset,text,selection).slice()
  if(dir)hits.sort((a,b)=>a.name.localeCompare(b.name,'en')*(dir==='down'?-1:1))
  const max=Math.ceil(hits.length/limit)
  page=Math.min(page,max||1)
  const params=new URLSearchParams()
  if(text)params.set('q',text)
  if(selection)params.set('group',selection)
  if(dir)params.set('sort',dir)
  if(page>1)params.set('p',page)
  const path=route+(params.size?'?'+params.toString():'')
  if(path!==route+location.search)history.replaceState(null,'',path)
  const start=(page-1)*limit,total=hits.length
  counter.textContent=total?(start+1)+'–'+Math.min(start+limit,total)+' of '+total.toLocaleString('en-US')+' '+(total===1?'article':'articles'):''
  entries(listed||results,hits.slice(start,start+limit),!!listed)
  pages.replaceChildren()
  if(max>1){
   const a=node('button',null,'Previous'),b=node('button',null,'Next')
   a.disabled=page===1;b.disabled=page===max
   a.onclick=()=>{page--;update(true)};b.onclick=()=>{page++;update(true)}
   pages.append(a,node('span',null,'Page '+page+' of '+max),b)
  }
  if(scroll){counter.tabIndex=-1;counter.focus({preventScroll:true});counter.scrollIntoView({block:'start'})}
 }
 const refresh=()=>{page=1;update()}
 let debounce
 searcher.oninput=()=>{clearTimeout(debounce);debounce=setTimeout(refresh,100)}
 if(group)group.onchange=refresh
 if(order)order.onchange=refresh
 if(results)search.onsubmit=e=>{e.preventDefault();refresh()}
 update()
}
cataloguePage().catch(()=>notify('Could not load the index. Reload this page to try again.'))
const suggest=$('#suggest')
if(suggest){
 const page=query.get('page')
 let target=''
 if(safePath(page))lookup().then(({by})=>{
  const item=by.get(page)
  if(item&&!suggest.elements.article.value){target=item.url;suggest.elements.article.value=item.name}
 }).catch(()=>notify('Please enter the article name.'))
 suggest.addEventListener('submit',ev=>{
  ev.preventDefault()
  const {article,change,evidence,version}=Object.fromEntries(new FormData(suggest))
  if([article,change,evidence,version].some(v=>!v.trim())){notify('Please complete every field.');return}
  const link=new URL('https://github.com/AttiHub/Songs-of-Warhammer-Wiki/issues/new')
  const plain=text=>text.trim().replace(/@/g,'＠').split(/\r?\n/).map(l=>'> '+l).join('\n')
  link.searchParams.set('title','Wiki edit — '+article.trim().replace(/@/g,'＠').slice(0,130))
  link.searchParams.set('body','### Article\n'+plain(article)+(target?'\n\nhttps://songs-of-warhammer.onrender.com'+target:'')+'\n\n### Game version\n'+plain(version)+'\n\n### Proposed change\n'+plain(change)+'\n\n### Evidence and steps to reproduce\n'+plain(evidence))
  if(link.href.length>7400){notify('Please shorten the text. More details can be added on GitHub.');return}
  location.assign(link.href)
 })
}
})()

