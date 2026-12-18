// Archive relations are explicit, never inferred from listening behaviour.
function archiveBranches(id,links){
 const grouped=new Map()
 for(const edge of links){
  if(edge.subject_id!==id&&edge.object_id!==id)continue
  const other=edge.subject_id===id?edge.object_id:edge.subject_id
  if(other===id)continue
  if(!grouped.has(other))grouped.set(other,{id:other,edges:[]})
  grouped.get(other).edges.push(edge)
 }
 return [...grouped.values()].sort((a,b)=>a.id.localeCompare(b.id))
}
function sharedArchiveDocuments(id,index){
 const out=[]
 for(const url of new Set(index.documents(id).map(row=>row.url).filter(Boolean))){
  const rows=index.mentions(url)
  const own=rows.find(x=>x.entity_id===id)
  if(!own)continue
  const others=[...new Set(rows.map(x=>x.entity_id).filter(x=>x&&x!==id))]
  if(others.length)out.push({url,title:own.title,others})
 }
 return out
}
function archiveContext(id,index,items){
 const media=items.filter(x=>x[7].includes(id))
 const docs=index.documents(id)
 const relations=archiveBranches(id,index.adjacent(id))
 return {counts:[['音源・作品資料',media.length,'results'],['文献・読み物',docs.length,'readPanel'],['関連名義・作品',relations.length,'graphPanel'],['地理記録',index.entityPlaces(id).length+index.workPlaces(id).length,'placePanel']]}
}

// Fixed, deterministic radial positions; no centrality or popularity ranking.
function networkPositions(count){
 return Array.from({length:count},(_,i)=>{const a=2*Math.PI*i/count-Math.PI/2;return {x:320+240*Math.cos(a),y:195+156*Math.sin(a)}})
}

// Editorial credits describe the printed name on one edition, never an entity match.
function featureCaption(page){
 return [page.title,page.label,page.number,page.provider].filter(Boolean).join(' · ')
}
function featureMatches(query){
 const q=norm(query)
 if(!q)return []
 const results=[]
 for(const page of Object.values(D.features)){
  const reason=page.number&&norm(page.number)===q?'品番が一致':
   norm(page.title).includes(q)?page.kind:page.label&&norm(page.label)===q?'レーベル表記':''
  if(reason)results.push([page,reason])
 }
 return results.sort(([a],[b])=>Number(b.number===query)-Number(a.number===query))
}
function renderFeatureDoors(){
 for(const page of Object.values(D.features)){
  if(page.key.startsWith('feature:')){
   for(const id of ['featureDoor','afterList']){
    const root=$(id)
    put(root,'small','発掘特集')
    recordAnchor(root,page.title+'　→',page)
   }
  }
  if(page.key.startsWith('document:'))recordAnchor($('documentDoor'),page.kind+' ｜ '+featureCaption(page),page)
 }
 for(const g of D.notices||[])noticeAnchor($('documentDoor'),g)
 if(editorial)renderDetours($('detours'))
}

// Editorial starting points. Resolve every destination against the current projection.
function renderDetours(root){
 function door(text,entry){
  if(!entry)return
  recordAnchor(root,text+'　→',entry)
 }
 for(const page of Object.values(D.features)){
  if(page.label&&page.key.startsWith('edition:'))door('レーベルから · '+page.label,{key:'label:'+page.label})
 }
 for(const g of D.notices||[])noticeAnchor(root,g)
 for(const item of D.web_items){
  if(item.note==='通信')door('通信の掲載名義から · '+item.title,records.byKey.get('source:'+item.url))
 }
 for(const e of D.entities){
  if(relations.incoming(e.entity_id).filter(x=>x.predicate==='performed_on').length>1)
   door('参加者をたどる · '+e.display_name,{key:'entity:'+e.entity_id})
 }
 for(const album of D.albums){
  if(/The Best of /i.test(album.title))door('ベスト盤の表題から · '+album.title,records.byKey.get('mb:'+album.release_group))
 }
 root.hidden=!root.children.length
}
