import fs from 'node:fs';
import net from 'node:net';
import dns from 'node:dns/promises';

const rows=JSON.parse(fs.readFileSync(new URL('../../harrity/rows.json',import.meta.url),'utf8'));
const provisional=JSON.parse(fs.readFileSync(new URL('../../deliverables/harrity_ip_people.json',import.meta.url),'utf8'));
const people=Array.isArray(provisional)?provisional:(provisional.people||provisional.rows||[]);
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
  constructor(host){this.host=host;this.sock=null;this.buf='';this.lines=[];this.waiters=[];this.closed=true;}
  async connect(){
    this.sock=net.createConnection({host:this.host,port:25});
    this.sock.setTimeout(30000);
    this.buf='';this.lines=[];this.closed=false;
    this.sock.on('data',d=>{this.buf+=d.toString();let i;while((i=this.buf.indexOf('\r\n'))>=0){const line=this.buf.slice(0,i);this.buf=this.buf.slice(i+2);const w=this.waiters.shift();if(w)w.resolve(line);else this.lines.push(line);}});
    this.sock.on('error',e=>{const w=this.waiters.shift();if(w)w.reject(e);});
    this.sock.on('close',()=>{this.closed=true;while(this.waiters.length)this.waiters.shift().reject(new Error('closed'));});
    this.sock.on('timeout',()=>this.sock.destroy());
    const greet=await this.next();console.log('S:',greet);
    await this.cmd('EHLO verify.example.com');
    await this.cmd('MAIL FROM:<verify@gmail.com>');
  }
  next(){return new Promise((resolve,reject)=>{if(this.lines.length)resolve(this.lines.shift());else this.waiters.push({resolve,reject});});}
  async cmd(c){console.log('C:',c);this.sock.write(c+'\r\n');const line=await this.next();console.log('S:',line);return line;}
  async rcpt(email){const line=await this.cmd('RCPT TO:<'+email+'>');return {email,code:Number(line.slice(0,3)),line};}
  async quit(){try{await this.cmd('QUIT');}catch(e){}try{this.sock.destroy();}catch(e){}}
}

const smtp=new Smtp(host);
await smtp.connect();
let checks=0;
const results=[];
const reconnect=async()=>{await smtp.quit();await sleep(2000);await smtp.connect();};
for(let i=0;i<people.length;i++){
  const p=people[i];
  const key=(p.first_name+'|'+p.last_name).toLowerCase();
  const pub=published[key]||[];
  const cands=[...new Set([...pub,...candidatesFor(p.first_name,p.last_name).map(x=>x+'@harrityllp.com')])];
  const checksOut=[];
  for(const email of cands){
    if(smtp.closed)await reconnect();
    let r;
    try{r=await smtp.rcpt(email);}catch(e){await reconnect();r=await smtp.rcpt(email);}
    checks++;
    checksOut.push({...r,published:pub.includes(email)});
    if(r.code!==250&&r.code!==550)console.log('UNEXPECTED',r);
    await sleep(350);
    if(checks%25===0)await reconnect();
  }
  const valid=checksOut.filter(x=>x.code===250);
  const chosen=valid.find(x=>x.published)?.email||valid[0]?.email||null;
  results.push({first_name:p.first_name,last_name:p.last_name,published:pub,candidates:checksOut,chosen,verified:Boolean(chosen)});
  console.log('PERSON',p.first_name,p.last_name,JSON.stringify(checksOut.map(x=>[x.email,x.code,x.published])),'=>',chosen);
  fs.writeFileSync('harrity/smtp-verification.json',JSON.stringify({host,checkedAt:new Date().toISOString(),results},null,2)+'\n');
}
await smtp.quit();
console.log('VERIFIED',results.filter(r=>r.verified).length,'OF',results.length);
