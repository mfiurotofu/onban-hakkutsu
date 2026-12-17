function outboundGroups(e,options={}){
 const q=encodeURIComponent(options.query??[...((e.entity_type==='work'&&typeof workArtists==='function')?workArtists(e.entity_id).map(label):[]),e.display_name.replace(/[『』]/g,'')].join(' '))
 const groups={buy:[],listen:[],database:[],search:[]}
 const add=(group,name,url,kind='search',note='')=>{if(/^https?:\/\//i.test(url||''))groups[group].push({name,url,kind,note})}
 const web=(site)=>'https://www.google.com/search?q='+q+'%20'+encodeURIComponent('site:'+site)
 const named=['person','group','work','track','candidate'].includes(e.entity_type)
 if(!named)return groups
 const releaseIds=[...new Set([...(options.releaseIds||[]),...D.releases.filter(x=>x.release_group_id===e.entity_id).map(x=>x.release_group_mbid).filter(Boolean)])]
 const confirmed=(D.external_links||[]).filter(x=>e.entity_id&&x.entity_id===e.entity_id&&x.checked_at)
 const shops=[['Bandcamp','https://bandcamp.com/search?q='+q],['OTOTOY',web('ototoy.jp')],['mora',web('mora.jp')],['レコチョク',web('recochoku.jp')],['iTunes',web('music.apple.com')],['タワーレコード',web('tower.jp')],['HMV',web('hmv.co.jp')],['ディスクユニオン',web('diskunion.net')],['Amazon','https://www.amazon.co.jp/s?k='+q],['公式ショップ','https://www.google.com/search?q='+q+'%20official%20shop']]
 const streams=[['YouTube','https://www.youtube.com/results?search_query='+q],['SoundCloud','https://soundcloud.com/search?q='+q],['Spotify','https://open.spotify.com/search/'+q],['Apple Music','https://music.apple.com/jp/search?term='+q]]
 const addService=(group,name,url,kind='search')=>{
  const known=confirmed.filter(x=>x.purpose===group&&x.service===name&&x.kind==='direct')
  if(known.length){for(const x of known)add(group,name,x.url,'direct','確認 '+x.checked_at)}
  else add(group,name,url,kind)
 }
 for(const [name,url] of shops)addService('buy',name,url)
 addService('listen',...streams[0])
 const page=(D.link_pages||[]).find(x=>e.entity_id&&x.entity_id===e.entity_id&&x.checked_at&&['supplement','replace'].includes(x.mode))
 if(page)add('listen',page.service+'（外部配信一覧）',page.url,'direct','確認 '+page.checked_at)
 if(page?.mode!=='replace')for(const [name,url] of streams.slice(1))addService('listen',name,url)
 addService('database','Discogs',e.discogs_id&&['person','group'].includes(e.entity_type)?'https://www.discogs.com/artist/'+e.discogs_id:'https://www.discogs.com/search/?q='+q,e.discogs_id&&['person','group'].includes(e.entity_type)?'direct':'search')
 if(releaseIds.length){for(const id of new Set(releaseIds))add('database','MusicBrainz','https://musicbrainz.org/release-group/'+id,'direct')}
 else addService('database','MusicBrainz',e.mbid&&['person','group'].includes(e.entity_type)?'https://musicbrainz.org/artist/'+e.mbid:'https://musicbrainz.org/search?query='+q+'&type='+(e.entity_type==='work'?'release_group':e.entity_type==='track'?'recording':'artist'),e.mbid&&['person','group'].includes(e.entity_type)?'direct':'search')
 addService('database','Wikipedia','https://ja.wikipedia.org/w/index.php?search='+q)
 if(e.wikidata_id)add('database','Wikidata','https://www.wikidata.org/wiki/'+e.wikidata_id,'direct')
 addService('database','Internet Archive','https://archive.org/search?query='+q)
 addService('database','Last.fm','https://www.last.fm/search?q='+q)
 for(const [t,term] of [['公式','公式 official'],['ファンサイト','ファンサイト'],['ブログ','感想 ブログ'],['Reddit','site:reddit.com'],['note','site:note.com'],['RYM','site:rateyourmusic.com'],['Album of the Year','site:albumoftheyear.org']])addService('search',t,'https://www.google.com/search?q='+q+'%20'+encodeURIComponent(term))
 for(const x of confirmed)if(groups[x.purpose]&&!groups[x.purpose].some(y=>y.url===x.url)&&!(page?.mode==='replace'&&x.purpose==='listen'&&x.service!=='YouTube'))add(x.purpose,x.service,x.url,x.kind,'確認 '+x.checked_at)
 return groups
}

// The same four groups are used on artist, album, source and track pages.
function renderOutboundGroups(root,groups,alreadyShown=new Set()){
 for(const [key,name] of [['buy','買う'],['listen','聴く（配信）'],['database','データベース'],['search','探す']]){
  const links=groups[key].filter(x=>!alreadyShown.has(x.url))
  if(!links.length)continue
  const section=put(root,'div');section.className='outboundGroup';put(section,'h4',name)
  for(const x of links){const link=a(section,x.name+(x.kind==='search'?'で検索':' ↗'),x.url);if(link&&x.note)link.title=x.note}
 }
}
