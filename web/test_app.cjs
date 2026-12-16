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
assert.equal(parsed.rows.length,1);assert.equal(parsed.warnings.length,1);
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
