// Minimal offline DOM smoke test. Browser layout needs separate inspection.
const assert=require('node:assert/strict'),fs=require('node:fs')
const els={}
function element(tag=''){return {parentElement:{},tagName:String(tag).toUpperCase(),open:false,children:[],value:'',style:{setProperty(){}},setAttribute(){},append(x){this.children.push(x)},replaceChildren(...xs){this.children=xs},add(x){this.append(x)},scrollIntoView(){},focus(){}}}
global.document={getElementById:id=>els[id]??=element(),createElement:element}
global.Option=function(t,v){this.value=v}
let script=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0]
if(process.argv.includes('--private-fixture')){
 global.fixture=JSON.parse(fs.readFileSync(0,'utf8'))
 script=script.replace(/^const D=.*;$/m,'const D=fixture;')
 eval(script+'\n'+`
const total=D.rows.length+D.ia.length+D.albums.length+(D.web_items||[]).length
assert.equal(items.length,total)
assert.equal($('seeds').children.length,D.entities.length)
for(const type of ['person','group']){
 $('nameType').value=type
 $('nameType').onchange()
 assert.equal($('seeds').children.length,D.entities.filter(e=>e.entity_type===type).length)
}
$('nameType').value='person'
$('nameQuery').value='Masami Shinoda'
$('nameQuery').oninput()
assert.equal($('seeds').children.length,1)
$('seeds').children[0].onclick()
assert.equal(recordActive,'entity:ent-0001')
closeRecord(true)
assert.equal($('nameQuery').value,'Masami Shinoda')
reset()
assert.equal($('ch').children.length,new Set(D.rows.map(r=>r[1])).size)
function go(x){$('graph').children.find(l=>l.children[0]?.textContent===x).children[0].onclick()}
function enter(q){$('q').value=q;$('q').oninput()}
openNode('ent-0001');go('『COMPOSTELA』');go('Víctor Jara');assert.equal(current,'ent-0005')
$('trail').children[0].onclick();assert.equal(current,'ent-0003')
$('all').onclick();assert.equal(hits.length,total);$('more').onclick();assert.equal($('list').children.length,50)
$('area').value='アフリカ';filter();assert(hits.length>0 && hits.every(x=>x[5]==='アフリカ'))
$('area').value='';$('src').value='参考盤あり';filter();assert(hits.length>=13)
$('src').value='Internet Archive';enter('Masami Shinoda');assert.equal(hits.length,4)
$('all').onclick();enter('メトロファルス GAIA');assert(hits.length>0)
enter('Victor Jara');assert.equal(exact('Victor Jara')[0].entity_id,'ent-0005')
enter('Compostela');assert.equal(hits.length,0)
assert.equal(exact('Compostela').length,2)
$('suggest').children[0].onclick();assert(recordActive.startsWith('entity:'))
closeRecord(true)
assert(!hits.some(x=>x[6]==='Nw1kg_4rAM8'))
openNode('ent-0003');assert.equal($('reading').children.length,1)
assert(hits.some(x=>x[6]==='Nw1kg_4rAM8'))
openNode(exact('横川理彦')[0].entity_id);go('After Dinner');go('Haco')
assert(!entities.get(current).mbid)
$('genre').value='個人ブログ';shelf();assert($('shelf').children.length>=6)
$('shelf').children[0].children[1].onclick();assert.equal($('library').hidden,true)
buttons.atlas.onclick();assert.equal($('chart').children.length,5)
$('era').value='1960年代';draw();assert.equal($('chart').children.length,1)
assert.equal($('locations').children.length,1)
$('medium').value='舞台';shelf();assert($('docs').children.length>=4)
buttons.dig.onclick();assert(hits.length>0);assert(hits.every(x=>D.metrics[x[6]][0]<=99))
$('limit').value='0';filter();assert(hits.length>0);assert(hits.every(x=>D.metrics[x[6]][0]===0))
delete D.metrics[hits[0][6]];$('limitMode').value='missing';filter();assert(hits.length>=1)
$('metric').value='owners';metricChange();assert.equal(hits.length,2)
$('metric').value='ratings';metricChange();assert.equal(hits.length,1);assert.equal(observation(hits[0])[0],980)
buttons.explore.onclick();reset()
const sample=hits[0];toggleSave(element(),sample);buttons.saved.onclick()
assert.equal(hits.length,1);assert.equal(hits[0][2],sample[2]);toggleSave(element(),sample);assert.equal(hits.length,0)
buttons.explore.onclick();enter("篠田");more();buttons.dig.onclick();buttons.explore.onclick();assert.equal($("q").value,"篠田")
const frozen=Object.freeze(readCriteria(false))
const original=hits.slice()
enter('Haco')
assert.deepEqual(searchCatalog(frozen,new Set()).hits,original)
assert.equal($('q').value,'Haco')
const savedQuery={...frozen,mode:'saved',q:''}
assert.deepEqual(searchCatalog(savedQuery,new Set([sample[2]])).hits,[sample])
$('nameType').value='candidate'
$('nameQuery').value='本多信介'
renderDirectory()
$('seeds').children[0].onclick()
assert.equal(entities.get(current).entity_type,'candidate')
assert(hits.length && hits.every(row=>row[4]===entities.get(current).channel))
assert.equal(hits.length,entities.get(current).total)
// Pasted URL lookup uses local canonical IDs, not text or network.
buttons.explore.onclick();reset()
const video=D.rows[0][0]
for(const url of [
 'https://www.youtube.com/watch?v='+video+'&t=4',
 'https://youtu.be/'+video+'?si=abc',
 'https://www.youtube.com/shorts/'+video,
 'https://music.youtube.com/watch?v='+video,
 video
]){
 enter(url)
 assert.equal(hits.length,1)
 assert.equal(hits[0][2],'https://youtu.be/'+video)
}
enter('https://youtube.com.evil.example/watch?v='+video)
assert.equal(hits.length,0)
assert.equal(lookupCatalogueURL($('q').value).unsupported,true)
enter('https://youtu.be/ABCDEFGHIJK')
assert.equal(hits.length,0)
assert.equal(lookupCatalogueURL($('q').value).unsupported,false)
const artist=D.entities.find(e=>e.discogs_id)
enter('https://www.discogs.com/ja/artist/'+artist.discogs_id+'-Name')
assert.equal(lookupCatalogueURL($('q').value).entityMatches[0].entity_id,artist.entity_id)
const album=D.albums[0]
enter('https://musicbrainz.org/release-group/'+album.release_group)
assert.equal(hits.length,1)
assert.equal(hits[0][1],album.title)
const ia=D.ia[0]
enter(ia.url+'?foo=bar')
assert.equal(hits.length,1)
assert.equal(hits[0][2],ia.url)
enter('Masami Shinoda')
assert.equal(exact('Masami Shinoda')[0].entity_id,'ent-0001')
// Atlas handles partial dates and parentless/country places without guessing.
assert.equal(decade({period_label:''}),'年代不明')
assert.equal(decade({period_label:'1971年初頭'}),'1970年代')
assert.equal(relationLabel({place_relation:'formed'}),'結成')
assert.equal(relationLabel({place_relation:'residence'}),'居住')
assert(inPlace(places.get('plc-0001'),'plc-0002'))
buttons.atlas.onclick()
$('era').value=$('kind').value=''
$('placeFilter').value='plc-0002';draw()
assert.equal($('locations').children.length,2)
assert.equal($('chart').children.length,2)
$('placeFilter').value='';draw()
assert.equal(pickDiscovery([],()=>0),null)
assert.equal(pickDiscovery([1,2,3],()=>0.99),3)
assert(relationDescription({subject_id:'x',predicate:'member_of',detail:'test'},'x').includes('所属'))
buttons.explore.onclick();reset()
const documentSample=D.documents[0]
enter(documentSample.url)
assert(searchCatalog(readCriteria(false),bookmarks).documents.some(x=>x.url===documentSample.url))
// Match fields: the field that matched is named, and stronger fields rank first.
const fakeRow=['YouTube','Test Title','https://youtu.be/x','some description','','','vid1',[]]
assert.equal(matchField(fakeRow,words('Test Title'),'Test Title').field,'原題')
assert.equal(matchField(fakeRow,words('Title'),'Title').rank,1)
assert.equal(matchField(fakeRow,words('description'),'description').field,'説明')
assert.equal(candidateRank({labels:['Masami Shinoda']},words('Masami Shinoda'),'Masami Shinoda'),0)
buttons.explore.onclick();reset()
$('src').value='Internet Archive';enter('Masami Shinoda')
const iaResult=searchCatalog(readCriteria(false),bookmarks)
assert(iaResult.matches&&iaResult.hits.length===4)
assert(iaResult.hits.every(h=>iaResult.matches.get(h).field==='名義'))
assert.equal(hitMatches.get(hits[0]).field,'名義')
buttons.explore.onclick();reset()
// Entity pages: one door for names, with counts, reading and outbound shelves.
const jara=exact('Víctor Jara')[0].entity_id
openEntity(jara)
assert.equal(recordActive,'entity:'+jara)
const pageHeads=[...$('recordDetail').children].map(s=>s.children?.[0]?.textContent)
assert(pageHeads.includes('この名義の資料構成'))
assert(pageHeads.includes('文献・読み物'))
assert(pageHeads.includes('外部リンク'))
closeRecord(true)
openEntity(tentative[0].entity_id)
assert.equal(recordActive,'')
assert.equal(current,tentative[0].entity_id)
buttons.explore.onclick();reset()
const g=outboundGroups(D.entities[0])
assert(!g.buy.some(x=>x.name==='Bandcamp'))
assert.equal(g.listen[0].name,'YouTube')
assert(g.database.some(x=>x.name==='Last.fm'))
assert(g.database.some(x=>x.name==='Internet Archive'))
assert(!Object.values(g).flat().some(x=>x.name==='Libre.fm'))
openNode('ent-0001')
assert($('nodeContents').children.length>0)
assert(!$('out').hidden)
const sampleRows=[['YouTube','B','u1','','A'],['YouTube','A','u2','','A'],['YouTube','C','u3','','B']]
assert.equal(shelfGroups(sampleRows).size,2)
assert.equal(drawCatalogue(sampleRows,'item',new Set(),()=>0.99)[2],'u3')
assert.equal(drawCatalogue(sampleRows,'shelf',new Set(),()=>0.51)[2],'u3')
assert.equal(drawCatalogue(sampleRows,'item',new Set(['u1','u2','u3']),()=>0),null)
assert.equal(orderCatalogue(sampleRows,'title',()=>0)[0][2],'u2')
assert.equal(sampleRows[0][2],'u1')
const paths=relationPaths('a',relationIndex({entity_links:[{subject_id:'a',object_id:'b',predicate:'p',source_url:'1'},{subject_id:'b',object_id:'c',predicate:'q',source_url:'2'}]}))
assert.equal(paths.length,1);assert.equal(paths[0].via,'b');assert.equal(paths[0].target,'c')
buttons.explore.onclick();reset();$('wanderDraw').onclick();assert.equal(drawSeen.size,1)
$('wanderDraw').onclick();assert.equal(drawSeen.size,2)
$('wanderReset').onclick();assert.equal(drawSeen.size,0)
const branches=archiveBranches('a',[{subject_id:'a',object_id:'b',predicate:'member_of'},{subject_id:'b',object_id:'a',predicate:'performed_on'},{subject_id:'b',object_id:'c',predicate:'p'}])
assert.equal(branches.length,1);assert.equal(branches[0].edges.length,2)
assert.deepEqual(sharedArchiveDocuments('a',relationIndex({documents:[{entity_id:'a',url:'u',title:'Book'},{entity_id:'b',url:'u',title:'Book'}]})),[{url:'u',title:'Book',others:['b']}])
openNode('ent-0001')
assert($('relationMap').children.length>0)
assert($('archiveContext').children.length>0)
assert.equal(networkPositions(0).length,0)
assert.equal(networkPositions(12).length,12)
assert(networkPositions(12).every(p=>p.x>=66&&p.x<=574&&p.y>=17&&p.y<=373))
const recordRow=items.find(x=>x[0]==='YouTube')
const recordEntry=records.byRow.get(recordRow)
assert(recordEntry&&records.byKey.has(recordEntry.key))
assert.equal(records.byKey.get('source:'+recordRow[2]),recordEntry)
assert(artworkOptions(recordEntry,recordRow).some(x=>x.label.includes('サムネイル')))
assert(openRecord(recordEntry.key,false))
assert(!$('recordPage').hidden)
assert($('recordDetail').children.some(x=>x.className==='recordRelated'))
assert($('list').children.every(x=>x.children.every(y=>!y.children?.some(z=>z.tagName==='DETAILS'))))
closeRecord(false)
assert($('recordPage').hidden)
assert.deepEqual(liveEvidence(['YouTube','Band - Live at Hall (soundboard bootleg)'],null),['live','boot','audience'])
assert.deepEqual(liveEvidence(['YouTube','Live Life'],null),[])
assert.deepEqual(liveEvidence(['Internet Archive','Band'],{mediatype:'etree'}),['live'])
assert.deepEqual(liveEvidence(['YouTube','Band - BBC session'],null),['live','broadcast'])
$('recordKind').value='live';filter();assert(hits.every(r=>liveEvidence(r,archiveByUrl.get(r[2])).includes('live')))
$('recordKind').value='';filter()
reset();$('iaCollection').value='netlabels';filter()
assert(hits.length>0)
assert(hits.every(r=>(archiveByUrl.get(r[2])?.collections||'').split('|').includes('netlabels')))
$('iaCollection').value='';filter()
reset()
assert(trackCatalogue.tracks.size>=12)
assert(openRecord('track:trk-0001',false))
assert(!$('recordPage').hidden)
assert($('recordDetail').children.some(x=>x.children?.[0]?.textContent==='ライブ・公演の単曲候補'))
closeRecord(false)
assert.deepEqual(trackLiveCandidates({title:'Song'},[
 ['YouTube','Band - Song (Live 1986)','u1'],
 ['YouTube','Other - Song (Live 1986)','u2'],
 ['YouTube','Band - Song (full concert live at hall)','u3']
],['Band'],()=>null).map(x=>x[2]),['u1'])
assert(concertCatalogue.has('gig-pm-19791124'))
assert(openRecord('concert:gig-pm-19791124',false))
assert($('recordDetail').children.some(x=>x.children?.[0]?.textContent==='演奏曲（部分索引）'))
assert(openRecord('track:trk-pm-0001',false))
assert($('recordDetail').children.some(x=>x.children?.[0]?.textContent==='公演記録・別演奏'))
closeRecord(false)
reset()
const ad=records.byKey.get('work:wrk-after-dinner-paradise')
assert(ad);assert(sourceMatrix(ad).get('buy').some(x=>x.service==='Bandcamp'))
assert(workQuery(ad).includes('After Dinner'))
assert(openRecord(ad.key,false))
assert(openRecord('label:RecRec Music',false))
closeRecord(false)
assert(openRecord('track:trk-ad-0001',false))
assert(trackCatalogue.byTrack.get('trk-ad-0001').some(x=>x.record_url.includes('latenighttales.bandcamp.com')))
closeRecord(false)
assert(indexRows('collection','etree').length>0)
assert(openRecord('collection:etree',false))
closeRecord(false)
const linkGroups=recordOutboundGroups(records.byKey.get('work:wrk-after-dinner-paradise'))
assert(linkGroups.listen.some(x=>x.name==='Spotify'))
assert(linkGroups.listen.some(x=>x.name==='Apple Music'))
assert(linkGroups.database.some(x=>x.name==='Wikipedia'))
assert(linkGroups.buy.some(x=>x.name==='OTOTOY'))
assert(openRecord('work:wrk-after-dinner-paradise',false))
const outboundSection=$('recordDetail').children.find(x=>x.className==='recordRelated')
assert(outboundSection)
const renderedLinks=node=>[...(node.href?[node.href]:[]),...Array.from(node.children||[]).flatMap(renderedLinks)]
assert(renderedLinks($('recordDetail')).some(u=>u.includes('open.spotify.com/')))
assert(renderedLinks($('recordDetail')).some(u=>u.includes('wikipedia.org/')))
const searchBlock=outboundSection.children.find(x=>x.className==='outboundSearch')
assert(searchBlock)
assert(searchBlock.children.filter(x=>x.className==='outboundDisclosure').every(x=>!x.open))
const visibleLinks=n=>[...(n.href?[n.href]:[]),...(n.tagName==='DETAILS'&&!n.open?[]:Array.from(n.children||[]).flatMap(visibleLinks))]
assert(!visibleLinks(outboundSection).some(u=>u.includes('open.spotify.com/search/')))
const parts=partitionOutbound(linkGroups,new Set(['https://haco-sound.bandcamp.com/album/paradise-of-replica']))
assert(parts.direct.every(g=>g.links.every(x=>x.kind==='direct')))
assert(parts.searches.every(g=>g.links.every(x=>x.kind==='search')))
assert(openRecord('track:trk-ad-0001',false))
assert(renderedLinks($('recordDetail')).some(u=>u.includes('music.apple.com/jp/search')))
assert(renderedLinks($('recordDetail')).some(u=>u.includes('ja.wikipedia.org/')))
closeRecord(false)
const channelSample=D.channels[0]
assert(openRecord('channel:'+channelSample.channel_id,false))
assert($('recordDetail').children[0].children.some(x=>x.textContent===channelSample.channel))
closeRecord(false)
assert(openRecord('release:rel-ad-2022-digital',false))
assert($('recordDetail').children.some(x=>x.children?.[0]?.textContent==='この版の資料'))
assert(openRecord('release:rel-ad-1989-recrec',false))
assert(!$('recordDetail').children.some(x=>x.children?.[0]?.textContent==='この版の資料'))
closeRecord(false)
assert(outboundGroups(entities.get('ent-0059')).listen.some(x=>x.name==='Spotify'&&x.kind==='direct'))
assert(outboundGroups(entities.get('ent-0059')).database.some(x=>x.name==='Wikipedia'&&x.kind==='direct'))
assert(openRecord('work:wrk-after-dinner-paradise',false))
const creditsSection=$('recordDetail').children.find(x=>x.children?.[0]?.textContent==='関連名義・作品')
assert(creditsSection&&creditsSection.children.some(x=>x.children?.[0]?.textContent?.includes('横川理彦')))
closeRecord(false)
assert.equal(discogsSourceEvidence('Potpourri',['P-MODEL'],'P-MODEL - Potpourri (Full Album)',false),'原題の名義・作品名一致')
assert.equal(discogsSourceEvidence('Potpourri',['P-MODEL'],'Potpourri',true),'登録名義・作品名一致')
assert.equal(discogsSourceEvidence('Potpourri',['P-MODEL'],'Potpourri',false),'')
assert.equal(discogsSourceEvidence('Potpourri',['P-MODEL'],'P-MODEL - Potpourri live',true),'')
const discogsSample=(D.discogs_catalog||[])[0]
if(discogsSample){
 assert(openRecord('discogs:'+discogsSample.release_id,false))
 const headings=$('recordDetail').children.filter(x=>x.tagName==='SECTION').map(x=>x.children[0]?.textContent)
 assert(headings.indexOf('収録資料候補（作品・版未同定）')>=0)
 assert(headings.indexOf('収録資料候補（作品・版未同定）')<headings.indexOf('参加者・制作クレジット'))
 closeRecord(false)
}
// Printed credits never pick up a similarly titled upload, recording or player.
const dossier=Object.values(D.features)
for(const page of dossier){
 assert(openRecord(page.key,false))
 for(const targets of Object.values(page.links))for(const key of targets)assert(Object.hasOwn(D.features,key))
 if(page.provider){
  const matrix=sourceMatrix(page)
  assert.deepEqual([...matrix.keys()],['reading'])
  assert.equal(matrix.get('reading')[0].url,page.url)
 }
 if(page.key.startsWith('credit:'))assert(Object.values(page.links).flat().every(key=>key.startsWith('edition:')))
 closeRecord(false)
}
const listed=dossier.find(x=>x.number==='FJSP511')
if(listed){
 for(const term of ['FJSP511','ＦＪＳＰ５１１','FJSP-511'])assert.equal(featureMatches(term)[0][0],listed)
 assert.equal(featureMatches('MR. KITE')[0][0].title,'MR.KITE')
 assert(!items.some(row=>row[7].some(id=>Object.hasOwn(D.features,id))))
}
console.log('UI logic OK')
`)

}else{
 eval(script+'\n'+`
 assert(editorial)
 const news=D.web_items.find(x=>x.item_id==='metro-news')
 for(const id of news.subjects){
  assert(hasRoute(id))
  assert(records.bySubject.get(id).has(records.byKey.get('source:'+news.url)))
  assert(openRecord('entity:'+id,false))
  closeRecord(false)
 }
 assert(!hasRoute('unknown'))
 assert.equal(renderResearchIndexes({mode:'explore',q:'同志社大学祭'}),1)
 assert.equal(renderResearchIndexes({mode:'explore',q:'P-MODEL'}),1+relations.concerts('ent-0059').length)
 for(const edge of D.entity_links){
  assert(relations.outgoing(edge.subject_id).includes(edge))
  assert(relations.incoming(edge.object_id).includes(edge))
  assert(edge.source_url && edge.evidence)
 }
 const announced={concert_id:'show',artist_id:'',name_as_listed:'Same',status:'announced'}
 const slot={concert_id:'show',track_id:'',position:2,evidence:['statement-1']}
 const probe=relationIndex({concerts:[announced],concert_tracks:[slot],
  entity_links:[{subject_id:'a',object_id:'b',detail:'作曲'},{subject_id:'a',object_id:'b',detail:'編曲'},
  {subject_id:'b',object_id:'c'},{subject_id:'c',object_id:''}]})
 assert.deepEqual(probe.concerts('Same'),[])
 assert.deepEqual(probe.concerts(''),[])
 assert.equal(probe.songs('show')[0],slot)
 assert.deepEqual(probe.performances(''),[])
 assert.equal(probe.adjacent('c').length,1)
 assert.equal(relationPaths('a',probe).length,2)
 for(const song of D.concert_tracks){
  assert(relations.songs(song.concert_id).includes(song))
  assert(relations.performances(song.track_id).includes(song))
 }
 assert.equal(items.length,D.web_items.length+D.ia.length+D.albums.length)
 assert(!D.rows.length&&!D.credits.length&&!D.discogs_catalog.length)
 for(const item of D.web_items){
  if(item.source==='編集書誌')assert.equal(D.provenance[item.evidence].source,item.url)
  assert(openRecord('source:'+item.url,false))
  closeRecord(false)
 }
 for(const e of D.entities){
  openNode(e.entity_id,false)
  assert(hits.every(x=>x[7].includes(e.entity_id)))
 }
 reset()
 if(entities.has('ent-0001')){
  $('q').value='Masami Shinoda';filter()
  assert(hits.length>0)
 }
 if(D.features['edition:gozira-lp']){
  assert.equal(featureMatches('ＦＪＳＰ５１１')[0][0].key,'edition:gozira-lp')
 }
 for(const key of Object.keys(D.features)){assert(openRecord(key,false));closeRecord(false)}
 for(const album of D.albums){
  assert(records.byKey.has('mb:'+album.release_group))
  assert(D.provenance[album.evidence].license.startsWith('CC0'))
 }
 for(const [prefix,rows,field] of [['concert:',D.concerts,'concert_id'],['track:',D.tracks,'track_id'],['release:',D.releases,'release_id']]){
  for(const x of rows){assert(openRecord(prefix+x[field],false));closeRecord(false)}
 }
 for(const e of D.entities){
  const links=outboundGroups(e)
  if(!['person','group','work'].includes(e.entity_type))continue
  assert(links.listen.some(x=>x.name==='YouTube Music'&&x.kind==='search'))
  assert(links.database.some(x=>x.name==='国立国会図書館サーチ'))
  assert(!Object.values(links).flat().some(x=>['Bandcamp','Discogs'].includes(x.name)))
 }
 console.log('Public UI logic OK')
 `)
}
