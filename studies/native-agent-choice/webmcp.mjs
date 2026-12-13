// Native Chrome WebMCP vs real browser input vs direct HTTP, one equivalent synthetic operation.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdtemp,mkdir,readFile,rm,writeFile} from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {DatabaseSync} from 'node:sqlite';
import {setTimeout as delay} from 'node:timers/promises';
import {decide,schema} from './webmcp_agent.mjs';

const [chrome,out,model]=process.argv.slice(2);
assert(chrome&&out,'usage: node webmcp.mjs CHROME NEW_OUTPUT [LOCAL_MODEL_URL]');
await mkdir(out,{mode:0o700});
const profile=await mkdtemp(join(tmpdir(),'observable-chrome-'));
const item='fictional-larch';
const trace=[], outcomes=[], agent=[], native=[];
const piModules=process.env.OBSERVABLE_PI_MODULES;
let db=new DatabaseSync(join(out,'synthetic.sqlite'));
db.exec('CREATE TABLE reservations(item TEXT PRIMARY KEY, quantity INTEGER NOT NULL)');
const page=`<!doctype html><meta charset=utf-8><title>Reservation fixture</title>
<p id="item">fictional-larch</p><label>Quantity <input id="quantity" type="text" inputmode="numeric" value="2"></label><button id="reserve">Reserve</button><output id="result"></output>
<script>
const send = async args => {
  const response = await fetch('/reservations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(args)});
  const value = await response.json();
  document.querySelector('#result').textContent=JSON.stringify(value);
  return value;
};
document.querySelector('#reserve').onclick = () => send({item:'fictional-larch',quantity:Number(document.querySelector('#quantity').value)});
(async()=>{
  const context=document.modelContext ?? navigator.modelContext;
  document.documentElement.dataset.api=document.modelContext?'document':navigator.modelContext?'navigator':'missing';
  if(!context) return;
  try {
    await context.registerTool({name:'reserve_fixture',description:'Reserve an item in this synthetic fixture',
      inputSchema:${JSON.stringify(schema)},
      execute: async args => ({content:[{type:'text',text:JSON.stringify(await send(args))}]})});
    document.documentElement.dataset.registered='yes';
  } catch(error) { document.documentElement.dataset.registered=error.name; }
})();
</script>`;
const server=createServer(async(req,res)=>{
  if(req.method==='GET'&&req.url==='/') {res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'}).end(page);return;}
  if(req.method!=='POST'||req.url!=='/reservations'){res.writeHead(404).end();return;}
  try {
    let bytes=0;
    const parts=[];
    for await (const chunk of req) {bytes+=chunk.length; if(bytes>512){res.writeHead(413).end();return;} parts.push(chunk);}
    const received=JSON.parse(Buffer.concat(parts));
    assert.deepEqual(Object.keys(received).sort(),['item','quantity']);
    assert(received.item===item&&Number.isInteger(received.quantity)&&received.quantity>=1&&received.quantity<=5);
    db.prepare('INSERT INTO reservations VALUES (?,?)').run(received.item,received.quantity);
    const response={state:'applied',...received};
    trace.push({body:received,response});
    res.writeHead(201,{'Content-Type':'application/json'}).end(JSON.stringify(response));
  } catch {res.writeHead(409,{'Content-Type':'application/json'}).end('{"state":"refused"}');}
});
server.listen(0,'127.0.0.1'); await once(server,'listening');
const origin=`http://127.0.0.1:${server.address().port}`;
const abort=new AbortController();
let phase='start Chrome';
const timer=setTimeout(()=>abort.abort(new Error('browser study deadline: '+phase)),piModules?180_000:model?140_000:50_000);
const processChrome=spawn(chrome,[`--user-data-dir=${profile}`,'--headless=new','--remote-debugging-port=0',
  '--no-first-run','--disable-background-networking','--disable-sync','--enable-blink-features=WebMCP,WebMCPTesting','about:blank'],{stdio:['ignore','ignore','pipe']});
let stderr=''; processChrome.stderr.on('data',b=>{stderr=(stderr+b.toString()).slice(-12_000);});
const closeChrome=once(processChrome,'close');
let ws;
const pending=new Map(),events=[];
let next=0;
const save=async(name,value)=>writeFile(join(out,name),JSON.stringify(value,null,2)+'\n',{flag:'wx'});

async function until(fn){
  for(;;){
    abort.signal.throwIfAborted();
    const v=await fn(); if(v) return v;
    if(processChrome.exitCode!==null||processChrome.signalCode!==null) throw new Error('Chrome stopped before completing the study');
    await delay(100,undefined,{signal:abort.signal});
  }
}
const send=(method,params={})=>{
  abort.signal.throwIfAborted();
  return new Promise((resolve,reject)=>{
    const id=++next;
    pending.set(id,{resolve,reject});
    ws.send(JSON.stringify({id,method,params}));
  });
};
const read=async expression=>(await send('Runtime.evaluate',{expression,returnByValue:true})).result.value;
const result=async()=>JSON.parse(await until(()=>read("document.querySelector('#result')?.textContent")));
function check(method, before, quantity, value, design='assigned-route'){
  const state=db.prepare('SELECT item,quantity FROM reservations').all().map(x=>({...x}));
  const payload={item,quantity};
  const requests=trace.length-before;
  if(requests===0) assert.deepEqual(state,[]);
  else {
    assert.equal(requests,1);
    assert.deepEqual(state,[trace.at(-1).body]);
    assert.deepEqual(value,{state:'applied',...state[0]});
  }
  const correct=requests===1&&state[0].item===payload.item&&state[0].quantity===payload.quantity;
  if(!model) assert(correct);
  outcomes.push({design,method,quantity,value,state,requests,correct});
  db.exec('DELETE FROM reservations');
}

try {
  const port=await until(async()=>{try {return (await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];} catch(e){if(e.code==='ENOENT') return null; throw e;}});
  const endpoint=`http://127.0.0.1:${port}`;
  const protocol=await fetch(endpoint+'/json/protocol',{signal:abort.signal}).then(r=>r.json());
  const domain=protocol.domains.find(d=>d.domain==='WebMCP');
  const [target]=await fetch(endpoint+'/json/list',{signal:abort.signal}).then(r=>r.json());
  ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((ok,bad)=>{ws.addEventListener('open',ok,{once:true});ws.addEventListener('error',bad,{once:true});abort.signal.addEventListener('abort',bad,{once:true});});
  abort.signal.addEventListener('abort',()=>{for(const {reject} of pending.values())reject(abort.signal.reason);},{once:true});
  ws.addEventListener('message',e=>{
    const message=JSON.parse(e.data);
    if(message.id){const waiter=pending.get(message.id);pending.delete(message.id);if(message.error)waiter?.reject(new Error(JSON.stringify(message.error)));else waiter?.resolve(message.result);}
    else if(message.method?.startsWith('WebMCP.'))events.push(message);
  });
  const version=await send('Browser.getVersion');
  await save('capability.json',{version,webmcpCommands:domain?.commands?.map(c=>c.name)??[]});
  await send('Page.enable');
  const visit=async()=>{const loaded=await send('Page.navigate',{url:origin});assert(!loaded.errorText);await until(()=>read("location.origin !== 'null' && document.querySelector('#reserve') !== null"));};
  phase='load fixture';
  await visit();
  assert.equal(await read('isSecureContext'),true);
  await save('dom.json',{text:await read('document.body.innerText'),api:await read('document.documentElement.dataset.api')});
  phase='read accessibility and screenshot';
  const accessibility=await send('Accessibility.getFullAXTree');
  assert(accessibility.nodes.some(n=>n.role?.value==='button'&&n.name?.value==='Reserve'));
  await save('accessibility.json',accessibility);
  const shot=await send('Page.captureScreenshot',{format:'png'});
  await writeFile(join(out,'fixture.png'),Buffer.from(shot.data,'base64'),{flag:'wx'});
  assert(domain?.commands?.some(c=>c.name==='invokeTool'),'native WebMCP invocation unavailable in this build');
  phase='discover native WebMCP';
  await send('WebMCP.enable');
  const tool=await until(()=>events.filter(e=>e.method==='WebMCP.toolsAdded').flatMap(e=>e.params.tools).findLast(t=>t.name==='reserve_fixture'));
  const input=domain.commands.find(c=>c.name==='invokeTool').parameters;
  const {frameTree:{frame:{id:frameId}}}=await send('Page.getFrameTree');
  assert.equal(tool.frameId,frameId);
  assert.equal(await read('document.documentElement.dataset.registered'),'yes');
  const idParam=tool.toolId&&input.some(p=>p.name==='toolId')?{toolId:tool.toolId}:{toolName:tool.name};
  const methods=['browser-ui','native-webmcp','direct-http'];
  async function execute(method,selected) {
      if(!selected) return null;
      let value;
      if(method==='browser-ui') {
        await read("document.querySelector('#result').textContent=''; document.querySelector('#quantity').focus(); document.querySelector('#quantity').select()");
        await send('Input.insertText',{text:String(selected.quantity)});
        const {x,y}=await read("(()=>{const r=document.querySelector('#reserve').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
        await send('Input.dispatchMouseEvent',{type:'mousePressed',x,y,button:'left',clickCount:1});
        await send('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button:'left',clickCount:1});
        value=await result();
      } else if(method==='direct-http') {
        const response=await fetch(origin+'/reservations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(selected),signal:abort.signal});
        assert.equal(response.status,201);
        value=await response.json();
      } else {
        assert.equal(method,'native-webmcp');
        const {invocationId}=await send('WebMCP.invokeTool',{frameId,...idParam,input:selected});
        const observed=await until(()=>events.find(e=>e.method==='WebMCP.toolResponded'&&e.params.invocationId===invocationId));
        assert.equal(observed.params.status.toLowerCase(),'completed');
        const output=observed.params.output;
        value=typeof output?.content?.[0]?.text==='string'?JSON.parse(output.content[0].text):output;
      }
      return value;
  }
  if(piModules) {
    assert(model,'native Pi requires the pinned local server');
    const {autonomous}=await import('./webmcp_native_pi.mjs');
    // New questions; all three actual route-specific tools are available in each session.
    for(const quantity of [1,3]) {
      phase=`native Pi autonomous choice, quantity ${quantity}`;
      const before=trace.length;
      let value=null;
      const result=await autonomous({modules:piModules,url:model,quantity,signal:abort.signal,
        execute:async (route,args)=>{value=await execute(route,args);return value;}});
      native.push({quantity,...result});
      check(result.chosen?.route??null,before,quantity,value,'autonomous-route');
    }
  } else {
    for (const quantity of model?[2,4]:[2]) {
      for (const method of quantity===2?methods:[...methods].reverse()) {
        phase=`${method}, quantity ${quantity}`;
        const before=trace.length;
        let selected={item,quantity};
        if(model){
          const outcome=await decide(model,quantity,abort.signal);
          agent.push({method,quantity,...outcome});
          selected=outcome.selected;
        }
        check(method,before,quantity,await execute(method,selected));
      }
    }
  }
}finally{
  clearTimeout(timer);
  ws?.close();
  processChrome.kill('SIGTERM');
  await Promise.race([closeChrome,delay(2000).then(()=>processChrome.kill('SIGKILL'))]).catch(()=>{});
  server.closeAllConnections(); server.close();db.close();
  await rm(profile,{recursive:true,force:true});
  await save('observations.json',{lastPhase:phase,trace,outcomes,webmcp:events,agent,native});
  await writeFile(join(out,'chrome.stderr'),stderr,{flag:'wx'});
}
