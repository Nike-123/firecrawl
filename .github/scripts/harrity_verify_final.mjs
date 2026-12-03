import fs from 'node:fs';
import net from 'node:net';
import dns from 'node:dns/promises';

const rows=JSON.parse(fs.readFileSync(new URL('../../harrity/rows.json',import.meta.url),'utf8'));
const existing=JSON.parse(fs.readFileSync(new URL('../../harrity/smtp-verification.json',import.meta.url),'utf8'));
const byName=new Map(existing.results.map(r=>[(r.first_name+'|'+r.last_name).toLowerCase(),r]));
const variants=JSON.parse(fs.readFileSync(new URL('../../harrity/smtp-variants.json',import.meta.url),'utf8'));
const published=JSON.parse(fs.readFileSync(new URL('../../harrity/published-emails.json',import.meta.url),'utf8'));
const roster=JSON.parse(fs.readFileSync(new URL('../../deliverables/harrity_ip_people.json',import.meta.url),'utf8'));
const people=Array.isArray(roster)?roster:roster.people;

const selected=[];
for(const p of people){
  const key=(p.first_name+'|'+p.last_name).toLowerCase();
  const name=p.first_name+' '+p.last_name;
  let email=null,evidence=null;
  const prev=byName.get(key);
  const pub=published[key];
  const pubVerified=(pub&&((prev?.candidates||[]).some(c=>c.email===pub[0]&&c.code===250)||(variants[name]||[]).some(c=>c.email===pub[0]&&c.code===250)));
  if(pubVerified){email=pub[0];evidence={type:'smtp',source:(prev?.candidates||[]).find(c=>c.email===pub[0])||(variants[name]||[]).find(c=>c.email===pub[0]),from:'published-verified'};}
  if(!email&&prev?.verified){email=prev.chosen;evidence={type:'smtp',source:prev.candidates.find(c=>c.email===prev.chosen),from:'initial-verification'};}
  if(!email && variants[name]){
    const v=variants[name].find(x=>x.code===250);
    if(v){email=v.email;evidence={type:'smtp',source:v,from:'variant-verification'};}
  }
  if(!email && published[key]){
    email=published[key][0];evidence={type:'published',source:published[key][0]};
  }
  selected.push({first_name:p.first_name,last_name:p.last_name,email,evidence});
}
fs.writeFileSync('harrity/final-email-selection.json',JSON.stringify(selected,null,2)+'\n');

// Independent re-verification of every selected address, plus catch-all control.
const mx=await dns.resolveMx('harrityllp.com');
const host=mx.sort((a,b)=>a.priority-b.priority)[0].exchange;
class Smtp {
  constructor(host){this.host=host;this.sock=null;this.buf='';this.pending=[];this.waiters=[];this.closed=true;}
  async connect(){this.sock=net.createConnection({host:this.host,port:25});this.sock.setTimeout(45000);this.buf='';this.pending=[];this.closed=false;
    this.sock.on('data',d=>{this.buf+=d.toString();let i;while((i=this.buf.indexOf('\r\n'))>=0){const line=this.buf.slice(0,i);this.buf=this.buf.slice(i+2);this.pending.push(line);this.pump();}});
    this.sock.on('error',e=>{const w=this.waiters.shift();if(w)w.reject(e);});
    this.sock.on('close',()=>{this.closed=true;while(this.waiters.length)this.waiters.shift().reject(new Error('closed'));});
    this.sock.on('timeout',()=>this.sock.destroy());
    await new Promise((res,rej)=>{this.sock.once('connect',res);this.sock.once('error',rej);});
    await this.response();
    await this.cmd('EHLO ['+(this.sock.localAddress||'127.0.0.1')+']');
    await this.cmd('MAIL FROM:<verify@gmail.com>');}
  pump(){while(this.waiters.length&&this.pending.length){const w=this.waiters[0];const idx=this.pending.findIndex(l=>/^\d{3}(?: |$)/.test(l));if(idx<0)return;const lines=this.pending.splice(0,idx+1);this.waiters.shift();w.resolve(lines);}}
  response(){return new Promise((resolve,reject)=>{this.waiters.push({resolve,reject});this.pump();});}
  async cmd(c){this.sock.write(c+'\r\n');const lines=await this.response();return lines[lines.length-1];}
  async rcpt(email){const line=await this.cmd('RCPT TO:<'+email+'>');return {email,code:Number(line.slice(0,3)),line};}
  async quit(){try{await this.cmd('QUIT');}catch(e){}try{this.sock.destroy();}catch(e){}}
}
const smtp=new Smtp(host);await smtp.connect();
const controls=[];
for(const local of ['zzzzz-not-a-user-91827','qqqqq-nonexistent-77231','xj-no-such-mailbox-5531']){
  controls.push(await smtp.rcpt(local+'@harrityllp.com'));
  await new Promise(r=>setTimeout(r,400));
}
const results=[];
for(let i=0;i<selected.length;i++){
  const p=selected[i];
  if(!p.email){results.push({...p,verification:null,verified:false});continue;}
  if(smtp.closed)await smtp.connect();
  let r;try{r=await smtp.rcpt(p.email);}catch(e){await smtp.quit();await smtp.connect();r=await smtp.rcpt(p.email);}
  let transient=(r.code===550&&/5\.7\.1|Service unavailable|blocked/i.test(r.line))||[421,450,451,452].includes(r.code);
  for(let attempt=0;attempt<4&&transient;attempt++){
    console.log('TRANSIENT',p.email,r.line,'retry',attempt+1);
    await smtp.quit();await new Promise(r=>setTimeout(r,10000*(attempt+1)));await smtp.connect();
    try{r=await smtp.rcpt(p.email);}catch(e){await smtp.quit();await smtp.connect();r=await smtp.rcpt(p.email);}
    transient=(r.code===550&&/5\.7\.1|Service unavailable|blocked/i.test(r.line))||[421,450,451,452].includes(r.code);
  }
  results.push({...p,verification:{host,checkedAt:new Date().toISOString(),...r,transient},verified:r.code===250});
  console.log('VERIFY',p.first_name,p.last_name,p.email,r.code);
  if(i%25===24){await smtp.quit();await new Promise(r=>setTimeout(r,1500));await smtp.connect();}
  await new Promise(r=>setTimeout(r,350));
  fs.writeFileSync('harrity/final-email-verification.json',JSON.stringify({host,checkedAt:new Date().toISOString(),controls,results},null,2)+'\n');
}
await smtp.quit();
console.log('FINAL VERIFIED',results.filter(r=>r.verified).length,'OF',results.length,'TRANSIENT',results.filter(r=>r.verification?.transient).length);
