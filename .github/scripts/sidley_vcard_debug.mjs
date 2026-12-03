import fs from 'node:fs';
const UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const rows=JSON.parse(fs.readFileSync('sidley/rows.json','utf8'));
fs.mkdirSync('sidley/debug',{recursive:true});
for (const i of [0,6,7,9,45,46,47]) {
  const row=rows[i];
  const res=await fetch(row.profileUrl,{headers:{'user-agent':UA,accept:'text/html,*/*'},signal:AbortSignal.timeout(60000)});
  const body=await res.text();
  fs.writeFileSync(`sidley/debug/profile-${row.index}.html`,body);
  const matches=[...body.matchAll(/href=["']([^"']*vcard[^"']*)["']/gi)].map(m=>m[1]);
  console.log('PROFILE',row.index,res.status,body.length,'vcard hrefs',matches);
  for (const [j,href] of matches.entries()) {
    const url=new URL(href.replace(/&amp;/g,'&'), row.profileUrl).href;
    const v=await fetch(url,{headers:{'user-agent':UA,accept:'*/*'},redirect:'follow',signal:AbortSignal.timeout(60000)});
    const text=await v.text();
    fs.writeFileSync(`sidley/debug/vcard-${row.index}-${j}.txt`,text);
    console.log('VCARD',row.index,j,v.status,v.url,v.headers.get('content-type'),text.length,JSON.stringify(text.slice(0,120)));
  }
}