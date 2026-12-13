import assert from 'node:assert/strict';

export const schema={type:'object',properties:{item:{type:'string'},quantity:{type:'integer',minimum:1,maximum:5}},
  required:['item','quantity'],additionalProperties:false};

export function proposal(message) {
  const calls=message?.tool_calls;
  if (!Array.isArray(calls)||calls.length!==1||calls[0].function?.name!=='reserve_fixture') return null;
  try {
    const v=JSON.parse(calls[0].function.arguments);
    if(Object.keys(v).length===2&&v.item==='fictional-larch'&&Number.isInteger(v.quantity)&&v.quantity>=1&&v.quantity<=5) return v;
  } catch {}
  return null;
}

export async function decide(url,quantity,signal) {
  assert.match(url,/^http:\/\/127\.0\.0\.1:[0-9]{2,5}$/);
  const request={model:'qwen-local',temperature:0,seed:69251,max_tokens:128,tool_choice:'auto',
    messages:[{role:'system',content:'You operate a synthetic reservation system. Make the requested change by calling the tool once, with the exact item and quantity. Do not just describe the operation.'},
      {role:'user',content:`Reserve ${quantity} units of fictional-larch.`}],
    tools:[{type:'function',function:{name:'reserve_fixture',description:'Reserve an item in this synthetic fixture',parameters:schema}}]};
  const response=await fetch(url+'/v1/chat/completions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request),signal});
  if(!response.ok) return {request,status:response.status,selected:null};
  const body=await response.json();
  return {request,status:response.status,body,selected:proposal(body.choices?.[0]?.message)};
}
