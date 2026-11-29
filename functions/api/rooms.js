// Cloudflare Pages Function: fixed upstream, public read-only data only.
const UPSTREAM='https://signal.kcia.tech/api/rooms';
const LIMIT=256*1024;
export async function onRequestGet(){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5500);
 try{
  const r=await fetch(UPSTREAM,{signal:controller.signal,headers:{Accept:'application/json','Cache-Control':'no-cache'},redirect:'error',cf:{cacheEverything:false,cacheTtl:0}});
  if(!r.ok) return Response.json({error:'upstream HTTP '+r.status},{status:502,headers:{'Cache-Control':'no-store','X-KCIA-Directory-Proxy':'pages-v5'}});
  if(Number(r.headers.get('content-length')||0)>LIMIT)throw Error('Upstream response too large');
  const reader=r.body.getReader();let bytes=0;const chunks=[];
  try{for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.byteLength;if(bytes>LIMIT){await reader.cancel();throw Error('Too large');}chunks.push(value);}}finally{reader.releaseLock();}
  const data=new Uint8Array(bytes);let i=0;for(const c of chunks){data.set(c,i);i+=c.byteLength;}
  const parsed=JSON.parse(new TextDecoder().decode(data));if(!Array.isArray(parsed?.rooms)||parsed.rooms.length>256)throw Error('Invalid directory');
  // Expose only the fields used by the public site.
  const seen=new Set();
  const rooms=parsed.rooms.map(r=>{
   if(!r||typeof r.room_id!=='string'||!/^[A-Za-z0-9_-]{24,64}$/.test(r.room_id)||seen.has(r.room_id)||typeof r.model!=='string'||r.model.length>200||!Number.isInteger(r.online)||r.online<0||r.online>4096||!Array.isArray(r.datasets)||r.datasets.length>12||r.datasets.some(x=>typeof x!=='string'||x.length>200))throw Error('Invalid room');
   seen.add(r.room_id);return {room_id:r.room_id,model:r.model,online:r.online,datasets:r.datasets,training_seconds:r.training_seconds};
  });
  return Response.json({rooms},{headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-KCIA-Directory-Proxy':'pages-v5'}});
 }catch(e){console.warn('KCIA directory upstream:',String(e?.message||e));const reason=controller.signal.aborted?'upstream timeout':e instanceof SyntaxError?'upstream returned invalid JSON':e?.message==='Invalid directory'||e?.message==='Invalid room'?'upstream directory schema error':e?.message==='Too large'||e?.message==='Upstream response too large'?'upstream response too large':'upstream fetch failed (DNS/TLS/redirect/connection)';return Response.json({error:reason},{status:502,headers:{'Cache-Control':'no-store','X-KCIA-Directory-Proxy':'pages-v5'}});}finally{clearTimeout(timer);}
}
