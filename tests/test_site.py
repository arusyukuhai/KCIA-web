from pathlib import Path
import json, os, shutil, tempfile, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]/'public'
OUT=Path(os.environ.get('KCIA_TEST_OUTPUT',tempfile.gettempdir())); OUT.mkdir(parents=True,exist_ok=True)
repo='https://github.com/arusyukuhai/KCIA'; rooms={'rooms':[{'room_id':'a'*32,'model':'test/Online','online':3,'training_seconds':7200,'datasets':['data/demo']},{'room_id':'b'*32,'model':'test/Offline','online':0,'training_seconds':3600,'datasets':[]}]}
tag='preview-test';assets=[{'name':n,'size':s,'browser_download_url':f'{repo}/releases/download/{tag}/{n}'} for n,s in [('KCIA-151.16-windows-x64-setup.exe',220874289),('KCIA-151.16-macos-arm64.dmg',541059010),('SHA256SUMS.txt',194)]]
release=[{'tag_name':tag,'draft':False,'prerelease':True,'published_at':'2026-11-29T09:00:00Z','assets':assets}]
import base64,re
html=(ROOT/'index.html').read_text()
html=re.sub(r'<link[^>]*href="style.online4.css"[^>]*>',lambda m:'<style>'+ (ROOT/'style.online4.css').read_text()+'</style>',html)
html=re.sub(r'<script[^>]*src="(?:app\.online5|i18n\.online3)\.js"[^>]*></script>','',html)
def inline(m):
 path=m.group(1);mime='image/svg+xml' if path.endswith('.svg') else 'image/png';return 'src="data:'+mime+';base64,'+base64.b64encode((ROOT/path).read_bytes()).decode()+'"'
html=re.sub(r'src="(assets/[^"]+)"',inline,html)
script=(ROOT/'i18n.online3.js').read_text()+'\n'+(ROOT/'app.online5.js').read_text()
def mount(page,failed=False,lang=None):
 mock="window.mockFailed="+str(failed).lower()+";Object.defineProperty(window,'localStorage',{value:{data:{},getItem(k){return this.data[k]??null;},setItem(k,v){this.data[k]=v;}}});window.fetch=async(url)=>{if(window.mockFailed)throw Error('Offline');return new Response(JSON.stringify(String(url).includes('github.com')?"+json.dumps(release)+":"+json.dumps(rooms)+"),{status:200});};"
 if lang:mock+="localStorage.setItem('kcia.site.locale',"+json.dumps(lang)+");"
 page.set_content(html.replace('</body>','<script>'+mock+'\n'+script+'</script></body>'))
try:
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
  page=b.new_page(viewport={'width':1440,'height':950},locale='ja-JP');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  mount(page);page.wait_for_function("document.querySelector('#stat-online').textContent==='3'");assert page.locator('html').get_attribute('lang')=='ja';assert page.locator('#stat-hours').inner_text()=='3';assert page.locator('#rooms tr').count()==1
  assert page.locator('h1').inner_text().strip()=='団結は革新の王道だ。';assert '2 時間' in page.locator('#rooms').inner_text();assert page.locator('#search-models').get_attribute('placeholder')=='モデル・データセットを検索'
  page.locator('#show-offline').check();assert page.locator('#rooms tr').count()==2
  page.locator('#search-models').fill('offline');assert 'test/Online' not in page.locator('#rooms').inner_text()
  page.locator('#search-models').fill('');page.locator('#show-offline').uncheck();page.wait_for_function("document.querySelector('#download-win').href.includes('preview-test')")
  page.locator('[data-language=en]').click();assert page.locator('html').get_attribute('lang')=='en';assert page.locator('h1').inner_text().strip()=='INTELLIGENCE\nWITHOUT\nA CENTER.';assert page.locator('.ribbon').is_visible();assert page.locator('.product-bar').is_visible();assert page.locator('#release-state').inner_text()=='PUBLIC ALPHA / PREVIEW';assert '2 h' in page.locator('#rooms').inner_text();assert 'preview-test' in page.locator('#download-win').get_attribute('href')
  assert page.evaluate("localStorage.getItem('kcia.site.locale')")=='en';assert page.evaluate("initialLocale()")=='en';assert page.evaluate("initialLocale('?lang=ja')")=='ja';page.locator('[data-language=ja]').click()
  page.evaluate('window.mockFailed=true');page.locator('#refresh-network').click();page.wait_for_function("document.querySelector('#network-state').textContent.includes('前回')");assert page.locator('#stat-online').inner_text()=='3'
  page.locator('[data-language=en]').click();assert 'cached data' in page.locator('#network-state').inner_text();assert 'test/Online' in page.locator('#rooms').inner_text();assert not errors,errors
  # Preview images: offline/unavailable state is honest; no mock stats shown.
  for lang in ['ja','en']:
   clean=b.new_page(viewport={'width':1440,'height':1000},locale='en-US');mount(clean,True,lang);clean.wait_for_function("document.querySelector('#network-state').classList.contains('stale')");assert clean.locator('html').get_attribute('lang')==lang
   assert 'preview-46249475010-1' in clean.locator('#download-win').get_attribute('href');assert clean.evaluate('document.documentElement.scrollWidth===innerWidth');clean.screenshot(path=str(OUT/f'KCIA_restored_{lang}_preview.png'),full_page=True);clean.screenshot(path=str(OUT/f'KCIA_restored_{lang}_hero.png'))
   for w in [320,390,640,768,1024]:
    clean.set_viewport_size({'width':w,'height':850});assert clean.evaluate('document.documentElement.scrollWidth===innerWidth'),(lang,w)
   clean.set_viewport_size({'width':390,'height':844});clean.locator('#menu').click();assert clean.locator('#navigation').is_visible();clean.locator('#navigation a').first.click();assert not clean.locator('#navigation').is_visible();clean.evaluate('window.scrollTo({top:0,behavior:"instant"})');clean.screenshot(path=str(OUT/f'KCIA_restored_{lang}_mobile.png'),full_page=True);clean.close()
  b.close();print('PASS: ja/en browser detection, switch, preference saving, URL precedence, dynamic metrics/units, stale cache, release state/links, filtering/search, 6 widths per language, mobile menu, no JS errors')
finally:pass
