import fs from 'node:fs';
import net from 'node:net';
import dns from 'node:dns/promises';

const targets={
  'Jacqueline Tapia Duenas':['jtapia','jtduenas','jtd','j.tapia','jacquelinetapia','jacquelineduenas','jduenas','jtapiaduenas','jtapiaduenasmx','j.tapia-duenas','jtduenas','jduenas1','j.tapia.duenas','jacqueline.tapia','jacqueline.duenas','tapiduenas','jtapiaduenas','jduenash','jacquelinetapiaduenas','jtduenaz','jtapiaduena'],
  'Patricia Feighan':['tfeighan','pfeighan','patriciafeighan','triciafeighan','tricia','patricia','pfeighan1','p.feighan','t.feighan','feighanp','feighant'],
  'James L. Olsen':['jolsen','jimolsen','jlolsen','jolson','j.olsen','jim.olsen','james.olsen','jlo','j.olsen','jolsen1','jimmyolsen'],
  'James M. Olsen':['jmolsen','jolsen','jamieolsen','jamie.olsen','j.olsen','jolson','james.olsen','jm.olsen','jmo','jolsen2','jamieso'],
  'Shawn Lillemo':['slillemo','shawnlillemo','s.lillemo','slillemo1']
};
const mx=await dns.resolveMx('harrityllp.com');
const host=mx.sort((a,b)=>a.priority-b.priority)[0].exchange;
class Smtp {
  constructor(host){this.host=host;this.sock=null;this.buf='';this.pending=[];this.waiters=[];this.closed=true;}
  async connect(){
    this.sock=net.createConnection({host:this.host,port:25});this.sock.setTimeout(45000);this.buf='';this.pending=[];this.closed=false;
    this.sock.on('data',d=>{this.buf+=d.toString();let i;while((i=this.buf.indexOf('\r\n'))>=0){const line=this.buf.slice(0,i);this.buf=this.buf.slice(i+2);this.pending.push(line);this.pump();}});
    this.sock.on('error',e=>{const w=this.waiters.shift();if(w)w.reject(e);});
    this.sock.on('close',()=>{this.closed=true;while(this.waiters.length)this.waiters.shift().reject(new Error('closed'));});
    this.sock.on('timeout',()=>this.sock.destroy());
    await new Promise((res,rej)=>{this.sock.once('connect',res);this.sock.once('error',rej);});
    const greet=await this.response();console.log('S:',greet.join(' | '));
    await this.cmd('EHLO ['+(this.sock.localAddress||'127.0.0.1')+']');
    await this.cmd('MAIL FROM:<verify@gmail.com>');
  }
  pump(){while(this.waiters.length&&this.pending.length){const w=this.waiters[0];const idx=this.pending.findIndex(l=>/^\d{3}(?: |$)/.test(l));if(idx<0)return;const lines=this.pending.splice(0,idx+1);this.waiters.shift();w.resolve(lines);}}
  response(){return new Promise((resolve,reject)=>{this.waiters.push({resolve,reject});this.pump();});}
  async cmd(c){this.sock.write(c+'\r\n');const lines=await this.response();console.log('C:',c,'=> S:',lines.join(' | '));return lines[lines.length-1];}
  async rcpt(email){const line=await this.cmd('RCPT TO:<'+email+'>');return {email,code:Number(line.slice(0,3)),line};}
  async quit(){try{await this.cmd('QUIT');}catch(e){}try{this.sock.destroy();}catch(e){}}
}
const smtp=new Smtp(host);await smtp.connect();
const out={};
for(const [name,locals] of Object.entries(targets)){
  out[name]=[];
  for(const local of [...new Set(locals)]){
    const email=local+'@harrityllp.com';
    if(smtp.closed)await smtp.connect();
    let r;try{r=await smtp.rcpt(email);}catch(e){await smtp.quit();await smtp.connect();r=await smtp.rcpt(email);}
    out[name].push(r);
    await new Promise(r=>setTimeout(r,400));
  }
  fs.writeFileSync('harrity/smtp-variants.json',JSON.stringify(out,null,2)+'\n');
}
await smtp.quit();
for(const [name,rs] of Object.entries(out))console.log('RESULT',name,JSON.stringify(rs.filter(r=>r.code===250)));
