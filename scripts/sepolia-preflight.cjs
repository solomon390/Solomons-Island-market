// Read-only diagnostics. No signing, deployment or minting.
const fs=require('node:fs'),path=require('node:path');
const {ethers}=require('ethers');
const {Chain}=require('../server/evm.cjs');
const root=path.join(__dirname,'..');try{process.loadEnvFile(path.join(root,'.env'));}catch(e){if(e.code!=='ENOENT')throw e;}
(async()=>{
 const env=process.env,checks=[],network=env.EVM_NETWORK||'sepolia';
 const check=(name,ok,detail)=>checks.push({name,ok:Boolean(ok),detail});
 check('network',network==='sepolia','EVM_NETWORK must be sepolia');
 check('EVM_SETTLEMENT_ENABLED',env.EVM_SETTLEMENT_ENABLED==='true','Must be true for the connected game');
 check('EVM_CONTRACT_ADDRESS',ethers.isAddress(env.EVM_CONTRACT_ADDRESS||'')&&env.EVM_CONTRACT_ADDRESS!==ethers.ZeroAddress,'Valid deployed contract address required');
 check('EVM_RELAYER_PRIVATE_KEY',/^(?:0x)?[a-f0-9]{64}$/i.test(env.EVM_RELAYER_PRIVATE_KEY||''),'Configured value hidden; 32-byte private key required');
 check('EVM_WALLET_MASTER_KEY',/^[a-f0-9]{64}$/i.test(env.EVM_WALLET_MASTER_KEY||''),'Backed-up 32-byte hex key required');
 check('SEPOLIA_RPC_URL',Boolean(env.SEPOLIA_RPC_URL||env.EVM_RPC_URL),'A Sepolia JSON-RPC endpoint is required');
 let chain;
 try{chain=new Chain(env);}catch(error){check('EVM configuration',false,error.message);}
 if(chain&&ethers.isAddress(env.EVM_CONTRACT_ADDRESS||'')){
  try{
   const router=chain.router();check('RPC chain ID',await router.call('eth_chainId')==='0xaa36a7','Endpoint must return 0xaa36a7 (11155111)');
   const code=await router.call('eth_getCode',[env.EVM_CONTRACT_ADDRESS,'finalized']);check('deployed bytecode',code!=='0x','Contract code must exist at the configured address');
   if(code!=='0x'){
    const artifact=require('../artifacts/contracts/SolomonIslandEconomy.sol/SolomonIslandEconomy.json');check('bytecode matches local build',code.toLowerCase()===artifact.deployedBytecode.toLowerCase(),'Compared finalized bytecode with the Hardhat artifact');
   }
   if(chain.relayerAddress){
    const settlerRole=await chain.view('SETTLER_ROLE');check('relayer role',await chain.view('hasRole',{role:settlerRole,account:chain.relayerAddress})===true,'Relayer must have SETTLER_ROLE');
    const balance=BigInt(await router.call('eth_getBalance',[chain.relayerAddress,'latest']));check('relayer Sepolia ETH',balance>0n,ethers.formatEther(balance)+' Sepolia ETH');
   }else check('relayer role and balance',false,'Valid relayer key required');
   const deploymentPath=path.join(root,'.deployments/sepolia.json'),deployment=fs.existsSync(deploymentPath)?JSON.parse(fs.readFileSync(deploymentPath,'utf8')):null,admin=env.EVM_ADMIN_ADDRESS||deployment?.admin;
   if(admin&&ethers.isAddress(admin)){const adminRole=await chain.view('DEFAULT_ADMIN_ROLE');check('admin role',await chain.view('hasRole',{role:adminRole,account:admin})===true,'Configured admin must have DEFAULT_ADMIN_ROLE');}
   else check('admin role configuration',false,'Retain .deployments/sepolia.json or set EVM_ADMIN_ADDRESS');
   const config=chain.publicConfig();check('public chain configuration',config.chainId===11155111&&config.contractAddress===ethers.getAddress(env.EVM_CONTRACT_ADDRESS)&&config.explorerUrl==='https://sepolia.etherscan.io','Chain ID, contract address and explorer must use Sepolia');
   if(env.ETHERSCAN_API_KEY){
    const query=new URLSearchParams({chainid:'11155111',module:'contract',action:'getsourcecode',address:env.EVM_CONTRACT_ADDRESS,apikey:env.ETHERSCAN_API_KEY});
    const response=await fetch('https://api.etherscan.io/v2/api?'+query,{signal:AbortSignal.timeout(15000)}),data=await response.json();
    check('Etherscan verified source',response.ok&&Boolean(data.result?.[0]?.SourceCode),'Run npm run contract:verify with a valid Etherscan API key');
   }else check('Etherscan verified source',false,'Set ETHERSCAN_API_KEY and run npm run contract:verify');
  }catch(error){check('live chain verification',false,error.message);}
 }
 console.log(JSON.stringify({network:'sepolia',chainId:11155111,checks,chainPreflightPassed:checks.every(c=>c.ok),productionStatus:'Read-only Sepolia checks only. Managed EVM custody is used; user key export and external transfer indexing are not offered.'},null,2));
 if(checks.some(c=>!c.ok))process.exitCode=1;
})().catch(()=>{console.error('Preflight failed. Check server configuration and RPC access. No transaction was signed.');process.exitCode=1;});
