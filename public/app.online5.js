'use strict';
const $=id=>document.getElementById(id);
const REPO='https://github.com/arusyukuhai/KCIA';
const SIGNAL='https://signal.kcia.tech/api/rooms';
const RELEASES='https://api.github.com/repos/arusyukuhai/KCIA/releases?per_page=30';
let fmt=new Intl.NumberFormat(locale);
let timeFormat=new Intl.DateTimeFormat(locale,{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
const metric=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=1e12?v:null;
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e;}
async function fetchJSON(url,limit=262144,timeout=6500){
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),timeout);
  try{
    const response=await fetch(url,{signal:controller.signal,credentials:'omit',headers:{Accept:'application/json'},cache:'no-store'});
    if(!response.ok){let reason='';const proxy=response.headers.get('x-kcia-directory-proxy');if(proxy){try{const d=await response.json();if(typeof d.error==='string')reason=' ('+proxy+': '+d.error.slice(0,120)+')';}catch{reason=' ('+proxy+')';}}else if(url==='/api/rooms')reason=' (no KCIA proxy marker; check deployed route)';throw Error('HTTP '+response.status+reason);}
    const length=Number(response.headers.get('content-length')||0);if(length>limit)throw Error('Response too large');
    if(!response.body){const raw=await response.text();if(raw.length>limit)throw Error('Response too large');try{return JSON.parse(raw);}catch{throw Error('Not JSON (static HTML or incorrect API route)');}}
    const reader=response.body.getReader(),decoder=new TextDecoder();let bytes=0,raw='';
    try{for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.byteLength;if(bytes>limit){await reader.cancel();throw Error('Response too large');}raw+=decoder.decode(value,{stream:true});}raw+=decoder.decode();}finally{reader.releaseLock();}
    try{return JSON.parse(raw);}catch{throw Error('Not JSON (static HTML or incorrect API route)');}
  }finally{clearTimeout(timer);}
}
function parseRooms(data){
  if(!data||!Array.isArray(data.rooms)||data.rooms.length>256)throw Error('Invalid directory');
  const seen=new Set();return data.rooms.map(r=>{
    if(!r||typeof r.room_id!=='string'||!/^[A-Za-z0-9_-]{24,64}$/.test(r.room_id)||seen.has(r.room_id)||typeof r.model!=='string'||r.model.length>200||!Number.isInteger(r.online)||r.online<0||r.online>4096||!Array.isArray(r.datasets)||r.datasets.length>12||r.datasets.some(x=>typeof x!=='string'||x.length>200))throw Error('Invalid room');
    seen.add(r.room_id);return {id:r.room_id,model:r.model,online:r.online,datasets:r.datasets,seconds:metric(r.training_seconds)};
  }).sort((a,b)=>b.online-a.online||(b.seconds??0)-(a.seconds??0)||a.id.localeCompare(b.id));
}
let rooms=null,lastSuccess=null,refreshing=false,page=0;
let networkError='';
const pageSize=8;
let networkStatus='connecting';
function hours(s){return s===null?'—':s>=3600?t('hourUnit',{n:fmt.format(Math.round(s/3600*10)/10)}):t('minutes',{n:fmt.format(Math.floor(s/60))});}
function renderRooms(){
  const body=$('rooms');body.replaceChildren();
  if(rooms===null){const tr=element('tr'),td=element('td',t(networkStatus==='connecting'?'loading':'unavailableHint'),'empty');td.colSpan=4;tr.append(td);body.append(tr);return;}
  const query=$('search-models').value.trim().toLowerCase(),offline=$('show-offline').checked;
  const filtered=rooms.filter(r=>(offline||r.online>0)&&[r.model,r.id,...r.datasets].join(' ').toLowerCase().includes(query));
  const pages=Math.max(1,Math.ceil(filtered.length/pageSize));page=Math.min(page,pages-1);
  if(!filtered.length){const tr=element('tr'),td=element('td',t(query?'noMatch':rooms.length&&!offline?'noOnline':'noRooms'),'empty');td.colSpan=4;tr.append(td);body.append(tr);}
  for(const r of filtered.slice(page*pageSize,(page+1)*pageSize)){
    const tr=element('tr'),name=element('td',r.model);name.append(element('small',t('roomId',{id:r.id.slice(0,12)})));tr.append(name,element('td',fmt.format(r.online),r.online?'online':'offline'),element('td',hours(r.seconds)),element('td',r.datasets.join(', ')||'—'));body.append(tr);
  }
  $('model-count').textContent=t('count',{shown:fmt.format(filtered.length),total:fmt.format(rooms.length)});$('page-number').textContent=`${page+1} / ${pages}`;$('prev-models').disabled=page===0;$('next-models').disabled=page>=pages-1;
}
function renderNetworkState(){const s=$('network-state');s.title=networkError;const detail=$('network-details');if(detail){detail.hidden=!networkError;detail.textContent=networkError;}s.textContent=t(networkStatus);s.className='state '+(networkStatus==='live'?'live':networkStatus==='connecting'?'':'stale');$('network-time').textContent=lastSuccess?t(networkStatus==='live'?'updated':'lastUpdate',{time:timeFormat.format(lastSuccess)}):t(networkStatus==='connecting'?'directory':'awaiting');}
function updateStats(){
  $('stat-online').textContent=fmt.format(rooms.reduce((n,r)=>n+r.online,0));$('stat-models').textContent=fmt.format(rooms.length);
  const reported=rooms.filter(r=>r.seconds!==null);$('stat-hours').textContent=!rooms.length?'0':reported.length===rooms.length?fmt.format(Math.round(reported.reduce((n,r)=>n+r.seconds,0)/3600*10)/10):'—';
}
async function refreshNetwork(){
  if(refreshing)return;refreshing=true;$('refresh-network').disabled=true;
  try{
    // Static hosts can return their HTML fallback (or invalid JSON) with 200.
    // Validate each response before considering an endpoint successful.
    const endpoints=location.protocol==='file:'?[SIGNAL]:['/api/rooms',SIGNAL];
    const failures=[];let fresh=null;
    for(const url of endpoints){
      try{fresh=parseRooms(await fetchJSON(url));break;}
      catch(error){failures.push(url+': '+String(error?.message||error));}
    }
    if(fresh===null)throw Error(failures.join(' | '));
    rooms=fresh;lastSuccess=new Date();networkError='';updateStats();networkStatus='live';renderNetworkState();
  }catch(error){
    networkError=String(error?.message||error);console.warn('KCIA room directory:',networkError);
    networkStatus=rooms===null?'unavailable':'stale';renderNetworkState();
  }finally{refreshing=false;$('refresh-network').disabled=false;renderRooms();}
}
$('refresh-network').addEventListener('click',refreshNetwork);$('search-models').addEventListener('input',()=>{page=0;renderRooms();});$('show-offline').addEventListener('change',()=>{page=0;renderRooms();});$('prev-models').addEventListener('click',()=>{page=Math.max(0,page-1);renderRooms();});$('next-models').addEventListener('click',()=>{page++;renderRooms();});
function validAsset(asset,tag,name){return asset&&asset.name===name&&asset.browser_download_url===`${REPO}/releases/download/${tag}/${name}`&&metric(asset.size)!==null&&asset.size>0;}
function releaseInfo(r){
  if(!r||r.draft||typeof r.tag_name!=='string'||!/^[A-Za-z0-9._-]{1,120}$/.test(r.tag_name)||!Array.isArray(r.assets))return null;
  const win=r.assets.find(a=>/^KCIA-[0-9]+\.[0-9]+-windows-x64-setup\.exe$/.test(a?.name));if(!win)return null;
  const version=win.name.match(/^KCIA-([0-9]+\.[0-9]+)-/)[1];const macName=`KCIA-${version}-macos-arm64.dmg`,mac=r.assets.find(a=>a?.name===macName),checksum=r.assets.find(a=>a?.name==='SHA256SUMS.txt');
  if(!validAsset(win,r.tag_name,win.name)||!validAsset(mac,r.tag_name,macName))return null;
  return {version,tag:r.tag_name,preview:!!r.prerelease,win,mac,checksum:validAsset(checksum,r.tag_name,'SHA256SUMS.txt')?checksum:null,date:Date.parse(r.published_at)||0};
}
let currentRelease=null;
function renderRelease(r){
  currentRelease=r;
  $('download-win').href=r.win.browser_download_url;$('download-mac').href=r.mac.browser_download_url;$('size-win').textContent=fmt.format(Math.round(r.win.size/1e6))+' MB';$('size-mac').textContent=fmt.format(Math.round(r.mac.size/1e6))+' MB';
  $('release-state').textContent=t(r.preview?'preview':'stable');$('release-state').className='state '+(r.preview?'preview':'live');$('release-version').textContent=t('releaseVersion',{version:r.version});$('release-link').href=REPO+'/releases/tag/'+r.tag;
  $('release-notice').textContent=t(r.preview?'previewNotice':'stableNotice');
  $('checksum-link').hidden=!r.checksum;if(r.checksum)$('checksum-link').href=r.checksum.browser_download_url;
}
async function refreshRelease(){try{
  const raw=await fetchJSON(RELEASES,2097152,8000);if(!Array.isArray(raw))throw Error('Invalid releases');
  const complete=raw.map(releaseInfo).filter(Boolean).sort((a,b)=>b.date-a.date);const chosen=complete.find(r=>!r.preview)||complete[0];if(chosen)renderRelease(chosen);
}catch{/* Keep verified snapshot. Never invent a download URL. */}}
// Schematic network illustration; never claim that the positions or edges are real peers.
function drawTopology(){
  const ns='http://www.w3.org/2000/svg',edges=$('edges'),nodes=$('nodes'),count=116,points=[];
  function shape(parent,tag,attrs){const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));parent.append(e);}
  for(let i=0;i<count;i++){const z=1-2*(i+.5)/count,r=Math.sqrt(1-z*z),a=i*2.399963,x=r*Math.cos(a),y=r*Math.sin(a);points.push({x:260+189*(x*.85+z*.526),y:260+189*y,z:z*.85-x*.526});}
  points.forEach((p,i)=>points.map((q,j)=>({q,j,d:Math.hypot(p.x-q.x,p.y-q.y)})).filter(o=>o.j>i&&o.d<63&&Math.abs(o.q.z-p.z)<.47).sort((a,b)=>a.d-b.d).slice(0,3).forEach(o=>shape(edges,'line',{x1:p.x,y1:p.y,x2:o.q.x,y2:o.q.y,stroke:'#34d399','stroke-width':.8,opacity:p.z>0?.44:.11})));
  points.sort((a,b)=>a.z-b.z).forEach((p,i)=>{shape(nodes,'circle',{cx:p.x,cy:p.y,r:p.z>0?2.1:1.2,fill:p.z>0?'#6ee7b7':'#1b6b4b',opacity:p.z>0?.95:.65});if(i%11===0&&p.z>0)shape(nodes,'circle',{cx:p.x,cy:p.y,r:6,stroke:'#34d399','stroke-width':.9,fill:'none',opacity:.8});});
}
const menu=$('menu'),nav=$('navigation');function closeMenu(){nav.classList.remove('open');menu.setAttribute('aria-expanded','false');menu.textContent=t('menuClosed');}menu.addEventListener('click',()=>{if(nav.classList.contains('open'))closeMenu();else{nav.classList.add('open');menu.setAttribute('aria-expanded','true');menu.textContent=t('menuOpen');}});nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',closeMenu));document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu();});
document.addEventListener('kcia:locale',()=>{fmt=new Intl.NumberFormat(locale);timeFormat=new Intl.DateTimeFormat(locale,{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});if(rooms!==null)updateStats();renderNetworkState();renderRooms();if(currentRelease)renderRelease(currentRelease);menu.textContent=t(nav.classList.contains('open')?'menuOpen':'menuClosed');});
menu.textContent=t('menuClosed');renderNetworkState();drawTopology();void refreshNetwork();void refreshRelease();setInterval(()=>{if(!document.hidden)void refreshNetwork();},15000);setInterval(()=>{if(!document.hidden)void refreshRelease();},300000);document.addEventListener('visibilitychange',()=>{if(!document.hidden){void refreshNetwork();}});
