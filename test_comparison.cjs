const assert=require('node:assert/strict')
const js=require('node:fs').readFileSync('puls_green/index.html','utf8').split('<script>')[1].split('</script>')[0]
const info=new Function(js.slice(js.indexOf('const exits='),js.indexOf('let showHistory'))+';return tradeInfo')()
for(const name of ['Utbrudd','Rekyl','Momentum']){
  const row=info([[1,'BTC','Kjøp',500,3,'Sidelengs · '+name+' · ramme 10.0%']],0)
  assert.match(row.reason,new RegExp(name))
  assert.doesNotMatch(row.plan,/følger trenden/)
}
const nodes={}
const draw=new Function('document',js.slice(0,js.indexOf('let paused'))+
  js.split('\n').filter(l=>l.startsWith('const signed=')||l.startsWith('const color=')).join('\n')+
  '\n'+js.slice(js.indexOf('function comparison('),js.indexOf('function draw(s)'))+';return comparison')({getElementById:id=>nodes[id]??={}})
draw(null)
assert(nodes.comparison.hidden)
const trend={total:5000,used:0,average:0,count:0,fees:0,dd:0,capture:null}
draw({base:5000,start:1797354000,active:{...trend,total:5050},trend},{Rekyl:[.01]})
assert.match(nodes.compareRows.innerHTML,/1,00 %/)
assert.match(nodes.lead.textContent,/50,00/)
assert.match(nodes.recent.textContent,/Rekyl 1,00 %/)
console.log('Comparison OK')
