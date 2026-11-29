// Verifies source on Etherscan, then performs a real checkpoint and replay.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const hre=require('hardhat');
const {Chain}=require('../server/evm.cjs');
const root=path.join(__dirname,'..');
try{process.loadEnvFile(path.join(root,'.env'));}catch(e){if(e.code!=='ENOENT')throw e;}
(async()=>{
 if((process.env.EVM_NETWORK||'sepolia')!=='sepolia')throw Error('Verification is Sepolia-only.');
 const chain=new Chain(process.env);if(!chain.ready)throw Error('Configure the Sepolia contract, relayer key and wallet master key in .env.');
 const deploymentPath=path.join(root,'.deployments/sepolia.json');
 const deployment=fs.existsSync(deploymentPath)?JSON.parse(fs.readFileSync(deploymentPath,'utf8')):null;
 const admin=process.env.EVM_ADMIN_ADDRESS||deployment?.admin;
 if(!admin)throw Error('Provide EVM_ADMIN_ADDRESS or retain .deployments/sepolia.json for source verification.');
 const address=chain.publicConfig().contractAddress;
 const artifact=await hre.artifacts.readArtifact('SolomonIslandEconomy');
 const code=await hre.ethers.provider.getCode(address,'finalized');
 if(code==='0x')throw Error('No contract bytecode exists at EVM_CONTRACT_ADDRESS.');
 if(code.toLowerCase()!==artifact.deployedBytecode.toLowerCase())throw Error('Deployed bytecode differs from the local Hardhat build.');
 try{await hre.run('verify:verify',{address,constructorArguments:[admin,chain.relayerAddress]});}
 catch(error){if(!/already\s+(?:been\s+)?verified/i.test(error.message))throw error;}
 const worldId='verification-'+Date.now()+'-'+crypto.randomUUID();
 const wallet=chain.wallet(worldId),payload={world_id:worldId,revision:1,changes:[{account_id:wallet,token_id:1,delta:'1'}],licence_owner:null};
 const transactionHash=await chain.settle(payload);
 if(!transactionHash)throw Error('Verification checkpoint was already applied; no new receipt was produced.');
 if(await chain.view('balanceOf',{account_id:wallet,token_id:'timber'})!=='1')throw Error('Final Sepolia balance did not match the settlement.');
 if(await chain.settle(payload)!==null)throw Error('Replaying the checkpoint did not return an idempotent no-op.');
 const record={network:'sepolia',chainId:11155111,contractAddress:address,transactionHash,replayNoOp:true,worldId,owner:wallet,item:'timber',balance:'1',sourceVerified:true,verifiedAt:new Date().toISOString()};
 fs.mkdirSync(path.join(root,'.deployments'),{recursive:true});
 fs.writeFileSync(path.join(root,'.deployments/sepolia-verification.json'),JSON.stringify(record,null,2)+'\n');
 if(deployment){deployment.sourceVerified=true;fs.writeFileSync(deploymentPath,JSON.stringify(deployment,null,2)+'\n');}
 console.log('Verified source, bytecode, settlement and replay on Sepolia:',transactionHash);
 console.log('Receipt: https://sepolia.etherscan.io/tx/'+transactionHash);
})().catch(e=>{console.error(e.message);process.exitCode=1;});
