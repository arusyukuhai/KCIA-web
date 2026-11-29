"""Exercise packaged standalone HTML and static fallback in Chromium."""
from pathlib import Path
import base64, json, re, shutil, threading, tempfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]/'public'
html=(ROOT/'index.html').read_text()
standalone=re.sub(r'<link[^>]*href="style\.online4\.css"[^>]*>',lambda _: '<style>'+ (ROOT/'style.online4.css').read_text()+'</style>',html)
standalone=re.sub(r'<script[^>]*src="(?:app\.online5|i18n\.online3)\.js"[^>]*></script>','',standalone)
def inline(m):
 path=m.group(2);mime='image/svg+xml' if path.endswith('.svg') else 'image/png';return m.group(1)+'="data:'+mime+';base64,'+base64.b64encode((ROOT/path).read_bytes()).decode()+'"'
standalone=re.sub(r'(src|href)="(assets/[^\"]+)"',inline,standalone)
standalone=standalone.replace('</body>','<script>'+ (ROOT/'i18n.online3.js').read_text()+'\n'+(ROOT/'app.online5.js').read_text()+'</script></body>')
# Use the exact generated standalone document. The sandbox forbids browser URL navigation.
import os
if os.getenv('KCIA_STANDALONE_OUT'):Path(os.environ['KCIA_STANDALONE_OUT']).write_text(standalone)
mock="Object.defineProperty(window,'localStorage',{value:{data:{},getItem(k){return this.data[k]??null},setItem(k,v){this.data[k]=v}}});window.fetch=async()=>new Response(JSON.stringify({rooms:[{room_id:'a'.repeat(32),model:'test/Online',online:3,training_seconds:7200,datasets:[]}]}),{status:200});"
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
 page=b.new_page(locale='ja-JP');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(standalone.replace('<script>', '<script>'+mock,1));page.wait_for_function("document.querySelector('#stat-online').textContent==='3'")
 def check(locale):
  assert page.locator('html').get_attribute('lang')==locale
  assert page.locator('h1').inner_text().strip()==('団結は革新の王道だ。' if locale=='ja' else 'INTELLIGENCE\nWITHOUT\nA CENTER.')
  assert page.evaluate("""() => [...document.querySelectorAll('[data-i18n]')].filter(e=>!['hero-title','network-state','network-time','release-state','release-version','release-notice','menu'].includes(e.id)).every(e=>e.textContent===t(e.dataset.i18n))""")
  if locale=='ja':
   assert 'INTELLIGENCE' not in page.locator('h1').text_content()
   assert 'PEER-TO-PEER' not in page.locator('body').inner_text()
   assert 'ルームID' in page.locator('#rooms').inner_text()
 check('ja');page.locator('[data-language=en]').click();check('en');page.locator('[data-language=ja]').click();check('ja')
 page.evaluate("document.querySelector('style').remove()")
 assert page.locator('h1').inner_text()=='団結は革新の王道だ。';assert not errors,errors
 # Static fallback with script tags removed, without depending on CSS.
 page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S));assert page.locator('h1').inner_text()=='団結は革新の王道だ。';assert 'INTELLIGENCE' not in page.locator('body').inner_text()
 b.close()
print('PASS: packaged standalone document, all static translation keys, switch, no CSS, no JS fallback')
