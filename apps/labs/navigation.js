(async () => {
  const session = await fetch("/api/session");
  if (!session.ok) return;
  const {actor, role, surfaces} = await session.json();
  if (!surfaces) return;
  const reviewer = role === "reviewer";
  const host = document.createElement("div");
  const root = host.attachShadow({mode:"open"});
  const make = (tag, text="") => {
    const node=document.createElement(tag);
    node.textContent=text;
    return node;
  };
  const style=make("style",`
    :host {position:fixed;bottom:14px;right:16px;z-index:2147483640;font:14px/1.45 system-ui;color:#f3f3ee}
    :host([inline]) {position:static;display:block}
    :host([inline]) section {width:auto;max-height:none}
    button,a,textarea,select {font:inherit;padding:9px 13px;border-radius:8px;border:1px solid #474754;color:inherit;background:#252633}
    button,a {cursor:pointer;text-decoration:none}
    button:hover,a:hover,.launch {background:#c8fc63;color:#161721}
    section {width:min(420px,calc(100vw - 64px));max-height:70vh;overflow:auto;background:#14151c;border:1px solid #565469;padding:14px;border-radius:14px;box-shadow:0 16px 64px #0007;margin-bottom:8px}
    nav,form {display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}
    .launch {float:right;font-weight:bold}
    article {border-top:1px solid #424152;padding:12px 0;overflow-wrap:anywhere}
    small {color:#cac0ff} textarea {width:100%} p {white-space:pre-wrap}
  `);
  const launch=make("button","◐ Labs");
  launch.className="launch";
  const panel=make("section");
  panel.hidden=true;
  const nav=make("nav");
  const links=[["Riset","/"],["Web","/web"],["Community","/community"]];
  if(reviewer) links.push(["Platform","/dashboard"],["LAW","/aws"]);
  for(const [label,path] of links){
    const link=make("a",label);
    link.href=path;
    nav.append(link);
  }
  const list=make("div");
  const message=make("p");
  message.setAttribute("role","status");
  const heading=make("b",reviewer?"Moderasi pengajuan":"Pengajuan saya");
  panel.append(make("small",actor+" · "+role),nav,heading,message,list);
  root.append(style,panel,launch);
  document.body.append(host);
  let page=0,caseId="",generation=0;
  async function refresh(){
    message.textContent="Memuat…";
    try{
      const run=++generation;
      const result=await fetch("/api/submissions?"+new URLSearchParams({page,case_id:caseId}));
      if(!result.ok)throw Error();
      const {items,more}=await result.json();
      if(run!==generation)return;
      list.replaceChildren();
      message.textContent=items.length?"":"Belum ada pengajuan.";
      for(const row of items){
        const card=make("article");
        card.append(make("small","#"+row.id+" · "+row.case_id+" · "+row.state),
          make("p",row.body),make("p","Sumber: "+(row.source||"belum tersedia")),
          make("small",row.actor+" · "+row.created+" UTC"));
        if(row.reviewer)card.append(make("p",row.reviewer+" · "+row.note));
        if(reviewer && row.state==="pending"){
          const form=make("form"),note=make("textarea"),state=make("select"),save=make("button","Simpan");
          for(const [label,value] of [["Terima","accepted"],["Tolak","rejected"]]){
            const opt=make("option",label);opt.value=value;state.append(opt);
          }
          note.placeholder="Alasan keputusan";note.required=true;note.maxLength=2000;
          form.append(note,state,save);
          form.onsubmit=async e=>{
            e.preventDefault();
            save.disabled=true;
            try{
              const res=await fetch("/api/submissions/"+row.id+"/decision",{
                method:"POST",headers:{"Content-Type":"application/json","X-Labs":"community"},
                body:JSON.stringify({state:state.value,note:note.value})
              });
              if(res.status===409){await refresh();message.textContent="Pengajuan telah diputuskan.";return}
              if(!res.ok)throw Error();
              await refresh();
            }catch{message.textContent="Keputusan belum tersimpan.";save.disabled=false}
          };
          card.append(form);
        }
        list.append(card);
      }
      for(const [label,delta] of [["Sebelumnya",-1],["Berikutnya",1]]){
        if(delta<0?!page:!more)continue;
        const b=make("button",label);
        b.onclick=()=>{page+=delta;refresh()};
        list.append(b);
      }
    }catch{message.textContent="Pengajuan tidak dapat dimuat."}
  }
  launch.onclick=()=>{
    panel.hidden=!panel.hidden;
    launch.textContent=panel.hidden?"◐ Labs":"Tutup";
    if(!panel.hidden)refresh();
  };
  window.addEventListener("submission-created",()=>{page=0;if(panel.hidden)launch.click();else refresh()});
  function position(){
    const slot=document.querySelector("[data-labs-inbox]");
    const target=slot||document.body;
    if(host.parentElement===target && caseId===(slot?.dataset.labsInbox||""))return;
    target.append(host);
    caseId=slot?.dataset.labsInbox||"";
    host.toggleAttribute("inline",Boolean(slot));
    launch.hidden=Boolean(slot);
    panel.hidden=!slot;
    launch.textContent="◐ Labs";
    page=0;
    if(slot)refresh();
  }
  new MutationObserver(position).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["data-labs-inbox"]});
  position();
})();
