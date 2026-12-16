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
function relationPaths(id,links){
 const index=new Map(),direct=new Set([id]),out=[]
 for(const edge of links){
  for(const key of new Set([edge.subject_id,edge.object_id])){
   if(!index.has(key))index.set(key,[])
   index.get(key).push(edge)
  }
 }
 const other=(edge,node)=>edge.subject_id===node?edge.object_id:edge.subject_id
 for(const first of index.get(id)||[])direct.add(other(first,id))
 const seen=new Set()
 for(const first of index.get(id)||[]){
  const via=other(first,id)
  if(via===id)continue
  for(const second of index.get(via)||[]){
   const target=other(second,via)
   if(direct.has(target))continue
   const key=JSON.stringify([via,target,first.predicate,second.predicate,first.source_url,second.source_url])
   if(!seen.has(key)){seen.add(key);out.push({via,target,first,second})}
  }
 }
 return out
}
