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
