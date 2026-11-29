'use strict';
const crypto=require('node:crypto');
const {createClient}=require('@supabase/supabase-js');
class Store {
  constructor(env){
    this.ready=Boolean(env.SUPABASE_URL&&env.SUPABASE_PUBLISHABLE_KEY&&(env.SUPABASE_SECRET_KEY||env.DATABASE_URL));
    this.walletIds=new Map();
    if(this.ready){this.db=createClient(env.SUPABASE_URL,env.SUPABASE_SECRET_KEY||env.SUPABASE_PUBLISHABLE_KEY,{auth:{persistSession:false,autoRefreshToken:false}});if(env.DATABASE_URL&&env.DATABASE_TRANSPORT!=='rest')this.sql=require('../db.js');}
  }
  // Wallet sign-in must map to a real Supabase Auth user because every game
  // table keys on a uuid column referencing auth.users. The external MetaMask
  // address is only used to recover the signer; gameplay identity stays a
  // managed in-game account.
  async walletUser(address){
    const cached=this.walletIds.get(address);
    if(cached)return cached;
    if(!this.db)throw Object.assign(new Error('Wallet sign-in needs the configured Supabase service.'),{status:503});
    const admin=this.db.auth.admin,email=`wallet-${address.slice(2)}@wallet.aftermarket.invalid`;
    for(let page=1;page<=10;page++){
      const {data,error}=await admin.listUsers({page,perPage:1000});
      if(error)throw Object.assign(new Error('Wallet sign-in is temporarily unavailable. Please retry.'),{status:503});
      const found=data.users.find(user=>user.email===email);
      if(found){this.walletIds.set(address,found.id);return found.id;}
      if(data.users.length<1000)break;
    }
    const password=crypto.randomBytes(32).toString('base64url');
    const {data,error}=await admin.createUser({email,password,email_confirm:true,app_metadata:{aftermarket_wallet:address}});
    if(error||!data?.user?.id)throw Object.assign(new Error('Your wallet island could not be prepared. Please retry.'),{status:503});
    this.walletIds.set(address,data.user.id);
    return data.user.id;
  }
  async user(token){const {data,error}=await this.db.auth.getUser(token);if(error||!data.user)throw Object.assign(new Error('Please sign in again.'),{status:401});return data.user;}
  async load(id){if(this.sql)return(await this.sql`select * from public.game_saves where user_id=${id} limit 1`)[0]||null;const {data,error}=await this.db.from('game_saves').select('*').eq('user_id',id).maybeSingle();if(error)throw error;return data;}
  async hasCommand(id,command){if(this.sql)return(await this.sql`select 1 from public.game_commands where user_id=${id} and command_id=${command} limit 1`).length>0;const {data,error}=await this.db.from('game_commands').select('command_id').eq('user_id',id).eq('command_id',command).maybeSingle();if(error)throw error;return Boolean(data);}
  async save(id,revision,snapshot,balances,wallet,payload,command=null){
    if(this.sql){const sql=this.sql;const rows=await sql`select public.commit_game(${id}::uuid,${revision}::bigint,${sql.json(snapshot)},${sql.json(balances)},${wallet},${payload?sql.json(payload):null}::jsonb,${command}) as revision`;return Number(rows[0].revision);}
    const {data,error}=await this.db.rpc('commit_game',{p_user_id:id,p_expected_revision:revision,p_snapshot:snapshot,p_balances:balances,p_wallet_id:wallet,p_payload:payload,p_command_id:command});
    if(error)throw error;return data;
  }
  async pending(){if(this.sql)return(await this.sql`select * from public.chain_outbox where status='pending' order by id limit 1`)[0];const {data,error}=await this.db.from('chain_outbox').select('*').eq('status','pending').order('id').limit(1);if(error)throw error;return data[0];}
  async list(table,order){const rows=[];for(let from=0;;from+=1000){const {data,error}=await this.db.from(table).select('*').order(order).range(from,from+999);if(error)throw error;rows.push(...data);if(data.length<1000)return rows;}}
  async allSaves(){if(this.sql)return this.sql`select * from public.game_saves order by user_id`;return this.list('game_saves','user_id');}
  async allOutbox(){if(this.sql)return this.sql`select * from public.chain_outbox order by id`;return this.list('chain_outbox','id');}
  async archivePending(ids){
    if(!ids.length)return 0;const values={status:'failed',error:'Archived legacy checkpoint during Sepolia cutover; not submitted to Sepolia.'};
    if(this.sql){const rows=await this.sql`update public.chain_outbox set status='failed',error=${values.error} where id in ${this.sql(ids)} and status='pending' returning id`;return rows.length;}
    const {data,error}=await this.db.from('chain_outbox').update(values).in('id',ids).eq('status','pending').select('id');if(error)throw error;return data.length;
  }
  async settlement(id,values){
    const receipt=values.status==='confirmed'&&Boolean(values.transaction_hash);
    if(this.sql){const sql=this.sql;await sql`update public.chain_outbox set ${sql(values)} where id=${id} and (status='pending' or (${receipt} and status='confirmed' and transaction_hash is null))`;return;}
    const table=this.db.from('chain_outbox');const first=await table.update(values).eq('id',id).eq('status','pending');if(first.error)throw first.error;
    // A duplicate worker can observe an idempotent no-op. It cannot replace an
    // existing receipt, and a later original receipt may fill a missing one.
    if(receipt){const second=await this.db.from('chain_outbox').update(values).eq('id',id).eq('status','confirmed').is('transaction_hash',null);if(second.error)throw second.error;}
  }
  async history(id){if(this.sql)return this.sql`select revision,status,transaction_hash,error from public.chain_outbox where user_id=${id} order by id desc limit 50`;const {data,error}=await this.db.from('chain_outbox').select('revision,status,transaction_hash,error').eq('user_id',id).order('id',{ascending:false}).limit(50);if(error)throw error;return data;}
  async delete(id){if(this.sql){const sql=this.sql;await sql`delete from public.game_saves where user_id=${id}`;await sql`delete from public.game_commands where user_id=${id}`;await sql`delete from public.chain_outbox where user_id=${id}`;await sql`delete from public.player_transactions where user_id=${id}`;await sql`delete from public.price_history where user_id=${id}`;return;}await this.db.from('game_saves').delete().eq('user_id',id);await this.db.from('game_commands').delete().eq('user_id',id);await this.db.from('chain_outbox').delete().eq('user_id',id);}
  async close(){if(this.sql)await this.sql.end({timeout:5});}
}
module.exports={Store};
