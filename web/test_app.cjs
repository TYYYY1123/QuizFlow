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
