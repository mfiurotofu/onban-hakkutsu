"""Exercise the portable file in a locally installed Chromium browser."""
from pathlib import Path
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
document.querySelector('.save').click()
buttons.saved.click()
check(hits.length===1,'bookmark')
document.querySelector('.save').click()
buttons.explore.click()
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
    for w in (390,1280):
        run=subprocess.run([browser,'--headless','--disable-gpu','--user-data-dir='+tmp+'/user',
                            f'--window-size={w},900','--dump-dom',file.as_uri()],
                           capture_output=True,timeout=60)
        if run.returncode or b'<body>ONBAN_OK' not in run.stdout:
            raise SystemExit(f'Browser check failed at {w}, code {run.returncode}')
        print('Browser OK',w)
