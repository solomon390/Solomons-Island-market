'use strict';
const crypto=require('node:crypto');
const {ethers}=require('ethers');
const ITEMS=['cash','timber','furniture','ore','gold','maize','cassava','milk'];
const ACTORS=['player','ts','ow','post','crew','port','mine','farm','market','lender','jobdesk','customerdesk'];
const CHAIN_ID=11155111;
const ZERO_ADDRESS='0x0000000000000000000000000000000000000000';
const privateKey=value=>/^(?:0x)?[a-f0-9]{64}$/i.test(value||'');
const normalizedKey=value=>value.startsWith('0x')?value:'0x'+value;
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
class Chain {
  constructor(env){
    this.env=env;this.network=env.EVM_NETWORK||'sepolia';
    if(this.network!=='sepolia')throw new Error('The settlement service is Sepolia-only.');
    if(env.EVM_CONTRACT_ADDRESS&&(!ethers.isAddress(env.EVM_CONTRACT_ADDRESS)||env.EVM_CONTRACT_ADDRESS===ZERO_ADDRESS))throw new Error('Use a valid EVM_CONTRACT_ADDRESS.');
    this.ready=Boolean(env.EVM_CONTRACT_ADDRESS&&privateKey(env.EVM_RELAYER_PRIVATE_KEY)&&/^[a-f0-9]{64}$/i.test(env.EVM_WALLET_MASTER_KEY||''));
    this.relayerAddress=privateKey(env.EVM_RELAYER_PRIVATE_KEY)?new ethers.Wallet(normalizedKey(env.EVM_RELAYER_PRIVATE_KEY)).address:null;
    this.confirmations=Math.max(1,Math.min(12,Number(env.EVM_CONFIRMATIONS)||1));
    this.confirmationTimeout=Math.max(1000,Number(env.EVM_CONFIRMATION_TIMEOUT_MS)||120000);
  }
  wallet(user,actor='player'){
    if(!this.ready)throw new Error('Sepolia credentials are not configured.');
    const seed=crypto.createHmac('sha256',Buffer.from(this.env.EVM_WALLET_MASTER_KEY,'hex')).update(`aftermarket:evm:v1:${user}:${actor}`).digest('hex');
    return new ethers.Wallet('0x'+seed).address;
  }
  balances(user,G){
    const balances={};
    for(const actor of ACTORS){const business=G.Eco[actor],id=this.wallet(user,actor);for(const item of ITEMS)balances[`${id}/${item}`]=String(item==='cash'?business?.cash||0:business?.inv[item]||0);}
    return balances;
  }
  payload(user,G,prior={}){
    const balances=this.balances(user,G),changes=[];
    for(const [key,value] of Object.entries(balances)){
      const delta=BigInt(value)-BigInt(prior[key]||0);
      if(delta!==0n){const split=key.lastIndexOf('/'),account_id=key.slice(0,split),item=key.slice(split+1);changes.push({account_id,token_id:ITEMS.indexOf(item),delta:String(delta)});}
    }
    const licence=Boolean(G.Eco.post.owner&&!prior.$licence);if(G.Eco.post.owner)balances.$licence='1';
    return {balances,payload:changes.length||licence?{world_id:user,changes,licence_owner:licence?this.wallet(user):null}:null};
  }
  interface(){
    this._interface||=new ethers.Interface(require('../artifacts/contracts/SolomonIslandEconomy.sol/SolomonIslandEconomy.json').abi);
    return this._interface;
  }
  router(){this.rpcRouter||=require('./rpc-router.cjs').createRouter(this.env);return this.rpcRouter;}
  async account(){
    if(!this.ready)throw new Error('Sepolia credentials are missing.');
    if(!this.client)this.client=new ethers.Wallet(normalizedKey(this.env.EVM_RELAYER_PRIVATE_KEY));
    return this.client;
  }
  licenceToken(worldId){return BigInt(ethers.solidityPackedKeccak256(['string','string'],['trading-post:',worldId]));}
  tokenId(value){if(typeof value==='number'||typeof value==='bigint')return BigInt(value);const text=String(value);if(/^\d+$/.test(text))return BigInt(text);const index=ITEMS.indexOf(text);return index>=0?BigInt(index):text.startsWith('trading-post:')?this.licenceToken(text.slice(13)):(()=>{throw new Error('Unknown economy token.');})();}
  async view(method,args={}){
    let parameters=[],types=[];
    if(method==='mt_batch_balance_of'||method==='balanceOfBatch'){
      const ids=args.token_ids||args.tokenIds,account=args.account_id||args.account;parameters=[Array(ids.length).fill(account),ids.map(id=>this.tokenId(id))];types=['address[]','uint256[]'];method='balanceOfBatch';
    }else if(method==='worldRevision'||method==='businessOwner'||method==='licenceTokenId'){
      parameters=[args.world_id||args.worldId];types=['string'];
    }else if(method==='balanceOf'){
      parameters=[args.account_id||args.account,this.tokenId(args.token_id??args.tokenId)];types=['address','uint256'];
    }else if(method==='totalSupply'){
      parameters=[this.tokenId(args.token_id??args.tokenId)];types=['uint256'];
    }else if(method==='hasRole'){
      parameters=[args.role,args.account];types=['bytes32','address'];
    }else if(method==='SETTLER_ROLE'||method==='DEFAULT_ADMIN_ROLE'){
      types=[];
    }else if(method==='walletWorld'){
      parameters=[args.account];types=['address'];
    }else throw new Error('Unsupported contract view.');
    const data=this.interface().encodeFunctionData(method,parameters);
    const encoded=await this.router().call('eth_call',[{to:this.env.EVM_CONTRACT_ADDRESS,data},'latest']);
    const decoded=this.interface().decodeFunctionResult(method,encoded);
    const convert=value=>typeof value==='bigint'?String(value):value instanceof Array?Array.from(value,convert):value;
    const result=convert(decoded);
    return result.length===1?result[0]:result;
  }
  async settle(payload){
    if(!payload||typeof payload.world_id!=='string'||!Number.isSafeInteger(Number(payload.revision))||Number(payload.revision)<1)throw new Error('Invalid settlement checkpoint.');
    const worldId=payload.world_id,revision=BigInt(payload.revision),changes=payload.changes||[];
    if(!Array.isArray(changes)||changes.length>100)throw new Error('Invalid settlement changes.');
    const current=BigInt(await this.view('worldRevision',{world_id:worldId}));if(current>=revision)return null;
    const converted=changes.map(change=>{
      if(!ethers.isAddress(change.account_id)||!Number.isInteger(change.token_id)||change.token_id<0||change.token_id>=ITEMS.length)throw new Error('Invalid settlement change.');
      return {account:ethers.getAddress(change.account_id),tokenId:change.token_id,delta:BigInt(change.delta)};
    });
    const licenceOwner=payload.licence_owner?ethers.getAddress(payload.licence_owner):ZERO_ADDRESS;
    const data=this.interface().encodeFunctionData('settleWorld',[worldId,revision,converted,licenceOwner]),account=await this.account(),router=this.router();
    const transaction={to:ethers.getAddress(this.env.EVM_CONTRACT_ADDRESS),data,from:account.address};
    let estimate;
    try{estimate=BigInt(await router.call('eth_estimateGas',[transaction,'latest']));}
    catch(error){throw new Error('Sepolia checkpoint rejected gas estimation. '+error.message);}
    const nonce=Number(BigInt(await router.call('eth_getTransactionCount',[account.address,'pending'])));
    const block=await router.call('eth_getBlockByNumber',['latest',false]);
    const priority=BigInt(await router.call('eth_maxPriorityFeePerGas',[]));
    const baseFee=block.baseFeePerGas?BigInt(block.baseFeePerGas):BigInt(await router.call('eth_gasPrice',[]));
    const gasLimit=estimate*120n/100n+5000n;
    const signed=await account.signTransaction({type:2,chainId:CHAIN_ID,nonce,to:transaction.to,data,value:0n,gasLimit,maxPriorityFeePerGas:priority,maxFeePerGas:baseFee*2n+priority});
    const hash=await router.call('eth_sendRawTransaction',[signed]);
    const receipt=await this.waitForReceipt(hash);
    if(receipt.status!=='0x1')throw new Error('Sepolia settlement transaction reverted.');
    let applied=false;
    for(const log of receipt.logs||[]){
      if(log.address?.toLowerCase()!==transaction.to.toLowerCase())continue;
      try{const event=this.interface().parseLog({topics:log.topics,data:log.data});if(event?.name==='WorldSettled'&&event.args.worldId===worldId&&event.args.revision===revision){applied=true;break;}}catch{/* unrelated contract log */}
    }
    return applied?hash:null;
  }
  async waitForReceipt(hash){
    const deadline=Date.now()+this.confirmationTimeout;
    for(;;){
      const receipt=await this.router().call('eth_getTransactionReceipt',[hash]);
      if(receipt){
        const latest=BigInt(await this.router().call('eth_getBlockByNumber',['latest',false]).then(block=>block.number));
        if(latest-BigInt(receipt.blockNumber)+1n>=BigInt(this.confirmations))return receipt;
      }
      if(Date.now()>=deadline)throw Object.assign(new Error('Timed out waiting for Sepolia settlement confirmations.'),{retryable:true});
      await delay(Math.min(1500,Math.max(1,deadline-Date.now())));
    }
  }
  publicConfig(){
    return {network:this.network,chainId:CHAIN_ID,configured:this.ready,contractId:this.env.EVM_CONTRACT_ADDRESS?ethers.getAddress(this.env.EVM_CONTRACT_ADDRESS):null,contractAddress:this.env.EVM_CONTRACT_ADDRESS?ethers.getAddress(this.env.EVM_CONTRACT_ADDRESS):null,relayerAddress:this.relayerAddress,signerId:this.relayerAddress,settlement:true,rpcFallbackConfigured:Boolean(this.env.EVM_FALLBACK_RPC_URL),explorerUrl:'https://sepolia.etherscan.io'};
  }
}
module.exports={Chain,ITEMS,ACTORS,CHAIN_ID};
