// Minimal offline DOM smoke test. Browser layout needs separate inspection.
const assert=require('node:assert/strict'),fs=require('node:fs')
const els={}
function element(){return {children:[],value:'',style:{setProperty(){}},setAttribute(){},append(x){this.children.push(x)},replaceChildren(...xs){this.children=xs},add(x){this.append(x)},scrollIntoView(){},focus(){}}}
global.document={getElementById:id=>els[id]??=element(),createElement:element}
global.Option=function(t,v){this.value=v}
eval(fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0]+ `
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
assert.equal(current,'ent-0001')
$('trail').children[0].onclick()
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
$('suggest').children[0].onclick();assert.equal($('reading').children.length,2)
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
const g=outboundGroups(D.entities[0])
assert.equal(g.buy[0].name,'Bandcamp')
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
const paths=relationPaths('a',[{subject_id:'a',object_id:'b',predicate:'p',source_url:'1'},{subject_id:'b',object_id:'c',predicate:'q',source_url:'2'}])
assert.equal(paths.length,1);assert.equal(paths[0].via,'b');assert.equal(paths[0].target,'c')
buttons.explore.onclick();reset();$('wanderDraw').onclick();assert.equal(drawSeen.size,1)
$('wanderDraw').onclick();assert.equal(drawSeen.size,2)
$('wanderReset').onclick();assert.equal(drawSeen.size,0)
const branches=archiveBranches('a',[{subject_id:'a',object_id:'b',predicate:'member_of'},{subject_id:'b',object_id:'a',predicate:'performed_on'},{subject_id:'b',object_id:'c',predicate:'p'}])
assert.equal(branches.length,1);assert.equal(branches[0].edges.length,2)
assert.deepEqual(sharedArchiveDocuments('a',[{entity_id:'a',url:'u',title:'Book'},{entity_id:'b',url:'u',title:'Book'}],[]),[{url:'u',title:'Book',others:['b']}])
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
console.log('UI logic OK')
`)
