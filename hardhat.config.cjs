require('@nomicfoundation/hardhat-ethers');
require('@nomicfoundation/hardhat-verify');
const path=require('node:path');
try{process.loadEnvFile(path.join(__dirname,'.env'));}catch(e){if(e.code!=='ENOENT')throw e;}

const SEPOLIA_RPC_URL = process.env.SEPOLIA_RPC_URL || process.env.EVM_RPC_URL || 'https://ethereum-sepolia-rpc.publicnode.com';
const deployerKey = process.env.EVM_DEPLOYER_PRIVATE_KEY || process.env.EVM_RELAYER_PRIVATE_KEY;
const accounts = deployerKey && /^(?:0x)?[a-f0-9]{64}$/i.test(deployerKey)
  ? [deployerKey.startsWith('0x') ? deployerKey : `0x${deployerKey}`]
  : [];

module.exports = {
  solidity: {
    version: '0.8.28',
    settings: {optimizer: {enabled: true, runs: 200}, evmVersion: 'cancun'}
  },
  paths: {
    sources: './contracts',
    tests: './test',
    cache: './.local/hardhat-cache',
    artifacts: './artifacts'
  },
  networks: {
    sepolia: {
      url: SEPOLIA_RPC_URL,
      chainId: 11155111,
      accounts
    }
  },
  etherscan: {
    apiKey: process.env.ETHERSCAN_API_KEY || ''
  },
  sourcify: {enabled: false}
};
