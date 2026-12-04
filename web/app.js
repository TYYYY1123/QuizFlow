"use strict";
const KEY="quizflow.web.v1";
const TYPES=["单选题","多选题","判断题","简答题","案例分析题"];
const MODES=["顺序练习","随机练习","模拟考试","错题重做"];
const FLOWERS={daisy:["小雏菊",3,3,"#F6D66D","#FFFCED"],tulip:["郁金香",5,4,"#D9959D","#F1B9BD"],lavender:["薰衣草",8,5,"#9A86B7","#C0ACDC"],sunflower:["向日葵",10,6,"#A67938","#F5CA63"]};
const fresh=()=>({banks:[],bank:null,session:null,history:[],sun:0,water:0,rewards:{},plants:[],next:1});
const escapeHtml=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function normalize(q){
  if(!q||typeof q.stem!=="string"||typeof q.answer!=="string"||!q.stem.trim()||!q.answer.trim())throw Error("题干和答案不能为空");
  const kind=q.kind||TYPES[0];if(!TYPES.includes(kind))throw Error("不支持的题型");
  let options={};
  if(q.options&&typeof q.options==="object"&&!Array.isArray(q.options))for(const [k,v] of Object.entries(q.options)){
    if(!/^[A-H]$/.test(k)||typeof v!=="string"||!v.trim())throw Error("选项须为 A-H 与非空文字");
    options[k]=v.trim();
  }
  let answer=q.answer.trim();
  if(kind===TYPES[2]&&!Object.keys(options).length){options={A:"正确",B:"错误"};answer=({"正确":"A","对":"A","错误":"B","错":"B"})[answer]||answer}
  if(TYPES.indexOf(kind)<3){
    answer=[...new Set(answer.toUpperCase().replace(/[\s,，、]/g,""))].sort().join("");
    if(Object.keys(options).length<2||!answer||[...answer].some(k=>!(k in options))||(kind!==TYPES[1]&&answer.length!==1))throw Error("参考答案或选项无效");
  }else options={};
  return {stem:q.stem.trim(),kind,options,answer,topic:typeof q.topic==="string"?q.topic:"未分类",explanation:typeof q.explanation==="string"?q.explanation:""};
}
function parseLegacy(text){
  const blocks=text.replace(/^\uFEFF/,"").trim().split(/\r?\n\s*\r?\n/);
  return blocks.map((block,i)=>{
    const lines=block.split(/\r?\n/).map(x=>x.trim()).filter(Boolean),options={};
    if(lines.length!==6)throw Error("TXT 第"+(i+1)+"题格式不符：需要题干、四行选项和答案");
    for(const line of lines.slice(1,5)){const m=line.match(/^([A-D])[.．、:：]\s*(.+)$/);if(!m||options[m[1]])throw Error("TXT 选项格式不符");options[m[1]]=m[2]}
    return normalize({stem:lines[0],options,answer:lines[5],kind:TYPES[0]});
  });
}
function localDay(d=new Date()){return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-")}
function grant(state,qid,day=localDay()){
  const key=qid+"@"+day;if(state.rewards[key])return false;
  state.rewards[key]=true;state.sun++;state.water++;return true;
}
function plant(state,species){
  if(!Object.hasOwn(FLOWERS,species)||state.sun<FLOWERS[species][1])return false;
  state.sun-=FLOWERS[species][1];state.plants.push({id:state.next++,species,growth:0});return true;
}
function irrigate(state,id){
  const p=state.plants.find(p=>p.id===id);if(!p||state.water<1||p.growth>=FLOWERS[p.species][2])return false;
  state.water--;p.growth++;return true;
}
function objective(q,response){return response!==""&&response===q.answer}
function latestWrong(state,bank){
  const last=new Map();for(const h of state.history)if(h.bank===bank.id)for(const a of h.attempts)last.set(a.id,a.correct);
  return bank.questions.filter(q=>last.get(q.id)===false);
}
function finalize(state,bank,session,marks={}){
  const attempts=session.ids.map(id=>{
    const q=bank.questions.find(q=>q.id===id);if(!q)throw Error("题目缺失");
    const response=session.responses[id]||"";
    const correct=!!response&&(TYPES.indexOf(q.kind)>=3?marks[id]===true:objective(q,response));
    return {id,response,correct};
  });
  const before=state.sun;
  for(const a of attempts)if(a.correct)grant(state,a.id);
  const result={bank:bank.id,mode:session.mode,at:new Date().toISOString(),attempts,score:attempts.filter(a=>a.correct).length,total:attempts.length,reward:state.sun-before};
  state.history.push(result);state.session=null;return result;
}
if(typeof module!=="undefined")module.exports={fresh,normalize,parseLegacy,grant,plant,irrigate,finalize,latestWrong,TYPES};
if(typeof document!=="undefined"){
const $=s=>document.querySelector(s),main=$("#main"),esc=escapeHtml;
let state,view="home",timer=null,toastTimer=null,result=null;
try{const saved=localStorage.getItem(KEY);state=saved?JSON.parse(saved):fresh();if(!Array.isArray(state.banks)||!Array.isArray(state.history)||!Array.isArray(state.plants)||!state.rewards)throw Error("invalid")}
catch(e){main.innerHTML="<h1>无法读取学习数据</h1><p>请检查浏览器是否允许本地存储。原有数据未被覆盖。</p>";throw e}
function save(){try{localStorage.setItem(KEY,JSON.stringify(state));return true}catch(e){toast("本地存储保存失败，请检查空间或浏览器设置。");return false}}
function toast(text){const node=$("#toast");node.textContent=text;node.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>node.hidden=true,3200)}
function bank(){return state.banks.find(b=>b.id===state.bank)}
function sessionBank(){return state.banks.find(b=>b.id===state.session?.bank)}
function page(next){view=next;render();main.focus({preventScroll:true})}
function heading(tag,title,sub="",action=""){return '<header class="head"><div><p class="eyebrow">'+tag+'</p><h1>'+title+'</h1><p class="muted">'+sub+'</p></div>'+action+'</header>'}
function flowerSvg(species="daisy",growth=3){
  const [, ,steps,center,petal]=FLOWERS[species],top=85-growth/steps*47;
  let bloom="";
  if(growth>=steps){
    if(species==="tulip")bloom='<path d="M40 '+(top-20)+' Q49 '+(top-26)+' 60 '+(top-13)+' Q71 '+(top-26)+' 80 '+(top-20)+' Q82 '+(top+10)+' 60 '+(top+12)+' Q38 '+(top+10)+' 40 '+(top-20)+'" fill="'+petal+'"/>';
    else if(species==="lavender"){for(let i=0;i<5;i++)for(const dx of [-5,5])bloom+='<ellipse cx="'+(60+dx)+'" cy="'+(top-i*7)+'" rx="6" ry="5" fill="'+petal+'"/>'}
    else{for(let i=0;i<8;i++){const a=i*Math.PI/4;bloom+='<ellipse cx="'+(60+Math.cos(a)*15)+'" cy="'+(top+Math.sin(a)*15)+'" rx="10" ry="10" fill="'+petal+'"/>'}bloom+='<circle cx="60" cy="'+top+'" r="11" fill="'+center+'"/>'}
  }else bloom='<ellipse cx="60" cy="'+top+'" rx="7" ry="9" fill="'+(growth?petal:"#8AAE83")+'"/>';
  return '<svg viewBox="0 0 120 145" aria-hidden="true"><ellipse cx="60" cy="134" rx="43" ry="8" fill="#c5d9bf" opacity=".5"/><path d="M60 105V'+top+'" stroke="#47755A" stroke-width="4" stroke-linecap="round"/><path d="M60 91Q30 61 29 82Q35 98 60 91M60 78Q82 48 92 62Q91 78 60 78" fill="#87ac82"/>'+bloom+'<path d="M36 106h48l-7 26H43z" fill="#C8A68B"/><rect x="33" y="102" width="54" height="10" rx="4" fill="#D8B89B"/></svg>';
}
function home(){
  const b=bank(),n=b?.questions.length||0,wrong=b?latestWrong(state,b).length:0,done=b?state.history.filter(h=>h.bank===b.id).length:0;
  main.innerHTML=heading("YOUR STUDY SPACE","学习工作台","按自己的节奏，慢慢发芽。",'<button class="primary" data-action="import">＋ 导入题库</button><input type="file" id="file" accept=".json,.txt" hidden>')+
  '<section class="hero"><div><p class="eyebrow">A LITTLE BETTER EVERY DAY</p><h2>把知识种成一片花园。</h2><p>每天认真学一点，阳光和露水都会积攒起来。</p><button data-action="garden" style="margin-top:12px">去看看花园 →</button></div>'+flowerSvg("daisy",3)+'</section>'+
  '<div class="stats">'+[["当前题量",n],["待复习错题",wrong],["已完成练习",done]].map(([k,v])=>'<div class="stat"><small>'+k+'</small><strong>'+v+'</strong></div>').join("")+'</div>'+
  '<div class="section-head"><h2>我的题库</h2><small>'+state.banks.length+' 个题库</small></div><section class="panel">'+(state.banks.length?state.banks.map(x=>'<div class="bank '+(x.id===state.bank?"selected":"")+'"><div><h3>'+esc(x.name)+'</h3><small>'+x.questions.length+' 道题</small></div><button data-action="select" data-id="'+x.id+'">'+(x.id===state.bank?"当前题库":"选择题库")+'</button></div>').join(""):'<div class="empty"><strong>第一片绿意，从一道题开始。</strong><p>导入 JSON / 标准 TXT，或先试试示例。</p><button data-action="sample">加载示例题库</button></div>')+'</section>'+
  '<h2>开始学习</h2><div class="modes">'+MODES.map((m,i)=>'<button class="mode" data-action="start" data-mode="'+i+'" '+(!b||state.session?"disabled":"")+'><span>'+["≡","⇄","◷","↺"][i]+'</span><b>'+m+'</b><small>'+["按题目顺序","打乱练习","限时考试","再练薄弱点"][i]+'</small></button>').join("")+'</div>'+
  (state.session?'<section class="panel"><div class="actions"><div><h3>有一轮未完成的学习</h3><small>答题进度已保存在本浏览器。</small></div><button class="primary" data-action="resume">继续练习</button><button data-action="discard">放弃本轮</button></div></section>':"")+
  '<p class="muted">网页版预览 · 题库与花园数据仅保存在此浏览器，不与桌面版自动同步。</p>';
  $("#file").addEventListener("change",async e=>{const file=e.target.files[0];if(!file)return;try{
    if(file.size>2_000_000)throw Error("预览版支持最大 2 MB 的题库文件");
    const text=await file.text();
    const data=file.name.toLowerCase().endsWith(".json")?JSON.parse(text):parseLegacy(text);
    const rows=Array.isArray(data)?data:data.questions;if(!Array.isArray(rows)||!rows.length||rows.length>5000)throw Error("题库必须有 1–5000 道题");
    const questions=rows.map(normalize);
    addBank(typeof data.name==="string"?data.name:file.name.replace(/\.[^.]+$/,""),questions);
  }catch(err){toast("导入失败："+err.message)}});
}
function addBank(name,qs){const b={id:state.next++,name:String(name).slice(0,150),questions:qs.map(q=>({...normalize(q),id:state.next++}))};state.banks.push(b);state.bank=b.id;save();page("home");toast("已导入 "+qs.length+" 道题")}
const samples=[
{stem:"C 语言程序的入口函数是什么？",options:{A:"start()",B:"begin()",C:"main()",D:"run()"},answer:"C"},
{stem:"scanf 函数主要用于什么？",options:{A:"输出",B:"判断",C:"输入",D:"定义变量"},answer:"C"},
{stem:"C 语言数组下标从 0 开始。",kind:"判断题",answer:"正确"},
{stem:"哪些是 C 语言常用数据类型？",kind:"多选题",options:{A:"int",B:"char",C:"float",D:"flower"},answer:"ABC"},
{stem:"请解释变量的作用。",kind:"简答题",answer:"为数据提供有名称的存储位置，可以在程序中读取或修改。"}];
function start(mode){
  const b=bank();if(!b||state.session)return;
  let qs=mode===3?latestWrong(state,b):[...b.questions];if(!qs.length){toast("当前没有待练习题目");return}
  if(mode===1||mode===2)for(let i=qs.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[qs[i],qs[j]]=[qs[j],qs[i]]}
  let deadline=null;
  if(mode===2){const raw=prompt("考试时间（分钟，0 表示不限时）","30");if(raw===null)return;const n=Number(raw);if(!/^\d+$/.test(raw.trim())||!Number.isInteger(n)||n<0||n>600){toast("请输入 0–600 的整数");return}deadline=n?Date.now()+n*60000:null}
  state.session={bank:b.id,mode:MODES[mode],ids:qs.map(q=>q.id),pos:0,responses:{},marks:{},locked:false,deadline,feedback:false};save();page("quiz")
}
function quiz(){
  const s=state.session,b=sessionBank();if(!s||!b){page("home");return}
  if(s.locked||(s.deadline&&Date.now()>=s.deadline)){s.locked=true;save();grade();return}
  const q=b.questions.find(q=>q.id===s.ids[s.pos]),exam=s.mode===MODES[2],old=s.responses[q.id]||"",subjective=TYPES.indexOf(q.kind)>=3;
  const answered=s.ids.filter(id=>s.responses[id]).length;
  main.innerHTML=heading("FOCUS TIME",s.mode,"第 "+(s.pos+1)+" / "+s.ids.length+" 题",exam?'<div id="timer" class="timer"></div>':'')+
  '<div class="progress"><i style="width:'+Math.round(answered/s.ids.length*100)+'%"></i></div><section class="panel"><small>'+esc(q.kind)+(exam?"":" · "+esc(q.topic))+'</small><div class="question">'+esc(q.stem)+'</div>'+
  (subjective?'<textarea id="answer" placeholder="在这里输入你的答案" '+(s.feedback?"disabled":"")+'>'+esc(old)+'</textarea>':'<div class="options">'+Object.entries(q.options).map(([k,v])=>'<label class="option"><input type="'+(q.kind===TYPES[1]?"checkbox":"radio")+'" name="choice" value="'+k+'" '+(old.includes(k)?"checked":"")+' '+(s.feedback?"disabled":"")+'>'+k+'. '+esc(v)+'</label>').join("")+'</div>')+
  (s.feedback?'<div class="feedback '+(!subjective&&!objective(q,old)?"wrong":"")+'">'+(subjective?"参考答案":objective(q,old)?"答对啦！":"再巩固一下")+'：'+esc(q.answer)+'\n'+esc(q.explanation)+'</div>':"")+
  (exam?'<div class="cardgrid">'+s.ids.map((id,i)=>'<button class="'+(s.responses[id]?"answered ":"")+(i===s.pos?"current":"")+'" data-action="jump" data-id="'+i+'">'+(i+1)+'</button>').join("")+'</div>':"")+
  '<div class="actions" style="margin-top:18px"><button data-action="home">保存并返回</button>'+
  (exam?'<button class="primary" data-action="finish">提交试卷</button>':s.feedback?(subjective?'<button data-action="mark" data-id="0">还没掌握</button><button class="primary" data-action="mark" data-id="1">我答对了</button>':'<button class="primary" data-action="next">继续学习</button>'):'<button class="primary" data-action="submit">提交本题</button>')+'</div></section>';
  function capture(){if(s.feedback||s.locked)return;if(s.deadline&&Date.now()>=s.deadline)return;
    s.responses[q.id]=subjective?($("#answer")?.value.trim()||""):[...document.querySelectorAll('input[name=choice]:checked')].map(el=>el.value).sort().join("");save()}
  main.addEventListener("input",capture,{once:false,signal:renderAbort.signal});
  if(exam){const tick=()=>{if(!s.deadline){$("#timer").textContent="不限时";return}
    const sec=Math.max(0,Math.ceil((s.deadline-Date.now())/1000));if(!sec){s.locked=true;save();render();return}
    $("#timer").textContent="剩余 "+String(Math.floor(sec/60)).padStart(2,"0")+":"+String(sec%60).padStart(2,"0");$("#timer").classList.toggle("urgent",sec<=60)};
    tick();timer=setInterval(tick,500)}
}
function grade(){
  const s=state.session,b=sessionBank();s.locked=true;save();
  const qs=s.ids.map(id=>b.questions.find(q=>q.id===id)).filter(q=>TYPES.indexOf(q.kind)>=3&&s.responses[q.id]&&!(q.id in s.marks));
  if(!qs.length){result=finalize(state,b,s,s.marks);save();view="result";render();return}
  const q=qs[0];main.innerHTML=heading("REVIEW","主观题自评","对照参考答案，诚实记录掌握情况。")+'<section class="panel"><div class="question">'+esc(q.stem)+'</div><p>你的答案：'+esc(s.responses[q.id])+'</p><div class="feedback">参考答案：'+esc(q.answer)+'</div><div class="actions"><button data-action="home">稍后自评</button><button data-action="grade" data-id="'+q.id+'" data-mark="0">还没掌握</button><button class="primary" data-action="grade" data-id="'+q.id+'" data-mark="1">我答对了</button></div></section>';
}
function next(){const s=state.session;s.feedback=false;if(s.pos+1>=s.ids.length){s.locked=true;save();render()}else{s.pos++;save();render()}}
function gardenView(){
  main.innerHTML=heading("GROW SOMETHING GOOD","我的学习花园","完成练习后，每道题每天首次答对获得 1 阳光 + 1 露水。",'<div class="wallet"><span class="pill">☀ '+state.sun+' 阳光</span><span class="pill">◉ '+state.water+' 露水</span></div>')+
  '<h2>花种商店</h2><div class="flowers">'+Object.entries(FLOWERS).map(([k,[name,cost,steps]])=>'<article class="flower">'+flowerSvg(k,steps)+'<h3>'+name+'</h3><small>成长需要 '+steps+' 露水</small><br><button data-action="plant" data-species="'+k+'" '+(state.sun<cost?"disabled":"")+'>'+cost+' 阳光 · 种植</button></article>').join("")+'</div><div class="section-head"><h2>我的植物</h2></div>'+
  (state.plants.length?'<div class="flowers">'+state.plants.map(p=>{const [name,,steps]=FLOWERS[p.species];return '<article class="flower">'+flowerSvg(p.species,p.growth)+'<h3>'+name+'</h3><small>'+(p.growth===steps?"已经开花":p.growth+" / "+steps+" 成长")+'</small><br><button data-action="water" data-id="'+p.id+'" '+(p.growth>=steps||state.water<1?"disabled":"")+'>浇水 · 1 露水</button></article>'}).join("")+'</div>':'<section class="panel empty"><strong>还没有种下花朵。</strong>先做几道题，收集一点阳光吧。</section>');
}
function historyView(){main.innerHTML=heading("YOUR PROGRESS","学习记录","每一次练习，都是成长的证据。")+
  '<section class="panel">'+(state.history.length?[...state.history].reverse().map(h=>'<div class="history-row"><div><h3>'+esc(state.banks.find(b=>b.id===h.bank)?.name||"题库")+' · '+esc(h.mode)+'</h3><small>'+esc(new Date(h.at).toLocaleString())+'</small></div><strong>'+h.score+' / '+h.total+'</strong></div>').join(""):'<div class="empty">还没有学习记录。</div>')+'</section>'}
function resultView(){if(!result){page("home");return}
  main.innerHTML=heading("YOU DID IT","本轮学习完成！","每一次坚持都值得记录。")+'<div class="stats"><div class="stat"><small>本次得分</small><strong>'+result.score+'/'+result.total+'</strong></div><div class="stat"><small>正确率</small><strong>'+Math.round(result.score/result.total*100)+'%</strong></div><div class="stat"><small>新增阳光与露水（各）</small><strong>'+result.reward+'</strong></div></div><section class="panel">'+result.attempts.map(a=>{const q=state.banks.find(b=>b.id===result.bank).questions.find(q=>q.id===a.id);return '<div class="feedback '+(a.correct?"":"wrong")+'">'+(a.correct?"✓ ":"× ")+esc(q.stem)+'\n你的答案：'+esc(a.response||"未答")+'\n参考答案：'+esc(q.answer)+'</div>'}).join("")+'<div class="actions"><button data-action="home">返回首页</button><button class="primary" data-action="garden">去花园种花</button></div></section>'}
let renderAbort;
function render(){
  clearInterval(timer);timer=null;if(renderAbort)renderAbort.abort();renderAbort=new AbortController();
  document.querySelectorAll(".nav").forEach(el=>el.classList.toggle("active",el.dataset.view===view));
  ({home,garden:gardenView,history:historyView,quiz,result:resultView}[view]||home)();
}
function fireworks(){
  if(matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  const c=$("#confetti"),ctx=c.getContext("2d");c.width=innerWidth;c.height=innerHeight;
  const p=Array.from({length:65},(_,i)=>({x:innerWidth*(.3+.4*Math.random()),y:innerHeight*.34,vx:(Math.random()-.5)*13,vy:-3-Math.random()*8,col:["#78A67E","#F3C96B","#E5A7AE","#A8CB9C"][i%4]}));
  let frame=0;function draw(){ctx.clearRect(0,0,c.width,c.height);for(const a of p){a.x+=a.vx;a.y+=a.vy;a.vy+=.25;ctx.fillStyle=a.col;ctx.fillRect(a.x,a.y,5,8)}if(++frame<55)requestAnimationFrame(draw);else ctx.clearRect(0,0,c.width,c.height)}requestAnimationFrame(draw)
}
document.addEventListener("click",e=>{
  const el=e.target.closest("button[data-action],button[data-view]");if(!el||el.disabled)return;
  if(el.dataset.view){page(el.dataset.view);return}
  const action=el.dataset.action,id=Number(el.dataset.id);
  if(action==="home"||action==="garden"){page(action);return}
  if(action==="sample"){addBank("C 语言示例",samples);return}
  if(action==="import"){$("#file")?.click();return}
  if(action==="select"){state.bank=id;save();render();return}
  if(action==="start"){start(Number(el.dataset.mode));return}
  if(action==="resume"){page("quiz");return}
  if(action==="discard"){if(confirm("放弃本轮未完成的学习？")){state.session=null;save();render()}return}
  if(action==="plant"){if(plant(state,el.dataset.species)){save();render();toast("种下了一颗新的希望")}return}
  if(action==="water"){if(irrigate(state,id)){save();render();const p=state.plants.find(p=>p.id===id);if(p.growth===FLOWERS[p.species][2]){toast("开花啦！");fireworks()}else toast("花朵长大了一点点")}return}
  const s=state.session,b=sessionBank();if(!s||!b)return;
  if(action==="grade"){s.marks[id]=el.dataset.mark==="1";save();render();return}
  if(s.locked||(s.deadline&&Date.now()>=s.deadline)){s.locked=true;save();render();return}
  const q=b.questions.find(q=>q.id===s.ids[s.pos]);
  if(action==="jump"){if(id>=0&&id<s.ids.length){s.pos=id;save();render()}return}
  if(action==="finish"){if(confirm("确定交卷？未答题计零分，交卷后不能修改。")){s.locked=true;save();render()}return}
  if(action==="submit"){if(!s.responses[q.id]){toast("请先作答");return}s.feedback=true;save();render();if(TYPES.indexOf(q.kind)<3&&objective(q,s.responses[q.id]))fireworks();return}
  if(action==="mark"){s.marks[q.id]=id===1;if(id===1)fireworks();next();return}
  if(action==="next"){next();return}
});
document.querySelector(".brand").addEventListener("click",e=>{e.preventDefault();page("home")});
render();
}
