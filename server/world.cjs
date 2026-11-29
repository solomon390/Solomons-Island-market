'use strict';
const {createGame}=require('../shared/core.js');
const State=require('../shared/state.js');
const Rules=require('../shared/merchant-rules.js');
const Credit=require('./credit.cjs');
const Employment=require('./employment.cjs');
const Retention=require('./retention.cjs');
const manifest=require('../shared/world.json');
function world(saved){
  const G=createGame(),S=G.Sim,w=structuredClone(manifest);
  for(const c of w.colliders)c.k==='s'?S.Col.addSeg(c.x1,c.z1,c.x2,c.z2,c.r,c.type):S.Col.add(c.x,c.z,c.hx*2,c.hz*2,c.type);
  for(const r of w.roads)S.Roads.add(r.cl,r.w,r.kind);
  S.init(w);if(saved){State.apply(G,saved,{restore:true});G.elapsedRemainder=saved.economicRemainder||0;G.ruleClock=saved.ruleClock||0;}Rules.update(G);
  Credit.ensure(G);Credit.tick(G);Employment.update(G);Retention.update(G);return G;
}
const marketActions={buyTimber:'ts',sellTimber:'ow',buyFurn:'ow',contract:'ow',buy_maize:'farm',buy_cassava:'farm',buy_milk:'farm',sellAgri:'market'};
// Returns [px, pz] to use for distance checks when the client-supplied
// predicted position is plausibly close to the server's last known player
// position (< 80 units ≈ 13 seconds of max-speed movement plus sync hiccups).
// Returns [undefined, undefined] otherwise — let the server's authoritative
// Sim.player coords do the rejection. This never mutates Sim.player directly,
// so the authoritative position stays aligned with the sync + ticker.
function clientPos(G,args){const S=G.Sim;if(typeof args.px==='number'&&typeof args.pz==='number'&&Math.hypot(args.px-S.player.x,args.pz-S.player.z)<80)return[args.px,args.pz];return[undefined,undefined];}
function action(G,name,args={}){
  const E=G.Eco,S=G.Sim;const [cpx,cpz]=clientPos(G,args);
  const actions={borrow:()=>Credit.borrow(G,args.amount),repayLoan:()=>Credit.repay(G,args.amount),buyTimber:()=>E.buyTimber(),sellTimber:()=>E.sellTimber(),buyFurn:()=>E.buyFurn(),contract:()=>E.contractAct(),buyPost:()=>E.buyPost(),stock:()=>E.stock(),upgrade:()=>E.upgrade(),sellAgri:()=>E.sellAgri(),
    buy_maize:()=>E.buyFarm('maize',1),buy_cassava:()=>E.buyFarm('cassava',1),buy_milk:()=>E.buyFarm('milk',1),sellGold:()=>E.sellGold(),sellFurniture:()=>E.sellFurniture(),craft:()=>{if(!S.startCraft('furniture',cpx,cpz))throw new Error('Visit Oak & Iron with 3 timber and $2 labour to craft furniture.');},
    setPrice:()=>{if(![-100,100].includes(args.delta))throw new Error('Invalid price adjustment');E.setPrice(args.delta);},
    moveCapital:()=>{if(![-2000,2000].includes(args.amount))throw new Error('Invalid transfer');E.move(args.amount);},
    harvest:()=>{if(!Number.isInteger(args.id)||!S.startHarvest(args.id,cpx,cpz))throw new Error('Walk closer to an available resource.');},
    processOre:()=>{const x=cpx??S.player.x,z=cpz??S.player.z;if(Math.hypot(x-58,z+21.5)>5)throw new Error('Visit the processing plant first.');E.processOre();},
    talk:()=>{if(!S.Talk.open(args.id,cpx,cpz))throw new Error('Walk closer to talk.');},
    choose:()=>S.Talk.choose(args.option),closeTalk:()=>S.Talk.close(),
    call:()=>{if(!S.Msg.call(args.id))throw new Error('Contact unavailable');},
    message:()=>{if(!S.Msg.contacts().some(n=>n.id===args.id))throw new Error('Contact unavailable');S.Msg.ask(args.id,args.topic);},
    invest:()=>{if(!['ts','ow','farm','market','port'].includes(args.business))throw new Error('Unknown merchant');if(E.player.cash<2000)throw new Error('Investment costs $20.');const B=E[args.business];E.player.cash-=2000;E.player.capital-=2000;B.cash+=2000;B.capital+=2000;E.say('Invested $20 in '+B.name+'.');}};
  Object.assign(actions,{acceptJob:()=>Employment.accept(G,args.offer),completeJob:()=>Employment.complete(G),cancelJob:()=>Employment.cancel(G)});
  Object.assign(actions,{acceptCustomer:()=>Retention.accept(G,args.customer),cancelCustomer:()=>Retention.cancel(G,args.customer),stockShop:()=>Retention.stock(G,args.item),packShop:()=>Retention.stock(G,args.item,true),shopPrice:()=>Retention.price(G,args.item,args.delta),startTownProject:()=>Retention.startProject(G),supplyTownProject:()=>Retention.supplyProject(G,args.item),readShopReport:()=>Retention.readReport(G)});
  if(!Object.hasOwn(actions,name))throw new Error('Unknown action');
  const biz=marketActions[name];if(biz&&E[biz].cash<1)throw new Error(E[biz].name+' is closed. Invest to reopen it.');
  actions[name]();Rules.update(G);Employment.update(G);Retention.update(G);
}
module.exports={world,action};
