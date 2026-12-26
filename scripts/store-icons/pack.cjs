const fs=require('fs');
const [idStr,name]=process.argv.slice(2),id=Number(idStr);
const word=(n,L=3)=>{const b=Buffer.alloc(L);b.writeUIntLE(n,0,L);return b};
const chunk=(k,b)=>Buffer.concat([Buffer.from(k),word(b.length,4),b,Buffer.alloc(b.length%2)]);
let N=96, side=176;
let duration=36+[1,4,2,0,5,3,6][id%7];
const parts=[Buffer.from('WEBP'),chunk('VP8X',Buffer.concat([word(18,4),word(side-1),word(side-1)])),chunk('ANIM',Buffer.alloc(6))];
for(let f=0;f<N;f++){
  const file='frames/'+idStr.padStart(2,'0')+'_'+String(f).padStart(3,'0')+'.webp';
  const b=fs.readFileSync(file);
  if(b.toString('ascii',12,16)!=='VP8X'||b.readUIntLE(24,3)+1!==side||b.readUIntLE(27,3)+1!==side)throw Error(file);
  const data=b.subarray(30);
  if(data.toString('ascii',0,4)!=='ALPH')throw Error('Missing alpha '+file);
  parts.push(chunk('ANMF',Buffer.concat([Buffer.alloc(6),word(side-1),word(side-1),word(duration),word(2,1),data])));
}
const result=chunk('RIFF',Buffer.concat(parts));
fs.writeFileSync('site/ajrak/objects/'+name+'.webp',result);
console.log(id,name,result.length);
