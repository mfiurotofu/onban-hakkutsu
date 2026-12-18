// A work page aggregates evidence without silently merging recordings or editions.
function workArtists(id){
 return [...new Set(relations.incoming(id).filter(x=>x.predicate==='has_work').map(x=>x.subject_id).filter(x=>entities.has(x)))]
}
function workQuery(entry){return [...workArtists(entry.work).map(label),entry.title.replace(/[『』]/g,'')].join(' ')}
function sourceMatrix(entry){
 const groups=new Map()
 function add(group,row){if(!groups.has(group))groups.set(group,[]);const list=groups.get(group);if(!list.some(x=>x.url===row.url))list.push(row)}
 if(entry.provider&&entry.url){
  add('reading',{service:entry.provider,title:'再発案内の原個票',url:entry.url,note:'書誌・収録名義の出典 · 試聴先ではありません'})
  return groups
 }
 for(const row of entry.rows){
  if(row[0]==='編集書誌'){
   const host=new URL(row[2]).hostname
   const doc=D.documents.find(x=>x.url===row[2])
   const rights=D.provenance[doc.evidence]
   add('reading',{service:host,title:row[1],url:row[2],row,
    note: rights.attribution+' · '+rights.license+' · 編集確認 '+rights.checked})
   continue
  }
  const evidence=editorial&&[...D.albums,...D.ia,...D.web_items].find(x=>x.url===row[2]||(x.release_group&&row[2].endsWith('/'+x.release_group)))
  const policy=evidence&&D.provenance[evidence.evidence]
  const note=policy?[row[3],policy.attribution,policy.license].join(' · '):row[3]
  add(row[0]==='MusicBrainz'?'database':'recordings',{service:row[0],title:row[1],url:row[2],row,note})
 }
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
function renderSourceMatrix(root,entry,groups=sourceMatrix(entry)){
 for(const [key,name] of [['recordings','収録資料・音源'],['buy','購入・版元'],['listen','配信'],['database','盤・作品情報'],['reading','関連資料']]){
  const list=groups.get(key)||[];if(!list.length)continue
  const section=put(root,'section');put(section,'h3',name)
  const services=[...new Set(list.map(x=>x.service))]
  for(const service of services){
   const block=put(section,'div');block.className='sourceService';put(block,'h4',service)
   for(const x of list.filter(x=>x.service===service)){
    const item=put(block,'article');a(item,x.title+' ↗',x.url)
    if(x.row?.[4]){const ch=channelByName.get(x.row[4]);if(ch)recordAnchor(item,ch.channel,{key:'channel:'+ch.channel_id})}
    if(x.note)put(item,'small',x.note)
    renderLinkObservation(item,x.url)
    if(x.row){const mark=btn(item,'',()=>toggleSave(mark,x.row));saveLabel(mark,x.row)}
   }
  }
 }
}
function recordOutboundGroups(entry){
 const entity=entities.get(entry.work)||{entity_id:'',entity_type:'work',display_name:entry.title}
 return outboundGroups(entity,{query:workQuery(entry),releaseIds:entry.groups})
}
function renderRecordSearch(root,entry,groups=sourceMatrix(entry)){
 const section=put(root,'section');section.className='recordRelated';put(section,'h3','外部リンク')
 put(section,'small','「で検索」は検索先。掲載・作品・版の一致は未確認。登録済みの資料は上の各節に表示。')
 const shown=new Set([...groups.values()].flat().map(x=>x.url))
 renderOutboundGroups(section,recordOutboundGroups(entry),shown)
 for(const r of entry.rows){if(r[0]==='Internet Archive'&&r[6]){a(section,'同題YouTube投稿','https://youtu.be/'+r[6]);put(section,'small','同題のみ。版・音源の一致は未確認。')}}
}
function labelAnchor(root,name){return recordAnchor(root,name,{key:'label:'+name})}
function openLabelPage(name,write=true){
 const list=(D.releases||[]).filter(x=>x.label===name)
 const features=Object.values(D.features).filter(x=>x.label===name&&x.key.startsWith('edition:'))
 if(!list.length&&!features.length)return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive='label:'+name
 for(const n of ['explore','atlas','library'])$(n).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key:recordActive})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 put(root,'small','レーベル表記別索引（名称による集約・法人同定未確認）');put(root,'h2',name)
 const section=put(root,'section');put(section,'h3','登録盤')
 for(const page of features)recordAnchor(section,featureCaption(page),page)
 for(const r of list){const line=put(section,'article')
  trailAnchor(line,r.release_group_id)
  recordAnchor(line,releaseCaption(r),{key:'release:'+r.release_id});put(line,'small',r.note);if(r.source_url)a(line,'出典',r.source_url)
 }
 globalThis.scrollTo?.(0,0);return true
}
function renderResearchMemo(root,key,title,urls){
 const section=put(root,'section');const disclosure=put(section,'details');disclosure.className='researchMemo';put(disclosure,'summary','調査メモ・資料リスト')
 const storage='onban-research-v1:'+key
 const area=put(disclosure,'textarea');area.setAttribute('aria-label','個人用調査メモ')
 area.placeholder='出典の違い、気になった点、確認すること'
 try{area.value=localStorage.getItem(storage)||''}catch{}
 const status=put(disclosure,'small','この端末だけに保存。')
 area.oninput=()=>{try{localStorage.setItem(storage,area.value);status.textContent='保存済み（この端末）'}catch{status.textContent='保存できません'}}
 const permitted=new Set(Object.values(D.provenance||{}).filter(x=>x.bulk).map(x=>x.source))
 const include=!editorial||urls.every(url=>permitted.has(url))
 btn(disclosure,include?'資料リスト・メモをJSON出力':'自分のメモのみJSON出力',()=>{
  if(!globalThis.Blob||!globalThis.URL?.createObjectURL)return
  const blob=new Blob([JSON.stringify({version:1,...(include?{key,title,urls}:{}),note:area.value},null,2)],{type:'application/json'})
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
 const rows=relations.editions(entry.work)
 if(rows.length<2)return
 const section=put(root,'section');const comparison=put(section,'details');comparison.className='editionComparison';put(comparison,'summary','版・出典の比較（'+rows.length+'件）')
 put(comparison,'small','版単位の記載。異なる発売年は矛盾とは限りません。空欄は未確認。')
 for(const field of ['release_date','label','catalog_no','release_country']){
  const values=[...new Set(rows.map(r=>r[field]).filter(Boolean))]
  const line=put(comparison,'article');put(line,'strong',({release_date:'発売時期',label:'レーベル',catalog_no:'規格番号',release_country:'発売国'}[field]))
  if(!values.length)put(line,'small','未確認')
  for(const value of values){const row=put(line,'div');put(row,'span',value);for(const url of new Set(rows.filter(r=>r[field]===value).map(r=>r.source_url).filter(Boolean)))a(row,'出典',url)}
 }
}

function renderArtistWorks(root,id){
 const artist=D.entities.find(e=>e.entity_id===id);if(artist?.discogs_id)renderDiscogsCatalog(root,artist.discogs_id,id)
 const works=[...new Set(relations.outgoing(id).filter(x=>x.predicate==='has_work').map(x=>x.object_id))]
 const own=records.byKey.get('work:'+id)
 if(own)recordAnchor(root,'作品詳細ページ',own)
 if(!works.length)return
 const details=put(root,'details');put(details,'summary','作品ページ')
 for(const w of works){const line=put(details,'div'),entry=records.byKey.get('work:'+w)
  if(entry)recordAnchor(line,entry.title,entry);else btn(line,label(w),()=>openEntity(w))
 }
}
function subjectTags(x){return [...new Set((x.topics||'').split(' | ').map(s=>s.trim()).filter(Boolean))]}
function indexRows(kind,value){
 return items.filter(row=>{
  const x=archiveByUrl.get(row[2]);if(!x)return false
  return kind==='collection'?(x.collections||'').split('|').includes(value):subjectTags(x).includes(value)
 })
}
function openResearchIndex(kind,value,write=true){
 const rows=indexRows(kind,value);if(!rows.length)return false
 const key=kind+':'+value
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 put(root,'small',kind==='collection'?'Internet Archive コレクション':'Internet Archive 主題表記（ジャンル典拠未確認）')
 put(root,'h2',value);put(root,'p',rows.length+' 件')
 if(kind==='collection'){
  a(root,'コレクション原資料 ↗','https://archive.org/details/'+value)
  const related=new Map()
  for(const row of rows){for(const c of (archiveByUrl.get(row[2])?.collections||'').split('|'))if(c&&c!==value)related.set(c,(related.get(c)||0)+1)}
  if(related.size){const section=put(root,'section');put(section,'h3','同じ資料に記載されたコレクション')
   put(section,'small','所属の共起。親子関係・レーベルの同一性は未確認。')
   for(const [c,count] of [...related].sort((a,b)=>a[0].localeCompare(b[0])).slice(0,50))recordAnchor(section,c+' ('+count+')',{key:'collection:'+c})
  }
 }
 const section=put(root,'section')
 function show(limit){section.replaceChildren();put(section,'h3','収録資料')
  for(const r of rows.slice(0,limit)){const line=put(section,'article');recordAnchor(line,r[1],records.byRow.get(r));put(line,'small',r[3])}
  if(rows.length>limit)btn(section,'続きを表示',()=>show(limit+50))
 }
 show(50);globalThis.scrollTo?.(0,0);return true
}
function renderResearchIndexes(criteria){
 const root=$('indexResults');root.replaceChildren();root.hidden=true
 if(criteria.mode!=='explore'||criteria.current||!criteria.q||criteria.area||criteria.channel||criteria.source||criteria.recordKind||criteria.iaCollection)return
 const tokens=words(criteria.q)
 const concerts=tokens.length?D.concerts.filter(g=>tokens.every(t=>norm([g.title,g.venue,g.date,label(g.artist_id)].join(' ')).includes(t))):[]
 if(concerts.length){
  root.hidden=false
  put(root,'h3','公演記録 · '+concerts.length+' 件')
  for(const g of concerts)concertAnchor(root,g)
 }
 const notices=(D.notices||[]).filter(g=>{
  const text=norm([noticeCaption(g),g.show_id,g.source_id,...g.slots.map(s=>s.name_as_listed)].join(' '))
  return tokens.length&&tokens.every(t=>text.includes(t))
 })
 if(notices.length){
  root.hidden=false
  put(root,'h3','公演告知 · '+notices.length+' 件')
  for(const g of notices)noticeAnchor(root,g)
 }
 const routes=D.entities.filter(e=>hasRoute(e.entity_id)&&
  tokens.length&&tokens.every(t=>e.labels.some(name=>norm(name).includes(t))))
 if(routes.length){
  root.hidden=false
  put(root,'h3','関係をたどる · '+routes.length+' 件')
  for(const e of routes)trailAnchor(root,e.entity_id).className='featureHit'
 }
 const matches=featureMatches(criteria.q)
 if(matches.length){
  root.hidden=false
  put(root,'h3','発掘特集の索引 · '+matches.length+' 件')
  for(const [page,reason] of matches)recordAnchor(root,reason+' ｜ '+featureCaption(page),page).className='featureHit'
 }
 const q=criteria.q.trim().toLowerCase()
 const labels=[...new Set([...D.releases,...Object.values(D.features)].map(x=>x.label).filter(Boolean))].filter(x=>x.toLowerCase().includes(q))
 const collections=[...new Set(D.ia.flatMap(x=>(x.collections||'').split('|').filter(Boolean)))].filter(x=>x.toLowerCase().includes(q))
 const topics=[...new Set(D.ia.flatMap(subjectTags))].filter(x=>x.toLowerCase().includes(q))
 const channels=(D.channels||[]).filter(x=>x.channel.toLowerCase().includes(q))
 if(!labels.length&&!collections.length&&!topics.length&&!channels.length)return notices.length+concerts.length+matches.length+routes.length
 root.hidden=false;put(root,'h3','資料索引')
 if(channels.length){const line=put(root,'div');put(line,'small','YouTube投稿元');for(const ch of channels.slice(0,20))recordAnchor(line,ch.channel,{key:'channel:'+ch.channel_id})}
 for(const [kind,title,list] of [['label','レーベル表記',labels],['collection','IAコレクション',collections],['tag','IA主題表記',topics]]){
  if(!list.length)continue
  const line=put(root,'div');put(line,'small',title)
  for(const v of list.sort().slice(0,20))recordAnchor(line,v,{key:kind+':'+v})
 }
 return notices.length+concerts.length+matches.length+routes.length
}
function renderShare(root){
 btn(root,'共有',async()=>{
  const loc=globalThis.location
  if(!loc||!['http:','https:'].includes(loc.protocol))return
  const url=loc.origin+loc.pathname+recordHash({key:recordActive})
  try{if(globalThis.navigator?.share){await navigator.share({url});return}
   if(globalThis.navigator?.clipboard){await navigator.clipboard.writeText(url);return}
  }catch{}
  const field=put(root,'input');field.value=url;field.readOnly=true;field.select?.()
 })
}
function renderLinkObservation(root,url){
 const obs=(D.link_checks||[]).find(x=>x.url===url)
 if(obs)put(root,'small','接続確認 '+obs.checked_at+' · '+({ok:'応答あり',missing:'404/410 応答',restricted:'アクセス制限・未確認',redirect:'転送・未確認',unknown:'未確認'}[obs.state]||'未確認'))
 if(obs?.state==='missing')a(root,'過去の保存記録を探す ↗','https://web.archive.org/web/*/'+url)
}

function openChannelPage(id,write=true){
 const ch=(D.channels||[]).find(x=>x.channel_id===id);if(!ch)return false
 const rows=items.filter(r=>r[0]==='YouTube'&&r[4]===ch.channel)
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive='channel:'+id
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key:recordActive})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const hero=put(root,'div');hero.className='trackHero'
 put(hero,'small','YouTube投稿元');put(hero,'h2',ch.channel);put(hero,'p',ch.section+' · '+rows.length.toLocaleString()+' 件')
 a(hero,'チャンネルを開く ↗','https://www.youtube.com/channel/'+id)
 const discovery=(D.discovered_sources||[]).find(x=>x.channel_id===id)
 if(discovery)put(hero,'small','自動発見 · '+discovery.discovered_at+' · 未精査')
 // Connections require a shared, already identified work, never a similar channel name.
 const works=new Set(rows.map(r=>records.byRow.get(r)?.work).filter(Boolean))
 if(works.size){
  const section=put(root,'section');put(section,'h3','他の資料元にもある作品')
  for(const w of [...works].sort()){
   const entry=records.byKey.get('work:'+w)
   if(!entry||!entry.rows.some(r=>r[0]!=='YouTube'||r[4]!==ch.channel))continue
   const line=put(section,'article');recordAnchor(line,entry.title,entry)
   put(line,'small',[...new Set(entry.rows.map(r=>r[4]||r[0]))].join(' / '))
  }
 }
 const section=put(root,'section');put(section,'h3','収録資料')
 const field=put(section,'input');field.placeholder='この投稿元の資料を検索';field.setAttribute('aria-label','この投稿元の資料を検索')
 const list=put(section,'div')
 function show(limit=50){
  const q=field.value.trim().toLowerCase()
  const filtered=rows.filter(r=>!q||r[1].toLowerCase().includes(q))
  list.replaceChildren();put(list,'small',filtered.length.toLocaleString()+' 件')
  for(const r of filtered.slice(0,limit)){const line=put(list,'article');recordAnchor(line,r[1],records.byRow.get(r))}
  if(filtered.length>limit)btn(list,'続きを表示',()=>show(limit+50))
 }
 field.oninput=()=>show();show();globalThis.scrollTo?.(0,0);return true
}

function releaseCaption(r){return [r.release_date,r.label,r.catalog_no,r.release_country].filter(Boolean).join(' · ')||'版情報未照合'}
function openReleasePage(id,write=true){
 const r=(D.releases||[]).find(x=>x.release_id===id);if(!r)return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive='release:'+id
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key:recordActive})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const hero=put(root,'div');hero.className='trackHero'
 put(hero,'small','版の記録 · 個別プレスの同定は出典に従う')
 put(hero,'h2',label(r.release_group_id));put(hero,'p',releaseCaption(r))
 trailAnchor(hero,r.release_group_id)
 const work=records.byKey.get('work:'+r.release_group_id)
 if(work)recordAnchor(hero,'作品全体へ',work);else btn(hero,'作品情報へ',()=>openEntity(r.release_group_id))
 const info=put(root,'section');put(info,'h3','版情報')
 for(const [field,title] of [['release_date','発売時期'],['label','レーベル'],['catalog_no','規格番号'],['release_country','発売国']]){
  const line=put(info,'article');put(line,'small',title)
  if(field==='label'&&r[field])labelAnchor(line,r[field]);else put(line,'span',r[field]||'未確認')
 }
 if(r.note)put(info,'p',r.note)
 if(r.source_url)a(info,'記載の出典 ↗',r.source_url)
 const sources=(D.release_sources||[]).filter(x=>x.release_id===id)
 if(sources.length){
  const section=put(root,'section');put(section,'h3','この版の資料')
  for(const x of sources){
   const line=put(section,'article');a(line,'資料元 ↗',x.record_url);put(line,'small',x.note)
   if(x.source_url!==x.record_url)a(line,'照合の出典',x.source_url)
  }
  const urls=new Set(sources.map(x=>x.record_url))
  const rows=(work?.rows||[]).filter(x=>urls.has(x[2]))
  if(rows.length)renderTrackList(root,{rows})
 }else put(info,'small','この版に直接照合された音源・曲順は未登録。作品全体の音源と区別しています。')
 const related=(D.releases||[]).filter(x=>x.release_group_id===r.release_group_id&&x.release_id!==id)
 if(related.length){
  const section=put(root,'section');put(section,'h3','同じ作品の別版')
  for(const x of related){const line=put(section,'article');recordAnchor(line,releaseCaption(x),{key:'release:'+x.release_id});if(x.note)put(line,'small',x.note)}
 }
 globalThis.scrollTo?.(0,0);return true
}

function mbEvidence(subjects){
 const keys=new Set(subjects)
 for(const id of subjects){
  const e=entities.get(id)
  if(e?.entity_type==='candidate'){
   const sample=(D.credits||[]).find(c=>c[0]===e.display_name&&c[1]===e.channel)?.[2]?.[0]
   if(sample)keys.add('video:'+sample)
  }
 }
 return (D.mb_graph||[]).filter(x=>keys.has(x.subject_id))
}
function renderEnrichedRelations(root,subjects){
 const rows=mbEvidence(subjects).filter(x=>x.kind!=='release_group')
 if(!rows.length)return
 const details=put(root,'details');put(details,'summary','MusicBrainzの関係・照合候補（'+rows.length+'件）')
 put(details,'small','外部データベースの記載。名義候補は同一人物・楽団と確定していません。')
 const local=new Map(D.entities.filter(e=>e.mbid&&['person','group'].includes(e.entity_type)).map(e=>[e.mbid,e.entity_id]))
 const list=put(details,'div')
 function show(limit){
  list.replaceChildren()
  for(const x of rows.slice(0,limit)){
   const line=put(list,'article'),id=local.get(x.target_id)
   if(id&&x.kind!=='identity_candidate')btn(line,label(id),()=>openEntity(id))
   else if(x.kind!=='identity_candidate')recordAnchor(line,x.title,{key:'mbartist:'+x.target_id})
   else a(line,x.title+' ↗','https://musicbrainz.org/artist/'+x.target_id)
   put(line,'small',({artist_relation:'関係記載',co_credit:'同一作品の名義クレジット',identity_candidate:'名称一致候補'}[x.kind])+' · '+[x.detail,x.date_from,x.date_to].filter(Boolean).join(' · '))
   a(line,'出典',x.source_url)
  }
  if(rows.length>limit)btn(list,'続きを表示',()=>show(limit+30))
 }
 show(30)
}
function renderRecordRelations(root,entry,ids){
 const explicit=relations.adjacent(entry.work)
 const creditIds=[...new Set(explicit.map(x=>x.subject_id===entry.work?x.object_id:x.subject_id))]
 const related=[...new Set([...ids,...workArtists(entry.work),...creditIds])].filter(id=>id!==entry.work)
 const keys=new Set(related)
 for(const r of entry.rows)if(r[0]==='YouTube')keys.add('video:'+r[6])
 // A candidate grouping is channel-local; use its stable sample video from the source index.
 for(const id of related){const e=entities.get(id);if(e?.entity_type==='candidate'){const sample=(D.credits||[]).find(c=>c[0]===e.display_name&&c[1]===e.channel)?.[2]?.[0];if(sample)keys.add('video:'+sample)}}
 const albums=[...keys].flatMap(relations.albums).filter(x=>!entry.groups.includes(x.release_group))
 const links=[...new Set([...keys].flatMap(relations.adjacent))]
 const evidence=mbEvidence([...keys])
 if(!related.length&&!albums.length&&!links.length&&!evidence.length)return
 const section=put(root,'section');put(section,'h3','関連名義・作品')
 for(const id of related){
  if(!entities.has(id)||id===entry.work)continue
  const line=put(section,'article');btn(line,caption(id),()=>openEntity(id))
  for(const edge of explicit.filter(x=>x.subject_id===id||x.object_id===id)){
   const row=put(line,'div');put(row,'span',edge.detail||edge.predicate);if(edge.source_url)a(row,'出典 ↗',edge.source_url)
  }
 }
 const others=[...new Set(links.flatMap(x=>[x.subject_id,x.object_id]))].filter(id=>!keys.has(id)&&id!==entry.work&&entities.has(id))
 if(others.length){const details=put(section,'details');put(details,'summary','登録済み関係をたどる（'+others.length+'件）');for(const id of others.slice(0,40))btn(details,caption(id),()=>openEntity(id))}
 const distinct=[...new Map(albums.map(x=>[x.release_group,x])).values()]
 if(distinct.length){const details=put(section,'details');put(details,'summary','関連名義の作品（'+distinct.length+'件）')
  const list=put(details,'div')
  function show(limit){list.replaceChildren();for(const x of distinct.slice(0,limit)){const line=put(list,'article'),target=records.byKey.get('mb:'+x.release_group);if(target)recordAnchor(line,x.title,target);else a(line,x.title,'https://musicbrainz.org/release-group/'+x.release_group);put(line,'small',label(x.entity_id))}if(distinct.length>limit)btn(list,'続きを表示',()=>show(limit+30))}
  show(30)
 }
 renderEnrichedRelations(section,[...keys])
}

function openExternalArtist(mbid,write=true){
 const own=(D.mb_graph||[]).find(x=>x.target_id===mbid&&['artist_relation','co_credit'].includes(x.kind))
 if(!own)return false
 const key='mbartist:'+mbid
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const hero=put(root,'div');hero.className='trackHero'
 put(hero,'small','MusicBrainz上の名義 · ローカル台帳との同一性未照合')
 put(hero,'h2',own.title);a(hero,'MusicBrainz ↗','https://musicbrainz.org/artist/'+mbid)
 const works=mbEvidence([key]).filter(x=>x.kind==='release_group')
 const section=put(root,'section');put(section,'h3','外部作品目録（'+works.length+'件）')
 if(!works.length)put(section,'small','自動巡回による作品取得はまだありません。')
 for(const x of works){const line=put(section,'article'),target=records.byKey.get('mb:'+x.target_id);if(target)recordAnchor(line,x.title,target);else a(line,x.title,x.source_url);put(line,'small',[x.detail,x.date_from].filter(Boolean).join(' · '))}
 renderEnrichedRelations(root,[key])
 globalThis.scrollTo?.(0,0);return true
}

function renderWorkMatchEvidence(root,entry){
 const matches=(D.work_matches||[]).filter(x=>x.work_id===entry.work)
 if(!matches.length)return
 const section=put(root,'section');put(section,'h3','作品照合の根拠')
 for(const x of matches){
  const line=put(section,'article');put(line,'span',x.source_artist+' · '+x.source_title+' · '+x.track_count+'曲の順序一致')
  a(line,'Bandcamp原資料',x.source_url);a(line,'MusicBrainz照合版','https://musicbrainz.org/release/'+x.witness_release_mbid)
  put(line,'small','作品グループの照合。個別プレス・同一マスターの認定ではありません。 '+x.checked_at)
 }
 const credits=(D.work_release_credits||[]).filter(x=>x.work_id===entry.work)
 if(credits.length){
  const subsection=put(section,'div');put(subsection,'h4','照合版のクレジット')
  for(const x of credits){
   const row=put(subsection,'article')
   const local=D.entities.filter(e=>e.mbid===x.artist_mbid)
   if(local.length===1)btn(row,x.credited_name,()=>openEntity(local[0].entity_id))
   else a(row,x.credited_name,'https://musicbrainz.org/artist/'+x.artist_mbid)
   put(row,'small',x.role);a(row,'版の出典',x.source_url)
  }
 }
}

function renderSourceCredits(root,ids){for(const m of (D.discogs_work_matches||[]).filter(x=>ids.includes(x.work_id)))recordAnchor(root,'Discogs照合盤（作品一致・版未同定）',{key:'discogs:'+m.release_id});const rows=(D.source_credits||[]).filter(x=>ids.includes(x.entity_id));if(!rows.length)return;const s=put(root,'section');put(s,'h3','出典別クレジット');for(const x of rows){const line=put(s,'article');put(line,'span',x.release_title+' · '+x.credited_name+' · '+x.role);const local=D.entities.filter(e=>x.source==='Discogs'&&x.external_id&&e.discogs_id===x.external_id);if(local.length===1)btn(line,caption(local[0].entity_id),()=>openNode(local[0].entity_id));else if(x.source==='Discogs'&&/^\d+$/.test(x.external_id))a(line,'名義','https://www.discogs.com/artist/'+x.external_id);a(line,'出典',x.source_url)}}

function discogsTitle(s){return (s||'').normalize('NFKC').toLowerCase().replace(/[‐‑‒–—−]/g,'-').replace(/\s+/g,' ').trim()}
// Candidate evidence only. Never infer a work or pressing from a title.
function discogsSourceEvidence(title,artistNames,raw,linked){
 const t=discogsTitle(title),s=discogsTitle(raw)
 if(!t||!s)return ''
 const variants=new Set([s])
 // Only remove explicitly album-level descriptors, not arbitrary words or dates.
 for(const v of [...variants])variants.add(v.replace(/\s*[\[(（](?:full album|album|フルアルバム|全曲)[\])）]\s*$/i,'').trim())
 for(const name of artistNames.map(discogsTitle).filter(Boolean)){
  for(const v of [...variants]){
   for(const sep of [' - ',': ',' / ',' – ','「','『']){
    if(v.startsWith(name+sep)){
     const rest=v.slice(name.length+sep.length).replace(/[」』]$/,'').trim()
     if(rest===t)return '原題の名義・作品名一致'
    }
   }
  }
 }
 if(linked&&variants.has(t))return '登録名義・作品名一致'
 return ''
}
let discogsSourceIndex=null
function discogsEvidenceIndex(){
 if(discogsSourceIndex)return discogsSourceIndex
 const byArtist=new Map(),byTitle=new Map(),byRelease=new Map()
 const unique=[...new Set(records.byKey.values())]
 for(const entry of unique)for(const row of entry.rows){
  if(!['YouTube','Internet Archive','Bandcamp'].includes(row[0]))continue
  for(const id of row[7]){
   if(!byArtist.has(id))byArtist.set(id,[])
   byArtist.get(id).push({entry,row})
  }
  const raw=discogsTitle(row[1])
  for(const sep of [' - ',': ',' / ','「','『']){
   const i=raw.indexOf(sep)
   if(i<0)continue
   const name=raw.slice(0,i)
   if(!byTitle.has(name))byTitle.set(name,[])
   byTitle.get(name).push({entry,row})
  }
 }
 const locals=new Map()
 for(const e of D.entities)if(e.discogs_id){
  if(!locals.has(e.discogs_id))locals.set(e.discogs_id,[])
  locals.get(e.discogs_id).push(e)
 }
 const main=new Map()
 for(const c of D.discogs_credits||[])if(c.role==='Main artist'){
  if(!main.has(c.release_id))main.set(c.release_id,new Set())
  main.get(c.release_id).add(c.artist_id)
 }
 for(const r of D.discogs_catalog||[]){
  // Appearance credits are not evidence of the main artist.
  if(r.role!=='Main'&&!main.get(r.release_id)?.has(r.artist_id))continue
  const local=locals.get(r.artist_id)||[]
  if(local.length!==1)continue
  const e=local[0],names=[e.display_name,...(e.labels||[]),...(D.names||[]).filter(n=>n.entity_id===e.entity_id).map(n=>n.name||n.label||'')]
  const pool=[...(byArtist.get(e.entity_id)||[]),...names.flatMap(n=>byTitle.get(discogsTitle(n))||[])]
  if(!byRelease.has(r.release_id))byRelease.set(r.release_id,new Map())
  const hits=byRelease.get(r.release_id)
  for(const {entry,row} of pool){
   const reason=discogsSourceEvidence(r.title,names,row[1],row[7].includes(e.entity_id))
   if(reason)hits.set(row[2],{entry,row,reason})
  }
 }
 const bySource=new Map()
 for(const [rid,hits] of byRelease)for(const url of hits.keys()){
  if(!bySource.has(url))bySource.set(url,new Set())
  bySource.get(url).add(rid)
 }
 return discogsSourceIndex={byRelease,bySource}
}
function discogsCandidates(r,id){
 return [...new Set([...(discogsEvidenceIndex().byRelease.get(r.release_id)||new Map()).values()].map(x=>x.entry))]
}
function renderDiscogsSourceCandidates(root,entry){
 const index=discogsEvidenceIndex(),ids=new Set(entry.rows.flatMap(r=>[...(index.bySource.get(r[2])||[])]))
 if(!ids.size)return
 const section=put(root,'section');put(section,'h3','Discogs作品候補（未同定）')
 for(const rid of ids){const r=(D.discogs_catalog||[]).find(x=>x.release_id===rid);if(r)recordAnchor(section,r.title+' · '+(r.year||'年不明'),{key:'discogs:'+rid})}
}
function renderDiscogsCatalog(root,aid,id){
 const rows=(D.discogs_catalog||[]).filter(r=>r.artist_id===aid)
 if(!rows.length)return
 const section=put(root,'section');put(section,'h3','作品・参加盤から資料を探す')
 function show(n){section.replaceChildren();put(section,'h3','作品・参加盤から資料を探す')
 for(const r of rows.slice(0,n)){const line=put(section,'article');recordAnchor(line,r.title,{key:'discogs:'+r.release_id});put(line,'small',[r.year,r.role].filter(Boolean).join(' · '));if(id)for(const e of discogsCandidates(r,id))recordAnchor(line,'収録資料候補：'+e.title,e)}
 if(rows.length>n)btn(section,'続きを表示',()=>show(n+30))}
 show(30)
}
function openDiscogsRelease(rid,write=true){
 const rows=(D.discogs_catalog||[]).filter(r=>r.release_id===rid)
 if(!rows.length)return false
 const key='discogs:'+rid
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key;for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 if(write&&globalThis.location&&globalThis.history&&location.hash!==recordHash({key}))history.pushState(null,'',recordHash({key}))
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren();put(root,'small','Discogs個別盤・資料横断探索');put(root,'h2',rows[0].title);a(root,'盤の出典','https://www.discogs.com/release/'+rid)
 const ids=new Set(rows.map(r=>r.artist_id))
 const cs=(D.discogs_credits||[]).filter(c=>c.release_id===rid)
 for(const c of cs)ids.add(c.artist_id)
 const section=put(root,'section');put(section,'h3','照合済み作品・関連文献')
 for(const m of (D.discogs_work_matches||[]).filter(x=>x.release_id===rid)){const e=records.byKey.get('work:'+m.work_id);if(e)recordAnchor(section,'作品照合済み：'+e.title,e);a(section,'照合原資料（'+m.track_count+'曲順一致）',m.source_url)}
 for(const aid of ids){for(const e of D.entities.filter(e=>e.discogs_id===aid)){for(const doc of [...D.documents,...D.reading].filter(d=>d.entity_id===e.entity_id))showReading(section,doc,false)}}
 const hits=[...(discogsEvidenceIndex().byRelease.get(rid)||new Map()).values()]
 const candidates=put(root,'section');put(candidates,'h3','収録資料候補（作品・版未同定）')
 if(!hits.length)put(candidates,'p','既存音源の原題・登録名義から一致候補を得られませんでした。異表記や未収集資料は未判定です。')
 for(const hit of hits){const line=put(candidates,'article');recordAnchor(line,hit.row[1],hit.entry);put(line,'small',hit.row[0]+' · '+hit.reason);a(line,'資料元',hit.row[2])}
 const creditSection=put(root,'section');put(creditSection,'h3','参加者・制作クレジット')
 for(const c of cs){ids.add(c.artist_id);const line=put(creditSection,'article');put(line,'span',c.name+' · '+c.role+' '+c.tracks);const local=D.entities.filter(e=>e.discogs_id===c.artist_id);if(local.length===1)btn(line,'名義ページ',()=>openNode(local[0].entity_id));else recordAnchor(line,'関連名義の探索',{key:'discogsartist:'+c.artist_id});a(line,'出典','https://www.discogs.com/artist/'+c.artist_id)}
 const main=cs.filter(c=>c.role==='Main artist').map(c=>c.name).join(' ')||''
 const q=encodeURIComponent(main+' '+rows[0].title)
 const searches=put(root,'section');put(searches,'h3','外部で探す')
 for(const [name,url] of [['YouTube','https://www.youtube.com/results?search_query='],['Internet Archive','https://archive.org/search?query=']])a(searches,name+'で検索（未照合）',url+q)
 globalThis.scrollTo?.(0,0);return true
}
function openDiscogsArtist(aid,write=true){
 const rows=(D.discogs_credits||[]).filter(c=>c.artist_id===aid)
 if(!rows.length)return false
 const key='discogsartist:'+aid
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key;for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 if(write&&globalThis.location&&globalThis.history&&location.hash!==recordHash({key}))history.pushState(null,'',recordHash({key}))
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren();put(root,'h2',rows[0].name);a(root,'名義の出典','https://www.discogs.com/artist/'+aid)
 for(const rid of new Set(rows.map(r=>r.release_id))){const r=(D.discogs_catalog||[]).find(x=>x.release_id===rid);if(r)recordAnchor(root,r.title,{key:'discogs:'+rid})}
 renderDiscogsCatalog(root,aid,'');globalThis.scrollTo?.(0,0);return true
}
