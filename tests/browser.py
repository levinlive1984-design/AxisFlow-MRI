from playwright.sync_api import sync_playwright
from pathlib import Path
from datetime import date,timedelta
import json, math, os, threading, http.server, functools, re, base64
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'evidence'; OUT.mkdir(exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
syms=['XLK','XLC','XLY','XLP','XLU','XLV']; rows=['date,'+','.join(syms)]; d=date(2024,1,1); i=0
while i<440:
 if d.weekday()<5:
  vals=[(100+30*k)*math.exp(.0004*i+(1 if k<3 else -.45)*(.08*math.sin(i/30)+.035*math.sin(i/8))+k*.003*math.sin(i/11)) for k in range(6)]; rows.append(d.isoformat()+','+','.join(map(str,vals)));i+=1
 d+=timedelta(days=1)
fixture=('\n'.join(rows)).encode();report=[]
html=(ROOT/'index.html').read_text();html=re.sub(r'<link rel="stylesheet" href="\./([^"]+)">',lambda m:'<style>'+ (ROOT/m[1]).read_text()+'</style>',html);html=re.sub(r'<script src="\./([^"]+)"></script>',lambda m:'<script>'+ (ROOT/m[1]).read_text().replace('</script>','<\\/script>')+'</script>',html);html=html.replace('./axisflow-logo.webp','data:image/webp;base64,'+base64.b64encode((ROOT/'axisflow-logo.webp').read_bytes()).decode());html=html.replace('<body class=', '<body class=',1)
def load(page,stored=None):
 # Sandbox navigation denied by administrator. Inject exact local HTML/assets and a storage stand-in; no real URL/CORS test.
 page.set_content(html.replace('<script src=', '<script src=').replace('<head>','<head><script>Object.defineProperty(window,"localStorage",{configurable:true,value:{_data:'+json.dumps(stored or {})+',getItem(k){return this._data[k]??null},setItem(k,v){this._data[k]=v}}});</script>',1))

with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox'])
 for w,h in [(1366,768),(1280,600),(390,844),(320,568)]:
  page=b.new_page(viewport={'width':w,'height':h}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));load(page);page.wait_for_selector('#empty');assert page.locator('#score').inner_text()=='—';page.screenshot(path=str(OUT/f'empty-{w}x{h}.png'))
  page.locator('#settings').click();page.locator('#mode').select_option('csv');page.locator('#csv').set_input_files({'name':'synthetic-test-not-market.csv','mimeType':'text/csv','buffer':fixture});page.locator('#save').click();page.wait_for_selector('#empty',state='hidden');page.wait_for_timeout(350)
  assert 'CSV' in page.locator('#sourceLabel').text_content();assert 0<=float(page.locator('#score').inner_text())<=100;assert page.locator('#score').is_visible();assert page.locator('.brand img').is_visible();assert page.locator('#chart canvas').count()>=2
  measure=page.evaluate('''()=>{const r=s=>{const e=document.querySelector(s),b=e.getBoundingClientRect(),c=getComputedStyle(e);return {x:b.x,y:b.y,w:b.width,h:b.height,right:b.right,bottom:b.bottom,bg:c.backgroundColor,border:c.borderTopColor}};return {chart:r('.mri-chart'),title:r('.chart-titlebar'),plot:r('.mri-plot'),footer:r('#workspaceFooter'),controls:r('.chart-head-buttons'),label:r('.chart-head-label'),footerControls:r('#workspaceFooter .header-status'),brand:r('.radar-brand-block'),scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],viewport:[innerWidth,innerHeight]}}''')
  assert measure['chart']['bottom']<=measure['footer']['y']+1,measure;assert measure['controls']['right']<=w+1,measure;assert measure['brand']['right']<=measure['footerControls']['x']+1,measure;assert measure['footerControls']['right']<=w+1,measure;assert measure['scroll']==[w,h],measure
  page.screenshot(path=str(OUT/f'mri-{w}x{h}.png'));page.locator('#weekly').click();assert page.locator('#weekly').get_attribute('aria-pressed')=='true';page.locator('#bb').click();assert page.locator('#bbLegend').is_visible();page.locator('#ma3').click();assert not page.locator('#maLegend').is_visible();page.locator('[data-range="3M"]').click();page.locator('#fit').click();plot=page.locator('#chart').bounding_box();page.mouse.move(plot['x']+plot['width']*.55,plot['y']+plot['height']*.5);page.mouse.wheel(0,-180);page.wait_for_timeout(200);assert 'MRI' in page.locator('#hover').inner_text();page.screenshot(path=str(OUT/f'weekly-{w}x{h}.png'));stored=page.evaluate('localStorage._data');page.close();page=b.new_page(viewport={'width':w,'height':h});page.on('pageerror',lambda e:errors.append(str(e)));load(page,stored);page.wait_for_selector('#empty',state='hidden');assert page.locator('#weekly').get_attribute('aria-pressed')=='true';assert page.locator('#bb').get_attribute('aria-pressed')=='true';assert page.locator('#ma3').get_attribute('aria-pressed')=='false';page.locator('#settings').click();page.locator('#csv').set_input_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'date,XLK\n2025-01-01,1'});page.locator('#save').click();page.wait_for_function("document.querySelector('#settingsError').textContent.includes('CSV')");page.keyboard.press('Escape');assert not page.locator('#settingsModal').is_visible();page.locator('#diagToggle').click();assert page.locator('#diagHolder').is_visible();assert not errors,errors;report.append({'viewport':[w,h],'geometry':measure,'errors':errors,'fixture':'synthetic, not market quotes; injected HTML/assets, localStorage stand-in','status':'PASS'});page.close();print('PASS',w,h,flush=True)
 b.close()
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));server.shutdown()
