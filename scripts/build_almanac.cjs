// Local production typesetter. Reads prepared illustration sheets, never calls Instagram.
// node scripts/build_almanac.cjs EDITION.json OUTPUT_DIRECTORY
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const {createCanvas, loadImage, GlobalFonts} = require('@napi-rs/canvas');
const root = path.join(__dirname, '..');
const input = path.resolve(process.argv[2]);
const dir = path.dirname(input);
const out = path.resolve(process.argv[3]);
const pages = JSON.parse(fs.readFileSync(input,'utf8'));
const keys = pages.map(p => p.day);
if (!keys.length || new Set(keys).size!==keys.length) throw Error('Missing or duplicate dates');
if (keys.some(k => !/^\d{4}-\d{2}-\d{2}$/.test(k))) throw Error('Expected ISO dates');
const skies = JSON.parse(execFileSync(process.env.ALMANAC_PYTHON || 'python',
  ['-B','-m','scripts.almanac_sky', ...keys], {encoding:'utf8',cwd:root}));
const W=1080, H=1920, digest=x=>createHash('sha256').update(x).digest('hex');
const design='astrology_almanac_2026-12-15_illustrated';
const used=new Set();
for (const [name,file] of Object.entries({SerifJP:'NotoSerifJP-VF',KaiseiJP:'KaiseiTokumin-Medium',ZenJP:'ZenMaruGothic-Bold'})){
 if(!GlobalFonts.registerFromPath(path.join(root,'backend/assets/fonts',file+'.ttf'),name)) throw Error(name);
}
async function page(p) {
 const key=p.day, {sky:b,moon:phase}=skies[key];
 const cv=createCanvas(W,H),c=cv.getContext('2d');
 const dt=new Date(key+'T00:00:00Z');
 p.date=dt.getUTCFullYear()+'年'+(dt.getUTCMonth()+1)+'月'+dt.getUTCDate()+'日（'+'日月火水木金土'[dt.getUTCDay()]+'）';
 if(!p.calendar || p.reading.length!==2 || p.seasonLines.length!==2) throw Error('Incomplete copy '+key);
 let seed=Number(key.replaceAll('-',''));
 const rand=()=>((seed=1664525*seed+1013904223>>>0)/4294967296);
 const paper=p.paper,ink=p.ink,deep=p.deep,warm=p.gilt,accent=p.accent,fg='#fff8e7';
 const fill=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
 const rule=(x,y,x2,y2,col,width=1.6)=>{c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.strokeStyle=col;c.lineWidth=width;c.stroke()};
 const dot=(x,y,r,col)=>{c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill()};
 function star(x,y,r,col){
   c.save();c.translate(x,y);c.scale(r*.81,r*1.12);c.beginPath();
   c.moveTo(0,-1);c.quadraticCurveTo(.08,-.1,1,0);c.quadraticCurveTo(.08,.09,0,1);c.quadraticCurveTo(-.08,.09,-1,0);c.quadraticCurveTo(-.08,-.1,0,-1);
   c.fillStyle=col;c.fill();c.restore()
 }
 function font(f,s,weight=400){c.font=weight+' '+s+'px "'+f+'"'}
 function width(t,f,s,wt=400){font(f,s,wt);return c.measureText(t).width}
 const checks=[];
 function txt(t,x,y,size,f='ZenJP',color=ink,align='left',maxw=948,weight=400,stroke=0){
   let s=size;while(width(t,f,s,weight)>maxw && s>30)s--;
   let w=width(t,f,s,weight),l=x-(align==='center'?w/2:align==='right'?w:0);
   if(w>maxw+.1||l<31||l+w>1049||y-s*.6<130||y+s*.6>1679)throw Error('Bounds '+JSON.stringify({t,x,y,l,w,s,maxw}));
   checks.push({t,x:l,w,size:s,y});
   c.textBaseline='alphabetic';c.textAlign=align;c.fillStyle=color;
   const yy=y+.371*s;
   if(stroke){c.lineJoin='round';c.strokeStyle=color;c.lineWidth=stroke;c.strokeText(t,x,yy)}
   c.fillText(t,x,yy)
 }
 function sky(y,h,top){
   const grad=c.createLinearGradient(0,y,0,y+h);
   grad.addColorStop(top?0:1,deep);grad.addColorStop(top?1:0,p.shade);
   fill(0,y,W,h,grad);
   c.save();
   for(let i=0;i<195;i++){
     let xx=rand()*W,yy=y+rand()*h;
     if((top?yy>134:yy<1687)&&xx>53&&xx<1027)continue;
     c.globalAlpha=.17+rand()*.65; let r=rand();
     if(r>.946)star(xx,yy,5+rand()*8,warm);else dot(xx,yy,.8+rand()*2.5,r>.42?fg:warm);
   }c.restore();
 }
 function lunar(x,y,r,pc){
   dot(x,y,r+1.7,'#ba9147');dot(x,y,r,ink);
   c.save();c.translate(x,y);if(!phase.waxing)c.scale(-1,1);c.rotate(.14);
   c.beginPath();c.arc(0,0,r-7,-Math.PI/2,Math.PI/2,false);
   for(let z=0;z<=90;z++){const a=Math.PI/2-z*Math.PI/90;c.lineTo((r-7)*(1-2*pc/100)*Math.cos(a),(r-7)*Math.sin(a))}
   c.closePath();c.fillStyle=warm;c.fill();c.restore();
   if(pc<49 && pc>0){const sign=phase.waxing?1:-1;star(x-sign*r*.41,y-r*.24,10,fg);star(x-sign*r*.22,y+r*.28,5,warm);dot(x-sign*r*.23,y-r*.47,2,fg)}
 }
 function tab(t,x,y,col){
   const w=181;fill(x,y-29,w,58,col);txt(t,x+w/2,y-1,36,'ZenJP',fg,'center',w-17,400,.55);
 }
 function split(y){
   rule(68,y,516,y,'#b49a71',1.7);star(540,y,10,'#ae8845');rule(564,y,1012,y,'#b49a71',1.7)
 }
 fill(0,0,W,H,paper);sky(0,480,true);sky(1472,448,false);
 // Small flecks in the paper / sky. The illustration is placed separately afterwards.
 let texture=c.getImageData(0,0,W,H),z=texture.data;
 for(let i=0;i<z.length;i+=4){
    const val=(rand()+rand()-1)*(i<W*480*4||i>W*1472*4?15:7);
    z[i]+=val;z[i+1]+=val;z[i+2]+=val;
 }c.putImageData(texture,0,0);
 // The landscape is always shown complete in a 1080 by 360 area. Never crop or zoom.
 const art=await loadImage(path.resolve(dir,p.art));
 const [sy,ey]=p.strip || [0,1];
 if (!(sy>=0 && sy<ey && ey<=1) || art.width<860) throw Error('Invalid panorama');
 const top=Math.round(sy*art.height),height=Math.round(ey*art.height)-top;
 if(Math.abs(art.width/height-3)>.3)throw Error('Unexpected aspect ratio of strip '+key);
 c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
 c.drawImage(art,0,top,art.width,height,0,480,W,360);
 rule(0,480,W,480,warm,3);rule(0,840,W,840,'#cdae77',3);
 // Masthead
 txt('月と暦',71,212,78,'KaiseiJP',warm,'left',265,400,1.1);
 star(358,212,13,warm);txt(p.date,1013,192,53,'SerifJP',fg,'right',626,600,.65);
 rule(72,278,1008,278,'#e3c793',1.7);

 const [a,h] = key==='2026-12-24' && phase.event==='満月' && !phase.days ? ['今日は','今年最大の満月'] : phase.heading;
 const face='KaiseiJP', sz=81;
 const w1=width(a,face,sz),w2=width(h,face,sz),gap=24,x0=(W-w1-w2-gap)/2;
 txt(a,x0,337,sz,face,fg,'left',w1+.5,400,1.4);
 txt(h,x0+w1+gap,337,sz,face,warm,'left',w2+.5,400,1.4);
 const sub=p.headline;
 const shift=/[。？]$/.test(sub)?12:0;
 txt(sub,540+shift,425,52,'ZenJP',fg,'center',930,400);
 const bySide=Math.min(951,540+width(sub,'ZenJP',52)/2+45);
 if(bySide<940){star(W-bySide,426,9,warm);star(bySide,426,9,warm)}
 // Lunar ephemeris and almanac
 lunar(151,926,64,b.illumination);
 txt(b.moon_line.includes('から')?b.moon_line.replace(/^月は(.+?)から、(\d+):(\d+)ごろ(.+?)。$/,'$1の月　$2時$3分ごろ$4').replace('　0','　'):'今日は一日、'+b.moon_sign+'の月',252,894,51,'SerifJP',ink,'left',764,700,.6);
 const detail = phase.days===0 ? phase.time_label+'に'+({'上弦':'半月','下弦':'半月','新月':'新月','満月':'満月'})[phase.event] : (phase.waxing?'満ちていく月':'欠けていく月');
 txt('朝4時の輝面率 '+b.illumination.toFixed(1)+'％　｜　'+detail,252,957,37,'ZenJP',p.shade,'left',765,500);
 split(1010);
 tab('星 読 み',69,1065,ink);
 txt(phase.days===0?({'上弦':'太陽と月が直角をつくる日','下弦':'太陽と月が直角をつくる朝','満月':'太陽と月が向かい合う日','新月':'太陽と月が同じ方向に並ぶ日'})[phase.event]:!b.aspect?'今日の月と暮らし':b.aspect.planets.join('と')+({'オポジション':'が向かい合う朝','トライン':'が約120度に','スクエア':'がほぼ直角に','セクスタイル':'が約60度に','コンジャンクション':'が重なる朝'})[b.aspect.aspect],280,1063,51,'SerifJP',ink,'left',736,700,.55);
 txt(p.reading[0],69,1132,44,'ZenJP',ink,'left',956,400);
 txt(p.reading[1],69,1189,44,'ZenJP',ink,'left',956,400);
 split(1237);
 tab('季節の暦',69,1295,accent);
 txt(p.season,279,1293,46,'SerifJP',ink,'left',738,700,.55);
 txt(p.seasonLines[0],69,1365,43,'ZenJP',ink,'left',956,400);
 txt(p.seasonLines[1],69,1424,43,'ZenJP',ink,'left',956,400);
 // One-line takeaway
 rule(0,1473,W,1473,'#d7b46d',4);
 txt('今日の星ことば',540,1536,38,'ZenJP',warm,'center',340,400,.5);
 star(346,1538,11,warm);star(734,1538,11,warm);
 rule(75,1538,319,1538,'#debd83',1.5);rule(761,1538,1005,1538,'#debd83',1.5);
 txt(p.action,550,1617,53,'KaiseiJP',fg,'center',957,400,.75);
 txt(p.calendar,990,248,34,'ZenJP',fg,'right',405);
 // Previously signed-off dates retain their original full JPEG bytes.
 let bytes, lines=checks, proof=cv;
 if(p.approved){
   bytes=fs.readFileSync(path.resolve(dir,p.approved));
   const orig=JSON.parse(fs.readFileSync(path.resolve(dir,p.report),'utf8')).find(row=>row.file===key+'.jpg');
   if(!orig || orig.type.map(x=>x.t).join('\n')!==checks.map(x=>x.t).join('\n'))
     throw Error('Approved page differs from current sky or text '+key);
   lines=orig.type;
   proof=await loadImage(bytes);
 } else bytes=cv.toBuffer('image/jpeg',93);
 const min=Math.min(...lines.map(x=>x.size)), bodyMin=Math.min(...[9,10,13,14].map(i=>lines[i].size));
 if(proof.width!==W || proof.height!==H || lines.length!==18 || min<32 || bodyMin<38 ||
    lines.some(q=>!q.t || /undefined|�|\n/.test(q.t) || q.x<31 || q.x+q.w>1049 || q.y-.60*q.size<130 || q.y+.60*q.size>1679))
    throw Error('Page preflight failed '+key+' '+min+' '+bodyMin+' '+lines.length);
 for (const [i,x] of lines.entries()) for (const y of lines.slice(i+1)){
   if (Math.abs(x.y-y.y)<0.49*(x.size+y.size) && x.x<y.x+y.w-.5 && y.x<x.x+x.w-.5)
     throw Error('Overlapping type '+key+' '+x.t+' '+y.t);
 }
 const image=createCanvas(1080,360),g=image.getContext('2d');
 g.drawImage(proof,0,480,1080,360,0,0,1080,360);
 const artHash=digest(g.getImageData(0,0,1080,360).data);
 if(used.has(artHash))throw Error('Duplicate art '+key);
 used.add(artHash);
 const entry={day:key, design, sha256:digest(bytes),art_sha256:artHash,moon:phase,
   sky:{moon_sign:b.moon_sign,moon_line:b.moon_line,illumination:b.illumination,
        planets:b.aspect?.planets??null,aspect:b.aspect?.aspect??null},
   calendar:p.calendar, headline:p.headline, reading:p.reading, season:p.season,
   season_lines:p.seasonLines, action:p.action,
   layout:{overlap_free:true,minimum_px:min,body_px:bodyMin}};
 fs.writeFileSync(path.join(out,key+'.jpg'),bytes,{flag:'wx'});
 fs.writeFileSync(path.join(out,key+'.json'),JSON.stringify(entry,null,2)+'\n',{flag:'wx'});
 console.log(key, phase.heading.join(' '),min,bodyMin,entry.sha256.slice(0,12));
}
(async()=>{
 fs.mkdirSync(out,{recursive:true});
 for(const p of pages) await page(p);
})().catch(e=>{console.error(e);process.exitCode=1});
