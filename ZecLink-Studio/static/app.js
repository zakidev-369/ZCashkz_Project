"use strict";
const $=id=>document.getElementById(id);
const testAddress="ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez";
let mode="create",current=null,generation=0;
const hide=(el,yes)=>el.classList.toggle("hidden",yes);
const text=(el,val)=>{el.textContent=val};
function tag(name,content,classes){const el=document.createElement(name);if(content!==undefined)text(el,content);if(classes)el.className=classes;return el;}
async function api(endpoint,payload){
  const res=await fetch("/api/"+endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  const data=await res.json();
  if(!res.ok)throw new Error(data.error||"Validation failed.");
  return data;
}
function clearResult(){
  generation++;
  current=null;hide($("result"),true);hide($("empty"),false);hide($("error"),true);
  $("status").className="status neutral";text($("status"),"Awaiting input");
}
function selectMode(next){
  mode=next;clearResult();
  for(const name of ["create","inspect"]){
    const active=name===next;hide($(name+"-panel"),!active);$(name+"-tab").classList.toggle("active",active);$(name+"-tab").setAttribute("aria-selected",String(active));
  }
}
function updateRecipients(){
  const rows=[...$("recipients").children];
  rows.forEach((row,i)=>{
    text(row.querySelector("h3"),"Recipient "+(i+1));
    hide(row.querySelector(".remove"),rows.length===1);
    text(row.querySelector(".unit"),$("network").value==="testnet"?"TAZ":"ZEC");
    row.querySelector(".address").placeholder=$("network").value==="testnet"?"utest1… or ztestsapling1…":"u1… or zs1…";
  });
  $("add").disabled=rows.length>=5;text($("count"),rows.length+"/5");
}
function addRecipient(initial={}){
  if($("recipients").children.length>=5)return;
  const node=$("recipient-template").content.firstElementChild.cloneNode(true);
  const fields={address:".address",amount:".amount-field",label:".label-field",memo:".memo",message:".message"};
  for(const [key,selector] of Object.entries(fields))node.querySelector(selector).value=initial[key]||"";
  const memo=node.querySelector(".memo"),count=node.querySelector(".memo-count"),feedback=node.querySelector(".address-feedback"),address=node.querySelector(".address");
  let timer, seq=0;
  function bytes(){const n=new TextEncoder().encode(memo.value).length;text(count,n+" / 512 bytes");count.style.color=n>512?"var(--error)":"";}
  async function check(){
    const stamp=++seq, value=address.value.trim();
    if(!value){text(feedback,"");feedback.className="address-feedback";return;}
    try{
      const info=await api("address",{address:value});
      if(stamp!==seq||value!==address.value.trim())return;
      feedback.className="address-feedback good";
      const wrong=info.network!==$("network").value;
      const blocked=$("guard").checked&&info.transparent;
      if(wrong||blocked){feedback.className="address-feedback bad";text(feedback,wrong?"Network mismatch.":"Contains a transparent receiver; disable the guard only if intended.");}
      else text(feedback,"✓ "+info.type+" · "+info.network+" · "+info.receivers.join(", "));
    }catch(e){if(stamp!==seq||value!==address.value.trim())return;feedback.className="address-feedback bad";text(feedback,e.message);}
  }
  node._check=check;
  node.addEventListener("input",e=>{
    clearResult();hide($("demo-notice"),true);bytes();
    if(e.target===address){seq++;clearTimeout(timer);timer=setTimeout(check,250);}
  });
  node.querySelector(".remove").addEventListener("click",()=>{node.remove();updateRecipients();clearResult();});
  $("recipients").append(node);bytes();updateRecipients();if(initial.address)check();
}
function getPayments(){
  return [...$("recipients").children].map(row=>({address:row.querySelector(".address").value.trim(),amount:row.querySelector(".amount-field").value.trim(),label:row.querySelector(".label-field").value,memo:row.querySelector(".memo").value,message:row.querySelector(".message").value}));
}
function renderQR(uri){
  const canvas=$("qr");
  hide(canvas,false);$("download-qr").disabled=false;
  try{
    const qr=new QRCode(-1,0); // error-correction level M
    qr.addData(uri);qr.make();
    const n=qr.getModuleCount(),scale=Math.max(3,Math.floor(720/(n+8))), size=(n+8)*scale;
    canvas.width=canvas.height=size;
    const ctx=canvas.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,size,size);ctx.fillStyle="#000";
    for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(qr.isDark(r,c))ctx.fillRect((c+4)*scale,(r+4)*scale,scale,scale);
    text($("qr-note"),"Scan with a ZIP 321-compatible wallet");
  }catch(e){hide(canvas,true);$("download-qr").disabled=true;text($("qr-note"),"Link too large for the QR encoder. Copy the URI instead.");}
}
function render(data){
  current=data;hide($("error"),true);hide($("empty"),true);hide($("result"),false);
  $("status").className="status valid";text($("status"),"Encoding valid");
  text($("total"),data.total===null?"Not fixed":data.total+" "+(data.network==="testnet"?"TAZ":"ZEC"));
  text($("result-network"),data.network.toUpperCase());text($("recipient-count"),data.payments.length+" recipient"+(data.payments.length===1?"":"s"));
  $("uri-output").value=data.uri;renderQR(data.uri);
  $("details").replaceChildren();
  for(const p of data.payments){
    const item=tag("div",undefined,"detail"),head=tag("div",undefined,"detail-head");
    head.append(tag("h3",p.label||"Recipient "+(p.index+1)),tag("span",p.type+(p.transparent?" · public receiver":""),"type"+(p.transparent?" transparent":"")));
    item.append(head,tag("p",p.address,"full-address"),tag("p","Receivers: "+p.receivers.join(", ")),tag("p","Amount: "+(p.amount===null?"Payer enters amount":p.amount+" "+(data.network==="testnet"?"TAZ":"ZEC")+" · "+p.zatoshi+" zatoshis")));
    if(p.memo_base64url!==null)item.append(tag("p","Memo ("+p.memo_bytes+" bytes): "+(p.memo===null?"Binary / non-UTF-8":p.memo)),tag("p","Base64url: "+p.memo_base64url,"full-address"));
    if(p.message)item.append(tag("p","Message: "+p.message));
    $("details").append(item);
  }
  $("warnings").replaceChildren();
  if(data.warnings.length){
    const notice=tag("div",undefined,"notice warning"),list=tag("ul");
    notice.append(tag("strong","Review before sharing"));
    data.warnings.forEach(w=>list.append(tag("li",w)));notice.append(list);$("warnings").append(notice);
  }
}
async function submit(endpoint,payload){
  clearResult();const token=generation;text($("status"),"Checking…");
  try{
    const data=await api(endpoint,payload);if(token===generation)render(data);
  }catch(e){
    if(token!==generation)return;
    $("status").className="status invalid";text($("status"),"Invalid request");text($("error"),e.message);hide($("error"),false);
  }
}
$("create-tab").addEventListener("click",()=>selectMode("create"));
$("inspect-tab").addEventListener("click",()=>selectMode("inspect"));
$("add").addEventListener("click",()=>{addRecipient();clearResult();});
$("network").addEventListener("change",()=>{clearResult();updateRecipients();for(const row of $("recipients").children)row._check();});
$("guard").addEventListener("change",()=>{clearResult();for(const row of $("recipients").children)row._check();});
$("builder").addEventListener("submit",e=>{e.preventDefault();submit("build",{payments:getPayments(),network:$("network").value,shielded_only:$("guard").checked});});
$("demo").addEventListener("click",()=>{
  $("recipients").replaceChildren();$("network").value="testnet";$("guard").checked=true;
  addRecipient({address:testAddress,amount:"0.025",label:"Campus workshop",memo:"REF-2026-001",message:"Workshop participation"});hide($("demo-notice"),false);
  submit("build",{payments:getPayments(),network:"testnet",shielded_only:true});
});
$("inspect").addEventListener("click",()=>submit("inspect",{uri:$("inspect-uri").value.trim(),network:$("inspect-network").value,shielded_only:$("inspect-guard").checked}));
for(const id of ["inspect-uri","inspect-network","inspect-guard"])$(id).addEventListener("input",clearResult);
$("inspect-demo").addEventListener("click",()=>{
  $("inspect-uri").value="zcash:"+testAddress+"?amount=1&memo=VGhpcyBpcyBhIHNpbXBsZSBtZW1vLg&message=Test%20example";
  $("inspect-network").value="testnet";$("inspect-guard").checked=true;$("inspect").click();
});
$("copy").addEventListener("click",async()=>{
  if(!current)return;
  try{await navigator.clipboard.writeText(current.uri);text($("copy"),"Copied!");setTimeout(()=>text($("copy"),"Copy link"),1800);}
  catch(e){$("uri-output").select();if(document.execCommand("copy")){text($("copy"),"Copied!");setTimeout(()=>text($("copy"),"Copy link"),1800);}else text($("copy"),"Select and copy URI");}
});
$("download-qr").addEventListener("click",()=>{if(current&&!$("download-qr").disabled){const a=tag("a");a.download="zeclink-request.png";a.href=$("qr").toDataURL("image/png");a.click();}});
addRecipient();
