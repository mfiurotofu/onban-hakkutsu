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
function sharedArchiveDocuments(id,documents,reading){
 const byURL=new Map()
 for(const row of [...documents,...reading]){
  if(!row.url)continue
  if(!byURL.has(row.url))byURL.set(row.url,[])
  byURL.get(row.url).push(row)
 }
 const out=[]
 for(const [url,rows] of byURL){
  const own=rows.find(x=>x.entity_id===id)
  if(!own)continue
  const others=[...new Set(rows.map(x=>x.entity_id).filter(x=>x&&x!==id))]
  if(others.length)out.push({url,title:own.title,others})
 }
 return out
}
function archiveContext(id,data,items){
 const media=items.filter(x=>x[7].includes(id))
 const docs=[...data.documents,...data.reading].filter(x=>x.entity_id===id)
 const relations=archiveBranches(id,data.entity_links)
 return {counts:[['音源・作品資料',media.length,'results'],['文献・読み物',docs.length,'readPanel'],['関連名義・作品',relations.length,'graphPanel'],['地理記録',[...(data.entity_places||[]),...(data.work_places||[])].filter(x=>(x.entity_id||x.work_id)===id).length,'placePanel']]}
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
}
