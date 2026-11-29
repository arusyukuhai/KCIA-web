"""Same-origin browser integration using the reported API shape, no external network."""
import sys, threading, json, shutil
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import serve
rows=[{'room_id':chr(65+i)*32,'model':m,'online':0,'datasets':['roneneldan/TinyStories'],'training_seconds':s} for i,(m,s) in enumerate(zip(['TinyStories-1M','TinyStories-33M','Qwen3.5-0.8B','TinyStories-1M','TinyStories-33M','llama2-15m-tinystories','Qwen3.5-0.8B'],[0,35.845,119839.42,24024.75,23529.692,0,0]))]
server=serve.ThreadingHTTPServer(('127.0.0.1',0),serve.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
try:
 with patch.object(serve,'directory',side_effect=lambda:json.dumps({'rooms':rows,'limit':256}).encode()),sync_playwright() as p:
  b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(locale='ja-JP');page.route('https://api.github.com/**',lambda r:r.fulfill(status=200,body='[]'))
  import urllib.request,re
  with urllib.request.urlopen(url+'/api/rooms',timeout=5) as response:
   assert response.headers['X-KCIA-Directory-Proxy']=='local-v5'
   payload=json.loads(response.read())
  root=serve.PUBLIC
  html=re.sub(r'<script[^>]*src="[^"]+"[^>]*></script>','',(root/'index.html').read_text())
  js=(root/'i18n.online3.js').read_text()+'\n'+(root/'app.online5.js').read_text()
  mock='window.payload='+json.dumps(payload)+';window.fetch=async u=>new Response(JSON.stringify(String(u).includes("github.com")?[]:window.payload));'
  page.set_content(html.replace('</body>','<script>'+mock+'\n'+js+'</script></body>'));page.wait_for_function("document.querySelector('#stat-online').textContent==='0'")
  assert page.locator('#stat-models').inner_text()=='7';assert page.locator('#stat-hours').inner_text()=='46.5'
  page.locator('#show-offline').check();assert page.locator('#rooms tr').count()==7
  assert page.locator('#network-details').is_hidden()
  page.evaluate('window.payload.rooms[0].online=3');page.locator('#refresh-network').click();page.wait_for_function("document.querySelector('#stat-online').textContent==='3'")
  page.locator('[data-language=en]').click();assert page.locator('#stat-online').inner_text()=='3'
  b.close()
finally:server.shutdown();server.server_close()
print('PASS: same-origin local proxy, reported seven-room schema, zero/nonzero counts, offline filter, language switching')
