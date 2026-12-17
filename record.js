// Work identity is explicit. Unmatched uploads remain separate source records.
function recordIndex(rows,data,entities){
 const byRow=new Map(),byKey=new Map(),workGroups=new Map()
 for(const r of data.releases||[]){
  if(!r.release_group_mbid)continue
  if(!workGroups.has(r.release_group_id))workGroups.set(r.release_group_id,new Set())
  workGroups.get(r.release_group_id).add(r.release_group_mbid)
 }
 for(const row of rows){
  const [source,title,url]=row
  const works=[...new Set(row[7].filter(id=>entities.get(id)?.entity_type==='work'&&entities.get(id)?.status==='confirmed'))]
  const mb=source==='MusicBrainz'?url.split('/').pop():''
  // An explicit work relation does not identify a specific pressing.
  const work=works.length===1?works[0]:''
  const key=work?'work:'+work:mb?'mb:'+mb:'source:'+url
  if(!byKey.has(key)){
   const e=work?entities.get(work):null
   const groups=work?[...(workGroups.get(work)||[])]:mb?[mb]:[]
   byKey.set(key,{key,work,title:e?e.display_name:title,groups,rows:[],kind:work?'作品':mb?'作品グループ':'資料（作品未同定）'})
  }
  const entry=byKey.get(key);entry.rows.push(row);byRow.set(row,entry)
 }
 return {byKey,byRow}
}
function recordHash(entry){return '#record='+encodeURIComponent(entry.key)}
function recordAnchor(parent,title,entry){
 const link=put(parent,'a',title);link.href=recordHash(entry)
 link.onclick=event=>{
  if(event&&(event.button>0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey))return
  event?.preventDefault();openRecord(entry.key)
 }
 return link
}
function artworkOptions(entry,row){
 const out=[]
 if(entry.groups.length===1&&/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(entry.groups[0])){
  const id=entry.groups[0]
  out.push({url:'https://coverartarchive.org/release-group/'+id+'/front-250',label:'作品グループの代表ジャケット',source:'https://musicbrainz.org/release-group/'+id+'/cover-art'})
 }
 if(row?.[0]==='YouTube'&&/^[A-Za-z0-9_-]{11}$/.test(row[6])){
  out.push({url:'https://i.ytimg.com/vi/'+row[6]+'/hqdefault.jpg',label:'YouTube投稿サムネイル（ジャケット未確認）',source:row[2]})
 }
 return out
}
function renderRecordArt(parent,entry,row,full){
 const options=artworkOptions(entry,row)
 if(!options.length)return
 const image=put(parent,'img');image.alt='';image.loading='lazy';image.decoding='async';image.referrerPolicy='no-referrer'
 let i=0
 function attempt(){
  const option=options[i]
  if(!option){image.hidden=true;parent.title='画像なし：索引用の抽象図形';if(full)$('recordArtCredit').textContent='画像未取得';return}
  image.hidden=true
  image.onload=()=>{image.hidden=false;parent.title=option.label;if(full){const credit=$('recordArtCredit');credit.replaceChildren();a(credit,option.label+' · 出典',option.source)}}
  image.onerror=()=>{i++;attempt()}
  image.src=option.url
 }
 attempt()
}
function openRecord(key,write=true){
 const entry=records.byKey.get(key)
 if(!entry)return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const id of ['explore','atlas','library'])$(id).hidden=true
 $('recordPage').hidden=false
 if(write&&globalThis.location&&globalThis.history&&location.hash!==recordHash(entry))history.pushState(null,'',recordHash(entry))
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true))
 const root=$('recordDetail');root.replaceChildren()
 const row=entry.rows.find(x=>x[0]==='YouTube')||entry.rows[0]
 const head=put(root,'div');head.className='recordHero'
 const art=put(head,'div');art.className='recordLargeArt disc motif'+printMark(row[2])
 const info=put(head,'div');put(info,'small',entry.kind)
 const h=put(info,'h2',entry.title);h.dir='auto'
 if(!entry.work&&!entry.groups.length)put(info,'p','原題の資料ページです。アルバム・曲・公演等の種別と同一性は未確認です。')
 const credit=put(info,'div');credit.id='recordArtCredit'
 // Use the element directly because the mock DOM has no ID registration.
 renderRecordArt(art,entry,row,false)
 // For the detail image the explicit label remains visible, including fallback.
 const options=artworkOptions(entry,row)
 if(options.length){put(credit,'small',options.map(x=>x.label).join(' ／ '));for(const option of options)a(credit,'画像出典',option.source)}
 else put(credit,'small','画像未取得')
 const ids=[...new Set(entry.rows.flatMap(x=>x[7]))].filter(id=>entities.has(id))
 if(ids.length){const section=put(root,'section');put(section,'h3','関連名義・作品');for(const id of ids)btn(section,caption(id),()=>openNode(id))}
 if(entry.work){
  const editions=(D.releases||[]).filter(x=>x.release_group_id===entry.work)
  if(editions.length){const section=put(root,'section');put(section,'h3','盤・版情報');for(const r of editions){const line=put(section,'article');put(line,'div',[r.label,r.catalog_no,r.release_date,r.release_country].filter(Boolean).join(' · ')||'版情報未照合');if(r.note)put(line,'small',r.note);if(r.source_url)a(line,'出典',r.source_url)}}
 }
 const sources=put(root,'section');put(sources,'h3','収録資料・音源')
 for(const r of entry.rows){const item=put(sources,'article');put(item,'small',[r[0],r[4],r[5]].filter(Boolean).join(' · '));a(item,r[1]+' ↗',r[2]);if(D.refs[r[6]]){a(item,'参考盤',D.refs[r[6]][0]);put(item,'small',D.refs[r[6]][1])}const mark=btn(item,'',()=>toggleSave(mark,r));saveLabel(mark,r)}
 const documents=[...D.documents,...D.reading].filter(x=>entry.work&&x.entity_id===entry.work)
 if(documents.length){const section=put(root,'section');put(section,'h3','文献・読み物');for(const x of documents)showReading(section,x,false)}
 const external=put(root,'section');put(external,'h3','外部データベース')
 for(const id of entry.groups)a(external,'MusicBrainz ↗','https://musicbrainz.org/release-group/'+id)
 const q=encodeURIComponent(entry.title.replace(/[『』]/g,''))
 a(external,'Discogsで検索','https://www.discogs.com/search/?q='+q)
 a(external,'Last.fmで検索','https://www.last.fm/search?q='+q)
 globalThis.scrollTo?.(0,0)
 return true
}
function closeRecord(write){
 if(!recordActive)return
 recordActive='';$('recordPage').hidden=true;change(mode)
 if(write&&globalThis.location&&globalThis.history&&location.hash.startsWith('#record='))history.pushState(null,'',location.pathname+location.search)
 globalThis.scrollTo?.(0,recordReturnY)
}
function syncRecordRoute(){
 const hash=globalThis.location?.hash||''
 if(hash.startsWith('#record=')){
  try{if(openRecord(decodeURIComponent(hash.slice(8)),false))return}catch{}
 }
 closeRecord(false)
}
