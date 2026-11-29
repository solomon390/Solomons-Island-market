'use strict';
const DEFAULT_RPC='https://ethereum-sepolia-rpc.publicnode.com';
const SEPOLIA_CHAIN_ID='0xaa36a7';
function endpoints(env=process.env,primary){return [...new Set([primary||env.SEPOLIA_RPC_URL||env.EVM_RPC_URL||DEFAULT_RPC,env.EVM_FALLBACK_RPC_URL].filter(Boolean))];}
// Credential-bearing URLs and upstream response bodies never enter public errors.
// Retries reuse identical JSON-RPC parameters, including signed transaction bytes.
class RpcRouter {
 constructor(urls,{fetchImpl=globalThis.fetch,timeoutMs=10000,now=Date.now}={}){
  if(!urls.length)throw new Error('At least one Sepolia RPC endpoint is required.');
  this.urls=urls;this.fetch=fetchImpl;this.timeoutMs=timeoutMs;this.now=now;this.checked=new Map();this.failedUntil=new Map();this.diagnostics={activeProvider:null,failovers:0};
 }
 async request(url,method,params){
  let response,data;
  try{response=await this.fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:'aftermarket-rpc',method,params}),signal:AbortSignal.timeout(this.timeoutMs)});}
  catch{throw Object.assign(new Error('Sepolia RPC transport unavailable.'),{retryable:true});}
  if(!response.ok)throw Object.assign(new Error('Sepolia RPC returned HTTP '+response.status+'.'),{retryable:true});
  try{data=await response.json();}catch{throw Object.assign(new Error('Sepolia RPC returned an invalid response.'),{retryable:true});}
  if(data.error){
   const text=JSON.stringify(data.error);
   if(/nonce too low|invalid nonce|replacement transaction underpriced/i.test(text))throw Object.assign(new Error('Invalid nonce returned by Sepolia RPC.'),{type:'InvalidNonce'});
   const retryable=/TIMEOUT|UNAVAILABLE|NOT_SYNCED|TOO_MANY_REQUESTS|RATE.LIMIT|INTERNAL.ERROR/i.test(text)||[-429,-32603,-32005].includes(data.error.code);
   throw Object.assign(new Error('Sepolia RPC rejected '+method+'.'),{retryable});
  }
  if(!Object.hasOwn(data,'result'))throw Object.assign(new Error('Sepolia RPC response has no result.'),{retryable:true});
  return data.result;
 }
 async call(method,params=[]){
  const ready=this.urls.filter(url=>(this.failedUntil.get(url)||0)<=this.now());const candidates=ready.length?ready:this.urls;
  for(const url of candidates){
   try{
    if((this.checked.get(url)||0)<=this.now()){
     const chainId=await this.request(url,'eth_chainId',[]);
     if(chainId!==SEPOLIA_CHAIN_ID)throw Object.assign(new Error('RPC network mismatch: Sepolia required.'),{networkMismatch:true});
     this.checked.set(url,this.now()+60000);
    }
    const result=await this.request(url,method,params);
    this.failedUntil.delete(url);this.diagnostics.activeProvider=this.urls.indexOf(url)===0?'primary':'fallback';return result;
   }catch(error){
    if(!error.retryable&&!error.networkMismatch)throw error;
    this.failedUntil.set(url,this.now()+30000);this.checked.delete(url);this.diagnostics.failovers++;
   }
  }
  throw new Error('Sepolia RPC providers unavailable. Check server RPC configuration.');
 }
}
function createRouter(env=process.env,primary,options){return new RpcRouter(endpoints(env,primary),options);}
module.exports={RpcRouter,endpoints,createRouter,DEFAULT_RPC,SEPOLIA_CHAIN_ID};
