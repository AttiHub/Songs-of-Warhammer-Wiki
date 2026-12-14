'use strict';
const CodexBuild=(()=>{
 const budget=level=>Math.max(0,level-9)
 const total=ranks=>ranks.reduce((a,b)=>a+b,0)
 function needed(node,nodes,ranks){
  let prior=0
  for(const t of nodes)if(t.branch===node.branch&&t.row<node.row)prior+=ranks[t.id]
  return Math.max(0,node.min-prior)
 }
 function valid(nodes,ranks,level){
  if(!Number.isInteger(level)||level<1||level>60||ranks.length!==63||total(ranks)>budget(level))return false
  const byId=new Map(nodes.map(t=>[t.id,t]))
  for(let i=0;i<63;i++){
   if(ranks[i]===0)continue
   const t=byId.get(i)
   if(!t||!Number.isInteger(ranks[i])||ranks[i]<0||ranks[i]>t.max||needed(t,nodes,ranks))return false
   if(t.parent>=0&&ranks[t.parent]!==byId.get(t.parent)?.max)return false
  }
  return true
 }
 function decode(str,nodes){
  if(!/^(?:[1-9]|[1-5][0-9]|60)\.[0-5]{63}$/.test(str))return null
  const [n,r]=str.split('.'),level=Number(n),ranks=Array.from(r,Number)
  return valid(nodes,ranks,level)?{level,ranks}:null
 }
 return {budget,total,valid,needed,decode}
})()
if(typeof module!=='undefined'&&module.exports)module.exports=CodexBuild
if(typeof document!=='undefined'){
 const planner=document.querySelector('.planner')
 if(planner){
  const box=q=>planner.querySelector(q)
  const el=box('.character-level'),msg=box('.plan-help'),info=box('.inspect'),plus=box('.plus'),minus=box('.remove')
  const nodes=Array.from(planner.querySelectorAll('.talent'),btn=>{
   const d=btn.dataset
   return {id:+d.id,row:+d.row,branch:+btn.closest('.branch').dataset.branch,parent:+d.parent,max:+d.max,min:+d.min,name:d.name,btn,
    values:Array.from(document.getElementById('rank-'+d.id).children,li=>li.textContent)}
  })
  const {budget,total,valid,needed,decode}=CodexBuild
  let current=nodes[0],ranks=Array(63).fill(0),level=60
  const initial=msg.textContent
  const url=new URL(location.href),code=url.searchParams.get('build')
  if(code!==null){
   const saved=decode(code,nodes)
   if(saved){level=saved.level;ranks=saved.ranks;current=nodes.find(t=>ranks[t.id])||current;msg.textContent='Shared build loaded.'}
   else msg.textContent='This build is invalid for this class and level. Showing an empty tree.'
  }
  function updateURL(){
   const addr=new URL(location.href)
   if(level===60&&!total(ranks))addr.searchParams.delete('build')
   else addr.searchParams.set('build',level+'.'+ranks.join(''))
   history.replaceState(null,'',addr)
  }
  function proposal(t,change){
   const copy=ranks.slice()
   copy[t.id]+=change
   return valid(nodes,copy,level)?copy:null
  }
  function redraw(){
   el.value=String(level)
   const balance=budget(level)-total(ranks),used=[0,0,0]
   box('.bank').textContent=balance+' of '+budget(level)+' available'
   for(const t of nodes){
    const r=ranks[t.id]
    t.btn.setAttribute('aria-pressed',String(t===current))
    t.btn.setAttribute('aria-label',t.name+', rank '+r+' of '+t.max)
    t.btn.querySelector('span').textContent=r+'/'+t.max
    t.btn.classList.toggle('spent',r>0)
    t.btn.classList.toggle('unavailable',!r&&!proposal(t,1))
    t.btn.classList.toggle('prereq',t.parent>=0)
    used[t.branch]+=r
   }
   for(const b of planner.querySelectorAll('.branch'))b.querySelector('h3 span').textContent=String(used[+b.dataset.branch])
   const t=current,r=ranks[t.id],parent=nodes.find(n=>n.id===t.parent),left=needed(t,nodes,ranks),advice=[]
   box('.inspect b').textContent=t.name+' · '+r+'/'+t.max
   box('.current').textContent=r?'Current · '+t.values[r-1]:''
   box('.next').textContent=r<t.max?'Next · '+t.values[r]:'At maximum rank.'
   plus.disabled=!proposal(t,1);minus.disabled=!proposal(t,-1)
   if(left)advice.push('Spend '+left+' more in earlier rows of this branch.')
   if(parent)advice.push('Requires '+parent.name+' at '+parent.max+'/'+parent.max+'.')
   if(r&&minus.disabled)advice.push('Refund dependent talents first.')
   if(!balance&&r<t.max)advice.push('No points left at this level.')
   box('.inspect small').textContent=advice.join(' ')
   if(matchMedia('(max-width:725px)').matches){
    t.btn.closest('.branch').append(info)
   }else if(info.parentNode!==planner)planner.append(info)
  }
  function change(t,amount){
   current=t
   const next=proposal(t,amount)
   if(next){ranks=next;msg.textContent=initial;updateURL()}
   redraw()
  }
  nodes.forEach(t=>{
   t.btn.onclick=()=>{
    current=t;redraw()
    if(matchMedia('(max-width:725px)').matches&&info.getBoundingClientRect().bottom>innerHeight)info.scrollIntoView({block:'nearest'})
   }
   t.btn.oncontextmenu=ev=>{ev.preventDefault();change(t,-1)}
   t.btn.onkeydown=ev=>{if(ev.key==='+'||ev.key==='-'){ev.preventDefault();change(t,ev.key==='+'?1:-1)}}
  })
  el.onchange=()=>{
   const n=Number(el.value)
   if(!valid(nodes,ranks,n)){
    msg.textContent=total(ranks)>0?'Refund points first. This build needs at least level '+(total(ranks)+9)+'.':'Enter a level from 1 to 60.'
    el.value=String(level);return
   }
   level=n;msg.textContent=initial;redraw();updateURL()
  }
  plus.onclick=()=>change(current,1);minus.onclick=()=>change(current,-1)
  box('.clear-plan').onclick=()=>{ranks.fill(0);msg.textContent='All talent points refunded.';redraw();updateURL()}
  box('.share-plan').onclick=async()=>{
   try{await navigator.clipboard.writeText(location.href);msg.textContent='Build link copied.'}
   catch{msg.textContent='Copy the current address to share this build.'}
  }
  info.setAttribute('aria-live','polite')
  matchMedia('(max-width:725px)').addEventListener('change',redraw)
  redraw()
 }
}
