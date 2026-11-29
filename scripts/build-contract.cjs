const {spawnSync}=require('node:child_process');
const path=require('node:path');
const root=path.join(__dirname,'..');
const cli=path.join(root,'node_modules','hardhat','internal','cli','cli.js');
const result=spawnSync(process.execPath,[cli,'compile'],{cwd:root,stdio:'inherit'});
process.exit(result.status??1);
