'use strict';
// One-time maintenance cutover. Stop every game worker before running this command.
const fs=require('node:fs'),path=require('node:path');
const {ethers}=require('ethers');
const root=path.join(__dirname,'..');
try{process.loadEnvFile(path.join(root,'.env'));}catch(e){if(e.code!=='ENOENT')throw e;}
const {Store}=require('../server/store.cjs'),{Chain,ITEMS,ACTORS}=require('../server/evm.cjs');
const {world}=require('../server/world.cjs'),State=require('../shared/state.js'),{drain}=require('../server/settlement.cjs');

function isEvmPayload(payload){
 if(!payload||!Array.isArray(payload.changes)||!payload.changes.length&&!payload.licence_owner)return false;
 return payload.changes.every(change=>ethers.isAddress(change.account_id)&&Number.isInteger(change.token_id)&&change.token_id>=0&&change.token_id<ITEMS.length)&&(!payload.licence_owner||ethers.isAddress(payload.licence_owner));
}
function writeJson(file,value){fs.writeFileSync(file,JSON.stringify(value,null,2)+'\n',{mode:0o600});}
async function auditWorld(store,chain,userId,expectedRevision){
 const saved=await store.load(userId);if(!saved)throw Error('Save disappeared during migration: '+userId);
 if(saved.snapshot.chainNetwork!=='sepolia')throw Error('Save is not marked for Sepolia: '+userId);
 const game=world(saved.snapshot),expected=chain.balances(userId,game);
 for(const [key,value]of Object.entries(expected))if(String(saved.chain_balances[key]??'0')!==value)throw Error('Supabase balance reconstruction differs for '+userId+' '+key);
 const actualRevision=BigInt(await chain.view('worldRevision',{world_id:userId}));
 if(expectedRevision!==null&&actualRevision!==BigInt(expectedRevision))throw Error('Revision mismatch for '+userId+': expected '+expectedRevision+', got '+actualRevision);
 if(actualRevision>BigInt(saved.revision))throw Error('Contract revision exceeds the Supabase save for '+userId);
 const balances={};
 for(const actor of ACTORS){
  const account=chain.wallet(userId,actor),values=await chain.view('balanceOfBatch',{account_id:account,token_ids:ITEMS});
  for(let i=0;i<ITEMS.length;i++){
   const key=account+'/'+ITEMS[i],wanted=BigInt(expected[key]||0),actual=BigInt(values[i]);
   if(actual!==wanted)throw Error('On-chain balance mismatch for '+userId+' '+actor+' '+ITEMS[i]+': expected '+wanted+', got '+actual);
   balances[key]=String(actual);
  }
 }
 const licence=await chain.view('balanceOf',{account_id:chain.wallet(userId),token_id:'trading-post:'+userId});
 if(BigInt(licence)!==BigInt(saved.chain_balances.$licence?1:0))throw Error('Trading Post licence mismatch for '+userId);
 return {userId,saveRevision:Number(saved.revision),worldRevision:String(actualRevision),balances,licence};
}
async function migrate(){
 if(!process.argv.includes('--confirm-worker-stopped'))throw Error('Stop every live game worker, then rerun with --confirm-worker-stopped.');
 if(process.env.GAME_MODE!=='connected'||(process.env.EVM_NETWORK||'sepolia')!=='sepolia'||process.env.EVM_SETTLEMENT_ENABLED!=='true')throw Error('Migration requires connected Sepolia settlement.');
 const chain=new Chain(process.env);let store;
 try{
  store=new Store(process.env);
  if(!chain.ready||!store.ready)throw Error('Operator database and Sepolia relayer configuration are missing.');
  const verificationPath=path.join(root,'.deployments/sepolia-verification.json');
  if(!fs.existsSync(verificationPath))throw Error('Run npm run contract:verify successfully before migrating saves.');
  const verification=JSON.parse(fs.readFileSync(verificationPath,'utf8'));
  if(!verification.sourceVerified||!verification.replayNoOp||verification.network!=='sepolia'||verification.chainId!==11155111||verification.contractAddress?.toLowerCase()!==chain.publicConfig().contractAddress.toLowerCase())throw Error('The deployed contract must match the successful source/settlement verification.');
  const settlerRole=await chain.view('SETTLER_ROLE');
  if(await chain.view('hasRole',{role:settlerRole,account:chain.relayerAddress})!==true)throw Error('The configured relayer lacks SETTLER_ROLE.');
  const balance=BigInt(await chain.router().call('eth_getBalance',[chain.relayerAddress,'latest']));if(balance===0n)throw Error('Fund the relayer with Sepolia ETH before migration.');
  const saves=await store.allSaves(),outbox=await store.allOutbox(),stamp=new Date().toISOString().replace(/[:.]/g,'-'),backupDir=path.join(root,'.local/sepolia-migration',stamp);
  fs.mkdirSync(backupDir,{recursive:true});
  writeJson(path.join(backupDir,'game_saves.json'),saves);writeJson(path.join(backupDir,'chain_outbox.json'),outbox);
  writeJson(path.join(backupDir,'configuration.json'),{network:'sepolia',chainId:11155111,chain:chain.publicConfig(),saveCount:saves.length,outboxCount:outbox.length,backedUpAt:new Date().toISOString()});
  const legacy=outbox.filter(job=>job.status==='pending'&&!isEvmPayload(job.payload));
  const archived=await store.archivePending(legacy.map(job=>job.id));if(archived!==legacy.length)throw Error('Pending-job archive raced with another writer. Stop all workers and rerun.');
  console.log('Backup complete: '+backupDir+'; archived '+archived+' legacy pending checkpoints.');
  const settle=async()=>drain({store,chain,maxJobs:Math.max(1000,saves.length*2+outbox.length),timeBudget:Number(process.env.MIGRATION_TIME_BUDGET_MS)||600000,onConfirmed:({id,hash})=>console.log('Checkpoint '+id+': '+(hash||'already applied'))});
  await settle();if(await store.pending())throw Error('Existing EVM settlement drain is incomplete. Rerun the same command to resume; do not reopen gameplay.');
  const expectedRevisions=new Map(),migrated=[];
  for(const saved of saves){
   const userId=saved.user_id,wallet=chain.wallet(userId);
   if(saved.snapshot.chainNetwork==='sepolia'){
    if(saved.wallet_id.toLowerCase()!==wallet.toLowerCase())throw Error('Saved Sepolia wallet does not match the master key for '+userId);
    const latest=(await store.history(userId)).find(row=>row.status==='confirmed');expectedRevisions.set(userId,latest?.revision??null);continue;
   }
   const game=world(saved.snapshot),generated=chain.payload(userId,game,{});
   if(generated.payload&&generated.payload.changes.length>100)throw Error('Full-state checkpoint exceeds the contract change limit for '+userId);
   const snapshot=State.capture(game,true);snapshot.commands=saved.snapshot.commands||[];snapshot.wallTimestamp=saved.snapshot.wallTimestamp||Date.now();snapshot.economicRemainder=game.elapsedRemainder||0;snapshot.ruleClock=game.ruleClock||0;snapshot.chainNetwork='sepolia';
   const revision=await store.save(userId,saved.revision,snapshot,generated.balances,wallet,generated.payload);
   expectedRevisions.set(userId,generated.payload?revision:null);migrated.push({userId,revision,changes:generated.payload?.changes.length||0,licence:Boolean(generated.payload?.licence_owner)});
   console.log((generated.payload?'Enqueued full Sepolia state for ':'Marked empty Sepolia state for ')+userId+' at revision '+revision+'.');
  }
  writeJson(path.join(backupDir,'enqueued.json'),migrated);
  await settle();if(await store.pending())throw Error('Settlement drain is incomplete. Rerun the same command to resume; do not reopen gameplay.');
  const audit=[];for(const saved of saves)audit.push(await auditWorld(store,chain,saved.user_id,expectedRevisions.get(saved.user_id)??null));
  writeJson(path.join(backupDir,'audit.json'),{network:'sepolia',contractAddress:chain.publicConfig().contractAddress,auditedAt:new Date().toISOString(),worlds:audit});
  console.log('Migration audited '+audit.length+' worlds. Keep the worker stopped until the new server configuration is deployed.');
 }finally{if(store)await store.close();}
}
if(require.main===module)migrate().catch(error=>{console.error('Sepolia migration failed: '+error.message);process.exitCode=1;});
module.exports={isEvmPayload};
