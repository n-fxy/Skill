/* Online rooms: the Claude `room` capability inside Claude, otherwise MQTT over
   secure WebSocket through two public brokers at once (Android app, browsers). */
{
const K=KG;
const BROKERS=Array.isArray(window.CHLR_BROKERS)?window.CHLR_BROKERS:['wss://broker.emqx.io:8084/mqtt','wss://broker.hivemq.com:8884/mqtt'];
const enc=new TextEncoder(),dec=new TextDecoder();
function mstr(s){const b=enc.encode(s);return[b.length>>8,b.length&255].concat(Array.from(b))}
function mpk(h,body){const out=[h];let n=body.length;do{let d=n%128;n=Math.floor(n/128);if(n)d|=128;out.push(d)}while(n);return new Uint8Array(out.concat(Array.from(body)))}

/* one auto-reconnecting MQTT 3.1.1 connection (QoS 0) */
function mqttLink(url,cid,will,sub,onMsg,onUp){
 const L={up:false,closed:false,ws:null};let tries=0,last=0,timer=0;
 L.send=b=>{try{if(L.ws&&L.ws.readyState===1)L.ws.send(b)}catch(e){}};
 L.pub=(topic,payload,retain)=>L.send(mpk(0x30|(retain?1:0),mstr(topic).concat(Array.from(payload))));
 function retry(){if(L.closed)return;clearTimeout(timer);timer=setTimeout(open,Math.min(10000,800*Math.pow(2,tries++)))}
 function open(){
  if(L.closed||L.ws)return;let ws;
  try{ws=new WebSocket(url,'mqtt')}catch(e){retry();return}
  L.ws=ws;ws.binaryType='arraybuffer';let buf=new Uint8Array(0);
  ws.onopen=()=>{last=Date.now();ws.send(mpk(0x10,mstr('MQTT').concat([4,0x26,0,30],mstr(cid),mstr(will),[0,0])))};
  ws.onmessage=e=>{last=Date.now();const d=new Uint8Array(e.data),nb=new Uint8Array(buf.length+d.length);nb.set(buf);nb.set(d,buf.length);buf=nb;
   while(buf.length>=2){let m=1,len=0,i=1,b;
    do{if(i>=buf.length)return;b=buf[i++];len+=(b&127)*m;m*=128}while((b&128)&&i<5);
    if(buf.length<i+len)return;
    const t=buf[0]>>4,f=buf[0]&15,body=buf.subarray(i,i+len);buf=buf.slice(i+len);
    if(t===2){if(body[1]!==0){ws.close();return}ws.send(mpk(0x82,[0,1].concat(mstr(sub),[0])))}
    else if(t===9){tries=0;L.up=true;onUp(true)}
    else if(t===3){const tl=body[0]<<8|body[1],off=2+tl+(((f>>1)&3)?2:0);onMsg(dec.decode(body.subarray(2,2+tl)),body.subarray(off),f&1)}}};
  ws.onclose=ws.onerror=()=>{if(L.ws!==ws)return;L.ws=null;try{ws.close()}catch(e){}if(L.up){L.up=false;onUp(false)}retry()}}
 const ping=setInterval(()=>{const ws=L.ws;if(!ws||ws.readyState!==1)return;if(Date.now()-last>50000)ws.onclose();else L.send(new Uint8Array([0xC0,0]))},15000);
 L.wake=()=>{if(!L.ws&&!L.closed){clearTimeout(timer);tries=0;open()}};
 L.end=topic=>{L.closed=true;clearInterval(ping);clearTimeout(timer);const ws=L.ws;L.ws=null;
  if(ws){try{if(ws.readyState===1){ws.send(mpk(0x31,mstr(topic)));ws.send(new Uint8Array([0xE0,0]))}ws.close()}catch(e){}}};
 open();return L}

/* a room with the same calls the Claude room has */
function mqttRoom(name){return new Promise((res,rej)=>{
 const id='p'+Array.from(crypto.getRandomValues(new Uint8Array(10)),x=>(x%36).toString(36)).join('');
 const base='charlireze/v1/'+name+'/',me=base+id,mine={},peers=new Map(),ph=new Set(),ch=new Set();
 let snap=Object.freeze([]),seq=0,done=false,nt=0,links=[];
 const notify=()=>{if(nt)return;nt=setTimeout(()=>{nt=0;const c={peers:snap};ph.forEach(h=>h(c))},0)};
 const rebuild=()=>{snap=Object.freeze([{peer:id,sameTab:true,isMe:true,presence:Object.freeze(Object.assign({},mine))}].concat(Array.from(peers,([k,v])=>({peer:k,sameTab:false,isMe:false,presence:v.p}))));notify()};
 const up=()=>links.some(l=>l.up);
 const send=()=>{seq++;const b=enc.encode(JSON.stringify({s:seq,p:mine}));links.forEach(l=>{if(l.up)l.pub(me,b,true)})};
 const onMsg=(topic,pl,ret)=>{if(topic.indexOf(base)!==0)return;const pid=topic.slice(base.length);if(!pid||pid===id||pid.indexOf('/')>=0)return;
  if(!pl.length){if(peers.delete(pid))rebuild();return}
  let d;try{d=JSON.parse(dec.decode(pl))}catch(e){return}
  if(!d||typeof d!=='object'||!d.p||typeof d.p!=='object'||Array.isArray(d.p)||!Number.isFinite(d.s))return;
  const now=Date.now(),o=peers.get(pid);
  if(o&&o.s>=d.s){if(!ret)o.seen=now;return}
  peers.set(pid,{s:d.s,p:Object.freeze(Object.assign({},d.p)),seen:ret?now-30000:now});rebuild()};
 const onUp=ok=>{if(ok)send();const u=up();ch.forEach(h=>h(u));if(ok&&!done){done=true;clearTimeout(to);res(R)}};
 const vis=()=>{if(document.visibilityState==='visible'){links.forEach(l=>l.wake());if(up())send()}};
 const R={name,peers:()=>snap,connected:up,
  presence(patch){for(const k in patch){if(patch[k]===null)delete mine[k];else mine[k]=patch[k]}rebuild();send();return Promise.resolve()},
  onPeers(h){ph.add(h);notify();return()=>ph.delete(h)},
  onConnection(h){ch.add(h);setTimeout(()=>{if(ch.has(h))h(up())},0);return()=>ch.delete(h)},
  leave(){clearInterval(hb);clearTimeout(to);document.removeEventListener('visibilitychange',vis);links.forEach(l=>l.end(me));links=[];ph.clear();ch.clear();return Promise.resolve()}};
 const to=setTimeout(()=>{if(!done){done=true;R.leave();rej({code:'offline'})}},12000);
 const hb=setInterval(()=>{if(up())send();const now=Date.now();let x=false;peers.forEach((v,k)=>{if(now-v.seen>55000){peers.delete(k);x=true}});if(x)rebuild()},20000);
 document.addEventListener('visibilitychange',vis);
 links=BROKERS.map(u=>mqttLink(u,id,me,base+'+',onMsg,onUp));
 rebuild()})}

let roomP=null;
K.getRoom=()=>roomP||(roomP=(async()=>{
 if(K.IN_CLAUDE){try{return await window.claude.use('room')}catch(e){return null}}
 if(window.WebSocket&&window.crypto&&crypto.getRandomValues)return{join:mqttRoom};
 return null})());
}
