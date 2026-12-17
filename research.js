// A work page aggregates evidence without silently merging recordings or editions.
function workArtists(id){
 return [...new Set(D.entity_links.filter(x=>x.object_id===id&&x.predicate==='has_work').map(x=>x.subject_id).filter(x=>entities.has(x)))]
}
function workQuery(entry){return [...workArtists(entry.work).map(label),entry.title.replace(/[『』]/g,'')].join(' ')}
function sourceMatrix(entry){
 const groups=new Map()
 function add(group,row){if(!groups.has(group))groups.set(group,[]);const list=groups.get(group);if(!list.some(x=>x.url===row.url))list.push(row)}
 for(const row of entry.rows)add(row[0]==='MusicBrainz'?'database':'recordings',{service:row[0],title:row[1],url:row[2],row,note:row[3]})
 for(const id of entry.groups)add('database',{service:'MusicBrainz',title:'作品グループ',url:'https://musicbrainz.org/release-group/'+id})
 for(const x of D.external_links||[]){
  if(x.entity_id!==entry.work||x.kind!=='direct')continue
  add(x.purpose==='search'?'reading':x.purpose,{service:x.service,title:x.service,url:x.url,note:[x.note,'確認 '+x.checked_at].filter(Boolean).join(' · ')})
 }
 for(const r of entry.rows){
  const ref=D.refs[r[6]]
  if(ref?.[0])add('database',{service:'参考盤',title:'参考盤（照合根拠）',url:ref[0],note:ref[1]})
 }
 for(const r of D.releases||[])if(r.release_group_id===entry.work&&r.source_url)add('database',{service:'盤情報の出典',title:r.label||'版情報',url:r.source_url,note:r.note})
 return groups
}
function renderSourceMatrix(root,entry){
 const groups=sourceMatrix(entry)
 for(const [key,name] of [['recordings','収録資料・音源'],['buy','購入・版元'],['listen','配信'],['database','盤・作品情報'],['reading','関連資料']]){
  const list=groups.get(key)||[];if(!list.length)continue
  const section=put(root,'section');put(section,'h3',name)
  const services=[...new Set(list.map(x=>x.service))]
  for(const service of services){
   const block=put(section,'div');block.className='sourceService';put(block,'h4',service)
   for(const x of list.filter(x=>x.service===service)){
    const item=put(block,'article');a(item,x.title+' ↗',x.url)
    if(x.note)put(item,'small',x.note)
    if(x.row){const mark=btn(item,'',()=>toggleSave(mark,x.row));saveLabel(mark,x.row)}
   }
  }
 }
}
function renderRecordSearch(root,entry){
 const section=put(root,'section');section.className='recordRelated';put(section,'h3','関連資料を探す')
 put(section,'small','以下は検索先。作品・版の一致は未確認。')
 const query=workQuery(entry),q=encodeURIComponent(query)
 for(const [title,url] of [
  ['Discogs','https://www.discogs.com/search/?q='+q],
  ['MusicBrainz','https://musicbrainz.org/search?type=release_group&query='+q],
  ['Last.fm','https://www.last.fm/search?q='+q],
  ['Bandcamp','https://bandcamp.com/search?q='+q],
  ['YouTube','https://www.youtube.com/results?search_query='+q],
  ['Internet Archive','https://archive.org/search?query='+q],
  ['SoundCloud','https://soundcloud.com/search?q='+q],
  ['Reddit','https://www.reddit.com/search/?q='+q],
  ['批評・ブログ','https://www.google.com/search?q='+encodeURIComponent(query+' review OR 批評 OR ブログ')],
  ['Rate Your Music','https://www.google.com/search?q='+encodeURIComponent(query+' site:rateyourmusic.com')]
 ])a(section,title,url)
 for(const r of entry.rows){if(r[0]==='Internet Archive'&&r[6]){a(section,'同題YouTube投稿','https://youtu.be/'+r[6]);put(section,'small','同題のみ。版・音源の一致は未確認。')}}
}
function labelAnchor(root,name){return recordAnchor(root,name,{key:'label:'+name})}
function openLabelPage(name,write=true){
 const list=(D.releases||[]).filter(x=>x.label===name)
 if(!list.length)return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive='label:'+name
 for(const n of ['explore','atlas','library'])$(n).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key:recordActive})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true))
 const root=$('recordDetail');root.replaceChildren()
 put(root,'small','レーベル表記別索引（名称による集約・法人同定未確認）');put(root,'h2',name)
 const section=put(root,'section');put(section,'h3','登録盤')
 for(const r of list){const line=put(section,'article'),entry=records.byKey.get('work:'+r.release_group_id)
  if(entry)recordAnchor(line,entry.title,entry);else btn(line,label(r.release_group_id),()=>openNode(r.release_group_id))
  put(line,'small',[r.release_date,r.catalog_no,r.note].filter(Boolean).join(' · '));if(r.source_url)a(line,'出典',r.source_url)
 }
 globalThis.scrollTo?.(0,0);return true
}
function renderResearchMemo(root,key,title,urls){
 const section=put(root,'section');put(section,'h3','調査メモ')
 const storage='onban-research-v1:'+key
 const area=put(section,'textarea');area.setAttribute('aria-label','個人用調査メモ')
 area.placeholder='出典の違い、気になった点、確認すること'
 try{area.value=localStorage.getItem(storage)||''}catch{}
 const status=put(section,'small','この端末だけに保存。')
 area.oninput=()=>{try{localStorage.setItem(storage,area.value);status.textContent='保存済み（この端末）'}catch{status.textContent='保存できません'}}
 btn(section,'資料リスト・メモをJSON出力',()=>{
  if(!globalThis.Blob||!globalThis.URL?.createObjectURL)return
  const blob=new Blob([JSON.stringify({version:1,key,title,urls,note:area.value},null,2)],{type:'application/json'})
  const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download='onban-research.json';link.click();URL.revokeObjectURL(url)
 })
}

function renderURLInvestigation(root,url){
 const details=put(root,'details');put(details,'summary','未登録URLを調査する')
 put(details,'p','公開サイトは静的索引です。未登録URLを直接取得しません。ローカル調査ツールでメタデータと照合候補を取得し、審査台へ送れます。')
 // Quote for POSIX shells; not intended for cmd.exe.
 const command="python3 inspect_url.py '"+url.replace(/'/g,"'\\''")+"'"
 put(details,'code',command)
 btn(details,'調査コマンドをコピー',()=>globalThis.navigator?.clipboard?.writeText(command))
}
function renderEditionComparison(root,entry){
 const rows=(D.releases||[]).filter(x=>x.release_group_id===entry.work)
 if(rows.length<2)return
 const section=put(root,'section');put(section,'h3','版・出典の比較')
 put(section,'small','版単位の記載。異なる発売年は矛盾とは限りません。空欄は未確認。')
 for(const field of ['release_date','label','catalog_no','release_country']){
  const values=[...new Set(rows.map(r=>r[field]).filter(Boolean))]
  const line=put(section,'article');put(line,'strong',({release_date:'発売時期',label:'レーベル',catalog_no:'規格番号',release_country:'発売国'}[field]))
  if(!values.length)put(line,'small','未確認')
  for(const value of values){const row=put(line,'div');put(row,'span',value);for(const url of new Set(rows.filter(r=>r[field]===value).map(r=>r.source_url).filter(Boolean)))a(row,'出典',url)}
 }
}
