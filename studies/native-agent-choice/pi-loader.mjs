import {createRequire} from 'node:module';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const versions={'@anthropic-ai/sdk':'0.129.0','@earendil-works/pi-ai':'1.8.0','@earendil-works/pi-agent-core':'1.8.0'};

export function loadLibraries(root) {
  assert(root&&resolve(root)===root,'use the absolute installed node_modules');
  const require=createRequire(join(root,'observable-lab.cjs'));
  return Promise.all(Object.entries(versions).map(([name,version])=>{
    const pkg=require(join(root,name,'package.json'));
    assert.equal(pkg.version,version);
    const entry=pkg.exports['.'].import??pkg.exports['.'].default;
    return import(pathToFileURL(join(root,name,entry)).href);
  }));
}
