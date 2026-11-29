'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
// Portable JSON store so development mode also runs on the published Node.js 20
// host. Public development deployments write to the platform temp directory
// because their application files are immutable.
class DevelopmentStore {
  constructor(filename){
    const directory=process.env.ALLOW_PUBLIC_DEVELOPMENT==='true'?os.tmpdir():path.join(__dirname,'../.local');
    this.file=filename||path.join(directory,'development.json');
    fs.mkdirSync(path.dirname(this.file),{recursive:true});
    this.data={saves:{},commands:{}};
    try{Object.assign(this.data,JSON.parse(fs.readFileSync(this.file,'utf8')));this.mtime=fs.statSync(this.file).mtimeMs;}catch(e){if(e.code!=='ENOENT')throw e;}
    this.ready=true;
  }
  refresh(){try{const stat=fs.statSync(this.file);if(stat.mtimeMs===this.mtime)return;this.data=JSON.parse(fs.readFileSync(this.file,'utf8'));this.mtime=stat.mtimeMs;}catch(e){if(e.code!=='ENOENT')throw e;}}
  flush(){const temporary=this.file+'.tmp';fs.writeFileSync(temporary,JSON.stringify(this.data));fs.renameSync(temporary,this.file);this.mtime=fs.statSync(this.file).mtimeMs;}
  async user(token){if(/^dev-[a-f0-9-]{36}$/.test(token))return{id:token.slice(4)};throw Object.assign(new Error('Invalid development session'),{status:401});}
  async load(id){this.refresh();const row=this.data.saves[id];return row?{user_id:id,...row}:null;}
  async hasCommand(id,command){this.refresh();return Boolean(this.data.commands[id]?.includes(command));}
  async save(id,revision,snapshot,balances,wallet,payload,command=null){
    if(payload)throw new Error('Development mode cannot settle blockchain assets.');
    this.refresh();
    const old=this.data.saves[id];
    if((old?.revision||0)!==revision)throw new Error('Save revision conflict');
    this.data.saves[id]={revision:revision+1,snapshot,chain_balances:balances,wallet_id:wallet};
    if(command){const list=this.data.commands[id]||(this.data.commands[id]=[]);if(!list.includes(command))list.push(command);}
    this.flush();return revision+1;
  }
  async delete(id){this.refresh();delete this.data.saves[id];delete this.data.commands[id];this.flush();}
  async pending(){return null;}async history(){return [];}close(){}
}
class DevelopmentChain {
  constructor(){this.ready=true;}wallet(user){return'local:'+user;}payload(){return{balances:{},payload:null};}
  publicConfig(){return{network:'development',configured:true,contractId:null,settlement:false};}
}
class OffchainChain extends DevelopmentChain {
  wallet(user){return'offchain:'+user;}
  publicConfig(){return{network:'offchain',configured:true,contractId:null,settlement:false};}
}
module.exports={DevelopmentStore,DevelopmentChain,OffchainChain};
