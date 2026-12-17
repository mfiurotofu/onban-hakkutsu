// Optional integration check. Run after build.py and features.py DIRECTORY.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const directory=process.argv[2]
const host='http://localhost/'
const files=new Map(fs.readdirSync(directory).map(file=>[file,path.join(directory,file)]))
files.set('index.html','index.html')
const failures=[]
async function visit(browser,width,file,js=true){
 const page=await browser.newPage({viewport:{width,height:850},javaScriptEnabled:js})
 page.setDefaultTimeout(4000)
 page.on('pageerror',e=>failures.push(e.message))
 await page.route('**/*',route=>{
  const url=new URL(route.request().url()),name=url.pathname.slice(1)
  if(url.origin+'/'!==host||!files.has(name)){
   failures.push(url.hostname)
   return route.abort()
  }
  return route.fulfill({path:files.get(name),contentType:'text/html; charset=utf-8'})
 })
 await page.goto(host+file)
 await fit(page)
 return page
}
async function fit(page){
 assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth+1),page.url())
}
async function follow(page,selector,text=''){
 const link=page.locator(selector).filter({hasText:text}).first()
 await link.focus()
 await page.keyboard.press('Enter')
 await fit(page)
}
async function shot(page,name,width){
 if(process.env.ONBAN_SHOTS)await page.screenshot({path:path.join(process.env.ONBAN_SHOTS,name+width+'.png')})
}
async function check(browser,width){
 const p=await visit(browser,width,'index.html?private=1')
 await p.evaluate(()=>Object.defineProperty(navigator,'share',{value:({url})=>window.shared=url}))
 const q=p.locator('#q')
 for(const term of ['FJSP511','ＦＪＳＰ５１１','FJSP-511','MR. KITE','MIRRORS']){
  await q.fill(term)
  assert.match(await p.locator('#indexResults').innerText(),term.startsWith('M')?/収録名義/:/品番が一致/)
 }
 await q.focus()
 await p.keyboard.press('Tab')
 assert.match(await p.locator(':focus').innerText(),/MIRRORS/)
 await p.keyboard.press('Enter')
 await p.keyboard.press('Tab')
 assert.match(await p.locator(':focus').innerText(),/FJSP511/)
 await p.keyboard.press('Enter')
 await fit(p)
 await shot(p,'edition',width)
 for(const name of ['MIRRORS','MR.KITE','FLESH','MARIA 023','TSUNEMATSU MASATOSHI','レコードの日']){
  await p.keyboard.press('Tab')
  const focused=p.locator(':focus')
  assert((await focused.innerText()).includes(name))
  assert(await focused.evaluate(el=>{
   const r=el.getBoundingClientRect()
   return r.height>=44&&el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
  }),name)
 }
 await p.keyboard.press('Enter')
 await fit(p)
 await shot(p,'document',width)
 await follow(p,'.featureLinks a','FJSP511')
 await follow(p,'.featureLinks a','MR.KITE')
 await follow(p,'#recordBack button','共有')
 const shared=await p.evaluate(()=>window.shared)
 assert.equal(shared,host+'index.html#record=credit%3Agozira-mr-kite')
 const other=await visit(browser,width,shared.slice(host.length))
 assert.equal(await other.locator('#recordDetail h2').innerText(),'MR.KITE')
 await other.close()
 await follow(p,'#recordBack button','戻る')
 assert.equal(await q.inputValue(),'MIRRORS')
 assert(await p.locator('#indexResults a:focus').count())
 await q.dispatchEvent('compositionstart')
 await q.evaluate(input=>{input.value='li';input.dispatchEvent(new InputEvent('input',{isComposing:true}))})
 assert(await p.locator('#indexResults a').count())
 await q.evaluate(input=>{input.value='live';input.dispatchEvent(new CompositionEvent('compositionend'))})
 await p.locator('#filters summary').click()
 await p.selectOption('#src','YouTube')
 await p.selectOption('#order','title')
 await follow(p,'#more')
 const origin=p.locator('#afterList a')
 await origin.focus()
 const state=()=>p.evaluate(()=>[scrollY,$('filters').open,$('q').value,$('src').value,$('order').value,pos,hits.map(x=>x[2])])
 const before=await state()
 assert.equal(before[5],50)
 await p.keyboard.press('Enter')
 await follow(p,'.featureLinks a','FJSP511')
 await follow(p,'.featureLinks a','レコードの日')
 await follow(p,'.featureLinks a','MR.KITE')
 const length=await p.evaluate(()=>history.length)
 await p.goBack()
 await p.locator('.featureLinks a:focus').filter({hasText:'MR.KITE'}).waitFor()
 for(let i=0;i<3;i++)await p.goBack()
 await origin.waitFor()
 assert.deepEqual(await state(),before)
 assert(await p.locator('#afterList a:focus').count())
 await p.goForward()
 await p.locator('#recordDetail h2').waitFor()
 await p.goBack()
 await origin.waitFor()
 assert.equal(await p.evaluate(()=>history.length),length)
 await follow(p,'#nav button','発掘')
 await follow(p,'#featureDoor a')
 await shot(p,'feature',width)
 await follow(p,'#nav button','文献')
 await follow(p,'#documentDoor a')
 assert.match(await p.locator('#recordDetail').innerText(),/ここに載る一枚/)
 await follow(p,'#nav button','音盤検索')
 const old=await p.evaluate(()=>[hits[0][2],document.querySelector('#list .title').hash])
 await p.evaluate(url=>localStorage.setItem('onban-v1-bookmarks',JSON.stringify([url])),old[0])
 await p.reload()
 await follow(p,'#nav button','しおり')
 assert.equal(await p.locator('#list .record').count(),1)
 await p.goto(host+'index.html'+old[1])
 await p.locator('#recordPage').waitFor()
 assert(await p.locator('#recordDetail h2').innerText())
 await p.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('disabled')}}))
 await p.goto(host+'index.html?storage=off')
 await follow(p,'.save')
 assert.match(await p.locator('#hint').innerText(),/保存領域/)
 await follow(p,'#nav button','しおり')
 assert.equal(await p.locator('#list .record').count(),1)
 await p.close()

 const s=await visit(browser,width,'feature-gozira.html',false)
 for(const [caption,file] of [['FJSP511','edition-gozira-lp.html'],['レコードの日','document-record-day-fjsp511.html'],['FJSP511','edition-gozira-lp.html'],['MR.KITE','credit-gozira-mr-kite.html']]){
  await s.locator('a').filter({hasText:caption}).first().press('Enter')
  await s.waitForURL(host+file)
  await fit(s)
 }
 await s.goto(host+'document-record-day-fjsp511.html')
 assert.equal(await s.locator('a[rel=noreferrer]').getAttribute('href'),'https://record-day.jp/item/fjsp511')
 await s.close()
 console.log('Feature OK',width)
}
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium'})
 try{
  for(const width of [320,1280])await check(browser,width)
  assert.deepEqual(failures,[])
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
