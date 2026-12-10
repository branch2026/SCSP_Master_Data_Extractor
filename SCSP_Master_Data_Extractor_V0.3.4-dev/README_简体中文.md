# SCSP Master Data Extractor V0.3.4-dev
头饰封面关联完善版 | DMM Windows 版 | GPL-3.0 源码工程

## V0.3.4-dev 更新
- 从本次解析的发型—头饰双向关系、同角色身份及同版索引生成派生头饰代用封面；复用 patchouliwxy/SCSP-Resource-Downloader v0.1.8 的关联发型图标方案。
- wardrobe-data.json 增量补充 icon、icon_hash（索引文件键）、icon_basis、icon_source_hair_id、icon_status；以原始发型记录顺序选择第一个有效候选。严格核对 PNG 唯一名称、资源 ID、文件键及重新计算的文件标识。无有效候选时保留空映射。
- extraction-report.json 和 export-manifest.json 增加 headwear_icons 统计，coverage.json 增加逐头饰证据及未映射原因。原有 15 份标准输出及 v030-1 数据契约保持不变，GUI 仅增加报告摘要。
- 使用方法不变：重新提取到新的空目录，再在 Local Resource Extractor V0.3.2 中重新导入该主数据目录（索引仍需同版且哈希一致）。不需要升级 Resource Indexer 或 Local Resource Extractor。
- 本版 43 项单元测试、下游严格导入/构造图片合成、Linux Tk 启动检查通过；20006500/20006650 历史数据模拟审计 2283/2293 条映射全部与上游一致。发布前新增 Windows 实机验收：用户实际生成的 20006600 输出中 2,293 条派生头饰映射全部成功，Local Resource Extractor V0.3.2 重新导入后用户确认此前的 X 消失。本次发布核对未独立重放原始 bytes 或重新测试 CDN。共享头饰采用通用代用图，58 个套装位置来源发型与套装发型不同；不保证所有缺图 X 消失。历史 JSON 只用作测试，不进入生产流程。
- 以下原有说明中的历史验证结果属于此前版本；本版最新实机结论见永久开发档案末尾及 VALIDATION.md 末尾。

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
- `character-data.json`：42个人物及原始 ID/显示代码、名称、体型外观候选字段、默认套装、头部候选；formations 在提供同版研究 ZIP 并通过验证时生成真实成员候选；否则为空并说明原因。
- `wardrobe-data.json`：20006600 样本 13206 条装扮（含2293派生头饰）、3271套装（记录数随数据变化）；原始资源ID、关联、图标、索引候选与来源。发型 preferred_models 是由主数据资源定义得到的首选候选，models 包含首选及可找到的基础替代；这不是运行时优先级。appearance_candidate 是外观载体而非普通模型。
- `viewer-catalog-candidates.json`：全量套装候选部件目录（20006600 为3271套），`runtimeReady=false`，不是旧 Viewer 的 runtime evidence 文件。`coverage.json`、`unresolved.json`、`export-manifest.json` 记录范围、未解决项、原始/解码SHA256、索引/schema哈希及来源。记录字节证据直接包含在主数据表和业务记录中。

## 已知限制
- 140条 NONEDR 已依据本地化确认为美瞳，实际外观绑定尚未确认，人物93未找到标准头部；不是资源不存在的证明。3条共享耳饰已补充 _00 候选。所有候选仍待 Unity 实际验证；发型变体、外观载体绑定、体型/Shader 实际应用及任意混穿规则不宣称完成。没有完整 IL2CPP Dump 或 IDA 业务伪代码。
- 当前版本不能直接替换 Viewer V0.1.0-dev 运行证据；需 Viewer V0.1.2-dev 独立适配并验证缓存、Bundle 真实偏移、依赖和装配。没有伪造 ready、offset 或运行成功。已在两个同游戏版本的资源样本上验证完整结构；未来资源版本仍需通过每次自动校验，其他游戏版本未认证。
- 历史跨版本验证见永久开发档案；本版28项原单元测试、20006600真实原始数据与122份真实载荷重放、旧数据回归及 Linux GUI 测试通过；新版实际CDN、Windows 10 22H2 / Python 3.14.10 实机及 Unity 未测试。输出体积增加、内存峰值未实测；需留足磁盘空间。程序源码不附游戏原始数据或生成的业务 JSON，私人输出单独保存。
- 获取模块保留 V0.2.2 内存暂存及 read1，遇网络失败优先关闭代理对照，不将代理故障误判为源码缺陷。开发档案和许可永久保留。

## V0.3.2-dev 增量
- 继承 Phase 4.3 Codex 关联层，新增 wardrobe-data.json 的 association_schema、identity、associations、hair_models；viewer-catalog-candidates.json 同步附加身份、槽及派生关联和发型候选。旧字段全部保留。候选命名族不是官方选择规则，official_default=null。
- 20006600 实际端到端：2331 个跨类别数字 ID 冲突、6383 个显式槽、2193 条套装派生头饰关系、2295 条多候选发型；与 20006500/20006550 历史数据分别统计。新关联统计见 extraction-report.json/coverage.json。
- 新版 Windows 与 Unity 尚未运行。V0.3.1 的 Windows 输出作为实际回归对照，Linux GUI 本版复测通过。见 DEVELOPMENT_HISTORY_zh-CN.md 和 research/phase4.3/。


## V0.3.3-dev 新功能使用说明
- 「提取任务」新增 **编队研究 ZIP（可选）**。直接选择辅助工具生成的 unit-output-*.zip，不需要解压；同时选择同资源版本、同 SHA256 的 scsp-index.json 与两份主数据 bytes。ZIP 内原始载荷独立重新解码，与已提供 decoded 和报告哈希比对。原获取工具仍独立，不在 GUI 中自动下载编队。
- 不选择 ZIP 时正常输出原有15份文件及新增装扮名称/标签/美瞳语义，formations 留空。错误 ZIP 不发布编队，报告提示失败；核心数据仍保留。部分通过包明确列出已定位但未提供的歌曲配置。
- CLI 可在旧命令末尾添加 `--unit-zip "D:\data\unit-output-20261205_122412_356924.zip"`。返回3代表可选编队包拒绝，核心提取报告仍需查看。原有 CLI 参数不变。
- 20006600 样本 119/194 歌曲配置（另75无精确索引目标），402成员，服装资源唯一候选402，发型商品身份38唯一/364多候选，去重精确发型Prefab候选402唯一；392条现有套装候选、10条不同配置。32首主数据位置示例与 unit 顺序不同，不能解释为物理站位。三份人物93剧情配置为空数组，不证明人物无模型。
- `character-data.json` 新增真实 formations（原始字段、候选、来源和哈希）、npc_unit_evidence、song_position_evidence；`wardrobe-data.json` 新增 localized_name、localized_name_source、semantic_class、costume_tags、is_wearable_live_raw、song_ids、constraint_evidence；`viewer-catalog-candidates.json` 增量同步名称及相关字段；未解决项保留140美瞳及人物93，新增语义证据，不冒称模型已绑定。所有原有字段保留，原 formations 空值在有效输入时填充。
- 不提供官方任意混穿、默认变体、站位坐标或运行时效果。当前所有结论限20006600实际数据/索引，其他版本根据现有结构检查及实际输入重新生成，不复制此版成果。
- 研究包、输入证据与历史记录见 research/v033 和 DEVELOPMENT_HISTORY_zh-CN.md；生产源码不附原始游戏资源或生成业务JSON。
