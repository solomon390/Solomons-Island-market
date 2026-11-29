const {test}=require('node:test');
const assert=require('node:assert/strict');
const {ethers}=require('ethers');
const {Chain,ITEMS}=require('../server/evm.cjs');
const {world}=require('../server/world.cjs');
const {isEvmPayload}=require('../scripts/migrate-sepolia.cjs');
const env=()=>({
  EVM_NETWORK:'sepolia',
  EVM_CONTRACT_ADDRESS:'0x1000000000000000000000000000000000000000',
  EVM_RELAYER_PRIVATE_KEY:'0x'+'1'.repeat(64),
  EVM_WALLET_MASTER_KEY:'a'.repeat(64),
  EVM_CONFIRMATIONS:'1'
});
const payloadFor=chain=>({world_id:'verification-world',revision:1,changes:[{account_id:chain.wallet('verification-world'),token_id:1,delta:'2'}],licence_owner:null});

test('managed EVM addresses are stable, actor-specific and never expose derived keys',()=>{
  const chain=new Chain(env()),player=chain.wallet('alice'),merchant=chain.wallet('alice','ts');
  assert.match(player,/^0x[a-fA-F0-9]{40}$/);assert.equal(player,chain.wallet('alice'));assert.notEqual(player,merchant);
  assert.notEqual(new Chain({...env(),EVM_WALLET_MASTER_KEY:'b'.repeat(64)}).wallet('alice'),player);
  assert.ok(ethers.isAddress(player));
});
test('payload conversion preserves integer units and uses token IDs 0 through 7',()=>{
  const chain=new Chain(env()),game=world(),result=chain.payload('island',game,{});
  assert.ok(result.payload.changes.length<=100);
  for(const change of result.payload.changes){assert.ok(Number.isInteger(change.token_id));assert.ok(change.token_id>=0&&change.token_id<ITEMS.length);assert.ok(ethers.isAddress(change.account_id));assert.equal(typeof change.delta,'string');}
  const replay=chain.payload('island',game,result.balances);assert.equal(replay.payload,null);
  game.Eco.post.owner=true;const licence=chain.payload('island',game,result.balances);assert.equal(licence.payload.licence_owner,chain.wallet('island'));assert.equal(licence.balances.$licence,'1');
});
test('only Sepolia is accepted',()=>{assert.throws(()=>new Chain({EVM_NETWORK:'mainnet'}),/Sepolia-only/);});
test('settlement returns the applied hash only after a successful WorldSettled receipt',async()=>{
  const chain=new Chain(env()),payload=payloadFor(chain),hash='0x'+'ab'.repeat(32);chain.view=async()=> '0';
  const event=chain.interface().encodeEventLog(chain.interface().getEvent('WorldSettled'),[ethers.keccak256(ethers.toUtf8Bytes(payload.world_id)),payload.world_id,1]);
  const sent=[];chain.rpcRouter={call:async(method,params)=>{
    if(method==='eth_estimateGas')return '0x10000';if(method==='eth_getTransactionCount')return '0x0';
    if(method==='eth_getBlockByNumber')return {number:'0x10',baseFeePerGas:'0x10'};if(method==='eth_maxPriorityFeePerGas')return '0x2';
    if(method==='eth_sendRawTransaction'){sent.push(params[0]);return hash;}throw new Error('Unexpected '+method);
  }};
  chain.waitForReceipt=async()=>({status:'0x1',logs:[{address:env().EVM_CONTRACT_ADDRESS,topics:event.topics,data:event.data}]});
  assert.equal(await chain.settle(payload),hash);assert.equal(sent.length,1);assert.ok(ethers.isHexString(sent[0]));
});
test('revision prechecks and no-event receipts return an idempotent null',async()=>{
  const chain=new Chain(env()),payload=payloadFor(chain);chain.view=async()=> '1';assert.equal(await chain.settle(payload),null);
  chain.view=async()=> '0';chain.rpcRouter={call:async method=>method==='eth_estimateGas'?'0x10000':method==='eth_getTransactionCount'?'0x0':method==='eth_getBlockByNumber'?{number:'0x1',baseFeePerGas:'0x1'}:method==='eth_maxPriorityFeePerGas'?'0x1':'0x'+'cd'.repeat(32)};
  chain.waitForReceipt=async()=>({status:'0x1',logs:[]});assert.equal(await chain.settle(payload),null);
});
test('reverted receipts and RPC failures never claim confirmation',async()=>{
  const chain=new Chain(env()),payload=payloadFor(chain);chain.view=async()=> '0';
  chain.rpcRouter={call:async()=>{throw new Error('RPC unavailable');}};await assert.rejects(chain.settle(payload),/RPC unavailable/);
  chain.rpcRouter={call:async method=>method==='eth_estimateGas'?'0x10000':method==='eth_getTransactionCount'?'0x0':method==='eth_getBlockByNumber'?{number:'0x1',baseFeePerGas:'0x1'}:method==='eth_maxPriorityFeePerGas'?'0x1':'0x'+'ef'.repeat(32)};
  chain.waitForReceipt=async()=>({status:'0x0',logs:[]});await assert.rejects(chain.settle(payload),/reverted/);
});
test('save migration recognizes EVM checkpoints and archives legacy payloads',()=>{
  const chain=new Chain(env()),payload=payloadFor(chain);
  assert.equal(isEvmPayload(payload),true);
  assert.equal(isEvmPayload({...payload,changes:[],licence_owner:chain.wallet('verification-world')}),true);
  assert.equal(isEvmPayload({...payload,changes:[{account_id:'alice.testnet',token_id:'cash',delta:'2'}]}),false);
  assert.equal(isEvmPayload({...payload,changes:[{account_id:chain.wallet('verification-world'),token_id:8,delta:'2'}]}),false);
  assert.equal(isEvmPayload(null),false);
});
