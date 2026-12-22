{
const ORDER=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];
const R={ib:12,ob:26,ti:96,to:116,di:150,do:172,num:189};
const IMP=[163,166,169,172,173,175,176,178,179];
const $=i=>document.getElementById(i);
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const MEMBERS=JSON.parse($('members-data').textContent);
const ME=JSON.parse($('me-data').textContent);
const SAVE_URL=document.body.dataset.saveUrl;
const KEY='darts-x01-v2-'+ME.id;
const memberName=id=>(MEMBERS.find(m=>m.id==id)||{}).name;
const uuid=()=>crypto.randomUUID?crypto.randomUUID():'10000000-1000-4000-8000-100000000000'.replace(/[018]/g,c=>(c^crypto.getRandomValues(new Uint8Array(1))[0]&15>>c/4).toString(16));
let S;

/* ---------- board ---------- */
const pt=(r,a)=>[(r*Math.cos(a)).toFixed(2),(r*Math.sin(a)).toFixed(2)];
function sector(r1,r2,a1,a2){const [x1,y1]=pt(r2,a1),[x2,y2]=pt(r2,a2),[x3,y3]=pt(r1,a2),[x4,y4]=pt(r1,a1);
return `M${x1} ${y1}A${r2} ${r2} 0 0 1 ${x2} ${y2}L${x3} ${y3}A${r1} ${r1} 0 0 0 ${x4} ${y4}Z`}
function drawBoard(){
 let h=`<circle r="202" fill="#111"/>`;
 ORDER.forEach((n,i)=>{
  const c=(i*18-90)*Math.PI/180,a1=c-Math.PI/20,a2=c+Math.PI/20,dark=i%2==0;
  const base=dark?'#1b1b1b':'#efe3c4',ring=dark?'#c8282d':'#17803f';
  [[R.ob,R.ti,1,base],[R.ti,R.to,3,ring],[R.to,R.di,1,base],[R.di,R.do,2,ring]].forEach(([r1,r2,m,f])=>
   h+=`<path d="${sector(r1,r2,a1,a2)}" fill="${f}" data-v="${n}" data-m="${m}"><title>${['','','Double ','Treble '][m]}${n}</title></path>`);
  h+=`<path d="${sector(R.do,198,a1,a2)}" fill="#111" stroke="none" data-v="0" data-m="0" style="stroke:none"><title>Miss</title></path>`;
  const [x,y]=pt(R.num,c);h+=`<text x="${x}" y="${y}">${n}</text>`;
 });
 h+=`<circle r="${R.ob}" fill="#17803f" data-v="25" data-m="1" stroke="#bfb6a5"/><circle r="${R.ib}" fill="#c8282d" data-v="25" data-m="2" stroke="#bfb6a5"/>`;
 h=h.replace(/<circle r="(\d+)" fill="([^"]+)" data-v/g,'<path d="M0 -$1A$1 $1 0 1 1 0 $1A$1 $1 0 1 1 0 -$1Z" fill="$2" data-v');
 $('board').innerHTML=h;
}

/* ---------- checkout solver ---------- */
const DARTS=[];
for(let n=20;n>=1;n--)DARTS.push({l:'T'+n,s:3*n,m:3,p:1});
for(let n=20;n>=1;n--)DARTS.push({l:String(n),s:n,m:1,p:0});
DARTS.push({l:'25',s:25,m:1,p:3});
for(let n=20;n>=1;n--)DARTS.push({l:'D'+n,s:2*n,m:2,p:2});
DARTS.push({l:'Bull',s:50,m:2,p:3});
const DPREF=[40,32,36,24,20,16,8,50,12,28,4,30,38,34,26,22,18,14,10,6,2];
const finals=dbl=>dbl?DARTS.filter(d=>d.m==2):DARTS;
const fcost=(d,dbl)=>dbl?(DPREF.indexOf(d.s)*3):d.p*2+(d.m==1?0:1);
const cache={};
function checkout(r,n,dbl){
 if(r<=0||n<1||r>(dbl?170:180))return null;
 const k=r+'|'+n+'|'+dbl;if(k in cache)return cache[k];
 let best=null,bc=1e9;
 const F=finals(dbl),try_=(arr,c)=>{if(c<bc){bc=c;best=arr}};
 for(const f of F)if(f.s==r)try_([f.l],fcost(f,dbl));
 if(!best&&n>=2)for(const a of DARTS)for(const f of F)if(a.s+f.s==r)try_([a.l,f.l],100+fcost(f,dbl)+a.p*2+(a.s>=40?0:1));
 if(!best&&n>=3)for(const a of DARTS){if(a.m!=3&&a.s!=50&&a.s!=25)continue;for(const b of DARTS)for(const f of F)if(a.s+b.s+f.s==r)try_([a.l,b.l,f.l],200+fcost(f,dbl)+(20-a.s/3)+b.p*2)}
 return cache[k]=best;
}

/* ---------- state ---------- */
// A seat is {user:<member id>} or {user:null, guest:'name'}.
function defaultSeats(){
 const other=MEMBERS.find(m=>m.id!=ME.id);
 return [{user:ME.id,guest:''},other?{user:other.id,guest:''}:{user:null,guest:''},{user:null,guest:''},{user:null,guest:''}];
}
function fresh(){return{screen:'setup',cfg:{start:501,dbl:true,legs:3,seats:defaultSeats()},count:2,players:[],cur:0,starter:0,visit:null,log:[],hist:[],over:null,msg:'',matchId:null,save:null}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
function snap(){const c=JSON.parse(JSON.stringify(S));delete c.hist;S.hist.push(c);if(S.hist.length>150)S.hist.shift()}
function undo(){if(S.save&&S.save.state!='error')return;const p=S.hist.pop();if(!p)return;const h=S.hist;S=p;S.hist=h;S.msg='Undone';render()}
const P=()=>S.players[S.cur];

function seatProblem(){
 const seats=S.cfg.seats.slice(0,S.count),ids=seats.map(s=>s.user).filter(Boolean);
 if(new Set(ids).size!=ids.length)return'A member can only take one seat';
 const empty=seats.findIndex(s=>!s.user&&!s.guest.trim());
 if(empty>=0)return`Pick a member or type a guest name for player ${empty+1}`;
 return'';
}
function startMatch(){
 const bad=seatProblem();if(bad){S.msg=bad;render();return}
 S.players=S.cfg.seats.slice(0,S.count).map(s=>({
  name:s.user?memberName(s.user):s.guest.trim(),user:s.user||null,guest:s.user?'':s.guest.trim(),
  rem:S.cfg.start,legs:0,darts:0,scored:0,legDarts:0,hi:0,t180:0,ton:0,best:0,last:null}));
 S.screen='game';S.cur=0;S.starter=0;S.log=[];S.hist=[];S.over=null;S.msg='';S.save=null;S.matchId=uuid();
 S.visit={darts:[],start:S.cfg.start};render();
}
function nextLeg(){
 S.players.forEach(p=>{p.rem=S.cfg.start;p.legDarts=0;p.last=null});
 S.starter=(S.starter+1)%S.players.length;S.cur=S.starter;S.over=null;
 S.visit={darts:[],start:S.cfg.start};S.msg='';render();
}
function endVisit(bust){
 const p=P(),tot=bust?0:S.visit.darts.reduce((a,d)=>a+d.s,0);
 p.last={d:S.visit.darts.map(d=>d.l),t:tot,bust};
 if(!bust){p.hi=Math.max(p.hi,tot);if(tot==180)p.t180++;else if(tot>=100)p.ton++}
 S.log.unshift(`${p.name}: ${p.last.d.join(' · ')||'visit'} = ${bust?'bust':tot}${bust?'':' → '+p.rem}`);
 if(S.log.length>60)S.log.pop();
 S.cur=(S.cur+1)%S.players.length;S.visit={darts:[],start:P().rem};
}
function won(){
 const p=P(),tot=S.visit.start;
 p.last={d:S.visit.darts.map(d=>d.l),t:tot,bust:false};p.hi=Math.max(p.hi,tot);if(tot==180)p.t180++;else if(tot>=100)p.ton++;
 p.best=Math.max(p.best,tot);p.legs++;
 S.log.unshift(`${p.name} checks out ${tot} in ${p.legDarts} darts`);
 S.over={i:S.cur,match:p.legs>=S.cfg.legs,out:tot,darts:p.legDarts};
}
function dart(v,m){
 if(S.screen!='game'||S.over)return;
 snap();
 const p=P(),s=v*m,l=m==0?'Miss':v==25?(m==2?'Bull':'25'):(['','','D','T'][m]+v);
 S.visit.darts.push({l,s});p.darts++;p.legDarts++;
 const nr=p.rem-s,dbl=S.cfg.dbl;
 S.msg='';
 if(nr<0||(dbl&&nr==1)||(nr==0&&dbl&&m!=2)){
  const prev=S.visit.darts.slice(0,-1).reduce((a,d)=>a+d.s,0);
  p.scored-=prev;p.rem=S.visit.start;S.msg=`Bust! ${p.name} stays on ${p.rem}`;endVisit(true);
 }else{
  p.rem=nr;p.scored+=s;
  if(nr==0)won();else if(S.visit.darts.length==3)endVisit(false);
 }
 render();
}
function typed(){
 const el=$('tot');if(!el)return;const t=parseInt(el.value,10);
 if(isNaN(t)||t<0||t>180||IMP.includes(t)){S.msg='Enter a possible visit score (0–180)';render();return}
 if(S.visit.darts.length){S.msg='Finish or undo the darts already tapped first';render();return}
 snap();const p=P(),nr=p.rem-t;
 S.visit.darts=[{l:String(t),s:t}];p.darts+=3;p.legDarts+=3;S.msg='';
 if(nr<0||(S.cfg.dbl&&nr==1)){S.msg=`Bust! ${p.name} stays on ${p.rem}`;S.visit.darts=[{l:'Bust',s:0}];endVisit(true)}
 else{p.rem=nr;p.scored+=t;if(nr==0)won();else endVisit(false)}
 render();setTimeout(()=>$('tot')?.focus(),0);
}

/* ---------- saving ---------- */
function csrf(){return(document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)||[])[1]||''}
async function saveMatch(){
 if(S.save&&S.save.state!='error')return;
 S.save={state:'saving'};render();
 const body={client_id:S.matchId,start_score:S.cfg.start,double_out:S.cfg.dbl,legs_to_win:S.cfg.legs,
  players:S.players.map(p=>({user_id:p.user,guest_name:p.guest,legs_won:p.legs,darts_thrown:p.darts,points_scored:p.scored,
   highest_visit:p.hi,best_checkout:p.best,tons:p.ton,one_eighties:p.t180}))};
 try{
  const r=await fetch(SAVE_URL,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf()},body:JSON.stringify(body),credentials:'same-origin'});
  const j=await r.json().catch(()=>({}));
  S.save=r.ok?{state:'saved',url:j.url}:{state:'error',error:j.error||`Saving failed (error ${r.status})`};
 }catch(e){S.save={state:'error',error:'No connection to the server. Check your internet and try again.'}}
 render();
}

/* ---------- render ---------- */
function seatHTML(i){
 const s=S.cfg.seats[i],opts=MEMBERS.map(m=>`<option value="${m.id}"${s.user==m.id?' selected':''}>${esc(m.name)}</option>`).join('');
 return `<div class="seat${s.user?' solo':''}"><select data-seat="${i}" aria-label="Player ${i+1}">${opts}<option value=""${s.user?'':' selected'}>Guest…</option></select>
 ${s.user?'':`<input data-guest="${i}" value="${esc(s.guest)}" placeholder="Guest name" aria-label="Player ${i+1} guest name" maxlength="30">`}</div>`;
}
function setupHTML(){
 const c=S.cfg,seg=(id,vals,cur,fmt=x=>x)=>`<div class="row">${vals.map(v=>`<button data-set="${id}" data-val="${v}" class="${v==cur?'sel':''}">${fmt(v)}</button>`).join('')}</div>`;
 return `<div class="panel"><h2>New match</h2>
 <label>Players</label>${seg('count',[1,2,3,4],S.count)}
 <div class="players" style="margin-top:10px">${Array.from({length:S.count},(_,i)=>seatHTML(i)).join('')}</div>
 <span class="hint">Members are tracked on the leaderboard. Guests are saved with the match only.</span>
 <label>Game</label>${seg('start',[301,501,701],c.start)}
 <label>Finish</label>${seg('dbl',[1,0],c.dbl?1:0,v=>v?'Double out':'Straight out')}
 <label>First to (legs)</label>${seg('legs',[1,2,3,5,7],c.legs)}
 <div class="msg" role="status" style="margin-top:12px">${esc(S.msg)}</div>
 <div class="row" style="margin-top:8px"><button class="pri" id="go" style="flex:1">Start ${c.start}</button></div></div>`;
}
function gameHTML(){
 const ps=S.players.map((p,i)=>{
  const on=i==S.cur&&!S.over,avg=p.darts?(p.scored/p.darts*3).toFixed(1):'–';
  const left=on?3-S.visit.darts.length:3,co=checkout(p.rem,left,S.cfg.dbl);
  const last=p.last?(p.last.bust?'bust':p.last.t):'–';
  return `<div class="pl${on?' on':''}"><div class="nm">${esc(p.name)}${p.user?'':'<em>guest</em>'}${i==S.starter?'<i>throws first</i>':''}</div>
  <div class="rem num">${p.rem}</div>
  <div class="st">Avg ${avg} · Last ${last} · Darts ${p.legDarts}</div>
  <div class="st row" style="gap:10px"><span class="legs">${Array.from({length:S.cfg.legs},(_,k)=>`<b class="${k<p.legs?'w':''}"></b>`).join('')}</span> ${p.t180?p.t180+'× 180 · ':''}${p.ton?p.ton+'× 100+ · ':''}High ${p.hi}</div>
  ${co?`<div class="co">Checkout: ${co.join(' · ')}</div>`:''}</div>`}).join('');
 const v=S.visit.darts,vt=v.reduce((a,d)=>a+d.s,0);
 return `<p class="subline">${S.cfg.start} · ${S.cfg.dbl?'double out':'straight out'} · first to ${S.cfg.legs}</p>
 <div class="players">${ps}</div>
 <div class="visit">${[0,1,2].map(k=>`<div class="slot${v[k]?' f':''}">${v[k]?esc(v[k].l):''}</div>`).join('')}<div class="vt num">${vt}</div></div>
 <div class="msg" role="status">${esc(S.msg)}</div>
 <div class="row"><button id="miss" style="flex:1">Miss</button><button id="undo" ${S.hist.length?'':'disabled'} style="flex:1">Undo</button></div>
 <form class="kp" id="kp"><input id="tot" type="number" inputmode="numeric" min="0" max="180" placeholder="Or type ${esc(P().name)}'s visit total" aria-label="Visit total"><button class="pri">Enter</button></form>
 <div class="row" style="margin-top:12px"><button id="quit" class="small">Quit match</button></div>
 <div class="log">${S.log.map(l=>`<div>${esc(l)}</div>`).join('')}</div>`;
}
function matchOverHTML(p,o){
 const sv=S.save,avgs=S.players.map(x=>`${esc(x.name)}: avg ${x.darts?(x.scored/x.darts*3).toFixed(1):'–'}`).join(' · ');
 let actions;
 if(!sv)actions=`<button id="ovundo">Undo</button><button class="pri" id="savematch">Save result</button>`;
 else if(sv.state=='saving')actions=`<button class="pri" disabled>Saving…</button>`;
 else if(sv.state=='error')actions=`<p class="msg">${esc(sv.error)}</p><button id="ovundo">Undo</button><button class="pri" id="savematch">Try again</button>`;
 else actions=`<p class="saved">Saved ✓ <a href="${esc(sv.url)}">View match</a></p><button class="pri" id="rematch">Rematch</button><button id="ovsetup">New setup</button>`;
 const discard=!sv||sv.state=='error'?`<p class="hint"><button id="discard" class="small">Don't save, start over</button></p>`:'';
 return `<h2>${esc(p.name)} wins!</h2><p>Match won ${S.players.map(x=>x.legs).join('–')}, finishing on ${o.out} in ${o.darts} darts.</p>
 <p>${avgs}</p><div class="row">${actions}</div>${discard}`;
}
function overlay(){
 const o=S.over;if(!o){$('ov').hidden=true;return}
 const p=S.players[o.i];
 $('ovp').innerHTML=o.match?matchOverHTML(p,o)
  :`<h2>Game shot!</h2><p>${esc(p.name)} takes the leg with ${o.out} in ${o.darts} darts.</p><p>Legs: ${S.players.map(x=>esc(x.name)+' '+x.legs).join(' · ')}</p>
   <div class="row"><button id="ovundo">Undo</button><button class="pri" id="nextleg">Next leg</button></div>`;
 $('ov').hidden=false;$('ovp').querySelector('.pri:not([disabled])')?.focus();
}
let armed=null;
function render(){
 const g=S.screen=='game';
 $('side').innerHTML=g?gameHTML():setupHTML();
 $('boardwrap').classList.toggle('off',!g);
 armed=null;overlay();save();
}
function toSetup(){S.screen='setup';S.over=null;S.save=null;S.msg='';render()}

/* ---------- events ---------- */
$('board').addEventListener('click',e=>{
 const t=e.target.closest('[data-v]');if(!t||S.screen!='game')return;
 t.classList.add('hit');setTimeout(()=>t.classList.remove('hit'),180);
 dart(+t.dataset.v,+t.dataset.m);
});
function confirmTap(b,label,action){
 if(armed!==b){armed=b;const old=b.textContent;b.textContent=label;setTimeout(()=>{if(armed===b){armed=null;b.textContent=old}},3000)}
 else action();
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.set){const k=b.dataset.set,v=+b.dataset.val;if(k=='count')S.count=v;else if(k=='dbl')S.cfg.dbl=!!v;else S.cfg[k]=v;S.msg='';render();return}
 switch(b.id){
  case'go':startMatch();break;
  case'miss':dart(0,0);break;
  case'undo':case'ovundo':undo();break;
  case'nextleg':nextLeg();break;
  case'savematch':saveMatch();break;
  case'rematch':startMatch();break;
  case'ovsetup':toSetup();break;
  case'quit':confirmTap(b,'Tap again to quit',toSetup);break;
  case'discard':confirmTap(b,'Tap again to discard this match',toSetup);break;
 }
});
document.addEventListener('change',e=>{
 const i=e.target.dataset.seat;if(i==null)return;
 S.cfg.seats[+i].user=e.target.value?+e.target.value:null;S.msg='';render();
 if(!e.target.value)setTimeout(()=>document.querySelector(`[data-guest="${i}"]`)?.focus(),0);
});
document.addEventListener('input',e=>{const i=e.target.dataset.guest;if(i!=null){S.cfg.seats[+i].guest=e.target.value;save()}});
document.addEventListener('submit',e=>{if(e.target.id=='kp'){e.preventDefault();typed()}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key=='z'&&S.screen=='game'){e.preventDefault();undo()}});

/* ---------- boot ---------- */
try{S=JSON.parse(localStorage.getItem(KEY))}catch(e){}
if(!S||!S.cfg||!S.cfg.seats)S=fresh();
S.hist=S.hist||[];
// Members who were removed since the last visit become empty guest seats.
S.cfg.seats.forEach(s=>{if(s.user&&!memberName(s.user))s.user=null});
if(S.save&&S.save.state=='saving')S.save={state:'error',error:'The last save may not have finished. Try again.'};
drawBoard();render();
}
