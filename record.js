// Evidence from titles and explicit archive media type, not a claim about release or authorization.
function liveSearchWords(kind){return {live:'ライブ 公演 concert live recording',broadcast:'放送 radio broadcast session',boot:'ブート ブートレッグ bootleg',audience:'観客録音 soundboard audience recording'}[kind]||''}
const liveLabels={live:'ライブ・公演記録候補',broadcast:'放送・セッション候補',boot:'ブートレッグ表記あり',audience:'観客録音・サウンドボード表記あり'}
function liveEvidence(row,archive){
 const text=[row[1],archive?.topics].filter(Boolean).join(' ').normalize('NFKC')
 const tags=[]
 const audience=/\b(?:audience (?:recording|tape)|soundboard|aud tape|sbd)\b|観客録音|客席録音|サウンドボード/i.test(text)
 const broadcast=/\b(?:radio (?:broadcast|session)|fm broadcast|bbc session|peel session|radio session|broadcast recording)\b|ラジオ放送|FM放送|放送音源|放送録音/i.test(text)
 if(audience||broadcast||archive?.mediatype==='etree'||/\blive (?:at|in|from|recording|concert|album|set|session)\b|\b(?:full concert|concert recording|live tape)\b|ライブ(?:録音|音源|公演|盤)|ライヴ(?:録音|音源|公演|盤)|公演録音/i.test(text))tags.push('live')
 if(broadcast)tags.push('broadcast')
 if(/\bbootleg\b|ブートレッグ|海賊盤/i.test(text))tags.push('boot')
 if(audience)tags.push('audience')
 return tags
}
// Work identity is explicit. Unmatched uploads remain separate source records.
function recordIndex(rows,data,entities){
 const byRow=new Map(),byKey=new Map(),workGroups=new Map()
 for(const r of data.releases||[]){
  if(!r.release_group_mbid)continue
  if(!workGroups.has(r.release_group_id))workGroups.set(r.release_group_id,new Set())
  workGroups.get(r.release_group_id).add(r.release_group_mbid)
 }
 for(const r of data.work_matches||[]){
  if(!workGroups.has(r.work_id))workGroups.set(r.work_id,new Set())
  workGroups.get(r.work_id).add(r.release_group_mbid)
 }
 for(const row of rows){
  const [source,title,url]=row
  const works=[...new Set(row[7].filter(id=>entities.get(id)?.entity_type==='work'&&entities.get(id)?.status==='confirmed'))]
  const mb=source==='MusicBrainz'?url.split('/').pop():''
  // An explicit work relation does not identify a specific pressing.
  const work=source!=='編集書誌'&&works.length===1?works[0]:''
  const key=work?'work:'+work:mb?'mb:'+mb:'source:'+url
  if(!byKey.has(key)){
   const e=work?entities.get(work):null
   const groups=work?[...(workGroups.get(work)||[])]:mb?[mb]:[]
   byKey.set(key,{key,work,title:e?e.display_name:title,groups,rows:[],kind:source==='編集書誌'?'編集書誌':work?'作品':mb?'作品グループ':'資料（作品未同定）'})
  }
  const entry=byKey.get(key);entry.rows.push(row);byRow.set(row,entry)
 }
 // Existing source permalinks still resolve after a confirmed work is registered.
 for(const [row,entry] of byRow){byKey.set('source:'+row[2],entry);if(row[0]==='MusicBrainz')byKey.set('mb:'+row[2].split('/').pop(),entry)}
 for(const [row,entry] of byRow)if(row[0]==='編集書誌'){
  for(const id of row[7])if(entities.get(id)?.entity_type==='work'&&!byKey.has('work:'+id))byKey.set('work:'+id,entry)
 }
 const bySubject=new Map()
 for(const [row,entry] of byRow)for(const id of row[7]){
  if(!bySubject.has(id))bySubject.set(id,new Set())
  bySubject.get(id).add(entry)
 }
 return {byKey,byRow,bySubject}
}
function recordHash(entry){return '#record='+encodeURIComponent(entry.key)}
function recordAnchor(parent,title,entry){
 const link=put(parent,'a',title);link.href=recordHash(entry)
 link.onclick=event=>{
  if(event&&(event.button>0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey))return
  event?.preventDefault()
  if(!recordActive)recordOrigin=link
  else if(globalThis.history){
   // Only a local catalogue key and position, never a search term or a note.
   history.replaceState({target:entry.key,y:globalThis.scrollY},'')
  }
  openRecord(entry.key)
 }
 return link
}
function artworkOptions(entry,row){
 if(D.provenance)return [] // No image rights follow from a bibliographic grant.
 const out=[]
 const verified=(D.artwork||[]).filter(x=>x.record_key===entry.key||x.record_key==='source:'+row?.[2])
 for(const x of verified)out.push({url:x.image_url,label:'確認済みアートワーク',source:x.source_url,kind:'cover'})
 if(entry.groups.length===1&&/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(entry.groups[0])){
  const id=entry.groups[0]
  out.push({url:'https://coverartarchive.org/release-group/'+id+'/front-250',label:'作品グループの代表ジャケット',kind:'cover',source:'https://musicbrainz.org/release-group/'+id+'/cover-art'})
 }
 if(row?.[0]==='YouTube'&&/^[A-Za-z0-9_-]{11}$/.test(row[6])){
  out.push({url:'https://i.ytimg.com/vi/'+row[6]+'/hqdefault.jpg',label:'YouTube投稿サムネイル（ジャケット未確認）',kind:'thumbnail',source:row[2]})
 }
 if(row?.[0]==='Internet Archive'){const item=archiveByUrl.get(row[2]);if(item&&/^[A-Za-z0-9_.-]+$/.test(item.identifier))out.push({url:'https://archive.org/services/img/'+item.identifier,label:'Internet Archive資料画像（ジャケット未確認）',kind:'thumbnail',source:row[2]})}
 return out
}
function renderRecordArt(parent,entry,row,credit=null){
 const options=artworkOptions(entry,row)
 const showCredit=option=>{
  if(!credit)return
  credit.replaceChildren()
  if(option)a(credit,option.label+' · 出典',option.source)
  else put(credit,'small','画像未取得（索引用の抽象図形）')
 }
 if(!options.length){showCredit(null);return}
 const image=put(parent,'img');image.alt='';image.loading='lazy';image.decoding='async';image.referrerPolicy='no-referrer'
 let i=0
 function attempt(){
  const option=options[i]
  if(!option){image.hidden=true;parent.title='画像なし：索引用の抽象図形';showCredit(null);return}
  image.style.opacity='0'
  image.onload=()=>{image.style.opacity='1';image.className=option.kind==='thumbnail'?'sourceThumb':'coverArt';parent.title=option.label;showCredit(option)}
  image.onerror=()=>{i++;attempt()}
  image.src=option.url
 }
 if(credit)put(credit,'small','画像取得中')
 attempt()
}
function openRecord(key,write=true){
 if(key.startsWith('notice:'))return openNotice(key,write)
 if(key.startsWith('entity:'))return openEntityPage(key.slice(7),write)
 if(Object.hasOwn(D.features,key))return openFeature(D.features[key],write)
 if(key.startsWith('discogs:'))return openDiscogsRelease(key.slice(8),write)
 if(key.startsWith('discogsartist:'))return openDiscogsArtist(key.slice(14),write)
 if(key.startsWith('mbartist:'))return openExternalArtist(key.slice(9),write)
 if(key.startsWith('release:'))return openReleasePage(key.slice(8),write)
 if(key.startsWith('channel:'))return openChannelPage(key.slice(8),write)
 if(key.startsWith('collection:'))return openResearchIndex('collection',key.slice(11),write)
 if(key.startsWith('tag:'))return openResearchIndex('tag',key.slice(4),write)
 if(key.startsWith('label:'))return openLabelPage(key.slice(6),write)
 if(key.startsWith('concert:'))return openConcertPage(key.slice(8),write)
 if(key.startsWith('track:'))return openTrackPage(key.slice(6),write)
 const entry=records.byKey.get(key)
 if(!entry)return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const id of ['explore','atlas','library'])$(id).hidden=true
 $('recordPage').hidden=false
 if(write&&globalThis.location&&globalThis.history&&location.hash!==recordHash(entry))history.pushState(null,'',recordHash(entry))
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const row=entry.rows.find(x=>x[0]==='YouTube')||entry.rows[0]
 const head=put(root,'div');head.className='recordHero'
 const art=put(head,'div');art.className='recordLargeArt disc motif'+printMark(row[2])
 const info=put(head,'div');put(info,'small',entry.kind)
 const h=put(info,'h2',entry.title);h.dir='auto'
 if(entry.kind==='編集書誌')put(info,'p',row[3])
 else if(editorial&&row[0]==='YouTube')put(info,'p','当室の曲順対照から辿る外部資料です。使用盤や録音の一致は未確認です。')
 else if(!entry.work&&!entry.groups.length)put(info,'p','原題の資料ページです。アルバム・曲・公演等の種別と同一性は未確認です。')
 const credit=put(info,'div');credit.id='recordArtCredit'
 const artists=workArtists(entry.work);for(const artist of artists)btn(info,caption(artist),()=>openEntity(artist))
 const images=artworkOptions(entry,row)
 if(images.length)btn(credit,'画像を外部から取得 · '+[...new Set(images.map(x=>new URL(x.url).hostname))].join(' / '),()=>renderRecordArt(art,entry,row,credit))
 else put(credit,'small','索引用の抽象図形')
 const evidence=[...new Set(entry.rows.flatMap(r=>liveEvidence(r,archiveByUrl.get(r[2]))))]
 if(evidence.length){const note=put(info,'p',evidence.map(k=>liveLabels[k]).join(' / '));note.title='原題・資料種別から抽出した候補。録音方式・公演日・権利状態は未確認。'}
 if(entry.kind==='編集書誌'){
  const guide=D.web_items.find(x=>x.url===row[2])?.guide
  if(guide){
   const section=put(root,'section')
   put(section,'h3','読みどころ · 音盤発掘室')
   put(section,'p',guide)
  }
  const credits=relations.mentions(row[2]).filter(x=>x.credit!=='関連資料')
  for(const x of credits)put(info,'p',x.credit+' · '+label(x.entity_id))
 }
 const groups=sourceMatrix(entry)
 renderSourceMatrix(root,entry,groups)
 renderDiscogsSourceCandidates(root,entry)
 renderTrackList(root,entry)
 const ids=[...new Set(entry.rows.flatMap(x=>x[7]))].filter(id=>entities.has(id))
 const linked=ids.filter(hasRoute)
 if(linked.length){
  const routes=put(root,'section');routes.className='routeLinks'
  put(routes,'h3','資料から関係をたどる')
  for(const id of linked)trailAnchor(routes,id)
 }
 renderRecordRelations(root,entry,ids)
 renderWorkMatchEvidence(root,entry)
 renderSourceCredits(root,[entry.work])
 const relatedWork=entry.work||(entry.kind==='編集書誌'&&ids.find(id=>entities.get(id)?.entity_type==='work'))
 if(relatedWork){
  const editions=relations.editions(relatedWork)
  if(editions.length){const section=put(root,'section');put(section,'h3','盤・版情報');for(const r of editions){const line=put(section,'article');recordAnchor(line,releaseCaption(r),{key:'release:'+r.release_id});if(r.label)labelAnchor(line,r.label);if(r.note)put(line,'small',r.note);if(r.source_url)a(line,'出典',r.source_url)}}
 }
 renderEditionComparison(root,entry)
 const iaRows=entry.rows.map(r=>archiveByUrl.get(r[2])).filter(Boolean)
 if(iaRows.some(x=>x.collections||x.recorded_date||x.venue||x.license_url)){
  const section=put(root,'section');put(section,'h3','Internet Archive の登録情報')
  for(const x of iaRows){const line=put(section,'article')
   if(x.subjects)put(line,'div','登録名義：'+x.subjects.split('|').join(' / '))
   if(x.recorded_date)put(line,'div','IA記載日：'+x.recorded_date)
   if(x.venue)put(line,'div','IA記載会場：'+x.venue)
   if(x.topics){const tags=put(line,'div');for(const t of subjectTags(x))recordAnchor(tags,t,{key:'tag:'+t})}
   for(const c of (x.collections||'').split('|').filter(c=>/^[A-Za-z0-9_.-]+$/.test(c))){recordAnchor(line,c,{key:'collection:'+c});a(line,'IA ↗','https://archive.org/details/'+c)}
   if(x.license_url)a(line,'IA記載ライセンス',x.license_url)
   put(line,'small','資料元の記載。作品・公演・権利の同定は未確認。')
  }
 }
 const documents=relations.documents(entry.work)
 if(documents.length){const section=put(root,'section');put(section,'h3','文献・読み物');for(const x of documents)showReading(section,x,false)}
 renderRecordSearch(root,entry,groups)
 renderResearchMemo(root,entry.key,entry.title,[...new Set([...entry.rows.map(r=>r[2]),...[...groups.values()].flat().map(x=>x.url),...documents.map(x=>x.url)])])
 globalThis.scrollTo?.(0,0)
 return true
}
function closeRecord(write){
 if(!recordActive)return
 recordActive='';$('recordPage').hidden=true;change(mode)
 if(write&&globalThis.location&&globalThis.history&&location.hash.startsWith('#record='))history.pushState(null,'',location.pathname+location.search)
 if(recordOrigin?.isConnected)recordOrigin.focus({preventScroll:true})
 globalThis.scrollTo?.(0,recordReturnY)
}
function syncRecordRoute(){
 const hash=globalThis.location?.hash||''
 if(hash.startsWith('#record=')){
  try{
   if(openRecord(decodeURIComponent(hash.slice(8)),false)){
    const resume=globalThis.history?.state
    if(resume?.target){
     const link=[...$('recordDetail').querySelectorAll('a')].find(x=>x.hash===recordHash({key:resume.target}))
     link?.focus({preventScroll:true})
     globalThis.scrollTo?.(0,resume.y)
    }
    return
   }
  }catch{}
 }
 closeRecord(false)
 if(hash.startsWith('#record='))$('hint').textContent='この資料は現在公開されていません。しおりはそのまま保持されます。'
}

function openFeature(page,write){
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=page.key
 for(const id of ['explore','atlas','library'])$(id).hidden=true
 $('recordPage').hidden=false
 if(write&&globalThis.history&&location.hash!==recordHash(page))history.pushState(null,'',recordHash(page))
 const back=$('recordBack');back.replaceChildren()
 btn(back,'← '+tabs[mode]+'に戻る',()=>closeRecord(true))
 renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const head=put(root,'div');head.className='recordHero featureHero'
 put(head,'div').className='disc motif1'
 const info=put(head,'div')
 put(info,'small',page.kind)
 const title=put(info,'h2',page.title);title.tabIndex=-1
 if(page.number)put(info,'strong',page.label+' · '+page.number)
 if(page.date)put(info,'small','編集・照合 '+page.date)
 put(head,'p',page.text)
 for(const [heading,keys] of Object.entries(page.links)){
  const section=put(root,'section');section.className='featureLinks'
  put(section,'h3',heading)
  for(const key of keys){
   const dest=D.features[key]
   recordAnchor(section,featureCaption(dest)+' →',dest)
  }
 }
 if(page.key.startsWith('credit:')){
  const section=put(root,'section')
  put(section,'h3','別の作品を探す')
  a(section,'MusicBrainz で収録名義を検索 ↗','https://musicbrainz.org/search?type=artist&query='+encodeURIComponent(page.title))
  put(section,'small','表記による外部検索です。同名の別人を含む場合があります。')
 }
 if(page.label)labelAnchor(root,page.label)
 if(page.rights)put(root,'small',page.rights.attribution+' · '+page.rights.license)
 if(page.url){
  renderSourceMatrix(root,page,sourceMatrix(page))
 }
 const resume=!write&&globalThis.history?.state
 const previous=resume?.target&&[...root.querySelectorAll('.featureLinks a')].find(a=>a.hash===recordHash({key:resume.target}))
 ;(previous||title).focus({preventScroll:true})
 globalThis.scrollTo?.(0,previous?resume.y:0)
 return true
}

// A relation page is an ID, not a representative edition or a name match.
function hasRoute(id){
 const e=entities.get(id)
 return e&&e.entity_type!=='candidate'&&Boolean(records.bySubject.has(id)||relations.adjacent(id).length||
  relations.documents(id).length||relations.concerts(id).length||relations.editions(id).length)
}
function trailAnchor(parent,id){
 return recordAnchor(parent,caption(id),{key:'entity:'+id})
}
function claimText(edge){
 const from=label(edge.subject_id),to=label(edge.object_id)
 const verb={
  has_work:from+'の作品として'+to+'を掲載',
  performed_on:from+'が'+to+'に参加',
  original_work_for:to+'に'+from+'の原曲を収録',
  member_of:from+'は'+to+'に所属した記録があります',
  founded:from+'が'+to+'を設立',
  participated_in:from+'が'+to+'に参加'
 }[edge.predicate]||from+' → '+to+'（'+(relationWords[edge.predicate]||edge.detail||'関係')+'）'
 return [verb,edge.detail!=='参加'&&edge.detail,[edge.valid_from,edge.valid_to].filter(Boolean).join(' – ')].filter(Boolean).join(' · ')
}
function openEntityPage(id,write){
 const entity=entities.get(id)
 if(!hasRoute(id))return false
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive='entity:'+id
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key:recordActive})
 if(write&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren()
 btn(back,'← '+tabs[mode]+'に戻る',()=>closeRecord(true))
 renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const head=put(root,'div');head.className='recordHero'
 put(head,'div').className='disc motif1'
 const info=put(head,'div')
 put(info,'small','関係をたどる · '+types[entity.entity_type])
 const title=put(info,'h2',label(id));title.tabIndex=-1
 if(entity.labels.length>1)put(info,'div',entity.labels.slice(1).join(' / '))
 if(entity.status!=='confirmed')put(info,'small','仮登録 · 表記の同定は未確定です。')
 const context=archiveContext(id,relations,items)
 if(context.counts.some(x=>x[1])){
  const shelf=put(root,'section');put(shelf,'h3','この名義の資料構成')
  const grid=put(shelf,'div');grid.className='archiveContextGrid'
  for(const [name,count] of context.counts){if(!count)continue;const cell=put(grid,'div');put(cell,'strong',String(count));put(cell,'span',name)}
 }
 const section=put(root,'section');section.className='routeLinks'
 put(section,'h3','つながりと根拠')
 for(const edge of relations.adjacent(id)){
  const other=edge.subject_id===id?edge.object_id:edge.subject_id
  if(!entities.has(other)||!edge.source_url)continue
  const line=put(section,'article')
  trailAnchor(line,other)
  put(line,'div',claimText(edge))
  if(entities.get(other).status!=='confirmed')put(line,'small','仮登録 · 名義の同定は未確定です。')
  const source=records.byKey.get('source:'+edge.source_url)
  if(source)recordAnchor(line,'書誌を読む',source)
  a(line,'出典 ↗',edge.source_url)
 }
 const docs=put(root,'section');docs.className='routeLinks'
 put(docs,'h3','関連資料・作品')
 for(const entry of records.bySubject.get(id)||[]){
  const line=put(docs,'article')
  recordAnchor(line,entry.title,entry)
  put(line,'small',entry.rows[0][0]+' · '+entry.kind)
 }
 for(const row of relations.editions(id))recordAnchor(put(docs,'article'),releaseCaption(row),{key:'release:'+row.release_id})
 renderArtistConcerts(docs,id)
 const reading=put(root,'section');reading.className='routeLinks'
 put(reading,'h3','文献・読み物')
 for(const row of relations.documents(id))showReading(reading,row,false)
 const locations=geo.filter(x=>(x.entity_id||x.work_id)===id)
 if(locations.length){
  const shelf=put(root,'section');shelf.className='routeLinks';put(shelf,'h3','関連する場所')
  for(const record of locations){const p=places.get(record.place_id);if(!p)continue;const line=put(shelf,'article');btn(line,p.display_name,()=>{closeRecord(false);switchTab('atlas');$('era').value=$('kind').value='';$('placeFilter').value=p.place_id;draw()});put(line,'small',relationLabel(record)+' · '+(record.period_label||'時期不明'));a(line,'出典',record.source_url)}
 }
 const shared=sharedArchiveDocuments(id,relations)
 if(shared.length){
  const shelf=put(root,'section');shelf.className='routeLinks';put(shelf,'h3','同じ資料に登場する名義')
  for(const x of shared.slice(0,20)){const line=put(shelf,'article');a(line,x.title,x.url);for(const other of x.others)trailAnchor(line,other)}
 }
 const out=put(root,'section');put(out,'h3','外部リンク')
 renderOutboundGroups(out,outboundGroups(entity))
 for(const block of [section,docs,reading,out])block.hidden=block.children.length===1
 title.focus({preventScroll:true})
 globalThis.scrollTo?.(0,0)
 return true
}
