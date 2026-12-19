from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
p=Path(__file__).resolve().parent/"fixtures"
p.mkdir(exist_ok=True)
lines=["1. Test question","A. Yes","B. No","Answer: A"]
# Real question parser expects Chinese answer labels, but PDF's base font only supports Latin.
# The standalone letter syntax is supported in all formats.
lines[-1]="A"
with ZipFile(p/"sample.docx","w",ZIP_DEFLATED) as z:
    z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t>'+escape(s)+'</w:t></w:r></w:p>' for s in lines)+'</w:body></w:document>')
with ZipFile(p/"sample.pptx","w",ZIP_DEFLATED) as z:
    z.writestr("ppt/slides/slide1.xml",'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:spTree>'+''.join('<a:p><a:r><a:t>'+escape(s)+'</a:t></a:r></a:p>' for s in lines)+'</p:spTree></p:sld>')
with ZipFile(p/"sample.xlsx","w",ZIP_DEFLATED) as z:
    matrix=[["question","A","B","answer","kind"],["Test question","Yes","No","A","单选题"]]
    z.writestr("xl/worksheets/sheet1.xml",'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+''.join('<row r="'+str(i+1)+'">'+''.join('<c r="'+chr(65+j)+str(i+1)+'" t="inlineStr"><is><t>'+escape(s)+'</t></is></c>' for j,s in enumerate(row))+'</row>' for i,row in enumerate(matrix))+'</sheetData></worksheet>')
stream=("BT /F1 14 Tf 50 750 Td "+' '.join(("0 -25 Td " if i else "")+"("+s+") Tj" for i,s in enumerate(lines))+" ET").encode()
objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream"]
out=bytearray(b"%PDF-1.4\n");offsets=[0]
for i,obj in enumerate(objects,1):
    offsets.append(len(out));out.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
xref=len(out);out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
for off in offsets[1:]:out.extend(f"{off:010} 00000 n \n".encode())
out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
(p/"sample.pdf").write_bytes(out)

# Complex Office regressions: synthetic, no external files.
from io import BytesIO
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"

def pack(parts):
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return out.getvalue()

def wr(text):
    return f"<w:r><w:t>{text}</w:t></w:r>"

def wp(text):
    return f"<w:p>{text}</w:p>"

def ar(text):
    return f"<a:r><a:t>{text}</a:t></a:r>"

def slide(*pars):
    text = "".join(f"<a:p>{p}</a:p>" for p in pars)
    return f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:txBody>{text}</p:txBody></p:sp></p:spTree></p:cSld></p:sld>'

soft = '<w:r><w:br/></w:r>'
word = f'<w:document xmlns:w="{W}"><w:body>'
word += wp(wr("单选题"))
word += '<w:tbl><w:tr><w:tc>' + wp(wr("1. 表格里的题") + soft + wr("A. 甲") + "<w:r><w:cr/></w:r>" + wr("B. 乙")) + '</w:tc></w:tr></w:tbl>'
word += '<w:moveFrom>' + wp(wr("1. 移除的题")) + '</w:moveFrom>'
word += wp('<w:r><w:pict><w:txbxContent>' + wp(wr("2. 文本框里的题") + soft + wr("A. 丙") + soft + wr("B. 丁")) + '</w:txbxContent></w:pict></w:r>')
word += wp(wr("答案汇总：") + soft + wr("1. A") + "<w:r><w:tab/></w:r>" + wr("2. B")) + "</w:body></w:document>"

manifest = (f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst>'
            '<p:sldId id="256" r:id="rQ"/><p:sldId id="257" r:id="rA"/>'
            '</p:sldIdLst></p:presentation>')
relations = (f'<Relationships xmlns="{PR}">'
             f'<Relationship Id="rA" Type="{R}/slide" Target="slides/slide1.xml"/>'
             f'<Relationship Id="rQ" Type="{R}/slide" Target="/ppt/slides/slide7.xml"/>'
             '</Relationships>')
deck = {"ppt/presentation.xml": manifest, "ppt/_rels/presentation.xml.rels": relations,
        "ppt/slides/slide7.xml": slide(ar("单选题"), "<a:br/>".join(map(ar, ("1. 幻灯片里的题", "A. 假", "B. 真")))),
        "ppt/slides/slide1.xml": slide(ar("答案汇总："), ar("1. B")),
        "ppt/slides/slide9.xml": slide(ar("1. 不在放映列表里的题"))}
files = {"complex.docx": pack({"word/document.xml": word}), "reordered.pptx": pack(deck),
         "bad-deck.pptx": pack({**deck, "ppt/_rels/presentation.xml.rels": relations.replace("slide7.xml", "slide404.xml")}),
         "image-only.docx": pack({"word/document.xml": f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:drawing/></w:r></w:p></w:body></w:document>'})}

for filename, content in files.items():
    (p / filename).write_bytes(content)

# Raster-only page beside a searchable page, plus a full scan fallback.
from zlib import compress

def emit_pdf(path, objects):
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(out)
    out.extend(f"xref\n0 {len(offsets)+1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.extend(f"{off:010} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(offsets)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(out)

def pdf_stream(payload, params=b""):
    return b"<< /Length " + str(len(payload)).encode() + b" " + params + b" >>\nstream\n" + payload + b"\nendstream"

def page_stream(content, image):
    image_ref = b"/XObject << /Im1 7 0 R >>" if image else b"/Font << /F1 6 0 R >>"
    return b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << " + image_ref + b" >> /Contents " + str(content).encode() + b" 0 R >>"

raster = compress(bytes(30 if i % 13 < 4 else 240 for i in range(4096)))
image = pdf_stream(raster, b"/Type /XObject /Subtype /Image /Width 64 /Height 64 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode")
catalog = b"<< /Type /Catalog /Pages 2 0 R >>"
font = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
scan = pdf_stream(b"q 250 0 0 250 60 420 cm /Im1 Do Q")
text_first = b"BT /F1 14 Tf 50 750 Td (1. Mixed PDF text item) Tj 0 -25 Td (A. Yes) Tj 0 -25 Td (B. No) Tj 0 -25 Td (B) Tj ET"
emit_pdf(p/"mixed.pdf", [catalog, b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",page_stream(5,False),page_stream(8,True),pdf_stream(text_first),font,image,scan])
emit_pdf(p/"scan-only.pdf", [catalog,b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",page_stream(8,True),b"null",b"null",font,image,scan])

# A single original item may continue over a physical page break.
split_first = pdf_stream(b"BT /F1 14 Tf 50 730 Td (1. Which value is even?) Tj 0 -25 Td (A. 3) Tj 0 -25 Td (B. 5) Tj 0 -25 Td (C. 7) Tj ET")
split_next = pdf_stream(b"BT /F1 14 Tf 50 730 Td (D. 8) Tj 0 -25 Td (D) Tj ET")
emit_pdf(p/"split-question.pdf", [catalog, b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
    page_stream(5,False),page_stream(7,False),split_first,font,split_next])

# Chinese searchable text, with source operators deliberately interleaving columns.
left=["1. 左栏第一题","A. 甲","B. 乙","答案：B"]
right=["2. 右栏第二题","A. 丙","B. 丁","答案：A"]
chars=sorted(set("".join(left+right)))
pairs="\n".join(f"<{ord(c):04X}> <{ord(c):04X}>" for c in chars)
cmap=pdf_stream((f"/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n/CMapName /SyntheticUnicode def\n/CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n{len(chars)} beginbfchar\n{pairs}\nendbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend").encode())
ops=["BT /F1 14 Tf"]
for i,(l,r) in enumerate(zip(left,right)):
    for x,t in [(46,l),(338,r)]:
        ops.append(f"1 0 0 1 {x} {735-i*24} Tm <{t.encode('utf-16-be').hex()}> Tj")
ops.append("ET")
cid=b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /SyntheticCJK /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /DW 1000 >>"
type0=b"<< /Type /Font /Subtype /Type0 /BaseFont /SyntheticCJK /Encoding /Identity-H /DescendantFonts [7 0 R] /ToUnicode 8 0 R >>"
emit_pdf(p/"double-column-zh.pdf",[catalog,b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",page_stream(5,False),b"null",pdf_stream("\n".join(ops).encode()),type0,cid,cmap])
