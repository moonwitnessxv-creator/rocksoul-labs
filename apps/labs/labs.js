const $=s=>document.querySelector(s)
function el(tag,text){const x=document.createElement(tag);x.textContent=text;return x}
function button(label,click){const x=el('button',label);x.onclick=click;return x}
let domain='RELATIONSHIP',offset=0,q='',key='',role,seq=0
async function api(path,opts){
 const res=await fetch('/api/'+path,opts)
 if(!res.ok)throw Error('Permintaan gagal ('+res.status+')')
 return res.json()
}
window.onunhandledrejection=e=>$('#error').textContent=e.reason.message
async function browse(){
 const id=++seq
 const data=await api('search?'+new URLSearchParams({domain,offset,q,queue:Number($('#queue').checked)}))
 if(id!==seq)return
 $('#list').replaceChildren()
 if(!data.items.length)$('#list').textContent='Tidak ada hasil.'
 for(const row of data.items){
  const b=button(row.title,()=>openRecord(row.key))
  b.dataset.key=row.key;b.classList.toggle('active',key===row.key)
  b.append(el('br',''),el('small',row.domain+' / '+row.status));$('#list').append(b)
 }
 $('#prev').disabled=!offset;$('#next').disabled=!data.more;$('#page').textContent='Halaman '+(1+offset/30)
 $('section').scrollTop=0
 if(data.items.length)await openRecord(data.items[0].key)
 else{key='';$('#detail').replaceChildren();$('#review').hidden=true}
}
async function openRecord(k){
 key=k;$('#error').textContent='';$('#review').hidden=true
 const d=$('#detail');d.textContent='Memuat…'
 const r=await api('record?'+new URLSearchParams({key:k}))
 if(k!==key)return
 document.querySelectorAll('#list button').forEach(b=>b.classList.toggle('active',b.dataset.key===key))
 const link=el('a',r.path+(r.line?' #'+r.line:''))
 link.href='https://github.com/moonwitnessxv-creator/rocksoul-labs/blob/main/'+r.path+(r.line?'#L'+r.line:'');link.target='_blank';link.rel='noopener'
 d.replaceChildren(el('small',r.domain+' / '+r.status),el('h1',r.title),el('p',r.body.description||r.body.summary||r.key),link)
 d.append(el('h2','Graph · '+r.edges.length+' relasi'))
 for(const e of r.edges){
  const block=el('div','');block.className='edge'
  function node(id,title){const b=button(title||id+' · belum tersedia',()=>openRecord(id));b.disabled=!title||id===key;return b}
  block.append(node(e.src,e.fromTitle),el('span',e.label+' →'),node(e.dst,e.toTitle),el('small',e.status))
  if(e.origin!==key)block.append(button('Buka bukti',()=>openRecord(e.origin)))
  d.append(block)
 }
 const raw=el('details','');raw.open=!r.edges.length
 raw.append(el('summary','Data sumber dan bukti'),el('pre',JSON.stringify(r.body,null,2)));d.append(raw)
 d.append(el('h2','Riwayat review · '+r.history.length))
 for(const h of r.history)d.append(el('small',h.created+' UTC / '+h.actor+' / '+h.decision),el('p',h.note))
 $('#review').reset();$('#review').hidden=role!=='reviewer';$('article').scrollTop=0
}
$('#review').onsubmit=async e=>{
 e.preventDefault();const id=key
 await api('review',{method:'POST',headers:{'Content-Type':'application/json','X-Labs':'review'},body:JSON.stringify({key,decision:$('select').value,note:$('textarea').value})})
 if(key===id)await openRecord(id)
}
$('#find').onsubmit=e=>{e.preventDefault();q=$('input').value;offset=0;browse()}
$('#queue').onchange=()=>{offset=0;browse()}
$('#next').onclick=()=>{offset+=30;browse()}
$('#prev').onclick=()=>{offset=Math.max(0,offset-30);browse()}
async function init(){
 const data=await api('domains');role=data.role;$('#role').textContent=role
 for(const x of [{domain:'',total:data.counts.reduce((s,x)=>s+x.total,0)},...data.counts]){
  const b=button(x.domain||'SEMUA',()=>{domain=x.domain;offset=0;$('nav .active')?.classList.remove('active');b.classList.add('active');browse()})
  b.append(el('span',x.total));b.classList.toggle('active',domain===x.domain);$('nav').append(b)
 }
 await browse()
}
init()
