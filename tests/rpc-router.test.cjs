const {test}=require('node:test'),assert=require('node:assert/strict');
const {RpcRouter,endpoints}=require('../server/rpc-router.cjs');
const primary='https://primary.example.invalid',fallback='https://fallback.example.invalid/private-token';
const ok=result=>({ok:true,status:200,json:async()=>({jsonrpc:'2.0',result})});
test('read RPC fails over, verifies Sepolia and avoids retrying an unhealthy primary immediately',async()=>{
 const calls=[];let now=100;
 const router=new RpcRouter([primary,fallback],{now:()=>now,fetchImpl:async(url,init)=>{const {method}=JSON.parse(init.body);calls.push({url,method});if(url===primary)throw Error('Secret URL '+url);return ok(method==='eth_chainId'?'0xaa36a7':'0x7b');}});
 assert.equal(await router.call('eth_blockNumber',[]),'0x7b');assert.equal(router.diagnostics.activeProvider,'fallback');
 await router.call('eth_blockNumber',[]);assert.equal(calls.filter(c=>c.url===primary).length,1);assert.equal(calls.filter(c=>c.url===fallback&&c.method==='eth_chainId').length,1);
 now+=31000;await router.call('eth_blockNumber',[]);assert.equal(calls.filter(c=>c.url===primary).length,2);
});
test('a mismatched provider never receives the contract query or signed transaction',async()=>{
 const calls=[];const router=new RpcRouter([primary,fallback],{fetchImpl:async(url,init)=>{const {method}=JSON.parse(init.body);calls.push({url,method});return ok(method==='eth_chainId'?(url===primary?'0x1':'0xaa36a7'):'0xhash');}});
 await router.call('eth_sendRawTransaction',['0xsigned']);assert.deepEqual(calls.filter(c=>c.url===primary).map(c=>c.method),['eth_chainId']);
});
test('transport retry submits the exact same signed bytes, and errors do not reveal endpoint credentials',async()=>{
 const submitted=[];const router=new RpcRouter([primary,fallback],{fetchImpl:async(url,init)=>{const body=JSON.parse(init.body);if(body.method==='eth_chainId')return ok('0xaa36a7');submitted.push(body.params);if(url===primary)throw Error('private-token');return ok('0xhash');}});
 const params=['0xsigned'];await router.call('eth_sendRawTransaction',params);assert.deepEqual(submitted,[params,params]);
 const broken=new RpcRouter([fallback],{fetchImpl:async()=>{throw Error(fallback);}});await assert.rejects(broken.call('eth_call',[]),e=>!e.message.includes('private-token')&&!e.message.includes(fallback));
});
test('deterministic nonce errors stay typed, do not switch providers and sanitize upstream bodies',async()=>{
 const calls=[];const router=new RpcRouter([primary,fallback],{fetchImpl:async(url,init)=>{const {method}=JSON.parse(init.body);calls.push(url);if(method==='eth_chainId')return ok('0xaa36a7');return{ok:true,json:async()=>({error:{code:-32000,message:'nonce too low private-token'}})};}});
 await assert.rejects(router.call('eth_sendRawTransaction',[]),e=>e.type==='InvalidNonce'&&!e.message.includes('private-token'));assert.ok(calls.every(u=>u===primary));
});
test('endpoint selection supports private fallback URLs without exposing them in diagnostics',()=>{
 const urls=endpoints({SEPOLIA_RPC_URL:primary,EVM_FALLBACK_RPC_URL:fallback});assert.deepEqual(urls,[primary,fallback]);const router=new RpcRouter(urls);assert.equal(JSON.stringify(router.diagnostics).includes('private-token'),false);
});
