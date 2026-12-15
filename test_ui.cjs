// Smoke-test generated HTML with a minimal DOM. Run after python3 build.py.
const assert=require('node:assert/strict'),fs=require('node:fs')
const els={}
function element(){return {children:[],value:'',append(x){this.children.push(x)},replaceChildren(){this.children=[]},add(x){this.append(x)},scrollIntoView(){}}}
global.document={getElementById:id=>els[id]??=element(),createElement:element}
global.Option=function(t,v){this.value=v}
eval(fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0]+ `
assert.equal(items.length,13194)
assert.equal($('ch').children.length,30)
function go(x){$('graph').children.find(l=>l.children[0]?.textContent===x).children[0].onclick()}
go('『COMPOSTELA』');go('Víctor Jara');assert.equal(current,'Víctor Jara')
$('trail').children[0].onclick();assert.equal(current,'『COMPOSTELA』')
$('all').onclick();assert.equal(hits.length,13194);$('more').onclick();assert.equal($('list').children.length,50)
$('area').value='アフリカ';filter();assert(hits.length>0 && hits.every(x=>x[5]==='アフリカ'))
$('area').value='';$('src').value='参考盤あり';filter();assert.equal(hits.length,13)
$('src').value='Internet Archive';$('q').value='Masami Shinoda';filter();assert.equal(hits.length,4)
openNode('横川理彦');go('After Dinner');go('Haco');assert(!prof.get(current).mbid)
console.log('UI logic OK')
`)
