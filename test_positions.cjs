const assert=require('node:assert/strict')
const html=require('node:fs').readFileSync('puls_green/index.html','utf8')
assert.match(html,/id="positions"[\s\S]*?<\/article>\s*<article><div class="row"><h2 id="orders"/)
const js=html.split('<script>')[1].split('</script>')[0]
const rows=new Function(js.slice(js.indexOf('function positionRows'),js.indexOf('function positions('))+';return positionRows')()
const state={pos:{BTC:{entry:100,qty:10,budget:1010,model:'Momentum'},SOL:{entry:100,qty:5,short:true}},log:[[2,'SOL','Åpne short',505,5],[1,'BTC','Kjøp',1010,10]],price:{SOL:[85,90],BTC:[110,115]},values:{BTC:1100,SOL:550},total:5000,radar:{BTC:{fee:.01},SOL:{fee:.01,stale:true}},exitReason:{SOL:'Signal utløpt'}}
assert.deepEqual(rows(state).map(r=>[r.k,r.result,r.fee]),[['BTC',90,11],['SOL',45,4.5]])
assert.equal(rows({...state,log:[]})[1].result,null)
assert.equal(rows({...state,values:{BTC:990}})[0].result,-20)
assert.equal(rows({...state,values:{}})[0].result,null)
assert.deepEqual(rows({pos:{}}),[])
console.log('Positions OK')
module.exports={state,html}
const nodes={positions:{children:[],append(n){this.children.push(n)}}}
const document={
 getElementById:id=>nodes[id]??={},
 createElement:()=>({dataset:{},style:{},firstChild:{},lastChild:{},remove(){nodes.positions.children.splice(nodes.positions.children.indexOf(this),1)}})
}
const draw=new Function('document',js.slice(0,js.indexOf('let paused'))+
 js.split('\n').filter(l=>l.startsWith('const signed=')||l.startsWith('const color=')).join('\n')+
 '\n'+js.slice(js.indexOf('function positionRows'),js.indexOf('function market('))+';return positions')(document)
draw(state)
assert.match(nodes.positionTotal.innerHTML,/135,00.*8,91 %/)
const sol=nodes.positions.children[1]
assert.match(sol.firstChild.innerHTML,/Utdatert kurs.*Venter på lukking/)
assert.match(sol.lastChild.innerHTML,/40,50.*8,02 %/)
sol.open=true
draw(state)
assert.equal(nodes.positions.children[1].open,true)
draw({...state,log:[]})
assert.match(nodes.positionTotal.innerHTML,/Ufullstendig/)
draw({pos:{}})
assert.equal(nodes.positions.children.length,0)
console.log('Position rendering OK')
const {performance:stats,holding,riskInfo,spark,cashReason,duration}=new Function(
 js.slice(0,js.indexOf('let paused'))+
 js.split('\n').filter(l=>l.startsWith('const signed=')||l.startsWith('const color=')).join('\n')+
 '\n'+js.slice(js.indexOf('const exits='),js.indexOf('let showHistory'))+
 js.slice(js.indexOf('function duration('),js.indexOf('function positions('))+
 ';return {performance,holding,riskInfo,spark,cashReason,duration}')()
assert.equal(duration(1,90001),'1 d 1 t')
assert.match(riskInfo({entry:100},100,String),/5,00 %/)
assert.match(riskInfo({entry:100,short:true,best:.06},95,x=>x.toFixed(2)),/103.50.*aktiv ved 96.00.*1,05 %/)
assert.match(holding({model:'Momentum'},{},{at:10,opened:1}),/tre målinger/)
assert.match(holding({},{stale:true},{},'exit'),/lukke/)
assert.match(spark({points:[[10,1],[20,.9]],at:20},{entry:100},90),/polyline/)
assert.match(cashReason({...state,cash:3000,signals:{ETH:'Stor spread'}}),/mangler fersk kurs/)
assert.match(cashReason({...state,radar:{},cash:3000,signals:{ETH:'Stor spread'}}),/Stor spread/)
const result=stats([[6,'BTC','Salg',110,2,''],[5,'SOL','Dekk short',105,2,''],
 [4,'BTC','Kjøp',101,1,'X · Rekyl · ramme 10%'],[3,'SOL','Åpne short',101,1,'X · Rekyl · ramme 10%']])
assert.match(result,/Rekyl.*50,00 % treff.*7,00.*8,00/)
console.log('Insights OK')
