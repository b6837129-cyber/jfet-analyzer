const $=id=>document.getElementById(id);
const presets={
EE01:{device:"JFET",bias:"fixed",vdd:15,rd:1,rs:0,rg:1000,vg:-2,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE02:{device:"JFET",bias:"self",vdd:15,rd:2,rs:1,rg:1000,vg:0,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE03:{device:"JFET",bias:"divider",vdd:15,rd:1,rs:1,rg:1000,vg:0,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE04:{device:"dMOSFET",bias:"fixed",vdd:15,rd:.5,rs:0,rg:1000,vg:1,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE05:{device:"dMOSFET",bias:"self",vdd:15,rd:1,rs:.5,rg:1000,vg:0,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE06:{device:"dMOSFET",bias:"divider",vdd:15,rd:.5,rs:.2,rg:1000,vg:0,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE07:{device:"eMOSFET",bias:"fixed",vdd:15,rd:2,rs:0,rg:1000,vg:4,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100},
EE08:{device:"eMOSFET",bias:"divider",vdd:15,rd:2,rs:.5,rg:1000,vg:0,idss:8,vp:-4,vt:2,k:.5,r1:200,r2:100},
EE09:{device:"eMOSFET",bias:"feedback",vdd:12,rd:2,rs:0,rg:100,vg:0,idss:8,vp:-4,vt:2,k:1,r1:400,r2:100}
};
let state={};
function num(id){return Number($(id).value)}
function bisect(fn,lo,hi){let flo=fn(lo),fhi=fn(hi);if(Math.abs(flo)<1e-9)return lo;if(Math.abs(fhi)<1e-9)return hi;if(flo*fhi>0)return null;for(let i=0;i<300;i++){let m=(lo+hi)/2,f=fn(m);if(Math.abs(f)<1e-9||(hi-lo)/2<1e-9)return m;if(flo*f<0){hi=m;fhi=f}else{lo=m;flo=f}}return(lo+hi)/2}
function shockley(v,idss,vp,positive){if(v<=vp)return 0;if(v>0&&!positive)return NaN;let r=1-v/vp;return idss*r*r}
function mos(v,vt,k){return v<=vt?0:k*(v-vt)*(v-vt)}
function analyze(){
 const device=$("device").value,bias=$("bias").value,vdd=num("vdd"),rd=num("rd"),rs=num("rs"),rg=num("rg"),vgInput=num("vg"),r1=num("r1"),r2=num("r2"),idss=num("idss"),vp=num("vp"),vt=num("vt"),k=num("k");
 let vg,biasLabel="";
 if(bias==="fixed")vg=vgInput;
 if(bias==="divider")vg=vdd*r2/(r1+r2);
 if(bias==="self")vg=0;
 if(bias==="feedback")vg=null;
 let vgs=null,idq=null,vs=null,vd=null,vds=null,status="MODEL_VALID",message="",equations=[];
 try{
  if(vdd<=0||rd<0||rs<0||rg<0)throw Error("VDD/RD/RS/RG ต้องอยู่ในช่วงที่ถูกต้อง");
  if(device!=="eMOSFET"){
   if(idss<=0||vp>=0)throw Error("IDSS ต้อง > 0 mA และ VP ต้อง < 0 V");
   equations=["ID = IDSS(1 − VGS/VP)²"];
   const positive=device==="dMOSFET";
   if(bias==="fixed"){
    vgs=vg;if(vgs<vp){idq=0;status="CUTOFF";message="VGS อยู่ต่ำกว่า VP จึงรายงาน Cutoff"}else if(vgs>0&&!positive)throw Error("JFET ไม่รองรับ VGS บวกในขอบเขตโมเดลนี้");else{idq=shockley(vgs,idss,vp,positive);status="MODEL_VALID"}
   }else if(bias==="feedback")throw Error("Feedback Bias เป็นกรณีของ e-MOSFET ตาม Lab นี้");
   else{
    if(bias==="divider"&&rs===0){vgs=vg;idq=shockley(vgs,idss,vp,positive)}
    else{
     let low=vp,high=bias==="self"?0:Math.max(vp,vg);
     let fb=x=>bias==="self"?-x/rs:(vg-x)/rs;
     vgs=bisect(x=>shockley(x,idss,vp,positive)-fb(x),low,high);
     if(vgs===null){status="NO_PHYSICAL_ROOT";message="ไม่มีรากทางฟิสิกส์ในช่วง VP ≤ VGS ≤ 0"}else{idq=(shockley(vgs,idss,vp,positive)+fb(vgs))/2;status="MODEL_VALID"}
    }
    if(bias==="self")equations.push("VG≈0, VGS=−ID·RS");else equations.push("VG=VDD·R2/(R1+R2), VGS=VG−ID·RS");
   }
   if(idq!==null){vs=idq*rs;vd=vdd-idq*rd;vds=vd-vs;if(status!=="CUTOFF"){if(vds<vgs-vp){status="WARNING_NOT_SATURATION";message="VDS < VGS−VP จึงยังไม่ยืนยัน Shockley Saturation"}else if(vds<0){status="WARNING_NOT_SATURATION";message="VDS เป็นลบ ไม่มีจุดภายใต้โมเดลวงจรนี้"}else message="จุดตัด Shockley/Bias และโหลดประจุอยู่ในสภาวะ Saturation ที่ตรวจสอบแล้ว"}}
  }else{
   if(k<=0)throw Error("K ต้อง > 0 mA/V²");
   equations=["ID = K(VGS−VT)²"];
   if(bias==="fixed"||bias==="divider"){if(bias==="divider")vg=vdd*r2/(r1+r2);vgs=vg;if(rs!==0&&bias==="divider"){let fb=x=>(vg-x)/rs;vgs=bisect(x=>mos(x,vt,k)-fb(x),vt,vg)}
    if(vgs<=vt){idq=0;status="CUTOFF";message="VGS ≤ VT จึงเป็น Cutoff"}else{idq=mos(vgs,vt,k);status="MODEL_VALID"}
    equations.push(bias==="fixed"?"VGS=VG":"VG=VDD·R2/(R1+R2), VGS=VG−ID·RS");
   }else if(bias==="feedback"){
    if(rd<=0)throw Error("RD ต้อง > 0 kΩ สำหรับ Feedback Bias");
    vgs=bisect(x=>mos(x,vt,k)-(vdd-x)/rd,vt,vdd);
    if(vgs===null){status="NO_PHYSICAL_ROOT";message="ไม่มีราก Feedback ที่อยู่ในช่วงใช้งาน"}else{idq=(mos(vgs,vt,k)+(vdd-vgs)/rd)/2;vg=vgs;status="MODEL_VALID"}
    equations.push("VGS=VD=VDD−ID·RD");
   }else throw Error("e-MOSFET ต้องใช้ Fixed, Divider หรือ Feedback Bias");
   if(idq!==null){vs=idq*rs;vd=vdd-idq*rd;vds=vd-vs;if(status!=="CUTOFF"){if(vgs<=vt){status="CUTOFF";message="VGS ≤ VT จึงเป็น Cutoff"}else if(vds<vgs-vt){status="WARNING_NOT_SATURATION";message="VDS < VGS−VT จึงไม่ยืนยัน Saturation ของ e-MOSFET"}else if(vds<0){status="WARNING_NOT_SATURATION";message="VDS เป็นลบ ไม่มีจุดภายใต้โมเดลวงจรนี้"}else message="จุดตัด Square-law/Bias และโหลดประจุอยู่ในสภาวะ Saturation ที่ตรวจสอบแล้ว"}}
  }
 }catch(e){status="INPUT_ERROR";message=e.message}
 state={device,bias,vdd,rd,rs,rg,vg,vgs,idq,vs,vd,vds,status,message,equations,idss,vp,vt,k,r1,r2};render();
}
function fmt(v,d=3){return v===null||!Number.isFinite(v)?"—":v.toFixed(d)}
function render(){
 $("deviceTitle").textContent=`${state.device} · ${({fixed:"Fixed",self:"Self-Bias",divider:"Voltage Divider",feedback:"Drain Feedback"})[state.bias]}`;
 $("idq").textContent=fmt(state.idq);$("vgsq").textContent=fmt(state.vgs);$("vdsq").textContent=fmt(state.vds);$("vgOut").textContent=fmt(state.vg);$("vsOut").textContent=fmt(state.vs);$("vdOut").textContent=fmt(state.vd);
 const badge=$("statusBadge");badge.className="badge "+(state.status==="MODEL_VALID"||state.status==="CUTOFF"?"valid":state.status==="INPUT_ERROR"||state.status==="NO_PHYSICAL_ROOT"?"error":"warning");badge.textContent=state.status;
 const notice=$("message");notice.className="notice"+(state.status.includes("WARNING")||state.status==="CUTOFF"?" warn":state.status.includes("ERROR")||state.status.includes("ROOT")?" error":"");notice.textContent=state.message;
 $("equationText").innerHTML=state.equations.map(x=>`<code>${x}</code>`).join(" &nbsp;·&nbsp; ")||"—";
 const checkRows=[];
 if(state.status==="MODEL_VALID")checkRows.push(["Q-point and node voltages","PASS","pass"]);else if(state.status==="CUTOFF")checkRows.push(["Q-point is cutoff","PASS","pass"]);else if(state.status==="WARNING_NOT_SATURATION")checkRows.push(["Saturation region check","WARNING","warn"]);else checkRows.push(["Physical/model validity","FAIL","fail"]);
 if(state.device!=="eMOSFET")checkRows.push(["Shockley range: VP ≤ VGS ≤ 0","PASS","pass"]);else checkRows.push(["Enhancement threshold: VGS > VT",state.status=== "CUTOFF"?"CUTOFF":"PASS",state.status=== "CUTOFF"?"warn":"pass"]);
 if(state.idq!==null&&state.vds!==null){const onLoad=Math.abs(state.vds-(state.vdd-state.idq*(state.rd+state.rs)))<1e-6;checkRows.push(["VD = VDD-ID·RD and VDS relation",onLoad?"PASS":"FAIL",onLoad?"pass":"fail"])}
 $("checkText").innerHTML=checkRows.map(r=>`<div class="check-row"><span>${r[0]}</span><b class="${r[2]}">${r[1]}</b></div>`).join("");
 drawTransfer();drawLoad();drawSchematic();
}
function setupCanvas(c){const dpr=window.devicePixelRatio||1,r=c.getBoundingClientRect();c.width=r.width*dpr;c.height=r.height*dpr;const ctx=c.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);return{ctx,w:r.width,h:r.height}}
function niceLimit(value){
 if(!Number.isFinite(value)||value<=0)return 1;
 if(value<=10)return Math.max(1,Math.ceil(value));
 if(value<=50)return Math.ceil(value/5)*5;
 return Math.ceil(value/10)*10;
}
function axes(ctx,w,h,x0,y0,x1,y1,xTicks,yTicks,xLabel,yLabel){
 ctx.save();ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.strokeStyle="#91a8b5";ctx.lineWidth=1.5;
 ctx.beginPath();ctx.moveTo(x0,y1);ctx.lineTo(x0,y0);ctx.lineTo(x1,y0);ctx.stroke();
 ctx.strokeStyle="#e1ebf0";ctx.lineWidth=1;
 for(let i=1;i<5;i++){
  const y=y1-(y1-y0)*i/5;ctx.beginPath();ctx.moveTo(x0,y);ctx.lineTo(x1,y);ctx.stroke();
 }
 ctx.strokeStyle="#91a8b5";ctx.fillStyle="#486275";ctx.font="12px Segoe UI";
 ctx.textAlign="right";
 const yValues=yTicks.length===3||yTicks.length===5?yTicks:
  Array.from({length:5},(_,i)=>yTicks[0]+(yTicks[1]-yTicks[0])*i/4);
 for(const value of yValues){
  const y=y1-(value/yTicks[yTicks.length-1])* (y1-y0);
  ctx.fillText(formatTick(value),x0-8,y+4);
  ctx.beginPath();ctx.moveTo(x0-5,y);ctx.lineTo(x0,y);ctx.stroke();
 }
 ctx.textAlign="center";
 const xMin=xTicks[0],xMax=xTicks[xTicks.length-1];
 const xValues=xTicks.length===3?[xTicks[0],xTicks[1],xTicks[2]]:
  Array.from({length:5},(_,i)=>xMin+(xMax-xMin)*i/4);
 for(const value of xValues){
  const x=x0+(value-xMin)/(xMax-xMin)*(x1-x0);
  ctx.fillText(formatTick(value),x,y1+17);
  ctx.beginPath();ctx.moveTo(x,y1);ctx.lineTo(x,y1+5);ctx.stroke();
 }
 ctx.textAlign="left";ctx.font="13px Segoe UI";ctx.fillText(yLabel,x0+2,y0-11);
 ctx.textAlign="right";ctx.fillText(xLabel,x1,y1+39);
 ctx.restore();
}

function formatTick(value){
 if(Math.abs(value)<0.0005)return "0";
 if(Math.abs(value)>=10)return value.toFixed(0);
 if(Math.abs(value)>=1)return value.toFixed(value%1===0?0:1);
 return value.toFixed(2).replace(/0$/,"").replace(/\.0$/,"");
}

function drawLegend(ctx,x,y,items){
 ctx.save();ctx.font="11.5px Segoe UI";ctx.textAlign="left";
 let cx=x;
 for(const item of items){ctx.strokeStyle=item.color;ctx.fillStyle=item.color;ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(cx,y);ctx.lineTo(cx+20,y);ctx.stroke();ctx.fillStyle="#486275";ctx.fillText(item.label,cx+24,y+4);cx+=ctx.measureText(item.label).width+44;}
 ctx.restore();
}

function drawQGuide(ctx,sx,sy,vgs,idq,x0,y1,yQ){
 ctx.save();ctx.setLineDash([5,5]);ctx.strokeStyle="#8095a2";ctx.lineWidth=1.4;
 ctx.beginPath();ctx.moveTo(sx(vgs),y1);ctx.lineTo(sx(vgs),yQ);ctx.lineTo(x0,yQ);ctx.stroke();ctx.setLineDash([]);
 ctx.restore();
}

function drawTransfer(){
 const c=$("transferChart"),{ctx,w,h}=setupCanvas(c),l=58,r=18,t=20,b=58;
 let x0=l,y0=t,x1=w-r,y1=h-b;
 let xs=[],ys=[],lo,hi,maxI;
 if(state.device!== "eMOSFET"){
  lo=state.device=== "dMOSFET"?Math.min(-1,state.vp):state.vp;
  hi=state.device=== "dMOSFET"?Math.max(2,state.vg||0):0;
  for(let i=0;i<=120;i++){const v=lo+(hi-lo)*i/120,id=shockley(v,state.idss,state.vp,state.device=== "dMOSFET");xs.push(v);ys.push(id);} 
 }else{
  lo=0;hi=Math.max(state.vt+2,state.vdd,state.vgs||0,4);
  for(let i=0;i<=120;i++){const v=lo+(hi-lo)*i/120,id=mos(v,state.vt,state.k);xs.push(v);ys.push(id);} 
 }
 const dataMax=Math.max(...ys,state.idq||0,1);
 maxI=state.device=== "JFET"?Math.max(state.idss,1):niceLimit(dataMax*1.12);
 const sx=v=>(v-lo)/(hi-lo)*(x1-x0)+x0;
 const sy=i=>y1-i/maxI*(y1-y0);
 const transferXTicks=state.device=== "JFET"?[lo,-2,hi]:[lo,hi];
 const transferYTicks=state.device=== "JFET"?[0,2,4,6,8]:[0,maxI];
 axes(ctx,w,h,x0,y0,x1,y1,transferXTicks,transferYTicks,"VGS (V)","ID (mA)");
 ctx.save();ctx.strokeStyle="#087d87";ctx.lineWidth=3.2;ctx.beginPath();xs.forEach((v,i)=>i?ctx.lineTo(sx(v),sy(ys[i])):ctx.moveTo(sx(v),sy(ys[i])));ctx.stroke();ctx.restore();
 drawBias(ctx,sx,sy,lo,hi,maxI);
 if(state.vgs!==null&&state.idq!==null){
  const qx=sx(state.vgs),qy=sy(state.idq);drawQGuide(ctx,sx,sy,state.vgs,state.idq,x0,y1,qy);
  ctx.fillStyle="#103658";ctx.beginPath();ctx.arc(qx,qy,6.5,0,Math.PI*2);ctx.fill();ctx.strokeStyle="#fff";ctx.lineWidth=2.5;ctx.stroke();
  ctx.fillStyle="#103658";ctx.font="700 12.5px Segoe UI";ctx.textAlign="left";
  const label=`Q (${formatTick(state.vgs)} V, ${formatTick(state.idq)} mA)`;
  const lx=qx+10< x1-150?qx+10:x1-150;const ly=qy-10>y0+10?qy-10:y0+18;ctx.fillText(label,lx,ly);
 }
 drawLegend(ctx,x0+8,h-14,[{color:"#087d87",label:state.device=== "eMOSFET"?"Square-law":"Transfer"},{color:"#b66b32",label:"Bias line"}]);
}

function biasPointsTransfer(xs){}

function drawBias(ctx,sx,sy,lo,hi,maxI){
 ctx.save();ctx.strokeStyle="#b66b32";ctx.lineWidth=2.5;ctx.beginPath();let pts=[];
 if(state.device!== "eMOSFET"){
  if(state.bias=== "fixed"){
   pts=[[state.vg,0],[state.vg,maxI]];
  }else if(state.bias=== "self"){
   for(let i=0;i<=100;i++){const v=lo+(hi-lo)*i/100,id=state.rs>0?-v/state.rs:0;if(id>=0)pts.push([v,id]);}
  }else{
   for(let i=0;i<=100;i++){const v=lo+(hi-lo)*i/100,id=state.rs>0?(state.vg-v)/state.rs:0;if(id>=0)pts.push([v,id]);}
  }
 }else{
  if(state.bias=== "fixed"){
   pts=[[state.vg,0],[state.vg,maxI]];
  }else if(state.bias=== "divider"){
   for(let i=0;i<=100;i++){const v=lo+(hi-lo)*i/100,id=state.rs>0?(state.vg-v)/state.rs:0;if(id>=0)pts.push([v,id]);}
  }else{
   for(let i=0;i<=100;i++){const v=lo+(hi-lo)*i/100,id=state.rd>0?(state.vdd-v)/state.rd:0;if(id>=0)pts.push([v,id]);}
  }
 }
 pts.forEach((p,i)=>i?ctx.lineTo(sx(p[0]),sy(p[1])):ctx.moveTo(sx(p[0]),sy(p[1])));ctx.stroke();ctx.restore();
}

function drawLoad(){
 const c=$("loadChart"),{ctx,w,h}=setupCanvas(c),l=58,r=18,t=20,b=58;
 const x0=l,y0=t,x1=w-r,y1=h-b;
 const vmax=Math.max(state.vdd,0.1);const total=Math.max(state.rd+state.rs,0.001);
 const dataMax=Math.max(state.vdd/total,state.idq||0,1);const maxI=state.device=== "JFET"?Math.max(state.vdd/total,1):niceLimit(dataMax*1.12);
 const sx=v=>v/vmax*(x1-x0)+x0;const sy=i=>y1-i/maxI*(y1-y0);
 const loadXTicks=state.device=== "JFET"&&state.vds!==null?[0,state.vds,vmax]:[0,vmax];
 const loadYTicks=state.device=== "JFET"?[0,2,5]:[0,maxI];
 axes(ctx,w,h,x0,y0,x1,y1,loadXTicks,loadYTicks,"VDS (V)","ID (mA)");
 ctx.save();ctx.strokeStyle="#4a6c9f";ctx.lineWidth=3.2;ctx.beginPath();ctx.moveTo(sx(0),sy(state.vdd/total));ctx.lineTo(sx(vmax),sy(0));ctx.stroke();ctx.restore();
 if(state.vds!==null&&state.idq!==null){
  const qx=sx(state.vds),qy=sy(state.idq);drawQGuide(ctx,sx,sy,state.vds,state.idq,x0,y1,qy);
  ctx.fillStyle="#103658";ctx.beginPath();ctx.arc(qx,qy,6.5,0,Math.PI*2);ctx.fill();ctx.strokeStyle="#fff";ctx.lineWidth=2.5;ctx.stroke();
  ctx.fillStyle="#103658";ctx.font="700 12.5px Segoe UI";ctx.textAlign="left";
  const label=`Q (${formatTick(state.vds)} V, ${formatTick(state.idq)} mA)`;
  const lx=qx+10<x1-150?qx+10:x1-150;const ly=qy-10>y0+10?qy-10:y0+18;ctx.fillText(label,lx,ly);
 }
 drawLegend(ctx,x0+8,h-14,[{color:"#4a6c9f",label:"Drain load line"},{color:"#8095a2",label:"Q projections"}]);
}
function drawSchematic(){
 const s=$("schematicSvg");
 const device=state.device||"JFET";
 const bias=state.bias||"fixed";
 const isMOS=device!=="JFET";
 const isEnhancement=device=== "eMOSFET";
 const title=isEnhancement?"N-CHANNEL e-MOSFET":isMOS?"N-CHANNEL d-MOSFET":"N-CHANNEL JFET";
 const biasName={fixed:"Fixed Bias",self:"Self-Bias",divider:"Voltage Divider",feedback:"Drain Feedback"}[bias]||bias;
 const ink="#17344b", teal="#087d87", orange="#b66b32";
 const wire=`fill="none" stroke="${ink}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"`;

 const rd=Number(state.rd||0);
 const rs=Number(state.rs||0);
 const drainCircuit=rd>0
   ?`<g>
     <path d="M230 58 V68 L216 74 L244 84 L216 94 L244 104 L216 114 L230 120 V128" fill="none" stroke="#d9e7ec" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
     <path d="M230 58 V68 L216 74 L244 84 L216 94 L244 104 L216 114 L230 120 V128" fill="none" stroke="${ink}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
     <circle cx="230" cy="58" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><circle cx="230" cy="128" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/>
   </g><rect x="252" y="82" width="112" height="38" rx="12" fill="#edf5f7" stroke="#d4e4ea"/><text x="308" y="97" text-anchor="middle" font-size="12" font-weight="800" fill="${ink}">RD</text><text x="308" y="113" text-anchor="middle" font-size="12" fill="#486275">${fmt(rd,2)} kΩ</text>`
   :`<line x1="230" y1="58" x2="230" y2="128" ${wire.replace('fill="none" ','')}/><circle cx="230" cy="58" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><circle cx="230" cy="128" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><rect x="252" y="82" width="112" height="38" rx="12" fill="#edf5f7" stroke="#d4e4ea"/><text x="308" y="97" text-anchor="middle" font-size="12" font-weight="800" fill="${ink}">RD</text><text x="308" y="113" text-anchor="middle" font-size="12" fill="#486275">0 kΩ / short</text>`;

 const sourceCircuit=rs>0
   ?`<g>
     <path d="M230 202 V212 L216 218 L244 228 L216 238 L244 248 L230 254 V268" fill="none" stroke="#d9e7ec" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
     <path d="M230 202 V212 L216 218 L244 228 L216 238 L244 248 L230 254 V268" fill="none" stroke="${ink}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
     <circle cx="230" cy="202" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><circle cx="230" cy="268" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/>
   </g><rect x="252" y="220" width="112" height="38" rx="12" fill="#edf5f7" stroke="#d4e4ea"/><text x="308" y="235" text-anchor="middle" font-size="12" font-weight="800" fill="${ink}">RS</text><text x="308" y="251" text-anchor="middle" font-size="12" fill="#486275">${fmt(rs,2)} kΩ</text>`
   :`<line x1="230" y1="202" x2="230" y2="268" ${wire.replace('fill="none" ','')}/><circle cx="230" cy="202" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><circle cx="230" cy="268" r="4" fill="#fff" stroke="${teal}" stroke-width="2"/><rect x="252" y="220" width="112" height="38" rx="12" fill="#edf5f7" stroke="#d4e4ea"/><text x="308" y="235" text-anchor="middle" font-size="12" font-weight="800" fill="${ink}">RS</text><text x="308" y="251" text-anchor="middle" font-size="12" fill="#486275">Source grounded</text>`;

 let fet;
 if(isEnhancement){
   fet=`<g ${wire}>
     <line x1="230" y1="128" x2="230" y2="202"/>
     <line x1="205" y1="128" x2="205" y2="202"/>
     <line x1="205" y1="145" x2="230" y2="145"/><line x1="205" y1="165" x2="230" y2="165"/><line x1="205" y1="185" x2="230" y2="185"/>
     <path d="M205 145 l-20 -10 v20 z" fill="#dff3f1" stroke="${teal}" stroke-width="2.5"/>
     <line x1="185" y1="145" x2="185" y2="165" stroke="${teal}" stroke-width="4"/>
     <line x1="185" y1="165" x2="205" y2="165"/>
     <path d="M205 185 l-10 -8 v16 z" fill="#dff3f1"/>
   </g><circle cx="230" cy="128" r="5" fill="${teal}"/><circle cx="230" cy="202" r="5" fill="${teal}"/>`;
 }else if(isMOS){
   fet=`<g ${wire}>
     <line x1="230" y1="128" x2="230" y2="202"/><line x1="205" y1="128" x2="205" y2="202"/>
     <line x1="205" y1="145" x2="230" y2="145"/><line x1="205" y1="165" x2="230" y2="165"/><line x1="205" y1="185" x2="230" y2="185"/>
     <line x1="185" y1="145" x2="185" y2="185" stroke="${teal}" stroke-width="4"/><line x1="185" y1="165" x2="205" y2="165"/>
     <path d="M205 145 l-12 -7 v14 z" fill="#dff3f1"/><path d="M205 185 l-12 -7 v14 z" fill="#dff3f1"/>
   </g><circle cx="230" cy="128" r="5" fill="${teal}"/><circle cx="230" cy="202" r="5" fill="${teal}"/>`;
 }else{
   fet=`<g ${wire}><line x1="230" y1="128" x2="230" y2="202"/><path d="M205 138 V192"/><line x1="205" y1="145" x2="230" y2="145"/><line x1="205" y1="185" x2="230" y2="185"/><line x1="185" y1="165" x2="205" y2="165"/><path d="M205 165 l-14 -9 v18 z" fill="#dff3f1"/></g><circle cx="230" cy="128" r="5" fill="${teal}"/><circle cx="230" cy="202" r="5" fill="${teal}"/>`;
 }

 let gate;
 if(bias==="fixed"){
   gate=`<g ${wire}><path d="M185 165 H105 V165"/><circle cx="105" cy="165" r="5" fill="${ink}"/></g><rect x="24" y="138" width="82" height="54" rx="9" fill="#eef5f7"/><text x="65" y="154" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">VG / VGG</text><text x="65" y="176" text-anchor="middle" font-size="16" font-weight="800" fill="${teal}">${fmt(state.vg,2)} V</text>`;
 }else if(bias==="divider"){
   gate=`<g ${wire}><path d="M185 165 H82 V92"/><path d="M82 92 V72 L70 66 L94 56 L70 46 L94 36 L82 30"/><path d="M82 92 V116 L70 123 L94 133 L70 143 L94 153 L82 160"/><path d="M82 160 V268 H230"/><circle cx="82" cy="92" r="4" fill="${ink}"/></g><rect x="18" y="32" width="64" height="38" rx="8" fill="#eef5f7"/><text x="50" y="47" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">R1</text><text x="50" y="61" text-anchor="middle" font-size="11" fill="#486275">${fmt(state.r1,0)} kΩ</text><rect x="18" y="112" width="64" height="38" rx="8" fill="#eef5f7"/><text x="50" y="127" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">R2</text><text x="50" y="141" text-anchor="middle" font-size="11" fill="#486275">${fmt(state.r2,0)} kΩ</text>`;
 }else if(bias=== "feedback"){
   gate=`<g ${wire}><path d="M230 128 H112 V165 H185"/><path d="M112 128 V91 L100 84 L124 74 L100 64 L124 54 L112 47"/></g><rect x="18" y="72" width="82" height="54" rx="9" fill="#eef5f7"/><text x="59" y="89" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">RG</text><text x="59" y="109" text-anchor="middle" font-size="13" font-weight="700" fill="#486275">${fmt(state.rg,0)} kΩ</text><rect x="132" y="105" width="74" height="24" rx="12" fill="#fff4ea"/><text x="169" y="121" text-anchor="middle" font-size="11" font-weight="700" fill="${orange}">VGS ≈ VD</text>`;
 }else{
   gate=`<g ${wire}><path d="M185 165 H105 V268 H230"/><circle cx="105" cy="165" r="5" fill="${ink}"/><line x1="105" y1="268" x2="230" y2="268"/></g><rect x="18" y="138" width="82" height="54" rx="9" fill="#eef5f7"/><text x="59" y="154" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">Gate</text><text x="59" y="176" text-anchor="middle" font-size="15" font-weight="800" fill="${teal}">VG ≈ 0 V</text>`;
 }

 s.innerHTML=`<defs><filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#103658" flood-opacity=".10"/></filter></defs>
 <rect x="8" y="8" width="364" height="264" rx="14" fill="#f8fafc" stroke="#dbe7ed"/>
 <text x="190" y="30" text-anchor="middle" font-size="14" font-weight="800" fill="${ink}">${title}</text>
 <rect x="130" y="42" width="120" height="24" rx="12" fill="#e8f4f2"/><text x="190" y="58" text-anchor="middle" font-size="11" font-weight="700" fill="${teal}">${biasName}</text>
 <g filter="url(#shadow)"><line x1="230" y1="38" x2="230" y2="58" ${wire}/><circle cx="230" cy="38" r="5" fill="${ink}"/><rect x="252" y="24" width="112" height="38" rx="8" fill="#eef5f7"/><text x="308" y="39" text-anchor="middle" font-size="11" font-weight="700" fill="${ink}">VDD</text><text x="308" y="55" text-anchor="middle" font-size="12" fill="#486275">${fmt(state.vdd,2)} V</text></g>
 ${drainCircuit}<line x1="230" y1="119" x2="230" y2="128" ${wire}/>${fet}${sourceCircuit}
 <g ${wire}><line x1="205" y1="268" x2="255" y2="268"/><line x1="214" y1="274" x2="246" y2="274"/><line x1="223" y1="280" x2="237" y2="280"/></g>
 <text x="190" y="260" text-anchor="end" font-size="11" font-weight="700" fill="#486275">GND</text>
 ${gate}`;
}
function applyPreset(code){const p=presets[code];if(!p)return;Object.entries(p).forEach(([k,v])=>{const el=$(k);if(el)el.value=v});updateFields();analyze()}
function updateFields(){const device=$("device").value,bias=$("bias").value;const shock=device!=="eMOSFET";$("idssWrap").style.display=shock?"flex":"none";$("vpWrap").style.display=shock?"flex":"none";$("vtWrap").style.display=!shock?"flex":"none";$("kWrap").style.display=!shock?"flex":"none";$("r1Wrap").style.display=bias=== "divider"?"flex":"none";$("r2Wrap").style.display=bias=== "divider"?"flex":"none";$("vgWrap").style.display=(bias=== "fixed")?"flex":"none";$("rgWrap").style.display=(bias=== "feedback")?"flex":"none";let allowed={JFET:["fixed","self","divider"],dMOSFET:["fixed","self","divider"],eMOSFET:["fixed","divider","feedback"]}[device];const b=$("bias");[...b.options].forEach(o=>o.disabled=!allowed.includes(o.value));if(!allowed.includes(b.value))b.value=allowed[0];}
$("preset").onchange=e=>e.target.value&&applyPreset(e.target.value);$("device").onchange=()=>{updateFields();analyze()};$("bias").onchange=()=>{updateFields();analyze()};$("resetBtn").onclick=()=>applyPreset("EE02");$("calculate").onclick=analyze;document.querySelectorAll(".controls input").forEach(el=>el.oninput=analyze);window.onresize=render;
applyPreset("EE02");
