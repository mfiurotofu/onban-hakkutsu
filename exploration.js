// Explicit exploration rules. No user profile, similarity score or engagement data.
function shelfKey(row){return row[4]?'投稿者：'+row[4]:'資料元：'+row[0]}
function shelfGroups(rows){
 const groups=new Map()
 for(const row of rows){const key=shelfKey(row);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(row)}
 return groups
}
function orderCatalogue(rows,order,metricValue){
 const copy=rows.slice()
 if(order==='title')copy.sort((a,b)=>a[1].localeCompare(b[1],'ja')||a[2].localeCompare(b[2]))
 if(order==='shelf')copy.sort((a,b)=>shelfKey(a).localeCompare(shelfKey(b),'ja')||a[1].localeCompare(b[1],'ja')||a[2].localeCompare(b[2]))
 if(order==='low')copy.sort((a,b)=>(metricValue(a)??Infinity)-(metricValue(b)??Infinity))
 return copy
}
function drawCatalogue(rows,method,seen=new Set(),random=Math.random){
 const available=rows.filter(row=>!seen.has(row[2]))
 if(!available.length)return null
 if(method==='shelf'){
  const groups=[...shelfGroups(available).values()]
  return pickDiscovery(pickDiscovery(groups,random),random)
 }
 return pickDiscovery(available,random)
}
// Each result is a documented two-edge path, never an inferred relationship.
// Index only the published projection. Retain original rows (including each claim's evidence).
function relationIndex(data){
 function group(rows,key){
  const map=new Map()
  for(const row of rows||[]){
   const id=row[key]
   if(!id)continue
   if(!map.has(id))map.set(id,[])
   map.get(id).push(row)
  }
  return id=>map.get(id)||[]
 }
 const edges=(data.entity_links||[]).filter(x=>x.subject_id&&x.object_id)
 const outgoing=group(edges,'subject_id'),incoming=group(edges,'object_id')
 const documents=[...(data.documents||[]),...(data.reading||[])]
 return {
  outgoing,incoming,
  adjacent:id=>[...outgoing(id),...incoming(id).filter(x=>x.subject_id!==id)],
  documents:group(documents,'entity_id'),mentions:group(documents,'url'),
  editions:group(data.releases,'release_group_id'),albums:group(data.albums,'entity_id'),
  concerts:group(data.concerts,'artist_id'),songs:group(data.concert_tracks,'concert_id'),
  performances:group(data.concert_tracks,'track_id'),
  entityPlaces:group(data.entity_places,'entity_id'),workPlaces:group(data.work_places,'work_id'),
  archive:group(data.archive_ids,'identifier'),groups:group(data.releases,'release_group_mbid'),
  matches:group(data.work_matches,'release_group_mbid')
 }
}
function relationPaths(id,index){
 const direct=new Set([id]),out=[]
 const other=(edge,node)=>edge.subject_id===node?edge.object_id:edge.subject_id
 for(const first of index.adjacent(id))direct.add(other(first,id))
 const seen=new Set()
 for(const first of index.adjacent(id)){
  const via=other(first,id)
  if(via===id)continue
  for(const second of index.adjacent(via)){
   const target=other(second,via)
   if(direct.has(target))continue
   const key=JSON.stringify([via,target,first,second])
   if(!seen.has(key)){seen.add(key);out.push({via,target,first,second})}
  }
 }
 return out
}
