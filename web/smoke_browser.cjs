const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs");
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[];page.on("pageerror",e=>errors.push(String(e)));
 page.on("dialog",d=>d.accept());
 await page.goto("http://127.0.0.1:8765/");
 await page.getByRole("heading",{name:"把知识种成一片花园"}).waitFor();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
 await page.locator('[data-action="sample"]').click();
 await page.getByText(/还有 5 道没做过/).waitFor();
 await page.getByRole("button",{name:/开始练习 · /}).click();
 await page.locator('input[value="C"]').check();
 await page.locator('[data-action="favorite"]').click();
 await page.locator('[data-action="submit"]').click();
 await page.getByText("答对啦！",{exact:false}).first().waitFor();
 await page.locator('[data-action="next"]').click();
 await page.locator('input[value="C"]').check();
 await page.locator('[data-action="home"]').click();
 await page.reload();
 await page.locator('[data-action="resume"]').click();
 assert.equal(await page.locator('input[value="C"]').isChecked(),true);
 await page.locator('[data-action="submit"]').click();
 await page.locator('[data-action="next"]').click();
 await page.locator('input[value="A"]').check();
 await page.locator('[data-action="submit"]').click();
 await page.locator('[data-action="next"]').click();
 for(const k of ["A","B","C"])await page.locator('input[value="'+k+'"]').check();
 await page.locator('[data-action="submit"]').click();
 await page.locator('[data-action="next"]').click();
 await page.locator('#answer').fill("存储数据");
 await page.locator('[data-action="submit"]').click();
 await page.locator('[data-action="mark"][data-id="1"]').click();
 await page.getByRole("heading",{name:"本轮学习完成！"}).waitFor();
 await page.locator('[data-action="garden"]').click();
 await page.getByRole("heading",{name:"花种解锁进度"}).waitFor();
 assert.match(await page.locator("main").innerText(),/暂时没有标注知识点/);
 assert.equal(await page.locator('[data-species="tulip"]').isDisabled(),true);
 assert.match(await page.locator('[data-species="tulip"]').innerText(),/0 \/ 1/);
 await page.locator('[data-action="plant"][data-species="daisy"]').click();
 await page.locator('[data-action="water"]').click();
 await page.locator('[data-view="home"]').click();
 await page.locator('[data-action="start"][data-mode="2"]').click();
 await page.locator('#minutes').fill("0");
 await page.locator('#random').uncheck();
 await page.locator('.exam-count').nth(0).fill("1");
 for(let i=1;i<9;i++)await page.locator('.exam-count').nth(i).fill("0");
 await page.locator('.exam-points').nth(0).fill("5");
 await page.locator('#target').fill("5");
 await page.locator('[data-action="begin-exam"]').click();
 await page.locator('input[value="C"]').check();
 await page.locator('[data-action="finish"]').click();
 await page.getByRole("heading",{name:"本轮学习完成！"}).waitFor();
 assert.match(await page.locator(".stats").innerText(),/5\/5/);
 await page.locator('[data-view="manage"]').click();
 await page.locator('[data-action="paste"]').click();
 await page.locator('#source').fill("填空题\n1. SQLite 是什么？\n答案：数据库");
 await page.locator('[data-action="parse-text"]').click();
 await page.locator('#course').fill("数据库");
 await page.locator('#bankname').fill("期末题库");
 await page.locator('[data-action="confirm-import"]').click();
 await page.getByRole("heading",{name:"期末题库",exact:true,level:2}).waitFor();
 await page.locator('.study-modes [data-action="start"][data-mode="0"]').click();
 await page.locator('#answer').fill("数据库");
 await page.locator('[data-action="submit"]').click();
 await page.locator('[data-action="next"]').click();
 await page.getByRole("heading",{name:"本轮学习完成！"}).waitFor();
 await page.locator('[data-action="theme"]').click();
 assert.equal(await page.locator("html").getAttribute("data-theme"),"dark");
 await page.reload();
 assert.equal(await page.locator("html").getAttribute("data-theme"),"dark");
 await page.locator('[data-view="ai"]').click();
 await page.locator("#ai-source").fill("数据库是有组织的数据集合。");
 await page.locator('[data-action="make-prompt"]').click();
 assert.match(await page.locator("#ai-prompt").inputValue(),/数据库是有组织/);
 await page.locator('[data-view="home"]').click();
 // Actual Office XML fixtures exercise browser ZIP/DOM, not mocks.
 for(const ext of ["docx","pptx","xlsx","pdf"]){
   await page.locator("#file").setInputFiles("web/fixtures/sample."+ext);
   await page.getByRole("heading",{name:"资料导入与校对"}).waitFor({timeout:30000});
   assert.match(await page.locator("#reviewjson").inputValue(),/Test question/);
   await page.locator('[data-action="home"]').click();
 }

 // Answer keys after soft breaks and reordered slides.
 for(const [file,stems,answers] of [
   ["complex.docx",["表格里的题","文本框里的题"],["A","B"]],
   ["reordered.pptx",["幻灯片里的题"],["B"]]
 ]){
   await page.locator("#file").setInputFiles("web/fixtures/"+file);
   await page.getByRole("heading",{name:"资料导入与校对"}).waitFor();
   const questions=JSON.parse(await page.locator("#reviewjson").inputValue());
   assert.deepEqual(questions.map(q=>q.stem),stems);
   assert.deepEqual(questions.map(q=>q.answer),answers);
   assert.ok(questions.every(q=>q.source==="imported"));
   await page.locator('[data-action="home"]').click();
 }
 for(const [file,notice] of [["bad-deck.pptx",/幻灯片顺序表有缺失/],["image-only.docx",/OCR/]]){
   await page.locator("#file").setInputFiles("web/fixtures/"+file);
   await page.waitForFunction(source=>new RegExp(source).test(document.querySelector("#toast")?.textContent||""),notice.source);
   assert.equal(await page.locator("#reviewjson").count(),0);
 }

 // The last option and the answer may be on the next PDF page.
 await page.locator("#file").setInputFiles("web/fixtures/split-question.pdf");
 await page.getByRole("heading",{name:"资料导入与校对"}).waitFor();
 const split=JSON.parse(await page.locator("#reviewjson").inputValue());
 assert.equal(split.length,1);
 assert.deepEqual([split[0].stem,split[0].options,split[0].answer,split[0].source],
   ["Which value is even?",{A:"3",B:"5",C:"7",D:"8"},"D","imported"]);
 await page.locator('[data-action="home"]').click();

 // Clearly separated Chinese question columns must not interleave.
 await page.locator("#file").setInputFiles("web/fixtures/double-column-zh.pdf");
 await page.getByRole("heading",{name:"资料导入与校对"}).waitFor();
 const columns=JSON.parse(await page.locator("#reviewjson").inputValue());
 assert.deepEqual(columns.map(q=>[q.stem,q.options,q.answer,q.source]),[
  ["左栏第一题",{A:"甲",B:"乙"},"B","imported"],
  ["右栏第二题",{A:"丙",B:"丁"},"A","imported"]
 ]);
 assert.equal(await page.getByText(/第 1 页按左栏后右栏读取/).isVisible(),true);
 await page.locator('[data-action="home"]').click();

 // Mixed PDFs must not silently discard raster pages.
 await page.locator("#file").setInputFiles("web/fixtures/mixed.pdf");
 await page.getByRole("heading",{name:"资料导入与校对"}).waitFor();
 const mixed=JSON.parse(await page.locator("#reviewjson").inputValue());
 assert.deepEqual(mixed.map(q=>[q.stem,q.answer,q.source]),[["Mixed PDF text item","B","imported"]]);
 assert.match(await page.getByText(/PDF 第 2 页没有可读取的文字/).innerText(),/本次跳过/);
 await page.locator('[data-action="parse-text"]').click();
 assert.equal(await page.getByText(/PDF 第 2 页没有可读取的文字/).isVisible(),true);
 await page.locator('[data-action="home"]').click();
 await page.locator("#file").setInputFiles("web/fixtures/scan-only.pdf");
 await page.waitForFunction(()=>/均无可读取文字/.test(document.querySelector("#toast")?.textContent||""));
 assert.equal(await page.locator("#reviewjson").count(),0);
 // Import, review, save, and grade teacher-format explanations separately.
 const teacherText=["1. 判断题 · 难度：入门 · 1 分","从 0 加 1 得到 1。","答案：正确","","详细解析：","第一次递增得到 1。","","2. 判断题 · 难度：入门 · 1 分","从 4 减 1 得到 4。","答案：错误","详细解析：","递减后是 3。"].join("\n");
 await page.locator("#file").setInputFiles({name:"资料解析回归.txt",mimeType:"text/plain",buffer:Buffer.from(teacherText)});
 await page.getByRole("heading",{name:"资料导入与校对"}).waitFor();
 const teacherRows=JSON.parse(await page.locator("#reviewjson").inputValue());
 assert.deepEqual(teacherRows.map(q=>[q.kind,q.answer,q.explanation]),[
   ["判断题","正确","第一次递增得到 1。"],["判断题","错误","递减后是 3。"]
 ]);
 await page.getByText("查看资料解析",{exact:true}).first().click();
 assert.equal(await page.getByText("第一次递增得到 1。",{exact:true}).isVisible(),true);
 await page.locator('[data-action="confirm-import"]').click();
 await page.getByRole("button",{name:/开始练习 · /}).click();
 await page.locator('input[value="A"]').check();
 await page.locator('[data-action="submit"]').click();
 assert.match(await page.locator(".feedback").innerText(),/答对啦！：A[\s\S]*资料解析：第一次递增得到 1。/);
 await page.locator('[data-action="next"]').click();
 await page.locator('input[value="A"]').check();
 await page.locator('[data-action="submit"]').click();
 assert.match(await page.locator(".feedback.wrong").innerText(),/再巩固一下：B[\s\S]*资料解析：递减后是 3。/);
 await page.locator('[data-action="next"]').click();
 await page.getByRole("heading",{name:"本轮学习完成！"}).waitFor();
 await page.screenshot({path:"dist/303-mobile-preview.png",fullPage:true});
 await page.setViewportSize({width:1200,height:850});
 await page.screenshot({path:"dist/303-desktop-preview.png",fullPage:true});
 assert.deepEqual(errors,[]);

 // A cold-cache context must read a real raster image, not pre-recognized text.
 const scan=await browser.newPage({viewport:{width:390,height:844}});
 const scanErrors=[],requests=[],failedRequests=[];
 scan.on("dialog",d=>d.accept());
 scan.on("pageerror",e=>scanErrors.push(String(e)));
 scan.context().on("request",r=>{if(/^https?:/.test(r.url()))requests.push({url:r.url(),method:r.method(),body:!!r.postDataBuffer()})});
 scan.context().on("requestfailed",r=>failedRequests.push(r.url()+" "+r.failure()?.errorText));
 try{
  await scan.goto("http://127.0.0.1:8765/");
  await scan.locator("#file").setInputFiles("web/fixtures/synthetic-ocr.png");
  // First-time model download may take a while. Fail explicitly, rather than saving an empty bank.
  await scan.waitForFunction(()=>document.querySelector("#reviewjson")||/导入失败/.test(document.querySelector("#toast")?.textContent||""),null,{timeout:120000});
  assert.equal(await scan.locator("#reviewjson").count(),1,await scan.locator("#toast").textContent());
  assert.equal(await scan.getByText(/这是图片 OCR 的识别稿/).isVisible(),true);
  const compact=s=>s.replace(/[\s?？]/g,"");
  const reviewed=JSON.parse(await scan.locator("#reviewjson").inputValue());
  assert.deepEqual(reviewed.map(q=>[compact(q.stem),q.options,q.answer,q.source]),[
    ["我国的首都是哪里",{A:"南京",B:"北京"},"B","imported"]
  ]);
  assert.equal(await scan.getByText("待补答案 · 1 道",{exact:true}).isVisible(),true);
  assert.match(await scan.locator("main").innerText(),/一周共有几天/);
  await scan.locator('[data-action="parse-text"]').click();
  assert.equal(await scan.getByText(/这是图片 OCR 的识别稿/).isVisible(),true);
  assert.equal(await scan.getByText("待补答案 · 1 道",{exact:true}).isVisible(),true);
  await scan.locator("#bankname").fill("合成扫描校对");
  await scan.locator('[data-action="confirm-import"]').click();
  await scan.getByRole("heading",{name:"合成扫描校对",exact:true,level:2}).waitFor();
  await scan.reload();
  const saved=await scan.evaluate(()=>JSON.parse(localStorage.getItem("quizflow.web.v1")));
  assert.equal(saved.banks.length,1);
  assert.deepEqual(saved.banks[0].questions.map(q=>[compact(q.stem),q.answer]),[["我国的首都是哪里","B"]]);
  // Blank page must never become a question or a second bank.
  await scan.locator("#file").setInputFiles("web/fixtures/blank-ocr.png");
  await scan.waitForFunction(()=>/未识别到文字/.test(document.querySelector("#toast")?.textContent||""),null,{timeout:120000});
  assert.equal(await scan.locator("#reviewjson").count(),0);
  assert.equal(await scan.evaluate(()=>JSON.parse(localStorage.getItem("quizflow.web.v1")).banks.length),1);
  assert.deepEqual(requests.filter(r=>r.body||!["GET","HEAD","OPTIONS"].includes(r.method)),[]);
  assert.deepEqual(scanErrors,[]);
  console.log("Cold-cache Chinese OCR, original answer, pending draft, blank page and observed read-only network passed");
 }catch(e){console.log("OCR requests",JSON.stringify(requests));console.log("OCR failed requests",failedRequests);console.log("OCR browser errors",scanErrors);throw e}
 finally{await scan.close()}
 console.log("Real Chromium interaction and document import passed");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
