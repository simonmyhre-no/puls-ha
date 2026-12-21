// Run with node test_log.cjs. The dashboard is self-contained.
const assert=require('node:assert/strict')
const html=require('node:fs').readFileSync('puls_green/index.html','utf8')
assert.match(html,/id="orders"[\s\S]*?<\/article>\s*<article><div class="row"><h2>Markedsradar/)
const js=html.split('<script>')[1].split('</script>')[0]
new Function(js)
const info=new Function(js.slice(js.indexOf('const exits='),js.indexOf('let showHistory'))+';return tradeInfo')()
const rows=[
  [6,'BTC','Salg',110,2,'Trend brutt'],
  [5,'USD','Dekk short',90,2,'Sikring av gevinst'],
  [4,'BTC','Kjøp',101,1,'Stigende · ramme 15.0%'],
  [3,'USD','Åpne short',101,1,'Dagssignal · ramme 7.5%'],
  [2,'BTC','Salg',95,2,'Stopp ved tap']]
assert.equal(info(rows,0).result,7)
assert.equal(info(rows,1).result,7)
assert.equal(info(rows,1).daily,true)
assert.equal(info(rows,2).result,null)
assert.equal(info(rows,3).limit[1],'7.5')
assert.equal(info(rows,4).result,null)
rows[1][3]=110
assert.equal(info(rows,1).result,-13)
rows[2][2]='Åpne short'
assert.equal(info(rows,0).result,null)
console.log('Trade log OK')
