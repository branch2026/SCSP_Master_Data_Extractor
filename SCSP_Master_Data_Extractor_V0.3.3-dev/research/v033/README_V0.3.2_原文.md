# SCSP Master Data Extractor V0.3.2-dev
Phase 4.3 装扮关联契约集成版 | DMM Windows 版 | GPL-3.0 源码工程

## 使用方法
1. 解压到可写目录。需要 Python 3.14 x64（含 Tk、venv、pip），未附 EXE 或独立 Python 运行时；首次双击 Start.bat 会通过 Setup.bat 创建工程内 .venv 并安装依赖（需要网络）。不写入游戏目录。
2. 在「主数据获取」导入 scsp-index.json，点击开始获取；保存原始文件后点「转到提取任务」。也可在「提取任务」手工选择同一资源版本的索引、masterdata.bytes、localizetext.bytes。原始 ZIP 必须解压；不是已解码数据。
3. 选择新输出目录，点击「开始解码与提取」。成功后查看「主数据表」「本地化数据表」「歌曲信息」「SHINY RUNWAY」「日志与报告」。主数据表左侧搜索真实表名/类型名；选表后右侧支持字段搜索、数值排序、分页、记录详情、复制及 JSON/CSV 导出（全部筛选页），可拖分隔栏。显示原始记录字节偏移（解码后）。字段名称及布局为 Metadata 辅助的候选定义，不能视为全部语义已确认。
4. 打开输出目录指向最近成功任务；新建路径不覆盖历史结果。失败保留上一成功浏览状态。不得覆盖输入与已知标准输出文件。不记忆上次导入路径，不新增打开历史结果功能。
5. CLI：`.venv\Scripts\python.exe app.py --cli --index "D:\data\scsp-index.json" --master "D:\data\masterdata.bytes" --locale "D:\data\localizetext.bytes" --output "D:\data\new-result"`。返回0表示结构样本或有限提取成功；2表示RUNWAY未确认，其余非零为错误。

## 解析范围
游戏 2.20.0 内不再固定资源版本。每次提取自动尝试已有候选 Schema，经连续读取、全文件重编码、歌曲/RUNWAY 交叉验证及关键引用与同版索引验证后才生成完整输出；失败时保留有限提取并记录阶段与异常（SCHEMA_VALIDATION_FAILED）。实际验证样本：20006550（183表、106258记录、4016657字节），20006600（183表、106708记录、4033403字节）。其他游戏版本仍走有限提取。未混用历史数据。解码或结构验证成功不等于全部字段语义及运行时规则已确认。

## 输出
- 原有 `song-names.json`、`song-identities.json`、`runway_mapping.json/.csv`、`localize-tables.json`、`extraction-report.json`、`extraction.log` 保持原有兼容能力。
- `master-tables.json`：逐表类型、布局、原始偏移、所有真实字段值；`master-schema.json`：Metadata 声明索引、候选布局及排除声明。
- `character-data.json`：42个人物及原始 ID/显示代码、名称、体型外观候选字段、默认套装、头部候选；formations 为空并明确缺少同版 unit.json。
- `wardrobe-data.json`：20006600 样本 13206 条装扮（含2293派生头饰）、3271套装（记录数随数据变化）；原始资源ID、关联、图标、索引候选与来源。发型 preferred_models 是由主数据资源定义得到的首选候选，models 包含首选及可找到的基础替代；这不是运行时优先级。appearance_candidate 是外观载体而非普通模型。
- `viewer-catalog-candidates.json`：全量套装候选部件目录（20006600 为3271套），`runtimeReady=false`，不是旧 Viewer 的 runtime evidence 文件。`coverage.json`、`unresolved.json`、`export-manifest.json` 记录范围、未解决项、原始/解码SHA256、索引/schema哈希及来源。记录字节证据直接包含在主数据表和业务记录中。

## 已知限制
- 140条 NONEDR 眼镜未找到精确索引模型，人物93未找到标准头部；不是资源不存在的证明。3条共享耳饰已补充 _00 候选。所有候选仍待 Unity 实际验证；发型变体、外观载体绑定、体型/Shader 实际应用及任意混穿规则不宣称完成。没有完整 IL2CPP Dump 或 IDA 业务伪代码。
- 当前版本不能直接替换 Viewer V0.1.0-dev 运行证据；需 Viewer V0.1.2-dev 独立适配并验证缓存、Bundle 真实偏移、依赖和装配。没有伪造 ready、offset 或运行成功。已在两个同游戏版本的资源样本上验证完整结构；未来资源版本仍需通过每次自动校验，其他游戏版本未认证。
- 本次两份真实样本、28项单元测试、7项旧版回归、17项兼容验证及 Linux GUI 浏览测试通过；本版没有重新执行 CDN 下载测试。Windows 10 22H2 / Python 3.14.10 实机及 Unity 未测试。输出体积增加、内存峰值未实测；需留足磁盘空间。程序源码不附游戏原始数据或生成的业务 JSON，私人输出单独保存。
- 获取模块保留 V0.2.2 内存暂存及 read1，遇网络失败优先关闭代理对照，不将代理故障误判为源码缺陷。开发档案和许可永久保留。

## V0.3.2-dev 增量
- 继承 Phase 4.3 Codex 关联层，新增 wardrobe-data.json 的 association_schema、identity、associations、hair_models；viewer-catalog-candidates.json 同步附加身份、槽及派生关联和发型候选。旧字段全部保留。候选命名族不是官方选择规则，official_default=null。
- 20006600 实际端到端：2331 个跨类别数字 ID 冲突、6383 个显式槽、2193 条套装派生头饰关系、2295 条多候选发型；与 20006500/20006550 历史数据分别统计。新关联统计见 extraction-report.json/coverage.json。
- 新版 Windows 与 Unity 尚未运行。V0.3.1 的 Windows 输出作为实际回归对照，Linux GUI 本版复测通过。见 DEVELOPMENT_HISTORY_zh-CN.md 和 research/phase4.3/。
