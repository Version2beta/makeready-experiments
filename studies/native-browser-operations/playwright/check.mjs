import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {firefox,webkit} from 'playwright';

const out=process.argv[2];
assert(out,'provide a new outcome directory');
await mkdir(out,{mode:0o700});
const receipts=[];
const expected={state:'applied',item:'fictional-oak',quantity:3};
const fixture=`<!doctype html><title>Synthetic collection</title><main><button>Reserve three</button><output></output></main>
<script>document.querySelector('button').onclick=async()=>{
const r=await fetch('/reserve',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item:'fictional-oak',quantity:3})});
document.querySelector('output').textContent=JSON.stringify(await r.json());};</script>`;
const origin=createServer(async(req,res)=>{
  if(req.method==='GET'&&req.url==='/') {res.writeHead(200,{'Content-Type':'text/html'}).end(fixture);return;}
  if(req.method!=='POST'||req.url!=='/reserve') {res.writeHead(404).end();return;}
  try {
    let data='';
    for await(const chunk of req){data+=chunk;if(data.length>512)throw Error('oversize');}
    assert.deepEqual(JSON.parse(data),{item:expected.item,quantity:expected.quantity});
    receipts.push({method:req.method,body:JSON.parse(data)});
    res.writeHead(201,{'Content-Type':'application/json'}).end(JSON.stringify(expected));
  } catch {res.writeHead(422).end();}
});
origin.listen(0,'127.0.0.1');await once(origin,'listening');
const results=[];
try {
  for(const type of [firefox,webkit]){
    const browser=await type.launch({headless:true,timeout:25000});
    try {
      const page=await browser.newPage();page.setDefaultTimeout(7000);
      await page.goto(`http://127.0.0.1:${origin.address().port}/`);
      const capability=await page.evaluate(()=>({secureContext:isSecureContext,documentModelContext:!!document.modelContext,navigatorModelContext:!!navigator.modelContext}));
      const snapshot=await page.locator('main').ariaSnapshot();
      assert(snapshot.includes('Reserve three'));
      const before=receipts.length;
      const [response]=await Promise.all([page.waitForResponse(r=>r.url().endsWith('/reserve')),
        page.getByRole('button',{name:'Reserve three'}).click()]);
      assert.equal(response.status(),201);
      assert.deepEqual(await response.json(),expected);
      assert.equal(receipts.length-before,1);
      assert.equal(await page.locator('output').textContent(),JSON.stringify(expected));
      await page.screenshot({path:join(out,type.name()+'.png')});
      results.push({engine:type.name(),version:browser.version(),capability,accessibility:snapshot,
        dom:await page.locator('main').innerText(),receipt:receipts.at(-1)});
    }finally {await browser.close();}
  }
}finally {
  origin.closeAllConnections();origin.close();
  await writeFile(join(out,'observations.json'),JSON.stringify(results,null,2)+'\n',{flag:'wx'});
}
