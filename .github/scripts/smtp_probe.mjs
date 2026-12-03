import net from 'node:net';
import dns from 'node:dns/promises';
const mx=await dns.resolveMx('harrityllp.com');
const host=mx.sort((a,b)=>a.priority-b.priority)[0].exchange;
console.log('MX',host);
const sock=net.createConnection({host,port:25});
sock.setTimeout(30000);
let buf='',stage=0;
const rcpts=['jharrity@harrityllp.com','pgurzo@harrityllp.com','zzzzz-not-a-user-91827@harrityllp.com','info@harrityllp.com'];
const results={};
function send(s){console.log('C:',s);sock.write(s+'\r\n');}
sock.on('connect',()=>console.log('CONNECTED'));
sock.on('data',d=>{
 buf+=d.toString();let idx;
 while((idx=buf.indexOf('\r\n'))>=0){
  const line=buf.slice(0,idx);buf=buf.slice(idx+2);console.log('S:',line);
  if(/^\d{3}-/.test(line))continue;
  const code=+line.slice(0,3);
  if(stage===0){send('EHLO verify.example.com');stage=1;}
  else if(stage===1){send('MAIL FROM:<verify@gmail.com>');stage=2;}
  else if(stage===2){send('RCPT TO:<'+rcpts[0]+'>');stage=3;}
  else if(stage>=3&&stage<6){results[rcpts[stage-3]]={code,line};send('RCPT TO:<'+rcpts[stage-2]+'>');stage++;}
  else if(stage===6){results[rcpts[3]]={code,line};send('QUIT');stage=7;}
 }
});
sock.on('timeout',()=>{console.log('TIMEOUT');sock.destroy();});
sock.on('error',e=>console.log('ERR',e.message));
sock.on('close',()=>console.log('RESULT',JSON.stringify(results)));
