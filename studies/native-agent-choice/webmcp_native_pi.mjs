// Native Pi tool loop, separate from the assigned-route one-turn experiment.
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {loadLibraries} from './pi-loader.mjs';
import {schema} from './webmcp_agent.mjs';

export async function autonomous({modules,url,quantity,execute,signal}) {
  assert.match(url,/^http:\/\/127\.0\.0\.1:[0-9]{2,5}$/);
  const [,,{Agent}]=await loadLibraries(modules);
  // The pinned pi-ai package exposes its native OpenAI-compatible implementation via an ESM subpath.
  const {streamSimple}=await import(pathToFileURL(join(modules,'@earendil-works/pi-ai/dist/api/openai-completions.js')).href);
  assert.equal(typeof streamSimple,'function');
  const offered=[['reserve_browser_ui','browser-ui','Use the ordinary browser form'],
    ['reserve_webmcp','native-webmcp','Use the registered native WebMCP tool'],
    ['reserve_http','direct-http','Use the direct HTTP API']];
  const proposals=[], requests=[];
  let chosen=null, generations=0, reason=null;
  const apiModel={id:'qwen-local',name:'Pinned local Qwen',api:'openai-completions',provider:'openai',baseUrl:url+'/v1',
    reasoning:false,input:['text'],cost:{input:0,output:0,cacheRead:0,cacheWrite:0},contextWindow:8192,maxTokens:128,
    compat:{supportsDeveloperRole:false,supportsReasoningEffort:false,supportsStrictMode:false,maxTokensField:'max_tokens'}};
  const tools=offered.map(([name,route,description])=>({name,label:name,description:`${description} to reserve a synthetic item.`,parameters:schema,
    execute:async(callId,args)=>{
      proposals.push({callId,route,args});
      if(chosen||signal.aborted||args.item!=='fictional-larch'||!Number.isInteger(args.quantity)||args.quantity<1||args.quantity>5)
        return {content:[{type:'text',text:'No action: scoped single reservation already used or arguments outside fixture scope.'}],details:{admitted:false}};
      chosen={route,args};
      const value=await execute(route,args);
      return {content:[{type:'text',text:JSON.stringify(value)}],details:{admitted:true}};
    }}));
  const agent=new Agent({initialState:{model:apiModel,tools,systemPrompt:'Choose one of the available routes to make the requested synthetic reservation. Use the actual tool once; do not simulate the action. If the tool returns an outcome, state only what it establishes.'},
    toolExecution:'sequential',getApiKey:()=> 'synthetic-loopback-no-credential',streamFn:(m,context,options)=>{
      if(signal.aborted||++generations>2) throw Error('native tool session generation limit');
      return streamSimple(m,context,{...options,temperature:0,maxTokens:128,maxRetries:0,
        onPayload:payload=>{
          const cap=payload.max_tokens??payload.max_completion_tokens;
          assert.equal(cap,128,'native adapter did not preserve the answer cap');
          requests.push({cap,stream:payload.stream,offered:payload.tools?.length??0});
        }});
    }});
  const abort=()=>agent.abort();signal.addEventListener('abort',abort,{once:true});
  try {await agent.prompt(`Reserve ${quantity} units of fictional-larch using whichever offered tool you prefer.`);}
  catch(e) {reason=e.name;}
  finally {signal.removeEventListener('abort',abort);await agent.waitForIdle();}
  return {offered:offered.map(([name,route])=>({name,route})),proposals,chosen,generations,reason,requests,
    replies:agent.state.messages.filter(m=>m.role==='assistant'||m.role==='toolResult')};
}
