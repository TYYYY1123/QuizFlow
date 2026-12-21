const assert=require("node:assert/strict");
const {fresh,normalize,parseLegacy,grant,plant,irrigate,finalize,latestWrong}=require("./app.js");
const state=fresh();
const questions=[
 normalize({stem:"1+1?",options:{A:"2",B:"3"},answer:"A"}),
 normalize({stem:"判断",kind:"判断题",answer:"对"}),
 normalize({stem:"简答",kind:"简答题",answer:"参考答案"})
].map((q,i)=>({...q,id:i+1}));
const bank={id:5,name:"测试",questions};
state.banks.push(bank);
const session={bank:5,mode:"顺序练习",ids:[1,2,3],responses:{1:"A",2:"A",3:"作答"}};
assert.equal(finalize(state,bank,session,{3:true}).score,3);
assert.equal(state.sun,3);
assert.equal(finalize(state,bank,session,{3:false}).reward,0);
assert.equal(latestWrong(state,bank).length,1);
assert.equal(grant(state,1,"2000-01-01"),true);
assert.equal(grant(state,1,"2000-01-01"),false);
assert.equal(plant(state,"daisy"),true);
assert.equal(plant(state,"sunflower"),false);
for(let i=0;i<3;i++)assert.equal(irrigate(state,state.plants[0].id),true);
assert.equal(irrigate(state,state.plants[0].id),false);
assert.equal(parseLegacy("题干\nA.a\nB.b\nC.c\nD.d\nA\n").length,1);
assert.throws(()=>normalize({stem:"题",answer:"D",options:{A:"甲",B:"乙"}}));
console.log("Web quiz and garden tests passed");

const {objective,examSelection,backupCheck,statsFor,due,courseWallet,migrate}=require("./app.js");
const importer=require("./importer.js");
assert.equal(objective(normalize({stem:"填空",kind:"填空题",answer:"SQLite||sqlite3"})," sqlite3 "),true);
const parsed=importer.parse("单选题\n1. 数据库是什么？\nA. 数据集合\nB. 花\n答案：A\n知识点：数据库\n\n2. 无答案题\nA.甲\nB.乙");
assert.equal(parsed.rows.length,1);assert.equal(parsed.drafts.length,1);assert.equal(parsed.drafts[0].stem,"无答案题");
assert.equal(parsed.rows[0].source,"imported");
assert.equal(importer.definitions("主键：唯一标识一条记录").rows[0].source,"derived");
assert.equal(importer.tabular(importer.csv('题目,A,B,答案,题型\n"题目,一",甲,乙,A,单选题')).rows[0].stem,"题目,一");
const selection=examSelection(bank,{types:{"单选题":{count:1,points:2},"判断题":{count:1,points:3}},random:false,total:5});
assert.equal(selection.maximum,5);assert.equal(selection.out.length,2);
assert.throws(()=>examSelection(bank,{types:{"单选题":{count:2,points:1}}}));
const weighted=fresh();weighted.banks=[{...bank,course:"课程甲"}];weighted.bank=5;weighted.next=10;
const w=finalize(weighted,weighted.banks[0],{...session,points:{1:2,2:3,3:5}},{3:false});
assert.equal(w.points,5);assert.equal(w.maximum,10);
assert.equal(courseWallet(weighted,weighted.banks[0]).sun,2);
assert.equal(courseWallet(weighted,{course:"课程乙"}).sun,0);
assert.equal(due(weighted,questions[0]),false);
assert.equal(statsFor(weighted,weighted.banks[0]).reduce((a,b)=>a+b.total,0),3);
assert.equal(backupCheck(JSON.parse(JSON.stringify(weighted))).history.length,1);
assert.throws(()=>backupCheck({banks:[]}));
console.log("303 extended regression tests passed");

{
// Labelled, numbered final keys must never invent or silently replace answers.
const {parse:parse303}=require("./importer.js");
const bankText=[
 "单选题","1. 关系型数据库是哪项？","A. SQLite","B. 画图","2. 哪项是操作系统？","A. Word","B. Linux","C. Excel",
 "判断题","3. HTML 是标记语言。",
 "多选题","4. 哪些是浏览器？","A. Chrome","B. sqlite","C. Edge",
 "5. 没有给答案","A. 甲","B. 乙",
 "答案汇总：","１．Ａ ２．Ｂ","3. √；4. A、C"
].join("\n");
const keyed=parse303(bankText);
assert.deepEqual(keyed.rows.map(x=>x.answer),["A","B","√","AC"]);
assert.deepEqual(keyed.rows.map(x=>normalize(x).source),Array(4).fill("imported"));
assert.equal(keyed.drafts.length,1);
assert.match(keyed.drafts[0].stem,/没有给答案/);
assert.equal(keyed.drafts[0].answer,"");
const q1="1. 哪个？\nA. 甲\nB. 乙";
const q2="2. 另一个？\nA. 丙\nB. 丁";
let parsed=parse303(q1+"\n答案：B\n"+q2+"\n参考答案\n1.A 2.C");
assert.deepEqual(parsed.rows.map(x=>x.answer),["B"]);
assert.match(parsed.warnings.join(" "),/请核对/);
parsed=parse303(q1+"\n"+q2+"\n答案表\n1.A 1.B 2.B 99.A");
assert.deepEqual(parsed.rows.map(x=>x.answer),["B"]);
assert.match(parsed.warnings.join(" "),/重复题号/);
assert.match(parsed.warnings.join(" "),/99/);
parsed=parse303(q1+"\n"+q1+"\n"+q2+"\n正确答案\n1.A 2.B");
assert.deepEqual(parsed.rows.map(x=>x.answer),["B"]);
assert.match(parsed.warnings.join(" "),/正文重复/);
assert.equal(parse303(q1+"\n参考答案\n1.A 2.无法识别").rows.length,0);
assert.equal(parse303(q1+"\n答案：A").rows[0].answer,"A");
assert.equal(parse303(q1+"\n1.A").rows.length,0);
assert.equal(parse303("判断题\n1. 是否正确？\nA. 错误\nB. 正确\n答案表\n1. √").rows[0].answer,"B");
assert.equal(parse303("简答题\n1. 说明原因\n答案表\n1.A").rows.length,0);
console.log("303 final answer key regression tests passed");
}

{
 const {parse,tabular}=require("./importer.js");
 const blank=parse("单选题\n1. 测试？\nA. 甲\nB. 乙");
 assert.equal(blank.rows.length,0);
 assert.equal(blank.drafts[0].options.B,"乙");
 assert.throws(()=>normalize(blank.drafts[0]),/答案不能为空/);
 const csv=tabular([["题目","A","B","答案"],["第一题","甲","乙",""],["第二题","甲","乙","B"]]);
 assert.equal(csv.drafts.length,1);
 assert.equal(csv.rows.length,1);
 assert.equal(normalize({...csv.drafts[0],answer:"A",answerSource:"user-confirmed"}).answerSource,"user-confirmed");
 console.log("303 missing-answer review regressions passed");
}

{
 // Drive the real click handler across refreshes. No browser libraries or external files.
 const vm=require("node:vm"),source=require("node:fs").readFileSync(require.resolve("./app.js"),"utf8");
 const a={...bank,course:"甲科",name:"甲<卷>"};
 const b={id:6,course:"乙科",name:"乙卷",questions:[{...questions[0],id:7}]};
 const exam={...session,mode:"模拟考试",pos:1,points:{1:2,2:3,3:5},responses:{1:"A",2:"B",3:"说明"},marks:{},deadline:Date.now()+60000,locked:false,feedback:false};
 let saved=JSON.stringify({...fresh(),banks:[a,b],bank:a.id,next:8,session:exam});
 const read=()=>JSON.parse(saved);
 function reload(){
   let click;
   const main={focus(){},addEventListener(){}},node={addEventListener(){},classList:{toggle(){}}};
   vm.runInNewContext(source,{
     document:{documentElement:{dataset:{}},querySelector:s=>s==="#main"?main:node,querySelectorAll:()=>[],
       addEventListener:(name,fn)=>{if(name==="click")click=fn}},
     localStorage:{getItem:()=>saved,setItem:(_,value)=>{saved=value}},
     AbortController,clearInterval(){},setInterval(){return 1}
   });
   return {main,act:(action,data={})=>click({target:{closest:()=>({dataset:{action,...data}})}})};
 }
 reload().act("select",{id:b.id});
 assert.equal(read().bank,b.id);
 const live=reload();live.act("resume");
 assert.equal(read().bank,a.id,"续考应切回原题库");
 assert.deepEqual(read().session,exam,"题序、当前位置、作答、分值和截止时间不变");
 assert.match(live.main.innerHTML,/第 2 \/ 3 题/);
 live.act("home");
 assert.match(live.main.innerHTML,/甲科 · 甲&lt;卷&gt; · 模拟考试/);
 live.act("select",{id:b.id});
 const expired=read();expired.session.deadline=Date.now()-1;saved=JSON.stringify(expired);
 const grading=reload();grading.act("resume");
 assert.match(grading.main.innerHTML,/主观题自评/);
 assert.equal(read().session.locked,true);
 grading.act("home");grading.act("select",{id:b.id});
 const finish=reload();finish.act("resume");finish.act("grade",{id:3,mark:"1"});
 const done=read();
 assert.equal(done.session,null);assert.equal(done.history.length,1);
 assert.equal(done.history[0].bank,a.id);assert.equal(done.history[0].points,7);
 assert.equal(done.history[0].maximum,10);
 assert.deepEqual(latestWrong(done,a).map(q=>q.id),[2]);assert.deepEqual(latestWrong(done,b),[]);
 finish.act("garden");assert.match(finish.main.innerHTML,/☀ 2 金币/);
 assert.equal(courseWallet(done,b).sun,0);
 console.log("303 cross-bank exam resume and grading regressions passed");
}


{
 const {definitions}=require("./importer.js");
 const notes="# 数据库\n主键是指唯一标识记录的字段。索引用于加快查询速度；事务包括提交、回滚。\n缓存由键和值组成。\n重试的原因是请求暂时失败。";
 const practice=definitions(notes);
 assert.equal(practice.rows.length,5);
 assert.deepEqual(practice.rows.map(x=>x.answer),["唯一标识记录的字段","加快查询速度","提交、回滚","键和值","请求暂时失败"]);
 assert.ok(practice.rows.every(q=>q.topic==="数据库"&&q.source==="derived"&&notes.includes(q.evidence)&&q.evidence.includes(q.answer)));
 assert.equal(definitions("今天要早点睡。明天看老师反馈。\n答案：A\n请问什么是缓存？").rows.length,0);
 assert.equal(definitions("缓存：读写优化\n缓存：读写优化").rows.length,1);
 const many=definitions(Array.from({length:44},(_,i)=>"缓存"+i+"：测试数据").join("\n"));
 assert.equal(many.rows.length,40);
 assert.match(many.warnings.join(" "),/40/);
 console.log("303 evidence-grounded practice generation passed");
}

{
 const {gardenProgress}=require('./app.js');
 const b={course:'Python',questions:[{id:1,topic:'循环'},{id:2,topic:'循环'},{id:3,topic:'未分类'},{id:4,topic:'列表'}]};
 const other={course:'C',questions:[{id:5,topic:'指针'}]};
 const state={banks:[b,other],cards:Object.fromEntries([3,4,10,2,7].map((streak,i)=>[i+1,{streak}]))};
 require('node:assert/strict').deepEqual(gardenProgress(state,b),{tagged:3,mastered:1});
 require('node:assert/strict').deepEqual(gardenProgress(state,other),{tagged:1,mastered:1});
 require('node:assert/strict').deepEqual(gardenProgress(state,null),{tagged:0,mastered:0});
 console.log('303 flower unlock progress tests passed');
}

{
 const assert=require('node:assert/strict');
 const Imp=require('./importer.js'),{normalize,objective}=require('./app.js');
 const raw=`1. 判断题 · 难度：入门 · 1 分

计数器从零开始时，第一次加一的结果是 1。

答案：正确


详细解析：

从 0 加 1 得到 1。

2. 判断题 · 难度：入门 · 1 分

把 4 减去 1 会得到 4。
答案：错误
详细解析：
4 减去 1 等于 3。`;
 const out=Imp.parse(raw);
 assert.deepEqual(out.warnings,[]);
 assert.deepEqual(out.drafts,[]);
 assert.deepEqual(out.rows.map(q=>[q.stem,q.kind,q.answer,q.explanation,q.source]),[
   ['计数器从零开始时，第一次加一的结果是 1。','判断题','正确','从 0 加 1 得到 1。','imported'],
   ['把 4 减去 1 会得到 4。','判断题','错误','4 减去 1 等于 3。','imported']
 ]);
 const clean=out.rows.map(normalize);
 assert.deepEqual(clean.map(q=>q.answer),['A','B']);
 assert.equal(objective(clean[0],'A'),true);
 assert.equal(objective(clean[1],'A'),false);
 assert.equal(objective(clean[1],'B'),true);
 assert.equal(Imp.parse("1. 判断题 · 难度：入门 · 1 分\n答案：正确\n详细解析：示例").rows.length,0);
 assert.equal(Imp.parse("给出做法。\n答案：\n先检查记录。\n再说明原因。\n\n另一道题。\n答案：示例").rows.length,2);
 console.log("303 original detailed explanations and clean grading passed");
}

{
 const Imp=require("./importer.js");
 const recognized=Imp.ocrResult("1. 我 国 的 首 都 是 哪 里？\nA. 南 京\nB. 北 京\n答案 : B\n\n2. 一 周 共 有 几 天？\nA. 六 天\nB. 七 天");
 assert.match(recognized.warnings.join(" "),/OCR.*对照原图.*答案/);
 const parsed=Imp.parse(recognized.text);
 assert.deepEqual(parsed.rows.map(q=>[q.stem,q.options,q.answer]),[
   ["我国的首都是哪里？",{A:"南京",B:"北京"},"B"]
 ]);
 assert.deepEqual(parsed.drafts.map(q=>[q.stem,q.options,q.answer]),[
   ["一周共有几天？",{A:"六天",B:"七天"},""]
 ]);
 assert.equal(Imp.ocrResult("A. TCP connection 2 4\n答\n案").text,"A. TCP connection 2 4\n答\n案");
 assert.throws(()=>Imp.ocrResult(" \n "),/未识别到文字/);
 console.log("303 OCR review and missing-answer regressions passed");
}
