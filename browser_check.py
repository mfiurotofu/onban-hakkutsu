"""Exercise the portable file in a locally installed Chromium browser."""
from pathlib import Path
import sys
import shutil
import subprocess
import tempfile

browser=shutil.which('google-chrome') or shutil.which('chromium')
if not browser:
    raise SystemExit('Chrome or Chromium required')
probe="""
<script>
const check=(condition,t)=>{if(!condition)throw Error(t)}
const fit=()=>check(document.body.scrollWidth<=innerWidth+1,'horizontal overflow')
fit()
check(document.querySelector('#list').getBoundingClientRect().top < (innerWidth<=700 ? 360 : 530),'results below fold')
for(const record of document.querySelectorAll('.record')){
 const title=record.querySelector('.title')
 const meta=record.querySelector('.meta')
 check(title.getBoundingClientRect().bottom<=meta.getBoundingClientRect().top,'title before context')
 check(title.offsetHeight>=44,'title touch height')
}
const q=$('q')
const first=$('list').firstElementChild
q.dispatchEvent(new CompositionEvent('compositionstart'))
q.value='しの'
q.dispatchEvent(new InputEvent('input',{isComposing:true}))
check(first===$('list').firstElementChild,'IME draft changed results')
q.value='篠田'
q.dispatchEvent(new CompositionEvent('compositionend'))
q.dispatchEvent(new InputEvent('input'))
check(hits.length>0&&first!==$('list').firstElementChild,'IME commit')
reset()
const saves=document.querySelectorAll('.save')
saves[0].click()
saves[1].click()
buttons.saved.click()
const second=document.querySelectorAll('.record')[1]
check(!document.querySelector('.record details'),'related actions must be on record page')
document.querySelector('.save').click()
check(document.activeElement===document.querySelector('.save'),'lost keyboard position')
check(hits.length===1,'bookmark')
document.querySelector('.save').click()
check(document.activeElement===$('empty').querySelector('button'),'empty focus')
buttons.explore.click()
const link=document.querySelector('.record .title');link.click()
check(!document.querySelector('#recordPage').hidden,'record page not open')
check(document.querySelector('.recordRelated'),'related search missing')
closeRecord(true)
openNode('ent-0001');fit()
buttons.atlas.click();fit()
check(document.querySelectorAll('#chart button').length===4,'pins')
buttons.library.click();fit()
buttons.dig.click();fit()
check(hits.length>0,'discovery')
document.body.replaceChildren('ONBAN_OK')
</script>
"""
with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp)/'probe.html'
    file.write_text(Path('index.html').read_text().replace('</html>',probe+'</html>'))
    if '--offline' in sys.argv:
        # Managed Chromium can deny file://. Serve exactly this probe in memory.
        subprocess.run(['node', '-e', """
const {chromium}=require('playwright')
const [executablePath,file]=process.argv.slice(1)
;(async()=>{
 const browser=await chromium.launch({executablePath})
 try{
  for(const width of [390,1280]){
   const page=await browser.newPage({viewport:{width,height:900},offline:true})
   page.on('pageerror',err=>console.error(err))
   const url='http://localhost/probe.html'
   await page.route('**/*',route=>route.request().url()===url
    ? route.fulfill({path:file,contentType:'text/html; charset=utf-8'}) : route.abort())
   await page.goto(url)
   if((await page.locator('body').textContent()).trim()!=='ONBAN_OK')throw Error('Probe failed at '+width)
   console.log('Offline browser OK',width)
   await page.close()
  }
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
""", browser, str(file)], check=True, timeout=60)
        raise SystemExit(0)
    for w in (390,1280):
        run=subprocess.run([browser,'--headless','--disable-gpu','--user-data-dir='+tmp+'/user',
                            f'--window-size={w},900','--dump-dom',file.as_uri()],
                           capture_output=True,timeout=60)
        if run.returncode or b'<body>ONBAN_OK' not in run.stdout:
            raise SystemExit(f'Browser check failed at {w}, code {run.returncode}')
        print('Browser OK',w)
