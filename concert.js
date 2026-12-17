// Concert metadata, performed song and public source are separate claims.
function concertAnchor(root,g){return recordAnchor(root,g.date+' · '+g.title,{key:'concert:'+g.concert_id})}
function renderArtistConcerts(root,id){
 const gigs=[...concertCatalogue.values()].filter(x=>x.artist_id===id).sort((a,b)=>a.date.localeCompare(b.date))
 const refs=(D.concert_references||[]).filter(x=>x.artist_id===id)
 if(!gigs.length&&!refs.length)return
 const details=put(root,'details');put(details,'summary','公演記録（'+gigs.length+'件）')
 for(const g of gigs){const line=put(details,'div');concertAnchor(line,g);put(line,'small',g.venue)}
 for(const r of refs){const line=put(details,'div');a(line,r.title,r.url);put(line,'small',r.note)}
}
function renderTrackConcerts(root,id){
 const links=(D.concert_tracks||[]).filter(x=>x.track_id===id)
 const sources=(D.concert_sources||[]).filter(x=>x.track_id===id)
 if(!links.length&&!sources.length)return
 const section=put(root,'section');put(section,'h3','公演記録・別演奏')
 for(const key of new Set([...links,...sources].map(x=>x.concert_id))){
  const g=concertCatalogue.get(key);if(!g)continue
  const line=put(section,'article');concertAnchor(line,g);put(line,'small',g.venue)
  for(const x of sources.filter(x=>x.concert_id===key)){a(line,x.status==='candidate'?'単曲資料候補 ↗':'単曲資料 ↗',x.url);put(line,'small',x.note);a(line,'出典',x.evidence_url)}
  if((D.concert_sources||[]).some(x=>x.concert_id===key&&x.kind==='full'))put(line,'small','公演全体の資料候補は公演ページへ。')
 }
}
function openConcertPage(id,write=true){
 const g=concertCatalogue.get(id);if(!g)return false
 const key='concert:'+id
 if(!recordActive)recordReturnY=globalThis.scrollY||0
 recordActive=key
 for(const name of ['explore','atlas','library'])$(name).hidden=true
 $('recordPage').hidden=false
 const hash=recordHash({key})
 if(write&&globalThis.location&&globalThis.history&&location.hash!==hash)history.pushState(null,'',hash)
 const back=$('recordBack');back.replaceChildren();btn(back,'← 資料一覧へ',()=>closeRecord(true));renderShare(back)
 const root=$('recordDetail');root.replaceChildren()
 const hero=put(root,'div');hero.className='trackHero'
 put(hero,'small','公演記録 · '+(g.status==='confirmed'?'確認済み':'資料記載'))
 put(hero,'h2',g.title);put(hero,'p',g.date+' · '+g.venue)
 btn(hero,label(g.artist_id),()=>openNode(g.artist_id));a(hero,'公演記録の出典',g.source_url)
 if(g.note)put(hero,'small',g.note)
 const songs=(D.concert_tracks||[]).filter(x=>x.concert_id===id).sort((a,b)=>(Number(a.position)||999)-(Number(b.position)||999))
 const section=put(root,'section');put(section,'h3','演奏曲（部分索引）')
 for(const x of songs){const line=put(section,'article');const t=trackCatalogue.tracks.get(x.track_id);if(!t)continue;put(line,'small',x.position?'曲順 '+x.position:'曲順未照合');trackAnchor(line,t.title,t.track_id);a(line,'出典',x.source_url)}
 if(!songs.length)put(section,'p','演奏曲未登録')
 const source=put(root,'section');put(source,'h3','公演全体・単曲の資料')
 for(const x of (D.concert_sources||[]).filter(x=>x.concert_id===id)){
  const line=put(source,'article');put(line,'small',({full:'全編・長尺',single:'単曲',excerpt:'抜粋',broadcast:'放送'}[x.kind])+' · '+(x.status==='candidate'?'候補':'確認済み'))
  if(x.track_id)trackAnchor(line,trackCatalogue.tracks.get(x.track_id).title,x.track_id)
  a(line,'資料元 ↗',x.url);put(line,'small',x.note);a(line,'照合資料',x.evidence_url)
 }
 const refs=put(root,'section');put(refs,'h3','公演史の参考資料')
 for(const x of (D.concert_references||[]).filter(x=>x.artist_id===g.artist_id)){a(refs,x.title,x.url)}
 globalThis.scrollTo?.(0,0);return true
}
