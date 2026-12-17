"use strict";
// Browser-first import, no document uploads. No invented answers.
const Import303=(()=>{
const kinds=["单选题","多选题","判断题","简答题","案例分析题","填空题","名词解释","计算题","编程题"];
const aliases={"单项选择题":"单选题","多项选择题":"多选题","名词解释题":"名词解释","程序设计题":"编程题","选择题":"单选题"};
// Accept only a labelled final key, with explicit numbers and closed-form answers.
function finalKey(lines){
  const titles=/^(?:参考答案|正确答案|答案|参考答案汇总|答案汇总|答案一览|答案表|参考答案表)\s*[:：]?\s*$/;
  const i=lines.findLastIndex(l=>titles.test(l.trim()));
  if(i<0)return {body:lines,key:new Map(),error:""};
  const body=lines.slice(0,i),key=new Map(),ambiguous=new Set();
  const clean=lines.slice(i+1).join(" ").normalize("NFKC").trim();
  if(!/^(?:第\s*\d+\s*题|\d+\s*[.:、)=])/.test(clean))return {body:lines,key:new Map(),error:""};
  const item=/\s*(?:[,、;|]\s*)*(?:第\s*(\d+)\s*题\s*(?:[.:、)=]\s*)?|(\d+)\s*[.:、)=]\s*)([A-H](?:[、,\/]*[A-H])*|正确|错误|对|错|√|×|✓|✗|true|false)(?=\s|[,、;|]|$)/iy;
  let p=0;
  while(p<clean.length){
    if(/^[\s,、;|]+$/.test(clean.slice(p)))break;
    item.lastIndex=p;const m=item.exec(clean);
    if(!m)return {body,key:new Map(),error:"文末答案表格式不明确，未自动配对。请使用「1.A  2.C」或逐行填写，并在校对区核对。"};
    p=item.lastIndex;
    const n=String(Number(m[1]||m[2])), value=m[3].toUpperCase().replace(/[、,\/]/g,"");
    if(key.has(n))ambiguous.add(n);
    key.set(n,value);
  }
  for(const n of ambiguous)key.delete(n);
  return {body,key,error:ambiguous.size?"文末答案表有重复题号，未使用这些答案："+[...ambiguous].join("、"):""};
}
function matchKey(q,value){
  const letters=Object.keys(q.options);
  if(q.kind==="判断题"){
    if(/^(正确|错误|对|错|√|×|✓|✗|TRUE|FALSE)$/.test(value)){
      if(!letters.length)return value==="✓"?"√":value==="✗"?"×":value;
      const positive=/^(正确|对|√|✓|TRUE)$/i, negative=/^(错误|错|×|✗|FALSE)$/i;
      const pattern=positive.test(value)?positive:negative;
      const matches=letters.filter(letter=>pattern.test(q.options[letter].trim()));
      return matches.length===1?matches[0]:"";
    }
    return /^[AB]$/.test(value)&&(!letters.length||letters.includes(value))?value:"";
  }
  if(q.kind&&!["单选题","多选题"].includes(q.kind))return "";
  if(!letters.length||!/^[A-H]+$/.test(value)||new Set(value).size!==value.length||![...value].every(k=>letters.includes(k)))return "";
  return q.kind==="单选题"&&value.length!==1?"":value;
}
function parse(text){
  const lines=text.replace(/^\uFEFF/,"").split(/\r?\n/);
  const {body,key,error}=finalKey(lines);
  const pending=[],rows=[],drafts=[],warnings=error?[error]:[];let current=null,section="",field="stem";
  const flush=()=>{if(current)pending.push(current);current=null;};
  for(const raw of body){
    let line=raw.trim();if(!line){if(current?.answer)flush();continue}
    const heading=line.replace(/^[一二三四五六七八九十\d]+[、.．]\s*/,"").replace(/[：:]$/,"");
    if(kinds.includes(heading)||Object.hasOwn(aliases,heading)){flush();section=aliases[heading]||heading;continue}
    const num=line.match(/^(?:第\s*(\d+)\s*题[：:.、]?|(\d+)[.．、)）])\s*(.+)$/);
    if(num){flush();line=num[3]}
    if(!current){current={stem:line,options:{},answer:"",kind:section,topic:"未分类",explanation:"",source:"imported",number:num?String(Number(num[1]||num[2])):null};field="stem";continue}
    const label=line.match(/^(参考答案|正确答案|答案|解析|知识点|题型)\s*[:：]\s*(.*)$/);
    const opt=line.match(/^([A-Ha-h])[.．、:：)）]\s*(.+)$/);
    if(label){field=({"参考答案":"answer","正确答案":"answer","答案":"answer","解析":"explanation","知识点":"topic","题型":"kind"})[label[1]];current[field]=label[2];if(field==="kind")current.kind=aliases[current.kind]||current.kind;}
    else if(opt&&!current.answer){current.options[opt[1].toUpperCase()]=opt[2];field="option:"+opt[1].toUpperCase()}
    else if(!current.answer&&Object.keys(current.options).length&&/^[A-H](?:[\s,，、]*[A-H])*$/.test(line)){current.answer=line;field="answer"}
    else if(field.startsWith("option:"))current.options[field.slice(-1)]+="\n"+line;
    else if(["stem","answer","explanation"].includes(field))current[field]+="\n"+line;
    else warnings.push("未识别："+line.slice(0,80));
  }
  flush();
  const counts=new Map(),seen=new Set();
  for(const q of pending)if(q.number)counts.set(q.number,(counts.get(q.number)||0)+1);
  for(const {number,...q} of pending){
    if(key.has(number)){
      seen.add(number);
      if(counts.get(number)!==1){if(!q.answer.trim())warnings.push("题号 "+number+" 在正文重复，未使用文末答案。");}
      else{
        const candidate=matchKey(q,key.get(number));
        if(!candidate)warnings.push("题号 "+number+" 的文末答案与题型或选项不符，已跳过该答案。");
        else if(!q.answer.trim())q.answer=candidate;
        else if(q.answer.toUpperCase().replace(/[\s,，、/]/g,"")!==candidate)warnings.push("题号 "+number+" 的题后答案和文末答案不同，暂保留题后答案，请核对。");
      }
    }
    if(!q.answer.trim()){if(number||Object.keys(q.options).length)drafts.push({...q,kind:q.kind||(Object.keys(q.options).length?"单选题":"简答题")});else warnings.push("未识别为题目："+q.stem.slice(0,80));continue;}
    if(!q.kind)q.kind=Object.keys(q.options).length?(q.answer.replace(/[\s,，、]/g,"").length>1?"多选题":"单选题"):/^(正确|错误|对|错|√|×|true|false)$/i.test(q.answer.trim())?"判断题":"简答题";
    rows.push(q);
  }
  for(const n of key.keys())if(!seen.has(n))warnings.push("文末答案 "+n+" 没有找到对应题号。");
  return {rows,drafts,warnings};
}
function definitions(text){const rows=[],warnings=[];let topic="未分类";
 for(const raw of text.split(/\r?\n/)){const line=raw.trim();if(!line)continue;
   if(/^#/.test(line)){topic=line.replace(/^#+\s*/,"");continue}
   const m=line.match(/^([^:：]{1,60})[:：]\s*(.{2,})$/);
   if(!m){warnings.push("未识别定义："+line.slice(0,80));continue}
   rows.push({stem:"请解释："+m[1],kind:"名词解释",options:{},answer:m[2],topic,explanation:"依据原笔记定义，请核对。",source:"derived",evidence:line});
 }return {rows,warnings}}
function csv(text){
  const matrix=[];let row=[],cell="",quoted=false;
  for(let i=0;i<text.length;i++){const c=text[i];if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++}else quoted=!quoted}
  else if(c===","&&!quoted){row.push(cell);cell=""}else if((c==="\n"||c==="\r")&&!quoted){if(c==="\r"&&text[i+1]==="\n")i++;row.push(cell);matrix.push(row);row=[];cell=""}else cell+=c}
  if(quoted)throw Error("CSV 引号未闭合");if(row.length||cell){row.push(cell);matrix.push(row)}return matrix;
}
function tabular(matrix){const header=matrix.shift()?.map(x=>String(x??"").replace(/^\uFEFF/,"").trim().toLowerCase())||[];
  const rows=[],drafts=[],warnings=[];for(const [i,line] of matrix.entries()){
    const obj=Object.fromEntries(header.map((k,j)=>[k,String(line[j]??"").trim()]));
    const get=(...ks)=>ks.map(k=>obj[k]).find(Boolean)||"";
    const stem=get("题干","题目","question","stem"),answer=get("答案","参考答案","answer");
    if(!stem){if(line.some(Boolean))warnings.push("第"+(i+2)+"行缺少题干");continue}
    const options={};for(const k of "ABCDEFGH"){const v=get(k.toLowerCase(),"选项"+k.toLowerCase());if(v)options[k]=v}
    const kind=get("题型","type","kind");
    (answer?rows:drafts).push({stem,answer,options,kind:aliases[kind]||kind||(Object.keys(options).length?(answer.replace(/[\s,，、]/g,"").length>1?"多选题":"单选题"):/^(正确|错误|对|错|√|×)$/i.test(answer)?"判断题":"简答题"),topic:get("知识点","topic")||"未分类",explanation:get("解析","explanation"),source:"imported"});
  }return {rows,drafts,warnings};
}
// Minimal bounded ZIP reader for modern Office Open XML. Supports store/deflate only.
async function unzip(buffer){
  const d=new DataView(buffer),u=new Uint8Array(buffer);let e=-1;
  for(let i=u.length-22;i>=Math.max(0,u.length-65557);i--)if(d.getUint32(i,true)===0x06054b50&&i+22+d.getUint16(i+20,true)===u.length){e=i;break}
  if(e<0)throw Error("不是有效的 Office ZIP 文件");
  const count=d.getUint16(e+10,true);if(count>3000)throw Error("文件条目过多");
  let p=d.getUint32(e+16,true),total=0;const entries=new Map(),dec=new TextDecoder();
  for(let i=0;i<count;i++){
    if(p+46>u.length||d.getUint32(p,true)!==0x02014b50)throw Error("ZIP 索引无效");
    const flags=d.getUint16(p+8,true),method=d.getUint16(p+10,true),size=d.getUint32(p+20,true),out=d.getUint32(p+24,true),n=d.getUint16(p+28,true),extra=d.getUint16(p+30,true),comment=d.getUint16(p+32,true),off=d.getUint32(p+42,true);
    if(p+46+n+extra+comment>u.length||off+30>u.length)throw Error("ZIP 文件越界");
    const name=dec.decode(u.slice(p+46,p+46+n));p+=46+n+extra+comment;
    if(!/^(word\/document\.xml|ppt\/slides\/slide\d+\.xml|xl\/sharedStrings\.xml|xl\/worksheets\/sheet\d+\.xml)$/.test(name))continue;
    total+=out;if(flags&1||out>8_000_000||total>24_000_000)throw Error("加密或体积过大的文档暂不支持");
    if(d.getUint32(off,true)!==0x04034b50)throw Error("ZIP 条目无效");
    const start=off+30+d.getUint16(off+26,true)+d.getUint16(off+28,true);
    if(start+size>u.length)throw Error("ZIP 条目越界");
    entries.set(name,async()=>{let bytes=u.slice(start,start+size);
      if(method===8){
        const reader=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();let chunks=[],length=0;
        try{while(true){const {done,value}=await reader.read();if(done)break;length+=value.length;if(length>out||length>8_000_000)throw Error("解压大小异常");chunks.push(value)}}finally{await reader.cancel().catch(()=>{});}
        bytes=new Uint8Array(length);let pos=0;for(const chunk of chunks){bytes.set(chunk,pos);pos+=chunk.length}
      }else if(method!==0)throw Error("不支持的 ZIP 压缩方式");
      if(bytes.length!==out)throw Error("ZIP 大小不匹配");return dec.decode(bytes);
    })
  }return entries;
}
function xml(s){if(/<!DOCTYPE|<!ENTITY/i.test(s))throw Error("不支持外部实体");const doc=new DOMParser().parseFromString(s,"application/xml");if(doc.getElementsByTagName("parsererror").length)throw Error("文档 XML 无效");return doc}
const tags=(el,name)=>Array.from(el.getElementsByTagNameNS("*",name));
const texts=el=>tags(el,"t").map(t=>t.textContent).join("");
async function office(file){
  const entries=await unzip(await file.arrayBuffer());const name=file.name.toLowerCase();
  if(name.endsWith(".docx")){
    if(!entries.has("word/document.xml"))throw Error("Word 正文缺失");
    const doc=xml(await entries.get("word/document.xml")());return {text:tags(doc,"p").map(texts).join("\n")};
  }
  if(name.endsWith(".pptx")){
    const slides=[...entries.keys()].filter(k=>k.startsWith("ppt/")).sort((a,b)=>Number(a.match(/(\d+)\.xml$/)[1])-Number(b.match(/(\d+)\.xml$/)[1]));
    const paragraphs=[];for(const s of slides){paragraphs.push(tags(xml(await entries.get(s)()),"p").map(texts).join("\n"))}return {text:paragraphs.join("\n\n")};
  }
  const shared=entries.has("xl/sharedStrings.xml")?tags(xml(await entries.get("xl/sharedStrings.xml")()),"si").map(texts):[];
  const sheets=[...entries.keys()].filter(k=>k.startsWith("xl/worksheets/")).sort((a,b)=>Number(a.match(/(\d+)\.xml$/)[1])-Number(b.match(/(\d+)\.xml$/)[1]));
  const rows=[],warnings=[];for(const s of sheets){const matrix=tags(xml(await entries.get(s)()),"row").map(row=>{
    const values=[];for(const c of tags(row,"c")){const col=c.getAttribute("r")?.match(/^[A-Z]+/)?.[0];if(!col)continue;let idx=0;for(const ch of col)idx=idx*26+ch.charCodeAt(0)-64;if(idx>128)continue;
      const v=tags(c,"v")[0]?.textContent||"";values[idx-1]=c.getAttribute("t")==="s"?shared[Number(v)]||"":c.getAttribute("t")==="inlineStr"?texts(c):v;}
    return values;});const part=tabular(matrix);rows.push(...part.rows);warnings.push(...part.warnings.map(w=>s+": "+w));}return {rows,warnings};
}
async function pdf(file){
  if(location.protocol==="file:")throw Error("PDF 需要完整网页包通过 HTTP/HTTPS 打开；单 HTML 可先粘贴 PDF 文字。");
  const base=new URL("vendor/pdf/",document.baseURI);
  let lib;try{lib=await import(new URL("pdf.mjs",base).href)}catch(e){throw Error("PDF 组件未加载，请使用完整网页包或在线版。")}
  lib.GlobalWorkerOptions.workerSrc=new URL("pdf.worker.mjs",base).href;
  const task=lib.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false,cMapUrl:new URL("cmaps/",base).href,cMapPacked:true,standardFontDataUrl:new URL("standard_fonts/",base).href,wasmUrl:new URL("wasm/",base).href});
  try{
    const doc=await task.promise;if(doc.numPages>200)throw Error("请将 PDF 拆分为不超过200页的文件");
    const pages=[];for(let n=1;n<=doc.numPages;n++){const page=await doc.getPage(n),content=await page.getTextContent();let line="",lastY=null,lines=[];
      for(const item of content.items){if(typeof item.str!=="string")continue;const y=item.transform?.[5];if(lastY!==null&&Number.isFinite(y)&&Math.abs(y-lastY)>4&&line.trim()){lines.push(line.trim());line=""}line+=item.str+(item.hasEOL?"":" ");lastY=y??lastY;if(item.hasEOL){lines.push(line.trim());line="";lastY=null}}
      if(line.trim())lines.push(line.trim());pages.push(lines.join("\n"));page.cleanup();
    }
    const text=pages.join("\n\n");if(!text.trim())throw Error("PDF 无文字层，扫描件请将页面保存为图片再 OCR。");return {text};
  }finally{await task.destroy()}
}
async function ocr(file){
  if(location.protocol==="file:")throw Error("图片 OCR 需要完整网页包通过 HTTP/HTTPS 打开。");
  if(!confirm("图片将在本机浏览器识别；首次需联网下载中英文字识别模型，不会把图片上传。识别结果必须人工核对。继续？"))throw Error("已取消图片识别");
  if(!globalThis.Tesseract){await new Promise((resolve,reject)=>{const s=document.createElement("script");s.src=new URL("vendor/ocr/tesseract.min.js",document.baseURI).href;s.onload=resolve;s.onerror=()=>reject(Error("OCR 组件未加载，请使用完整网页包"));document.head.append(s)})}
  const base=new URL("vendor/ocr/",document.baseURI);
  const worker=await Tesseract.createWorker(["chi_sim","eng"],1,{workerPath:new URL("worker.min.js",base).href,corePath:new URL("core/",base).href});
  try{const result=await worker.recognize(file);if(!result.data.text.trim())throw Error("未识别到文字，请换更清晰的图片");return {text:result.data.text}}finally{await worker.terminate()}
}
async function read(file){
 if(file.size>20_000_000)throw Error("单份资料最大20MB");
 const ext=file.name.toLowerCase().split(".").pop();
 if(["docx","pptx","xlsx"].includes(ext))return office(file);
 if(ext==="pdf")return pdf(file);
 if(["png","jpg","jpeg"].includes(ext))return ocr(file);
 if(ext==="csv")return tabular(csv(await file.text()));
 if(ext==="json"){const data=JSON.parse((await file.text()).replace(/^\uFEFF/,""));const rows=Array.isArray(data)?data:data.questions;if(!Array.isArray(rows))throw Error("JSON 必须包含题目数组");return {rows,warnings:[],name:data.name};}
 if(ext==="txt"||ext==="md")return {text:await file.text()};
 throw Error("当前离线版不支持此格式。PDF 或图片请先复制/识别为文字，再粘贴导入。");
}
return {parse,definitions,csv,tabular,read};
})();
if(typeof module!=="undefined")module.exports=Import303;
