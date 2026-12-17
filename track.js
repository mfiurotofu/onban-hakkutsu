// Separate the song, a recording, and a segment of an album upload.
function makeTrackCatalogue(data){
 const tracks=new Map((data.tracks||[]).map(t=>[t.track_id,t])),byTrack=new Map(),byRecord=new Map()
 for(const row of data.track_sources||[]){
  if(!byTrack.has(row.track_id))byTrack.set(row.track_id,[])
  if(!byRecord.has(row.record_url))byRecord.set(row.record_url,[])
  byTrack.get(row.track_id).push(row);byRecord.get(row.record_url).push(row)
 }
 return {tracks,byTrack,byRecord}
}
function trackAnchor(parent,title,id){return recordAnchor(parent,title,{key:'track:'+id})}
function renderTrackList(root,entry){
 const groups=entry.rows.map(r=>({row:r,tracks:(trackCatalogue.byRecord.get(r[2])||[]).filter(x=>x.kind==='segment'||x.position)})).filter(g=>g.tracks.length)
 if(!groups.length)return
 const section=put(root,'section');put(section,'h3','収録曲（登録分）')
 for(const g of groups){
  const group=put(section,'div');group.className='trackList'
  if(groups.length>1)put(group,'h4',g.row[1])
  for(const x of g.tracks.slice().sort((a,b)=>Number(a.position)-Number(b.position))){
   const t=trackCatalogue.tracks.get(x.track_id);if(!t)continue
   const line=put(group,'div');line.className='trackLine'
   put(line,'small',x.position||'—');trackAnchor(line,t.title,t.track_id);a(line,x.kind==='album_track'?'単曲ページ ↗':'この曲から聴く ↗',x.source_url)
  }
 }
}
function phraseMatches(hay,needle){
 const a=hay.normalize('NFKC').toLowerCase().replace(/[‐‑–—]/g,'-')
 const b=needle.normalize('NFKC').toLowerCase().replace(/[‐‑–—]/g,'-').trim()
 if(!b)return false
 if(/^[\x00-\x7f]+$/.test(b)){
  const escaped=b.replace(/[.*+?^$\{\}()|[\]\\]/g,'\\$&')
  return new RegExp('(?:^|[^a-z0-9])'+escaped+'(?:$|[^a-z0-9])','i').test(a)
 }
 return a.includes(b)
}
function trackLiveCandidates(track,rows,artistLabels,archiveLookup,excluded=new Set()){
 return rows.filter(r=>{
  if(excluded.has(r[2])||!['YouTube','Internet Archive','Bandcamp','SoundCloud'].includes(r[0]))return false
  if(/\b(?:full\s+(?:album|concert|show|set|cd|lp|ep)|complete\s+(?:concert|show|album)|entire\s+(?:concert|show))\b|全曲|全公演|フルアルバム/i.test(r[1]))return false
  const ia=archiveLookup(r[2]),text=r[1]||''
  const live=liveEvidence(r,ia).includes('live')||/\b(?:live|concert|session)\s*[\](:-]?\s*(?:19|20)\d{2}\b|[\[(]live[\])]|ライブ映像|ライヴ映像/i.test(text)
  return live&&phraseMatches(text,track.title)&&artistLabels.some(n=>phraseMatches(text,n)||phraseMatches(ia?.subjects||'',n))
 })
}
function renderTrackResults(criteria){
 const root=$('trackResults');root.replaceChildren();root.hidden=true
 if(criteria.mode!=='explore'||criteria.current||!criteria.q||criteria.area||criteria.channel||criteria.source||criteria.recordKind||criteria.iaCollection)return
 const tokens=words(criteria.q);if(!tokens.length)return
 const matches=[...trackCatalogue.tracks.values()].filter(t=>{
  const text=[t.title,...(entities.get(t.artist_id)?.labels||[])].join(' ')
  return tokens.every(k=>has(words(text).join(' ')+' '+norm(text),k))
 })
 if(!matches.length)return
 root.hidden=false
 function show(limit){root.replaceChildren();put(root,'h3','楽曲 · '+matches.length+' 件')
  for(const t of matches.slice(0,limit)){const row=put(root,'article');trackAnchor(row,t.title,t.track_id);put(row,'small',label(t.artist_id))}
  if(matches.length>limit)btn(root,'全件表示',()=>show(matches.length))
 }
 show(20)
}
function openTrackPage(id,write=true){
 const t=trackCatalogue.tracks.get(id);if(!t)return false
 const key='track:'+id
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const hero=put(root,'div');hero.className='trackHero'
 put(hero,'small',t.status==='confirmed'?'楽曲':'楽曲・暫定登録')
 put(hero,'h2',t.title).dir='auto';btn(hero,label(t.artist_id),()=>openNode(t.artist_id))
 const rows=trackCatalogue.byTrack.get(id)||[]
 for(const [kind,title] of [['segment','収録盤・収録位置'],['album_track','収録盤・単曲ページ'],['standalone','単曲音源'],['live','ライブ映像・公演録音'],['broadcast','放送・セッション'],['alternate','別テイク'],['cover','カバー']]){
  const list=rows.filter(x=>x.kind===kind);if(!list.length)continue
  const section=put(root,'section');put(section,'h3',title)
  for(const x of list){
   const line=put(section,'article'),entry=records.byKey.get('source:'+x.record_url)
   if(entry)recordAnchor(line,entry.title,entry);else a(line,x.record_url.includes('bandcamp.com')?'Bandcamp':x.record_url.includes('youtu.be')?'YouTube':'収録資料',x.record_url)
   if(x.note)put(line,'small',x.note)
   const seconds=x.start_seconds===''?null:Number(x.start_seconds)
   a(line,seconds===null?'資料元を開く ↗':'曲の開始位置 '+Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0')+' ↗',x.source_url)
  }
 }
 renderTrackConcerts(root,id)
 const section=put(root,'section');put(section,'h3','ライブ・公演の単曲候補')
 const found=trackLiveCandidates(t,items,entities.get(t.artist_id)?.labels||[],u=>archiveByUrl.get(u),new Set(rows.map(r=>r.record_url)))
 put(section,'small','原題の曲名・名義・公演表記を照合した候補。単曲収録・同一曲・録音内容は未確認。')
 for(const r of found.slice(0,30)){const line=put(section,'article');recordAnchor(line,r[1],records.byRow.get(r));put(line,'small',r[0]);a(line,'資料元 ↗',r[2])}
 if(!found.length)put(section,'p','収録済み資料に候補なし。')
 const external=put(root,'section');external.className='recordRelated';put(external,'h3','外部リンク')
 const q=label(t.artist_id)+' '+t.title
 put(external,'small','「で検索」は検索先。配信・記事の存在や録音の一致は未確認。')
 const live=put(external,'details');live.className='outboundDisclosure';put(live,'summary','別演奏を探す')
 a(live,'YouTube · ライブ映像で検索','https://www.youtube.com/results?search_query='+encodeURIComponent(q+' live'))
 a(live,'Internet Archive · 公演録音で検索','https://archive.org/search?query='+encodeURIComponent(q+' live'))
 renderOutboundGroups(external,outboundGroups({entity_id:id,entity_type:'track',display_name:t.title},{query:q}),new Set(rows.map(x=>x.source_url)))
 globalThis.scrollTo?.(0,0);return true
}
