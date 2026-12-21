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
  const explanationLabel=/^(详细解析|答案解析|解析)\s*[:：]/;
  for(let i=0;i<body.length;i++){
    let line=body[i].trim();
    if(!line){
      if(current?.answer){
        while(i+1<body.length&&!body[i+1].trim())i++;
        // A labelled explanation can follow a blank line or a PDF page break.
        if(!explanationLabel.test(body[i+1]?.trim()||"")&&!(field==="explanation"&&!current.explanation))flush();
      }
      continue;
    }
    const heading=line.replace(/^[一二三四五六七八九十\d]+[、.．]\s*/,"").replace(/[：:]$/,"");
    if(kinds.includes(heading)||Object.hasOwn(aliases,heading)){flush();section=aliases[heading]||heading;continue}
    const num=line.match(/^(?:第\s*(\d+)\s*题[：:.、]?|(\d+)[.．、)）])\s*(.+)$/);
    if(num){flush();line=num[3]}
    if(!current){
      const meta=num&&line.match(/^([^·|｜]+?)\s*[·|｜]\s*难度\s*[:：].+$/);
      const given=meta&&(Object.hasOwn(aliases,meta[1])?aliases[meta[1]]:meta[1]);
      const kind=kinds.includes(given)?given:"";
      current={stem:kind?"":line,options:{},answer:"",kind:kind||section,topic:"未分类",explanation:"",source:"imported",number:num?String(Number(num[1]||num[2])):null};field="stem";continue}
    const label=line.match(/^(参考答案|正确答案|答案|详细解析|答案解析|解析|知识点|题型)\s*[:：]\s*(.*)$/);
    const opt=line.match(/^([A-Ha-h])[.．、:：)）]\s*(.+)$/);
    if(label){field=({"参考答案":"answer","正确答案":"answer","答案":"answer","详细解析":"explanation","答案解析":"explanation","解析":"explanation","知识点":"topic","题型":"kind"})[label[1]];current[field]=label[2];if(field==="kind")current.kind=aliases[current.kind]||current.kind;}
    else if(opt&&!current.answer){current.options[opt[1].toUpperCase()]=opt[2];field="option:"+opt[1].toUpperCase()}
    else if(!current.answer&&Object.keys(current.options).length&&/^[A-H](?:[\s,，、]*[A-H])*$/.test(line)){current.answer=line;field="answer"}
    else if(field.startsWith("option:"))current.options[field.slice(-1)]+="\n"+line;
    else if(["stem","answer","explanation"].includes(field))current[field]+=(current[field]?"\n":"")+line;
    else warnings.push("未识别："+line.slice(0,80));
  }
  flush();
  const counts=new Map(),seen=new Set();
  for(const q of pending)if(q.number)counts.set(q.number,(counts.get(q.number)||0)+1);
  for(const {number,...q} of pending){
    if(!q.stem.trim()){warnings.push("题号 "+(number||"未标")+" 缺少题干，请核对原文。");continue;}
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
function definitions(text){
  const rows=[],warnings=[],seen=new Set();let topic="",omitted=0,overflow=false;
  const rules=[
    [/^(.{2,35}?)\s*(?:是指|指的是|指)\s*(.{3,230})$/,"definition"],
    [/^(.{2,35}?)\s*(?:主要包括|包括|分为)\s*[:：]?\s*(.{3,230})$/,"list"],
    [/^(.{2,35}?)\s*由\s*(.{3,200}?)\s*组成$/,"parts"],
    [/^(.{2,35}?)\s*(?:的主要作用是|的作用是|主要用于|用于)\s*(.{3,230})$/,"use"],
    [/^(.{2,35}?)\s*(?:的主要原因是|的原因是|是由于)\s*(.{3,230})$/,"cause"],
    [/^([^：:。！？?，,；;]{2,40})[:：]\s*(.{2,230})$/,"definition"]
  ];
  for(const raw of String(text??"").split(/\r?\n/)){
    const line=raw.trim();if(!line)continue;
    const h=line.match(/^#{1,6}\s*(.{1,80})$/);if(h){topic=h[1].trim();continue}
    for(const fragment of line.match(/[^。！？；]+[。！？；]?/g)||[]){
      const evidence=fragment.trim();
      const clause=evidence.replace(/^(?:[-*•]\s+|[（(]?\d{1,3}[）).．、]\s*)/,"").replace(/[。！？；]$/,"").trim();
      if(!clause||/[?？]$/.test(evidence)||/^(?:答案|参考答案|解析|例题|练习|备注|注意|思考|章节|第.{0,8}节)\s*[:：]/.test(clause)){omitted++;continue}
      let item=null;
      for(const [rule,type] of rules){
        const hit=clause.match(rule);if(!hit)continue;
        const name=hit[1].trim(),answer=hit[2].trim();
        if(!name||!/[\p{L}\p{N}]/u.test(answer)||/[，,、:：。!！?？]/.test(name)||answer.length<2)continue;
        const stem=type==="definition"?"请解释："+name:type==="list"?"按资料列出「"+name+"」的分类或内容。":type==="parts"?"「"+name+"」由哪些部分组成？":type==="use"?"「"+name+"」的作用是什么？":"资料给出的「"+name+"」的原因是什么？";
        item={stem,kind:type==="definition"?"名词解释":"简答题",options:{},answer,topic:topic||name,explanation:"由资料原文提炼，仅作练习参考。",source:"derived",evidence};
        break;
      }
      if(!item){omitted++;continue}
      const key=item.stem+"\\u0000"+item.answer;if(seen.has(key))continue;
      if(rows.length>=40){overflow=true;break}
      seen.add(key);rows.push(item);
    }
    if(overflow)break;
  }
  if(overflow)warnings.push("一次最多生成 40 道；其余资料可以分批生成。");
  if(omitted)warnings.push("有 "+omitted+" 段未提取到清楚的作答依据，已跳过，未猜答案。");
  return {rows,warnings};
}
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
    if(!/^(word\/document\.xml|ppt\/(?:slides\/slide\d+\.xml|presentation\.xml|_rels\/presentation\.xml\.rels)|xl\/sharedStrings\.xml|xl\/worksheets\/sheet\d+\.xml)$/.test(name))continue;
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
// OOXML soft breaks are elements, not characters in text runs.
const WORD_NS=new Set(["http://schemas.openxmlformats.org/wordprocessingml/2006/main","http://purl.oclc.org/ooxml/wordprocessingml/main"]);
const DRAW_NS=new Set(["http://schemas.openxmlformats.org/drawingml/2006/main","http://purl.oclc.org/ooxml/drawingml/main"]);
const REL_NS=["http://schemas.openxmlformats.org/officeDocument/2006/relationships","http://purl.oclc.org/ooxml/officeDocument/relationships"];
function officeParagraphs(doc,word){
  const ns=word?WORD_NS:DRAW_NS,omitted=el=>word&&ns.has(el.namespaceURI)&&["del","moveFrom"].includes(el.localName);
  return tags(doc,"p").filter(p=>{
    if(!ns.has(p.namespaceURI))return false;
    for(let el=p.parentElement;el;el=el.parentElement)if(omitted(el))return false;
    return true;
  }).map(p=>{
    const parts=[],stack=[...p.children].reverse();
    while(stack.length){
      const el=stack.pop(),local=el.localName;
      if(omitted(el))continue;
      if(ns.has(el.namespaceURI)){
        if(local==="p")continue; // Nested text-box paragraphs have their own turn.
        if(local==="t"){parts.push(el.textContent);continue}
        if(local==="br"||(word&&local==="cr")){parts.push("\n");continue}
        if(word&&local==="tab"){parts.push("\t");continue}
      }
      for(let node=el.lastElementChild;node;node=node.previousElementSibling)stack.push(node)
    }
    return parts.join("");
  }).join("\n");
}
async function orderedSlides(entries){
  const list=entries.get("ppt/presentation.xml");
  if(!list)return [...entries.keys()].filter(k=>/^ppt\/slides\/slide\d+\.xml$/.test(k))
    .sort((a,b)=>Number(a.match(/(\d+)\.xml$/)[1])-Number(b.match(/(\d+)\.xml$/)[1]));
  const presentation=xml(await list()),ids=tags(presentation,"sldIdLst")[0];
  if(!ids||!ids.children.length)return [];
  const rels=entries.get("ppt/_rels/presentation.xml.rels");
  if(!rels)throw Error("幻灯片顺序表缺失，请用 PowerPoint 重新保存后再导入");
  const paths=new Map();
  for(const rel of tags(xml(await rels()),"Relationship")){
    if(!REL_NS.some(ns=>rel.getAttribute("Type")===ns+"/slide")||rel.getAttribute("TargetMode")==="External")continue;
    const part=rel.getAttribute("Target")?.match(/^(?:\.\/|\/ppt\/)?(slides\/slide\d+\.xml)$/)?.[1];
    const id=rel.getAttribute("Id");
    if(part&&id)paths.set(id,paths.has(id)?null:"ppt/"+part);
  }
  const out=[],seen=new Set();
  for(const el of Array.from(ids.children).filter(el=>el.localName==="sldId")){
    const id=REL_NS.map(ns=>el.getAttributeNS(ns,"id")).find(Boolean),part=paths.get(id);
    if(!part||!entries.has(part)||seen.has(part))throw Error("幻灯片顺序表有缺失或重复，请重新保存后再导入");
    seen.add(part);out.push(part);
  }
  return out;
}
async function office(file){
  const entries=await unzip(await file.arrayBuffer());const name=file.name.toLowerCase();
  if(name.endsWith(".docx")){
    if(!entries.has("word/document.xml"))throw Error("Word 正文缺失");
    const text=officeParagraphs(xml(await entries.get("word/document.xml")()),true);
    if(!text.trim())throw Error("Word 正文没有可读取的文字；如果是扫描页，请另存为图片后用 OCR 识别");
    return {text};
  }
  if(name.endsWith(".pptx")){
    const slides=await orderedSlides(entries),paragraphs=[];
    for(const s of slides)paragraphs.push(officeParagraphs(xml(await entries.get(s)()),false));
    const text=paragraphs.join("\n\n");
    if(!text.trim())throw Error("PPT 没有可读取的文字；如果整页是图片，请另存为图片后用 OCR 识别");
    return {text};
  }
  const shared=entries.has("xl/sharedStrings.xml")?tags(xml(await entries.get("xl/sharedStrings.xml")()),"si").map(texts):[];
  const sheets=[...entries.keys()].filter(k=>k.startsWith("xl/worksheets/")).sort((a,b)=>Number(a.match(/(\d+)\.xml$/)[1])-Number(b.match(/(\d+)\.xml$/)[1]));
  const rows=[],warnings=[];for(const s of sheets){const matrix=tags(xml(await entries.get(s)()),"row").map(row=>{
    const values=[];for(const c of tags(row,"c")){const col=c.getAttribute("r")?.match(/^[A-Z]+/)?.[0];if(!col)continue;let idx=0;for(const ch of col)idx=idx*26+ch.charCodeAt(0)-64;if(idx>128)continue;
      const v=tags(c,"v")[0]?.textContent||"";values[idx-1]=c.getAttribute("t")==="s"?shared[Number(v)]||"":c.getAttribute("t")==="inlineStr"?texts(c):v;}
    return values;});const part=tabular(matrix);rows.push(...part.rows);warnings.push(...part.warnings.map(w=>s+": "+w));}return {rows,warnings};
}
// Only reorder clearly separated, independently parseable question columns.
function pdfColumns(items, view, rotation){
  if(rotation!==0||!Array.isArray(view))return null;
  const width=view[2]-view[0],mid=view[0]+width/2,gutter=width*.025;
  if(!(width>200))return null;
  const cols=[[],[]];
  for(const it of items){
    if(typeof it.str!=="string"||!it.str.trim())continue;
    const [a,b,c,d,x,y]=it.transform||[];
    if(a<=0||d<=0||Math.abs(b)>.05||Math.abs(c)>.05||![x,y,it.width].every(Number.isFinite)||it.width<=0)return null;
    if(x+it.width<=mid-gutter)cols[0].push({x,y,text:it.str});
    else if(x>=mid+gutter)cols[1].push({x,y,text:it.str});
    else return null;
  }
  function lines(col){
    const rows=[];
    for(const it of col.sort((a,b)=>b.y-a.y||a.x-b.x)){
      const row=rows.at(-1);
      if(row&&Math.abs(row.y-it.y)<=2)row.items.push(it);
      else rows.push({y:it.y,items:[it]});
    }
    return rows;
  }
  const [left,right]=cols.map(lines);
  if(left.length<4||right.length<4)return null;
  let overlap=0,j=0;
  for(const row of left){
    while(j<right.length&&right[j].y>row.y+4)j++;
    if(j<right.length&&Math.abs(right[j].y-row.y)<=4){overlap++;j++;}
  }
  if(overlap<3)return null;
  const texts=[left,right].map(rows=>rows.map(r=>r.items.sort((a,b)=>a.x-b.x).map(it=>it.text.trim()).join(" ")).join("\n"));
  if(!texts.every(t=>{const p=parse(t);return p.rows.length>0&&!p.drafts.length&&!p.warnings.length;}))return null;
  return texts.join("\n\n");
}
async function pdf(file){
  if(location.protocol==="file:")throw Error("PDF 需要完整网页包通过 HTTP/HTTPS 打开；单 HTML 可先粘贴 PDF 文字。");
  const base=new URL("vendor/pdf/",document.baseURI);
  let lib;try{lib=await import(new URL("pdf.mjs",base).href)}catch(e){throw Error("PDF 组件未加载，请使用完整网页包或在线版。")}
  lib.GlobalWorkerOptions.workerSrc=new URL("pdf.worker.mjs",base).href;
  const task=lib.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false,cMapUrl:new URL("cmaps/",base).href,cMapPacked:true,standardFontDataUrl:new URL("standard_fonts/",base).href,wasmUrl:new URL("wasm/",base).href});
  try{
    const doc=await task.promise;if(doc.numPages>200)throw Error("请将 PDF 拆分为不超过200页的文件");
    const pages=[],noText=[],twoColumns=[];for(let n=1;n<=doc.numPages;n++){const page=await doc.getPage(n),content=await page.getTextContent();let line="",lastY=null,lines=[];
      for(const item of content.items){if(typeof item.str!=="string")continue;const y=item.transform?.[5];if(lastY!==null&&Number.isFinite(y)&&Math.abs(y-lastY)>4&&line.trim()){lines.push(line.trim());line=""}line+=item.str+(item.hasEOL?"":" ");lastY=y??lastY;if(item.hasEOL){lines.push(line.trim());line="";lastY=null}}
      if(line.trim())lines.push(line.trim());const ownText=lines.join("\n").trim(), columns=pdfColumns(content.items,page.view,page.rotate);
      const pageText=columns||ownText;if(columns&&columns.replace(/\s+/g," ")!==ownText.replace(/\s+/g," "))twoColumns.push(n);if(!pageText)noText.push(n);pages.push(pageText);page.cleanup();
    }
    const text=pages.join("\n\n");if(!text.trim())throw Error("PDF 共 "+doc.numPages+" 页，均无可读取文字；若是扫描件，请将页面另存为图片再 OCR。");
    const warning=noText.length?"PDF 第 "+noText.slice(0,20).join("、")+" 页没有可读取的文字"+(noText.length>20?"（共 "+noText.length+" 页）":"")+"，本次跳过。若是扫描页，请另存为图片后使用 OCR。":"";
    const warnings=warning?[warning]:[];
    if(twoColumns.length)warnings.push("PDF 第 "+twoColumns.slice(0,20).join("、")+" 页按左栏后右栏读取"+(twoColumns.length>20?"（共 "+twoColumns.length+" 页）":"")+"，请校对题目顺序与答案。");
    return {text,warnings};
  }finally{await task.destroy()}
}
function ocrResult(text){
  if(!text.trim())throw Error("未识别到文字，请换更清晰的图片");
  // Restore only spaces OCR inserted between Han characters; keep line breaks,
  // option labels, English word boundaries and the recognized answer unchanged.
  return {text:text.replace(/(?<=\p{Script=Han})[ \t]+(?=\p{Script=Han})/gu,""),
    warnings:["这是图片 OCR 的识别稿。请对照原图核对题干、选项和答案；没有识别到答案的题请手动补充。"]};
}
async function ocr(file){
  if(location.protocol==="file:")throw Error("图片 OCR 需要完整网页包通过 HTTP/HTTPS 打开。");
  if(!confirm("图片将在本机浏览器识别；首次需联网下载中英文字识别模型，不会把图片上传。识别结果必须人工核对。继续？"))throw Error("已取消图片识别");
  if(!globalThis.Tesseract){await new Promise((resolve,reject)=>{const s=document.createElement("script");s.src=new URL("vendor/ocr/tesseract.min.js",document.baseURI).href;s.onload=resolve;s.onerror=()=>reject(Error("OCR 组件未加载，请使用完整网页包"));document.head.append(s)})}
  const base=new URL("vendor/ocr/",document.baseURI);
  const worker=await Tesseract.createWorker(["chi_sim","eng"],1,{workerPath:new URL("worker.min.js",base).href,corePath:new URL("core/",base).href});
  try{const result=await worker.recognize(file);return ocrResult(result.data.text)}finally{await worker.terminate()}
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
return {parse,definitions,csv,tabular,read,ocrResult};
})();
if(typeof module!=="undefined")module.exports=Import303;
