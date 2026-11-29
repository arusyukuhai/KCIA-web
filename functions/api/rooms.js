// Cloudflare Pages Function: fixed upstream, public read-only data only.
const UPSTREAM='https://signal.kcia.tech/api/rooms';
const LIMIT=256*1024;
export async function onRequestGet(){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5500);
 try{
  const r=await fetch(UPSTREAM,{signal:controller.signal,headers:{Accept:'application/json'},redirect:'error',cf:{cacheEverything:true,cacheTtl:10}});
  if(!r.ok||Number(r.headers.get('content-length')||0)>LIMIT)throw Error('Upstream unavailable');
  const reader=r.body.getReader();let bytes=0;const chunks=[];
  try{for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.byteLength;if(bytes>LIMIT){await reader.cancel();throw Error('Too large');}chunks.push(value);}}finally{reader.releaseLock();}
  const data=new Uint8Array(bytes);let i=0;for(const c of chunks){data.set(c,i);i+=c.byteLength;}
  const parsed=JSON.parse(new TextDecoder().decode(data));if(!Array.isArray(parsed?.rooms)||parsed.rooms.length>256)throw Error('Invalid directory');
  // Expose only the fields used by the public site.
  const rooms=parsed.rooms.map(r=>({room_id:r.room_id,model:r.model,online:r.online,datasets:r.datasets,training_seconds:r.training_seconds}));
  return Response.json({rooms},{headers:{'Cache-Control':'public, max-age=10','X-Content-Type-Options':'nosniff'}});
 }catch{return Response.json({error:'Public room directory unavailable'},{status:502,headers:{'Cache-Control':'no-store'}});}finally{clearTimeout(timer);}
}
