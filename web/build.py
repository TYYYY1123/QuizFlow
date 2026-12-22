from pathlib import Path
import shutil
root=Path(__file__).resolve().parent
dist=root.parent/"dist"
dist.mkdir(exist_ok=True)
for name in ("index.html","style.css","importer.js","app.js"):
    shutil.copy2(root/name,dist/name)
html=(root/"index.html").read_text(encoding="utf-8")
html=html.replace('<link rel="stylesheet" href="style.css">','<style>\n'+(root/"style.css").read_text(encoding="utf-8")+'\n</style>')
for name in ("importer.js","app.js"):
    html=html.replace(f'<script defer src="{name}"></script>',"")
    js=(root/name).read_text(encoding="utf-8").replace("</script","<\\/script")
    html=html.replace("</body>","<script>\n"+js+"\n</script>\n</body>")
(dist/"303-Study-Garden.html").write_text(html,encoding="utf-8")
modules=root.parent/"node_modules"
if (modules/"pdfjs-dist").exists():
    package=modules/"pdfjs-dist"
    target=dist/"vendor/pdf"
    target.mkdir(parents=True,exist_ok=True)
    for name in ("pdf.mjs","pdf.worker.mjs"):
        shutil.copy2(package/"legacy/build"/name,target/name)
    for name in ("cmaps","standard_fonts","wasm"):
        if (package/name).exists(): shutil.copytree(package/name,target/name,dirs_exist_ok=True)
    shutil.copy2(package/"LICENSE",target/"LICENSE")
if (modules/"tesseract.js").exists():
    package=modules/"tesseract.js"
    target=dist/"vendor/ocr"
    target.mkdir(parents=True,exist_ok=True)
    for name in ("tesseract.min.js","worker.min.js"):
        shutil.copy2(package/"dist"/name,target/name)
    shutil.copytree(modules/"tesseract.js-core",target/"core",dirs_exist_ok=True)
    for lic in package.glob("LICENSE*"): shutil.copy2(lic,target/lic.name)
print("303 browser bundle staged")
