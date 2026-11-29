'use strict';
const path=require('node:path');
try{process.loadEnvFile(path.join(__dirname,'../.env'));}catch(e){if(e.code!=='ENOENT')throw e;}
const {Store}=require('../server/store.cjs'),{Chain}=require('../server/evm.cjs'),{drain}=require('../server/settlement.cjs');
(async()=>{
 if((process.env.EVM_NETWORK||'sepolia')!=='sepolia'||process.env.EVM_SETTLEMENT_ENABLED!=='true')throw Error('Recovery is Sepolia-only and requires the operator environment.');
 const chain=new Chain(process.env),store=new Store(process.env);
 try{
  if(!chain.ready||!store.ready)throw Error('Operator database/relayer configuration is missing.');
  if(await chain.router().call('eth_chainId')!=='0xaa36a7')throw Error('RPC must be Ethereum Sepolia.');
  const count=await drain({store,chain,maxJobs:250,timeBudget:600000,onConfirmed:({id,hash})=>console.log('Checkpoint '+id+': '+(hash?'https://sepolia.etherscan.io/tx/'+hash:'already applied; original receipt preserved'))});
  console.log('Confirmed '+count+' checkpoints. Pending head: '+Boolean(await store.pending()));
 }finally{await store.close();}
})().catch(e=>{console.error('Sepolia recovery failed: '+e.message);process.exitCode=1;});
