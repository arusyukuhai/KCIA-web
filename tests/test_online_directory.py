"""Test endpoint fallback, genuine zero, unavailable and stale data in Chromium."""
from pathlib import Path
import json, shutil, re
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'public'
html=re.sub(r'<script[^>]*src="[^"]+"[^>]*></script>','', (root/'index.html').read_text())
script=(root/'i18n.online3.js').read_text()+'\n'+(root/'app.online5.js').read_text()
mock='''window.scenario='fallback';window.calls=[];
window.fetch=async (url, options)=>{url=String(url);if(url.includes('github.com'))return new Response('[]');calls.push([url,options.cache]);
if(scenario==='down')throw Error('Offline');
if(scenario==='fallback'&&url==='/api/rooms')return new Response(JSON.stringify({unexpected:true}));
if(scenario==='html'&&url==='/api/rooms')return new Response('<html>SPA fallback</html>');
if(scenario==='zero')return new Response(JSON.stringify({rooms:[]}));
return new Response(JSON.stringify({rooms:[{room_id:'a'.repeat(32),model:'test/A',online:3,datasets:[],training_seconds:3600},{room_id:'b'.repeat(32),model:'test/B',online:2,datasets:[],training_seconds:7200}]}));};'''
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(locale='ja-JP');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(html.replace('</body>','<script>'+mock+'\n'+script+'</script></body>'))
 page.wait_for_function("document.querySelector('#stat-online').textContent==='5'")
 assert page.evaluate("calls.map(x=>x[0])") == ['/api/rooms','https://signal.kcia.tech/api/rooms']
 assert page.evaluate("calls.every(x=>x[1]==='no-store')")
 for scenario,expected in [('html','5'),('down','5'),('zero','0'),('fallback','5')]:
  page.evaluate('(s)=>{scenario=s;calls=[]}',scenario);page.locator('#refresh-network').click();page.wait_for_function("!document.querySelector('#refresh-network').disabled")
  assert page.locator('#stat-online').inner_text()==expected
  assert page.locator('#network-state').get_attribute('class').endswith('stale' if scenario=='down' else 'live')
  if scenario=='down':assert 'Offline' in page.locator('#network-state').get_attribute('title')
 page.locator('[data-language=en]').click();assert page.locator('#stat-online').inner_text()=='5';assert not errors,errors
 b.close()
print('PASS: invalid JSON schema/HTML fallback, cache bypass, actual zero, stale retention, recovery, i18n')
