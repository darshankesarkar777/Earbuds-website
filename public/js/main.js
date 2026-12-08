const $=id=>document.getElementById(id),$$=s=>[...document.querySelectorAll(s)];
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
/* ---------- page chrome (works without WebGL) ---------- */
const nav=$('nav');
$('menu').onclick=()=>{const o=nav.classList.toggle('open');$('menu').setAttribute('aria-expanded',o)};
$('links').onclick=()=>{nav.classList.remove('open');$('menu').setAttribute('aria-expanded',false)};
if(!still&&'IntersectionObserver'in window){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.remove('pre');io.unobserve(e.target)}}),{threshold:.12});
 $$('.chapter .copy,.tile,figure').forEach(el=>{if(el.getBoundingClientRect().top>innerHeight){el.classList.add('pre');io.observe(el)}})}

(function(){
const D=window.OVAE_DATA;
const cv=$('c'),gl=cv.getContext('webgl2',{antialias:true,premultipliedAlpha:true});
if(!gl){$('err').hidden=false;$('dock').hidden=true;return}
const VS=`#version 300 es
layout(location=0)in vec3 p;layout(location=1)in vec4 n;uniform mat4 VP,M;out vec3 wp,wn;out float ao;
void main(){vec4 w=M*vec4(p/500.,1);wp=w.xyz;wn=mat3(M)*n.xyz;ao=n.w;gl_Position=VP*w;}`;
const FS=`#version 300 es
precision highp float;in vec3 wp,wn;in float ao;uniform vec3 eye,base,emis;uniform float metal,rough,glow;uniform vec4 pick;uniform float fade;out vec4 o;
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
float box(vec3 r,vec3 d,float s,float soft){return smoothstep(s-soft,s+soft,dot(r,normalize(d)));}
vec3 env(vec3 r,float k){float s=.03+k*k*.5;
 vec3 c=mix(vec3(.16,.155,.15),vec3(.52,.54,.57),smoothstep(-.5-s,.5+s,r.y));
 c+=vec3(1.5)*box(r,vec3(-.6,.7,.55),.88,s)+vec3(.8)*box(r,vec3(.9,.25,.25),.9,s)+vec3(.9)*box(r,vec3(.2,.45,-.9),.92,s);return c;}
vec3 light(vec3 N,vec3 V,vec3 L,vec3 col,vec3 F0,vec3 alb){
 vec3 H=normalize(L+V);float nl=max(dot(N,L),0.),nv=max(dot(N,V),.05),nh=max(dot(N,H),0.),a=rough*rough,a2=a*a;
 float d=nh*nh*(a2-1.)+1.,Dg=a2/(3.14159*d*d),G=.5/(nl*(nv*(1.-a)+a)+nv*(nl*(1.-a)+a)+1e-4);
 vec3 F=F0+(1.-F0)*pow(1.-max(dot(V,H),0.),5.);return (alb+F*Dg*G*3.14159)*col*nl;}
void main(){
 if(fade<1.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>fade)discard;
 if(pick.a>0.){o=pick;return;}
 vec3 N=normalize(wn),V=normalize(eye-wp);if(!gl_FrontFacing&&dot(N,V)<0.)N=-N;
 vec3 b=lin(base),F0=mix(vec3(.04),b,metal),alb=b*(1.-metal);
 vec3 c=light(N,V,normalize(vec3(-.5,.75,.6)),vec3(.62,.6,.57),F0,alb)+light(N,V,normalize(vec3(.8,.3,.4)),vec3(.2,.21,.24),F0,alb)+light(N,V,normalize(vec3(.1,.5,-.9)),vec3(.24),F0,alb);
 vec3 irr=mix(vec3(.30,.29,.28),vec3(.55,.56,.58),N.y*.5+.5);
 float nv=max(dot(N,V),0.);vec3 F=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
 c+=alb*irr*ao+env(reflect(-V,N),rough)*F*mix(1.,ao,.8)*(1.-rough*.45);
 c*=mix(1.,ao,.35);c+=lin(emis)*glow*1.6;
 c=mix(c,.82+.18*(1.-exp(-(c-.82)/.18)),step(.82,c));
 o=vec4(pow(c,vec3(1./2.2)),1);}`;
const SV=`#version 300 es
layout(location=0)in vec2 p;uniform mat4 VP;uniform vec4 s;out vec2 q;void main(){q=p;gl_Position=VP*vec4(s.x+p.x*s.z,-.2,s.y+p.y*s.w,1);}`;
const SF=`#version 300 es
precision highp float;in vec2 q;uniform float a;out vec4 o;void main(){float d=length(q);o=vec4(0,0,0,a*pow(max(1.-d,0.),1.6));}`;
function prog(v,f){const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);const u={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n]=gl.getUniformLocation(p,n)}return{p,u}}
const P=prog(VS,FS),S=prog(SV,SF);
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer;
const parts=D.parts.map(q=>{const v=gl.createVertexArray();gl.bindVertexArray(v);
 const buf=(t,d)=>{const b=gl.createBuffer();gl.bindBuffer(t,b);gl.bufferData(t,d,gl.STATIC_DRAW)};
 buf(gl.ARRAY_BUFFER,bytes(q.p));gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.SHORT,false,0,0);
 buf(gl.ARRAY_BUFFER,bytes(q.n));gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.BYTE,true,0,0);
 const ix=bytes(q.i);buf(gl.ELEMENT_ARRAY_BUFFER,ix);return{node:q.node,mat:q.mat,v,count:ix.byteLength/2}});
const quad=gl.createVertexArray();gl.bindVertexArray(quad);{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0)}
const mul=(a,b)=>{const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o};
const T=(x,y,z)=>new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]);
const RX=a=>new Float32Array([1,0,0,0,0,Math.cos(a),Math.sin(a),0,0,-Math.sin(a),Math.cos(a),0,0,0,0,1]);
const RY=a=>new Float32Array([Math.cos(a),0,-Math.sin(a),0,0,1,0,0,Math.sin(a),0,Math.cos(a),0,0,0,0,1]);
const ease=u=>u*u*(3-2*u),clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),mix=(a,b,t)=>a+(b-a)*t;

const {PIV,BX,BY}=D.meta;
let color=0;
const want={lid:0,L:0,R:0,detail:0},now={lid:0,L:0,R:0,detail:0};
function budMatrix(side,u,det){
 const up=ease(clamp(u/.55,0,1)),out=ease(clamp((u-.55)/.45,0,1));
 let p=[side*(BX+24*out),BY+30*up-14*out,24*out],yaw=side*.5*out;
 if(det>0&&side>0){const e=ease(det);p=[mix(p[0],0,e),mix(p[1],86,e),mix(p[2],20,e)];yaw=mix(yaw,0,e)}
 return mul(T(...p),RY(yaw));
}
const matrices=s=>({base:T(0,0,0),lid:mul(T(...PIV),RX(-ease(s.lid)*112*Math.PI/180)),budR:budMatrix(1,s.R,s.detail),budL:budMatrix(-1,s.L,0)});
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
const TAN=Math.tan(14*Math.PI/180),IDS={lid:1,budL:2,budR:3,base:4};
/* pose: az, el, t (look-at), r (radius to fit, mm), x,y,w,h (screen region as fractions) */
function viewProj(c){
 const asp=cv.width/cv.height,f=1/TAN,n=5,far=3000,d=c.r/(TAN*Math.max(.12,Math.min(c.h,c.w*asp)));
 const e=[c.t[0]+d*Math.cos(c.el)*Math.sin(c.az),c.t[1]+d*Math.sin(c.el),c.t[2]+d*Math.cos(c.el)*Math.cos(c.az)];
 const proj=new Float32Array([f/asp,0,0,0,0,f,0,0,-(2*c.x-1),-(1-2*c.y),(far+n)/(n-far),-1,0,0,2*far*n/(n-far),0]);
 const view=mul(mul(T(0,0,-d),RX(c.el)),mul(RY(-c.az),T(-c.t[0],-c.t[1],-c.t[2])));
 return{vp:mul(proj,view),eye:e};
}
function draw(c,s,picking){
 const {vp,eye}=viewProj(c),M=matrices(s);
 gl.viewport(0,0,cv.width,cv.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
 if(!picking&&c.el>0&&s.detail<1){gl.useProgram(S.p);gl.uniformMatrix4fv(S.u.VP,false,vp);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);gl.bindVertexArray(quad);
  const k=(1-s.detail)*Math.min(1,c.el*6),sh=(x,z,w,h,a)=>{gl.uniform4f(S.u.s,x,z,w,h);gl.uniform1f(S.u.a,a*k);gl.drawArrays(gl.TRIANGLES,0,6)};
  sh(0,0,46,30,.34);sh(0,0,28,17,.36);for(const[n,u]of[['budL',s.L],['budR',s.R]])if(u>.6)sh(M[n][12],M[n][14],13,11,.18*(u-.6)/.4);
  gl.disable(gl.BLEND);gl.depthMask(true)}
 gl.useProgram(P.p);gl.uniformMatrix4fv(P.u.VP,false,vp);gl.uniform3fv(P.u.eye,eye);
 for(const q of parts){
  const fade=q.node==='budR'?1:1-s.detail;if(fade<=0||(picking&&fade<.5))continue;
  const m=D.mats[q.mat];gl.uniformMatrix4fv(P.u.M,false,M[q.node]);gl.uniform1f(P.u.fade,fade);
  gl.uniform3fv(P.u.base,hex(m.c[color]));gl.uniform3fv(P.u.emis,m.e?hex(m.e):[0,0,0]);gl.uniform1f(P.u.glow,m.e?1:0);
  gl.uniform1f(P.u.metal,m.m);gl.uniform1f(P.u.rough,m.r);
  gl.uniform4f(P.u.pick,picking?IDS[q.node]/255:0,0,0,picking?1:0);
  gl.bindVertexArray(q.v);gl.drawElements(gl.TRIANGLES,q.count,gl.UNSIGNED_SHORT,0)}
}
/* ---------- scroll choreography ---------- */
const TAU=Math.PI*2;
const K={ // az turns accumulate so the model keeps rotating as you scroll
 hero:{az:-.35,el:.28,t:[0,27,0],r:34,side:0},
 stone:{az:1.05,el:.14,t:[0,26,0],r:42,side:1},
 open:{az:TAU-.42,el:.6,t:[0,35,0],r:47,side:-1,lid:1},
 lift:{az:TAU+.12,el:.2,t:[0,40,0],r:58,side:1,lid:1,L:1,R:1},
 mesh:{az:TAU-.8,el:.12,t:[0,77,20],r:23,side:-1,lid:1,L:1,R:1,detail:1},
 contacts:{az:TAU-.5,el:-.82,t:[0,70,20],r:23,side:1,lid:1,L:1,R:1,detail:1},
 usb:{az:TAU,el:-1.28,t:[0,14,0],r:41,side:-1},
 tech:{az:TAU+.85,el:.3,t:[0,77,20],r:23,side:1,lid:1,R:1,detail:1},
 spec:{az:2*TAU,el:.06,t:[0,25,0],r:42,side:-1},
 finish:{az:2*TAU+.18,el:.24,t:[0,37,0],r:58,side:0,lid:1,L:1,R:1}};
const chapters=$$('.chapter'),bands=$$('.band,footer');
let marks=[],narrow=false,slotBox=null;
function measure(){
 const dpr=Math.min(devicePixelRatio,narrow?1.75:2),w=cv.clientWidth,h=cv.clientHeight;
 narrow=innerWidth<=860;cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);
 marks=chapters.map(el=>({k:el.dataset.k,el,top:el.offsetTop,h:el.offsetHeight}));
 const s=$('slot').getBoundingClientRect();slotBox={y:(s.top+scrollY+s.height/2)/h,h:s.height/h};
}
function region(k){
 if(k==='hero')return{x:.5,y:slotBox.y,w:narrow?.94:.8,h:slotBox.h*1.06};
 if(k==='finish')return{x:.5,y:.5,w:narrow?.96:.8,h:narrow?.42:.52};
 if(narrow){if(k==='spec')return{x:.5,y:.3,w:.9,h:.36};
  const vh=cv.clientHeight,m=marks.find(m=>m.k===k),free=clamp(vh-92-m.el.querySelector('.copy').offsetHeight-66,vh*.2,vh*.52);
  return{x:.5,y:(66+free/2)/vh,w:.9,h:free/vh*(k==='usb'?.8:.92)}}
 const s=K[k].side;return{x:s>0?.71:.29,y:.5,w:.46,h:.68};
}
const poseOf=k=>({az:K[k].az,el:K[k].el,t:K[k].t,r:K[k].r,...region(k)});
const lerpPose=(a,b,u)=>{const o={t:a.t.map((v,i)=>mix(v,b.t[i],u))};for(const n of['az','el','r','x','y','w','h'])o[n]=mix(a[n],b[n],u);return o};
function scrollTarget(){
 // each chapter holds its pose while it fills the screen, then eases to the next
 const vh=cv.clientHeight,pos=scrollY+vh/2,c=marks.map(m=>({k:m.k,a:m.top+Math.min(m.h,vh)*.5-vh*.12,b:m.top+m.h-Math.min(m.h,vh)*.5+vh*.12}));
 let i=0;while(i<c.length-1&&pos>c[i].b)i++;
 if(i===0||pos>=c[i].a)return{pose:poseOf(c[i].k),k:c[i].k};
 const u=ease(clamp((pos-c[i-1].b)/(c[i].a-c[i-1].b),0,1));
 return{pose:lerpPose(poseOf(c[i-1].k),poseOf(c[i].k),u),k:u<.5?c[i-1].k:c[i].k};
}
let cam=null,active=null,override=null,user={az:0,el:0,zoom:1},raf=0,last=0;
function setState(o){want.lid=o.lid||0;want.L=o.L||0;want.R=o.R||0;want.detail=o.detail||0;labels()}
function covered(){ // true when opaque bands hide the whole stage
 const vh=innerHeight;return bands.some(b=>{const r=b.getBoundingClientRect();return r.top<=70&&r.bottom>=vh-1})}
function tick(t){
 raf=0;const dt=Math.min((t-last)/1000||.016,.1);last=t;let busy=false;
 const sc=scrollTarget();
 if(sc.k!==active){active=sc.k;override=null;user={az:0,el:0,zoom:1};setState(K[active])}
 if(override&&Math.abs(scrollY-override.at)>90){override=null;setState(K[active])}
 const step=(k,rate)=>{const d=want[k]-now[k];if(d){now[k]=still?want[k]:now[k]+Math.sign(d)*Math.min(Math.abs(d),dt*rate);busy=true}};
 // lid opens before a bud leaves; buds are home before it shuts
 const seated=now.L===0&&now.R===0;
 if(!(want.lid===0&&!seated))step('lid',1.8);else busy=true;
 if(now.lid>.85||want.L===0)step('L',1.4);
 if(now.lid>.85||want.R===0)step('R',1.4);
 if(want.detail===0||now.R>.9)step('detail',1.8);
 let goal=sc.pose;
 // the final scene scrolls away with its section instead of sliding under the footer text
 const fin=marks[marks.length-1];goal={...goal,y:goal.y-Math.max(0,scrollY-fin.top)/cv.clientHeight};
 if(override)goal={...goal,...override.pose};
 goal={...goal,az:goal.az+user.az,el:clamp(goal.el+user.el,-1.45,1.4),r:goal.r/user.zoom};
 if(!cam)cam=still?goal:{...goal,az:goal.az-1.5,r:goal.r*1.25};
 const k=still?1:1-Math.exp(-dt*6);
 const diff=Math.abs(goal.az-cam.az)+Math.abs(goal.el-cam.el)+Math.abs(goal.r-cam.r)*.01+Math.abs(goal.x-cam.x)+Math.abs(goal.y-cam.y)+Math.abs(goal.t[1]-cam.t[1])*.01;
 cam=diff>.001?lerpPose(cam,goal,k):goal;if(diff>.001)busy=true;
 const hide=covered();
 $('dock').classList.toggle('off',hide||bands.some(b=>{const r=b.getBoundingClientRect();return r.top<(b.tagName==='FOOTER'?innerHeight-40:innerHeight*.6)&&r.bottom>innerHeight-60})||(narrow&&active==='spec'&&$('specs').querySelector('table').getBoundingClientRect().top<innerHeight*.45));
 if(!hide){draw(cam,now);document.documentElement.style.setProperty('--gx',cam.x*100+'%');document.documentElement.style.setProperty('--gy',cam.y*100+'%')}
 if(busy)go();
}
function go(){if(!raf)raf=requestAnimationFrame(tick)}
/* ---------- controls (same interactions as the standalone viewer) ---------- */
function labels(){const s=narrow;$('lid').textContent=want.lid?(s?'Close':'Close lid'):(s?'Open':'Open lid');
 $('bl').textContent=(want.L?(s?'↓ L':'Return left'):(s?'↑ L':'Remove left'));$('br').textContent=(want.R?(s?'↓ R':'Return right'):(s?'↑ R':'Remove right'))}
function hold(pose){override={at:scrollY,pose};user={az:0,el:0,zoom:1}}
function framed(){ // keep everything in view when parts move by hand
 const out=want.L||want.R;hold({t:[0,out?38:want.lid?35:27,0],r:out?60:want.lid?47:K[active].side?42:40,el:Math.max(K[active].el,.2)})}
function toggleLid(){want.detail=0;want.lid=want.lid?0:1;if(!want.lid)want.L=want.R=0;framed();labels();go()}
function toggleBud(n){want.detail=0;want[n]=want[n]?0:1;if(want[n])want.lid=1;framed();labels();go()}
$('lid').onclick=toggleLid;$('bl').onclick=()=>toggleBud('L');$('br').onclick=()=>toggleBud('R');
const nearest=a=>a+TAU*Math.round((cam.az-a)/TAU);
const VIEWS={front:()=>{setState({lid:want.lid,L:want.L,R:want.R});framed();Object.assign(override.pose,{az:nearest(0),el:.08})},
 top:()=>{setState({lid:1});hold({az:nearest(0),el:.85,t:[0,35,0],r:47})},
 under:()=>{setState({});hold({az:nearest(0),el:-1.35,t:[0,12,0],r:41})},
 bud:()=>{setState({lid:1,R:1,detail:1});hold({az:nearest(-.75),el:.12,t:[0,77,20],r:23})}};
$('views').onclick=e=>{const v=e.target.dataset.v;if(v){VIEWS[v]();go()}};
const zoom=f=>{user.zoom=clamp(user.zoom*f,.6,2);go()};
$('zi').onclick=()=>zoom(1.2);$('zo').onclick=()=>zoom(1/1.2);
$('more').onclick=()=>{const o=$('dock').classList.toggle('more');$('more').setAttribute('aria-pressed',o);$('more').textContent=o?'Parts':'Views'};
const NAMES=['White','Mint green','Dark gray'];
function setColor(i){color=i;$$('.sw').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.c===i));
 document.documentElement.style.setProperty('--tint',[0,2,4].map(j=>parseInt(['EEE9DD','9FE0BE','9AA8B8'][i].substr(j,2),16)));stills();go()}
for(const[host,named]of[['colors',false],['names',true]])NAMES.forEach((n,i)=>{const b=document.createElement('button');b.className='sw';b.dataset.c=i;b.setAttribute('aria-label',n+' finish');b.title=n;b.setAttribute('aria-pressed',i===0);
 b.innerHTML=`<i style="background:${D.mats.body.c[i]}"></i>`+(named?n:'');b.onclick=()=>setColor(i);$(host).appendChild(b)});
$('dots').innerHTML=D.mats.body.c.map((c,i)=>`<button class="sw" data-c="${i}" aria-label="${NAMES[i]} finish" aria-pressed="${!i}" style="border-radius:50%;padding:3px"><i style="background:${c};width:42px;height:42px"></i></button>`).join('');
$('dots').onclick=e=>{const b=e.target.closest('button');if(b)setColor(+b.dataset.c)};
/* drag, pinch, tap. Plain wheel scrolls the page; ctrl+wheel or trackpad pinch zooms */
const ptr=new Map();let moved=0,pinch=0;
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);ptr.set(e.pointerId,[e.clientX,e.clientY]);if(ptr.size===1)moved=0;else moved=99;pinch=0};
cv.onpointermove=e=>{const o=ptr.get(e.pointerId);if(!o)return;const dx=e.clientX-o[0],dy=e.clientY-o[1];ptr.set(e.pointerId,[e.clientX,e.clientY]);
 if(ptr.size===2){const[a,b]=[...ptr.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pinch)zoom(d/pinch);pinch=d}
 else{moved+=Math.abs(dx)+Math.abs(dy);user.az-=dx*.008;if(e.pointerType!=='touch')user.el=clamp(user.el+dy*.008,-1.9,1.9);cam.az-=dx*.008;go()}};
cv.onpointercancel=e=>ptr.delete(e.pointerId);
cv.onpointerup=e=>{ptr.delete(e.pointerId);if(moved>6)return;
 const r=cv.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)/r.width*cv.width),y=Math.floor((1-(e.clientY-r.top)/r.height)*cv.height),px=new Uint8Array(4);
 draw(cam,now,true);gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);draw(cam,now);
 if(px[0]===1||px[0]===4)toggleLid();else if(px[0]===2)toggleBud('L');else if(px[0]===3)toggleBud('R')};
cv.addEventListener('wheel',e=>{if(e.ctrlKey||e.metaKey){e.preventDefault();zoom(Math.exp(-e.deltaY*.01))}},{passive:false});
/* ---------- lifestyle scenes: painted backdrops with live renders of the same model ---------- */
const SCENES={
 dawn:{sky:['#27324f','#c9867a','#f3c99a'],ground:['#6b5560','#2a2330'],pose:{az:.12,el:.2,t:[0,40,0],r:56,x:.5,y:.55,w:.94,h:.6},state:{lid:1,L:1,R:1,detail:0},
  paint(g,W,H){const s=g.createRadialGradient(W*.5,H*.5,0,W*.5,H*.5,W*.55);s.addColorStop(0,'#fff1d0');s.addColorStop(.28,'#ffd9a4cc');s.addColorStop(1,'#ffd9a400');g.fillStyle=s;g.fillRect(0,0,W,H);
   for(const[y,a,c]of[[.55,40,'#8a6a74'],[.6,28,'#6f5663']]){g.fillStyle=c;g.beginPath();g.moveTo(0,H);for(let x=0;x<=W;x+=20)g.lineTo(x,H*y+Math.sin(x/130+a)*a);g.lineTo(W,H);g.fill()}}},
 desk:{sky:['#d9d2c6','#b9ac9a','#a8998a'],ground:['#8a6f57','#4a392d'],pose:{az:-.45,el:.5,t:[0,35,0],r:46,x:.5,y:.57,w:.8,h:.6},state:{lid:1,L:0,R:0,detail:0},
  paint(g,W,H){g.save();g.transform(1,0,-.55,1,W*.35,0);g.fillStyle='#fff6e455';for(let i=0;i<4;i++)g.fillRect(i*190+60,0,120,H*.66);g.restore()}},
 night:{sky:['#060a18','#13203f','#2b3560'],ground:['#1b2033','#07090f'],pose:{az:-.4,el:.18,t:[0,26,0],r:38,x:.5,y:.58,w:.72,h:.5},state:{lid:0,L:0,R:0,detail:0},
  paint(g,W,H){let n=7;const rnd=()=>(n=(n*16807)%2147483647)/2147483647;for(let i=0;i<90;i++){const x=rnd()*W,y=H*(.28+rnd()*.34),r=5+rnd()**3*34;g.fillStyle=['#ffc47a','#7fb2ff','#ff8fa8','#d8e4ff'][i%4]+'3a';g.beginPath();g.arc(x,y,r,0,TAU);g.fill()}}}};
function stills(){
 const W=cv.width,H=cv.height;cv.width=800;cv.height=1000;
 for(const c of $$('canvas[data-s]')){const s=SCENES[c.dataset.s],g=c.getContext('2d'),w=c.width,h=c.height;
  const grad=(y0,y1,cols)=>{const l=g.createLinearGradient(0,y0,0,y1);cols.forEach((v,i)=>l.addColorStop(i/(cols.length-1),v));return l};
  g.fillStyle=grad(0,h*.66,s.sky);g.fillRect(0,0,w,h);s.paint(g,w,h);
  g.fillStyle=grad(h*.64,h,s.ground);g.fillRect(0,h*.64,w,h*.36);g.fillStyle='#ffffff30';g.fillRect(0,h*.64,w,2);
  draw(s.pose,s.state);g.drawImage(cv,0,0,w,h)}
 cv.width=W;cv.height=H;if(cam)draw(cam,now);
}
addEventListener('scroll',()=>{nav.classList.toggle('on',scrollY>20);go();
 let cur=null;for(const a of $$('#links a')){const s=document.querySelector(a.getAttribute('href'));if(s.getBoundingClientRect().top<innerHeight*.5)cur=a;a.removeAttribute('aria-current')}cur&&cur.setAttribute('aria-current','true')},{passive:true});
let rs=0;addEventListener('resize',()=>{clearTimeout(rs);rs=setTimeout(()=>{measure();labels();go()},80)});
measure();labels();stills();go();
document.fonts&&document.fonts.ready.then(()=>{measure();go()});
window.__ovae={now,want,get cam(){return cam}};
})();
