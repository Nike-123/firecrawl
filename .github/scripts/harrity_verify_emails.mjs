import fs from 'node:fs';
import net from 'node:net';
import dns from 'node:dns/promises';

const provisional=JSON.parse(fs.readFileSync(new URL('../../deliverables/harrity_ip_people.json',import.meta.url),'utf8'));
const people=(Array.isArray(provisional)?provisional:(provisional.people||provisional.rows||[])).filter(p=>!(p.first_name==='James'&&p.last_name.includes('Olsen')));
const published=JSON.parse(fs.readFileSync(new URL('../../harrity/published-emails.json',import.meta.url),'utf8'));
const norm=s=>(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'');
const candidatesFor=(first,last)=>{
  const f=norm(first), l=norm(last);
  const firstToken=norm(String(first).split(/\s+/)[0]);
  const lastToken=norm(String(last).split(/\s+/).pop());
  const out=new Set();
  if(firstToken&&lastToken) out.add(firstToken[0]+lastToken);
  if(f&&l) out.add(f[0]+l);
  return [...out].filter(x=>x.length>2);
};
const mx=await dns.resolveMx('harrityllp.com');
const host=mx.sort((a,b)=>a.priority-b.priority)[0].exchange;
console.log('MX',host);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
class Smtp {
  constructor(host){this.host=host;this.sock=null;this.buf='';this.pending=[];this.waiters=[];this.closed=true;}
  async connect(){
    this.sock=net.createConnection({host:this.host,port:25});this.sock.setTimeout(45000);this.buf='';this.pending=[];this.closed=false;
    this.sock.on('data',d=>{this.buf+=d.toString();let i;while((i=this.buf.indexOf('\r\n'))>=0){const line=this.buf.slice(0,i);this.buf=this.buf.slice(i+2);this.pending.push(line);this.pump();}});
    this.sock.on('error',e=>{const w=this.waiters.shift();if(w)w.reject(e);});
    this.sock.on('close',()=>{this.closed=true;while(this.waiters.length)this.waiters.shift().reject(new Error('closed'));});
    this.sock.on('timeout',()=>this.sock.destroy());
    await new Promise((res,rej)=>{this.sock.once('connect',res);this.sock.once('error',rej);});
    await this.response();
    await this.cmd('EHLO ['+(this.sock.localAddress||'127.0.0.1')+']');
    await this.cmd('MAIL FROM:<verify@gmail.com>');
  }
  pump(){while(this.waiters.length&&this.pending.length){const w=this.waiters[0];const idx=this.pending.findIndex(l=>/^\d{3}(?: |$)/.test(l));if(idx<0)return;const lines=this.pending.splice(0,idx+1);this.waiters.shift();w.resolve(lines);}}
  response(){return new Promise((resolve,reject)=>{this.waiters.push({resolve,reject});this.pump();});}
  async cmd(c){this.sock.write(c+'\r\n');const lines=await this.response();return lines[lines.length-1];}
  async rcpt(email){const line=await this.cmd('RCPT TO:<'+email+'>');return {email,code:Number(line.slice(0,3)),line};}
  async quit(){try{await this.cmd('QUIT');}catch(e){}try{this.sock.destroy();}catch(e){}}
}
const isTransient=r=>(r.code===550&&/5\.7\.1|Service unavailable|blocked/i.test(r.line))||[421,450,451,452].includes(r.code);
const smtp=new Smtp(host);await smtp.connect();
let checks=0;
const results=[];
const reconnect=async()=>{await smtp.quit();await sleep(1500);await smtp.connect();};
const rcpt=async email=>{
  if(smtp.closed)await reconnect();
  let r;try{r=await smtp.rcpt(email);}catch(e){await reconnect();r=await smtp.rcpt(email);}
  for(let a=0;a<3&&isTransient(r);a++){console.log('TRANSIENT',email,r.line);await sleep(8000*(a+1));await reconnect();try{r=await smtp.rcpt(email);}catch(e){await reconnect();r=await smtp.rcpt(email);}}
  return r;
};
for(let i=0;i<people.length;i++){
  const p=people[i];
  const key=(p.first_name+'|'+p.last_name).toLowerCase();
  const pub=published[key]||[];
  const cands=[...new Set([...pub,...candidatesFor(p.first_name,p.last_name).map(x=>x+'@harrityllp.com')])];
  const checksOut=[];
  for(const email of cands){
    const r=await rcpt(email);checks++;
    checksOut.push({...r,published:pub.includes(email)});
    await sleep(350);
    if(checks%40===0)await reconnect();
  }
  const valid=checksOut.filter(x=>x.code===250&&!x.transient);
  const chosen=valid.find(x=>x.published)?.email||valid[0]?.email||null;
  results.push({first_name:p.first_name,last_name:p.last_name,published:pub,candidates:checksOut,chosen,verified:Boolean(chosen)});
  console.log('PERSON',p.first_name,p.last_name,JSON.stringify(checksOut.map(x=>[x.email,x.code,x.published])),'=>',chosen);
  fs.writeFileSync('harrity/smtp-verification.json',JSON.stringify({host,checkedAt:new Date().toISOString(),results},null,2)+'\n');
}
await smtp.quit();
console.log('VERIFIED',results.filter(r=>r.verified).length,'OF',results.length);
