// Public, read-only ERC-1155 inspection. No signer or wallet extension needed.
const path=require('node:path');
const {ethers}=require('ethers');
const {Chain,ITEMS}=require('../server/evm.cjs');
try{process.loadEnvFile(path.join(__dirname,'../.env'));}catch(e){if(e.code!=='ENOENT')throw e;}
(async()=>{
 if((process.env.EVM_NETWORK||'sepolia')!=='sepolia')throw Error('This inspector is Sepolia-only.');
 const account=process.argv[2],worldId=process.argv[3];
 if(!ethers.isAddress(account))throw Error('Usage: npm run sepolia:items -- <managed EVM address> [world ID]');
 if(worldId&&(!Buffer.byteLength(worldId)||Buffer.byteLength(worldId)>64))throw Error('World ID must contain 1-64 UTF-8 bytes.');
 const chain=new Chain(process.env);if(!process.env.EVM_CONTRACT_ADDRESS)throw Error('Configure EVM_CONTRACT_ADDRESS.');
 const tokenIds=[...ITEMS];if(worldId)tokenIds.push('trading-post:'+worldId);
 const values=await chain.view('balanceOfBatch',{account_id:account,token_ids:tokenIds});
 console.log(JSON.stringify({network:'sepolia',chainId:11155111,contract:chain.publicConfig().contractAddress,owner:ethers.getAddress(account),balances:Object.fromEntries(tokenIds.map((id,i)=>[id,values[i]])),units:'cash: game cents, non-redeemable; gold: milligrams; other items: whole units'},null,2));
})().catch(error=>{console.error(error.message);process.exitCode=1;});
