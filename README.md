# 颜颜的期末复习花园 · 303 Study Garden

本分支从原 QuizFlow 的桌面与浏览器版本演进，保留原始 C、Python 和 SQLite 代码。**期末复习优先使用网页版**。

## 立即使用

- 在 [Actions](https://github.com/TYYYY1123/QuizFlow/actions) 选择 **303 Study Garden web verification** 的成功验证任务。
- Artifacts → **303-Study-Garden-offline**：下载 ZIP，解压并打开 `303-Study-Garden.html`。不需要安装 Python，不需要账号或 AI 密钥；TXT、JSON、CSV、现代 Office 文件的浏览器原生解析可离线使用（需支持 DecompressionStream 的现代浏览器）。
- Artifacts → **303-Study-Garden-full-web**：完整网页包，包含 PDF/OCR 组件。解压后通过静态 HTTP 服务打开 `index.html`（例如已有 Python 时在目录运行 `python -m http.server 8000`，打开 http://localhost:8000）。本地单 HTML 无法直接启动 PDF/OCR worker，完整网页或在线版可用；图片 OCR 首次需联网获取语言模型。
- 如需公开的固定网址，仓库管理员在 Settings → Pages → Build and deployment → Source 选择 GitHub Actions，然后重跑本分支的部署任务。是否发布成功以实际运行记录为准。此仓库公开，**不要把个人题库、真实复习资料或密钥上传到 GitHub**。静态页面不向服务器提交学习记录。
- 网页学习数据与旧桌面版独立，网页使用同一个 localStorage 键迁移旧网页版记录；不同浏览器、文件路径和网址之间可能无法共享记录，请先导出 JSON 备份再迁移。不要清理站点数据。

## 使用顺序

1. 学习首页 → 导入资料，或科目题库 → 粘贴资料/手动录题。
2. 选择科目、题库，检查题型、答案与未识别内容，确认后保存。支持 JSON 题库、带列名的 CSV/XLSX、文字 DOCX/PPTX/TXT/MD、文字 PDF 及图片 OCR（完整网页）。
3. 按科目切换题库；顺序、随机、错题、专项题型、收藏、薄弱知识点或到期复习。
4. 模拟考试可配置各题型数量、每题分值、目标总分、时长和随机抽题；占比由题量×分值计算。判断/选择自动评分，填空按精确答案匹配（可用 || 分隔同义答案），计算/编程等主观题自评，不执行学生代码。
5. 复习计划可设置考试日期、查看题库知识点错误率与建议题量、抽取记忆卡片。间隔规则为 1/3/7/14/30/60 天，错误清零，不是经过校准的 FSRS。
6. 蓝蓝 AI 助手：优先使用本地资料；可复制提示词到已有 ChatGPT，也可自行配置本地 Ollama（需关闭云功能并允许浏览器访问本机服务；不同浏览器或站点可能阻止请求）。不储存 API Key，不自动购买 API。实际推理尚需真实模型验证。
7. 学习花园：每科独立；完成练习后每日每道正确题首次获得 1 金币、1 露水及 10 XP。连续正确触发庆祝；连对三次的已标注知识点作为解锁花种的近似指标，不代表真实掌握。答错不扣资源。深色模式和浏览器减少动画设置可用。
8. 科目题库 → 导出全部备份 / 恢复备份。恢复将替换当前数据，须确认；删除会移除关联学习记录，先备份。

## 题库格式与来源

文本示例（题型标题可省略，但需明确答案）：

```text
单选题
1. SQLite 是什么？
A. 数据库
B. 操作系统
答案：A
知识点：数据库
解析：SQLite 是关系型数据库。

填空题
2. C 程序入口函数是____。
答案：main||main()
```

CSV/XLSX 列名：题目、A、B、C、D、答案、题型、知识点、解析。结构化 JSON 可为题目数组或 {name,questions}，字段为 stem、kind、options、answer、topic、explanation、source、sourceName、evidence、keywords。source 使用 imported（资料原题）、derived（从明确术语定义派生）、ai（AI生成、非老师标准答案）、manual（手动题）或 sample（示例）。所有导入需用户校对；无明确答案的题目暂不自动入库，不编造老师答案。复杂表格、混排图文、Word 旧 .doc/PPT 旧 .ppt/Excel 旧 .xls、统一文末答案映射以及扫描 PDF 自动 OCR 尚未完整支持；图片 OCR 和 PDF 结果须核对，尤其中文公式与双栏文本。

## 开源项目评估（2026-12-16）

- [QuizForge](https://github.com/kkkkikun/QuizForge)：MIT，Python，仓库非归档，2026-12-16 最近推送。其“规则优先、题库 JSON、独立 HTML”路线适合期末快刷；其模型补答案策略不直接采用，303 缺失答案必须人工核对。
- [QuizBox](https://github.com/Skit1z/QuizBox)：Vue 3/TypeScript/Vite、Dexie/IndexedDB，2026-07-15 最近推送，非归档。README 标称 MIT，但 GitHub API 未返回许可证且 LICENSE 路径未找到，因此不复制其实现；参考其本地优先、校对、移动端与错题流程。
- [OpenTutor](https://github.com/zijinz456/OpenTutor)：MIT，Python/FastAPI、Next.js，2026-12-15 最近推送。其引用资料的 AI 学习、卡片和适应性思路适合后续，完整 Docker/后端部署不符合当前零安装优先。
- [Anki MCP](https://github.com/ankimcp/anki-mcp-server)：MIT，TypeScript，2026-11-29 最近推送。需要 Anki/AnkiConnect 或配套插件，不适合浏览器独立运行；参考间隔复习思路，不引入其服务或复制代码。
- 直接集成的第三方库：Mozilla [PDF.js](https://github.com/mozilla/pdf.js)（Apache-2.0，pdfjs-dist 6.5.438）及 [Tesseract.js](https://github.com/naptha/tesseract.js)（Apache-2.0，7.0.0），均仅在完整浏览器包中使用，本地解析不上传文档。依赖由 CI 构建复制，许可证随完整包分发；基础刷题无需加载这些组件。

## 验证与限制

```sh
node --check web/app.js
node --check web/importer.js
node web/test_app.cjs
npm install --ignore-scripts --no-save --package-lock=false pdfjs-dist@6.5.438 tesseract.js@7.0.0 playwright@1.56.1
python web/build.py
python web/make_fixtures.py
npx playwright install chromium
# 在一个终端运行 python -m http.server 8765 --bind 127.0.0.1 --directory dist
# 另一个终端运行 node web/smoke_browser.cjs
```

CI 执行核心测试与真实 Chromium 页面交互，PDF/Office 测试使用生成的最小夹具；真实课程资料、不同移动设备、OCR 模型和真实 AI 推理效果需另行验收。当前无云同步、跨浏览器自动迁移、复杂自然语言组卷与完整 AI 学习画像。未引入付费服务。

---

## 原 QuizFlow 桌面版文档（保留）
# QuizFlow · 学习辅助系统

原始版本：C 语言命令行刷题 + Python 多文件导入器，保留在原路径。
新版：`desktop/`，使用 Python tkinter 和 SQLite，独立运行，不改变原 C 代码。

## 快速开始（Windows 独立程序 / VS Code）

### Windows 独立程序（预览版）

在 GitHub Actions 的 **QuizFlow Windows package** 工作流中打开一次成功完成的构建，在 Artifacts 下载 `QuizFlow-Windows-x64` 压缩包，解压后双击 `QuizFlow.exe`。不需要预装 Python。此为未签名的开发预览程序，仅从本仓库构建记录下载；如系统提示安全风险，请核对来源和随包提供的 SHA256 校验值，不要关闭安全防护。构建产物有效期 30 天。AI 功能仍需要单独安装并配置本地模型。

### 从源码运行（开发者）

安装 Python 3.10 或以上版本（Windows 安装时包含 Tcl/Tk），下载或克隆仓库后切换到新版所在分支，在项目根目录终端运行：

```sh
python -m pip install -r desktop/requirements.txt
python desktop/app.py
```

只使用 TXT / CSV 时不需要安装第三方依赖。macOS/Linux 如缺少 tkinter，需安装对应系统的 Tk 软件包。

启动后点击「加载原项目示例」可立即体验，也可以导入自己的文件。
数据库位于用户目录 `.quizflow/study.sqlite3`，关闭程序不会清除学习进度。备份数据库前请先退出应用。数据库不提交到 GitHub，暂不提供云同步。主页提供「备份学习数据」，可将完整 SQLite 数据库保存到新文件（包括 AI 反馈），不会覆盖已有文件。恢复时先完全退出 QuizFlow，另行备份当前数据库，然后将备份复制至用户目录 `.quizflow/study.sqlite3`；旧数据将被替换，请先确认备份正确。

## 新版功能

- 多题库：同名追加去重，不同题库的进度、成绩和错题独立。
- 五类题目：单选、多选、判断、简答、案例分析。
- 四种模式：顺序、随机、模拟考试（随机抽题或手动按题型配额）、错题重做。
- 普通练习每提交一题保存进度；模拟考试输入答案时自动保存，完成整组后计入成绩与错题。
- 模拟考试提交前不显示答案；简答/案例题在完成时由用户对照参考答案自评，不假装自动理解语义。
- 记录成绩、答题详情及按知识点汇总的错误率；最近一次答错的题进入错题本，答对后移出。

## 导入题库

支持 UTF-8 TXT、CSV、XLSX、DOCX 和文字型 PDF。只导入带明确参考答案的题目，避免凭空生成错误答案。暂不支持扫描 PDF、复杂排版、跨页题目自动拼接、文末统一答案表或普通教材自动智能出题；导入时显示无法识别的记录。Excel 默认读取第一张工作表。

TXT / Word / 文字 PDF 推荐格式（每题之间留一空行，答案、解析、知识点放在同一题块中）：

```text
1. Python 列表使用什么括号？
A. []
B. ()
C. {}
D. <>
答案：A
知识点：Python 数据类型
解析：列表字面量使用方括号。

判断题
2. SQLite 是关系型数据库。
答案：正确
知识点：数据库

简答题
3. 什么是主键？
参考答案：唯一标识一条记录的字段或字段组合。
知识点：数据库
```

CSV / Excel 表头：question, A, B, C, D, answer, type, topic, explanation。
可使用中文表头：题目、A、B、C、D、答案、题型、知识点、解析。
type 可填单选题、多选题、判断题、简答题、案例分析题；多选答案如 AC。主观题不需要选项。判断题可填正确/错误或 A/B，若提供自定义 A/B 选项则以给定标签为准。知识点和解析可选，未填写知识点显示「未分类」。

## 开发测试

```sh
python -m unittest discover -s desktop -p "test_*.py" -v
```

## 新增：题目校对与组卷

导入后会打开校对窗口，可以双击修改题干、选项、答案、知识点和解析，也可以新增、移除待导入题目。主页「管理题目」支持新增和修改未进入任何练习的题目；已经进入练习的题目禁止覆盖，以保护历史成绩。需要修订时可导入一个新题库。

「笔记转练习」支持 TXT、DOCX、文字 PDF 中明确的术语定义，例如：

```text
# 数据库
主键：唯一标识记录的字段
外键：关联其他表的字段
```

程序离线生成简答题，参考答案直接来自原笔记，无法识别的段落会列出供校对。这是规则转换，不是大模型智能出题。

「按组卷配置考试」支持导入 JSON 文件，示例：

```json
{
  "total": 10,
  "types": {"单选题": 6, "判断题": 4},
  "topics": {"数据库": 60, "Python": 40}
}
```

types 为每种题型的题数，topics 为相对知识点权重，可省略其中一项。权重按最大余数法换算成整数题数，算法同时满足两类配额；若题库不足会报错，不会悄悄降低要求。知识点名称必须与题库一致。「识别考试要求」可从 TXT、DOCX 或文字 PDF 导入通知，也可粘贴文字，尝试提取常见中文题型数量、已存在的知识点比例及分钟数。例如「共20题，单选题12题，判断题8题；数据库占60%，Python占40%；考试90分钟」。结果以可编辑配置展示，需核对后确认；复杂通知、未匹配知识点、分值或小时表达需手工处理，不会自动猜测。

## 模拟考试操作

开始考试时选择 0–600 分钟，0 表示不限时。答题时可以通过答题卡下拉框跳转，也可以前后翻题。选择题实时保存，主观题在输入、粘贴、剪切或翻题时保存。退出或关闭程序后，计时仍按现实时间继续；重新打开未完成试卷时恢复已保存的答案。到期自动锁卷（应用关闭时会在下一次打开该试卷时处理），提前交卷会提示未答题数量。未作答记零分，锁卷后不能修改；有作答的主观题仍需自评，可稍后恢复自评。所有题目等权计分。

## 个性化复习与学习报告

主页「今日推荐复习」优先安排最近答错的题，其次安排已经到期的题和新题。连续答对后的复习间隔依次为 1、3、7、14、30、60 天，答错则清零连续正确次数并立即重新进入推荐列表。该机制是可解释的离线规则，不是经过校准的记忆预测；仅已完成的练习计入统计。「连对≥3次」是一个学习进度指标，不代表已经证明掌握。

学习记录显示总正确率、题库覆盖率、近期八次练习正确率柱状图及知识点错误率。可以导出 UTF-8 BOM 编码的 CSV 学习报告，在 Excel 中打开；报告含每题作答次数、错误次数、连续正确次数、复习状态和下次复习时间（UTC）。记录保存在本地，不上传给外部服务。

## 可选：本地 AI 智能出题与主观题批改

原有功能不依赖 AI，无需账号、API Key 或额外 Python 包。智能出题使用本机 Ollama 的结构化 JSON 接口（https://docs.ollama.com/api/chat），模型需要用户自行安装，程序不会自动下载模型、登录或购买服务。

1. 从 https://ollama.com/download 安装 Ollama，按电脑内存和显卡能力选择支持中文及结构化输出的本地模型。
2. 按官方 FAQ（https://docs.ollama.com/faq）关闭云功能：在 Ollama 的 `~/.ollama/server.json` 配置中设置 `"disable_ollama_cloud": true`（保留其他已有配置），或者为 Ollama 服务设置环境变量 `OLLAMA_NO_CLOUD=1`，重启 Ollama，并确认日志显示 `Ollama cloud disabled: true`。
3. 运行 `ollama list`，找到已经安装的本地模型名称。
4. 在 QuizFlow 主页点击「AI 智能出题」，选择 TXT、DOCX 或文字 PDF，检查待处理的资料，填写模型名称、题量和题型。
5. 模型返回后会进行格式、题型、答案选项及资料原文引用检查，再进入人工校对窗口；校对确认后才写入题库。

每批最多 10 题、12,000 字符，长资料需手动分段；实际可处理长度和生成速度取决于模型及硬件。原文引用存在不代表推理必然正确，仍需检查题意和答案。连接地址固定为本机 127.0.0.1:11434，不使用代理或跳转，不支持云模型名称；请勿将 Ollama 服务暴露到外网。程序无法独立确认本机服务是否关闭云功能，处理私密资料前必须确认该配置。

主观题提交后可选择本地 AI 给出 0–100 建议分、覆盖要点、遗漏要点及改进建议。建议分不直接写入成绩，正式记录仍以用户自评对错为准，避免模型误判破坏学习记录。AI 建议及模型名称保存在本地数据库中，可通过练习详情的「查看 AI 批改记录」回看；若自评中断，恢复时可复用同一答案的批改建议。请求失败、取消等待或没有安装模型时可以继续离线自评。关闭等待窗口不保证立即停止模型计算。

自动测试模拟模型响应并检查错误输出、题目验证及批改结果；实际模型推理质量、速度及不同设备兼容性需在安装模型后测试。

## 开发预览验收

- GitHub Actions 执行 Python 回归测试，并在虚拟桌面执行 Tk 交互冒烟测试。
- Windows 打包工作流在 Windows 上运行回归测试，构建独立 EXE，并运行打包自检（样题资源、数据库、第三方导入库、Tk 初始化）。
- 自动测试不代表实际用户电脑的全部功能已经验证；AI 推理仍需安装本地模型后验收。
- 尚不支持自动 OCR、任意文档格式识别、任意自然语言通知解析、云端账号/同步；考试按题等权计分。

原有规则型自动出题器仍保留在 importer/ 下，暂未接入新版。


## 学习花园 · 2.7

桌面版采用奶白、浅绿和鼠尾草绿。普通练习客观题答对时显示短暂的烟花庆祝动画；考试期间不显示正确性反馈。完成练习后，每道题每天首次答对奖励 1 阳光和 1 露水（不补发旧版本历史奖励）。阳光可兑换小雏菊、郁金香、薰衣草及向日葵，露水用于浇水，成长到指定次数后开花。资源、奖励记录与花园状态存储于现有 SQLite 数据库，备份也包含它们。

## 网页版预览

`web/index.html` 可与同目录的 `style.css`、`app.js` 一起在浏览器打开。GitHub Actions 的 QuizFlow web preview 工作流也会打包成独立 HTML（Artifacts → QuizFlow-Garden-Web → 解压后打开 QuizFlow-Garden.html），无需 Python 或 EXE。网页版支持响应式首页、示例题库、标准六行 TXT 和结构化 JSON 导入、五类题型、四种练习模式、考试计时和答题卡、学习记录、烟花与花园。JSON 可为题目数组或 {name,questions} 对象，每题使用 stem、kind、options（A-H 键到选项文本）、answer、topic、explanation 字段。

这是独立的轻量浏览器预览，不等同于桌面版全部功能；Word/PDF/Excel 导入、AI、复杂组卷和间隔复习暂未移植。浏览器 localStorage 数据与桌面 SQLite 不同步，清理浏览器站点数据可能丢失记录。当前未发布在线网站，不需要用户开启云端服务；如需固定网址，可后续配置静态托管。
