# V0.1.0-dev_GUI_Preview 验证报告

## 本次实际执行（2026-12-02）
| 类别 | 结果 |
|---|---|
| 交接包 10 个受校验文件 SHA256 | 10/10 通过 |
| 历史参考代码原样执行 | 两份解码与全部歌曲名称结果复现 |
| 新工程真实数据回归 | PASS_LIMITED_SCOPE |
| Python 编译静态检查 | 通过 |
| 合成单元测试 | 7/7 通过（详见 validation/unit-test.log） |
| 真实 Master Data 前移 43 字节的重新定位试验 | 通过：所有记录相同，偏移同步增加 43 |
| Linux/Xvfb Tk GUI 实际运行 | 通过：启动、后台真实数据提取、表选择、歌曲过滤；详见 gui-smoke.log |
| Windows 10 22H2 / Python 3.14.10 | 未实机运行；启动 BAT、依赖 wheel、系统字体待验证 |

测试容器 Python 3.13.5，cryptography 46.0.4、lz4 4.4.5，Linux；未测试目标 Python 3.14.10。GUI 导出依赖通用 JSON/CSV 函数，未实测 Windows 文件对话框。

## 真实回归
游戏 2.20.0；资源 20006550@aJT1TA1sM/Fo2jV52cTYMHM=；索引 194545 条。两份输入与索引长度、可复算文件标识一致，非官方内容哈希认证。
- masterdata.bytes：1047983 → 4016657，解码 SHA256 19b3debe177127954b45ea438d1f01e1931993013efc220a17f6cd3bd028c353。
- localizetext.bytes：1906492 → 9027694，解码 SHA256 bb9c9c6ccd3ca0adcfec17e9542bc0296a0f6369581f0bedbb5ca2704c882144。
- 5759 表，145671 文本，193 身份，192 歌曲。完整 song-names 对象等于历史同版对象；192 项映射等于 20006500 旧表。175_hnotri 未匹配。
- RUNWAY 93 条记录全部字段与历史 JSON 一致；93 ACB 索引匹配、92 原歌曲关联、93 封面候选。偏移从 2797340 到 2801341（不含终点）；历史 report 的 record_end 2801342 多计一个字节。实际最后一字节是偏移 2801340 的 flag=0；2801341 起为后续数据。除 record_end 外整个对象一致。未按历史数值硬改。
- 所有新输出从原始数据计算；旧 JSON 仅在提取后作为回归比较基准。

## 局限
RUNWAY 仍为有限特征解析，要求连续 ID、统一组值、字符串特征、歌曲及索引唯一匹配；未来布局变化可能拒绝解析。完整 Master Data 反序列化、未知字段语义、跨资源版本、普通 BGM 公共封面、运行时封面绑定未解决。输入损坏/异版可被部分检查拒绝，但不能声称能检出所有混版情况。无真实音频试听、无 CDN 自动下载。未逐个功能审计参考工程的所有非相关源码。

# V0.1.1-dev 新增验证（2026-12-02）
历史章节原样保留。V0.1.0 用户 Windows 实机报告已收到，核心提取通过；V0.1.1 未在 Windows 实机运行。

- 三个核心解析器源文件 SHA256 与 V0.1.0 一致；pipeline.py 仅增加阶段回调、拆分原语句及更新版本。
- 交接原始数据重新提取，历史歌曲/RUNWAY 全字段及偏移变动检查通过。五个输出文件（song-names.json、song-identities.json、localize-tables.json、runway_mapping.json、runway_mapping.csv）与 V0.1.0 归档及 V0.1.1 GUI 输出均逐字节一致。V0.1.0 Windows 报告的输入哈希及核心统计字段也一致。详细结果见 validation/v011-comparison.json。
- 单元测试 11/11 通过；Linux Xvfb GUI 真实输入回归通过（validation/v011-gui-smoke.log）。测试脚本可复现：python -m validation.gui_smoke HANDOFF_DIR NEW_OUTPUT_DIR（测试输出打开调用在 Linux 用 mock，不实际打开文件管理器）。
- GUI 测试覆盖：真实提取、100% 状态、自动选表、分隔栏位置变动、表名/英文特殊空格/日文筛选、复制、数值排序、全页导出、701 行模拟分页、已知输入/输出覆盖保护、真实重复输出错误及保留旧浏览结果。
- 测试环境 Linux / Python 3.13.5；Windows 10 / Python 3.14.10 的 V0.1.1 BAT 与系统目录打开、中文字体/缩放、实际保存对话框待实机验证。没有新增依赖。
- 已知限制同 V0.1.0。进度表示阶段，不是准确耗时；导出保护仅限当前会话已知路径，用户仍应选择专门的导出文件夹。CSV 空值显示为空字段，JSON 保留 null。

# V0.2.0-dev 验证（2026-12-02）
- V0.1.1 Windows 13/13 项功能由用户反馈通过；用户确认 Music Player 使用其 song-names.json 成功。旧章节中的「待实机」为当时状态。
- Python 3.13.5 / Linux：22/22 单元测试（原11项 + 获取11项）；源码编译通过。新测试覆盖本地原始字节、注入 CDN、索引歧义、错误标识、预期哈希、同大小坏数据、缺失、覆盖保护、来源重叠、超长响应、503重试与403停止。详见 validation/v020-unit-test.log。
- 真实手动回归：5759表、145671文本、193歌曲身份、192歌曲名称、93 RUNWAY；历史全对象及偏移验证通过。原 GUI 真实数据回归及筛选、排序、复制、导出、分隔栏、分页和重复任务保护通过（Linux Xvfb）。
- 新 GUI：六页顺序、从重建本地 D 缓存获取真实原始文件、从模拟 CDN transport 取得真实原始文件、打开保存目录调用（mock）、转到提取任务并实际解析、失败不覆盖旧文件和不改变旧解析数据，通过。模拟传输不是实网 HTTPS 验证。
- 5个标准数据输出在手动回归、手动 GUI、模拟 CDN 获取后 GUI 提取三条路径中均与 V0.1.1 归档 SHA256 一致。三个核心解析器源文件与 V0.1.1 一致。详见 validation/v020-comparison.json。
- 真 CDN 使用生产入口尝试，当前容器 DNS 报 gaierror（Temporary failure in name resolution）；三次尝试未到达 HTTP，无发布目录；见 validation/v020-cdn-live-attempt.log。不能据此认定服务器停服、文件不存在或下载成功。Windows 实机、实际 DMM 缓存、真实 HTTPS/代理路径均待验证。
- 局限：仅支持索引中两个唯一 type66 主数据；未验证未来资源版本。无预期 SHA256 时，大小、索引标识和解码校验不等于官方内容认证。无取消按钮、自动版本检测或隐式 CDN 回退；强制结束写入可能留下残缺目录。主数据完整反序列化仍未实现。

# V0.2.1-dev 验证（2026-12-03）
- V0.2.0 用户实机：CDN 普通网络模式在 SSL 读取阶段报 FileNotFoundError；日本节点 + TUN 成功。实际本地缓存按已知名称搜索无结果。根因及其他命名/格式缓存未知。新版仅保留 CDN 获取 + 独立手动提取。
- Python 3.13.5 Linux：源码编译通过，27/27 单元测试通过（validation/v021-unit-test.log）。新增或调整覆盖 read1 优先（read 故意抛异常）、read 回退、部分下载中断后清理重试、三次中断终止、短读重试、403/429 停止、文件尺寸与哈希、同长度坏数据、第二文件失败不发布、索引改变、游戏及已有文件保护。模拟 FileNotFoundError 非 Windows SSL 实网复现。
- 真实原始数据手动回归通过（v021-regression.log、v021-regression-comparison.json），历史全对象及偏移变动断言全部通过。Linux Xvfb 两套 GUI 实际测试通过（v021-gui-smoke.log、v021-acquisition-smoke.log）；含六标签顺序、取消本地入口、模拟 CDN 真实字节获取、目录打开调用 mock、转到提取任务、真实数据提取、失败状态和临时文件清理，以及原五页功能回归。
- v021-comparison.json：三条真实数据提取路径的五个标准输出与 V0.1.0 实际归档及 V0.2.0 记录的基准哈希完全相同；两份模拟 CDN 原始文件与原始交接 ZIP 一致。三核心解析器、底层传输、通用表格及依赖文件与 V0.2.0 字节相同；pipeline 仅版本号改变。
- v021-cdn-preflight.log：生产 CDN 域名 DNS 预检失败，未发出 HTTP 请求；真实 CDN 下载和 Windows 非 TUN 验证均未通过本次环境实测，不能宣称原故障已根治。无续传/取消按钮；正常异常清理并非强制退出/断电事务保证。完整 Master Data 解析与跨版本兼容仍有限。

## V0.2.2-dev 本次验证
- 28/28 单元测试通过，含两份校验通过前无中间文件写入测试。真实交接数据回归全部通过；Linux GUI 注入真实原始字节的模拟 CDN 获取、转到提取及失败保护通过。五份标准输出与 V0.2.1 记录 SHA256 完全一致。真实 CDN 与 Windows 实机未测试。历史测试日志保留。

## V0.3.0-dev 新增验证（2026-12-05）
- 28项单元测试、7项真实数据回归、Linux GUI 实际数据、注入真实字节的模拟 CDN 获取、转入提取、错误保护：通过。见 validation/v030-*。
- 两次独立提取13份结构化数据逐字节一致；当前样本完整结构重编码一致；四套历史样本有实际同版模型候选及基础发型候选。错误资源版本/截断/错误根头/错误记录头/尾部多余字节负对照通过。
- 未验证：实际 Windows GUI、真实 CDN、Unity 实际资源加载和视觉结果、其他游戏/资源版本全结构解析、140条眼镜和人物93头部、外观/Shader及体型实际应用。不得标为 PASS。


## 2026-12-05 — V0.3.1-dev 跨资源版本结构兼容版

### 实机反馈与归因
用户在 Windows 运行 V0.3.0-dev 并使用 Resource Indexer 的 20006600 索引及同版主数据；本地化 5776 表/146071 文本，歌曲身份 194/官方名称193、RUNWAY93 均成功，但主数据页 0 表/0记录，状态 UNSUPPORTED_SCHEMA。源码原先将完整结构解析限定为 20006550 的完整资源版本标识。不是索引读取故障，不是 GUI 故障，也没有证据说明结构变化。

### 本轮真实研究与改动
直接使用用户上传的 20006600 索引及两个原始 bytes，195513条资源；原始 Master Data 1052717字节，解码4033403字节；Localize Text 原始1909940字节，解码9054832字节。原有 Schema 不变，183个集合连续解析106708条记录，全部解码字节重编码一致。人物42、服装3393、发型4059、原始饰品3461、派生头饰2293、套装3271。全部3271套装人物归属匹配。主数据解码 SHA256：b5d89847ddb2ad0ba7a24ca891c374b52b29ddbd60dcd4b7be48426d2c1fea80。

pipeline.py 改为同游戏版本（2.20.0）自动尝试候选 Schema，逐次验证全文件边界、重编码、歌曲/RUNWAY、关键装扮引用、本地化ID、默认套装及同版索引候选；失败时保留有限提取并报告 SCHEMA_VALIDATION_FAILED 与具体阶段。不同游戏版本仍保持保护。master_parser.py 仅增加出错表及偏移诊断；app.py 与 common/report_view.py 仅修改说明及错误报告。原 Schema、网络下载、解码、歌曲、RUNWAY、Viewer 导出及表格组件未改。版本号变化不保证任意未来资源版本支持；结构验证不是官方业务语义确认，资源一致性仍沿用原有索引标识、长度、解码校验及本地哈希机制，不冒充官方内容签名。

### 验证与限制
28项原有单元测试、7项原20006550真实数据回归、17项兼容检查全部通过；新旧样本均完整解析，13份新样本重复输出哈希一致；截断、根头/记录头损坏、尾部追加、旧索引混用拒绝。模拟解码后根对象头破坏的负向控制确认有限提取仍可输出歌曲，不发布完整主数据及 Viewer JSON。Linux Tk GUI 使用真实新样本输出，验证183表浏览、服装表选择及数值排序。未重新进行实际 CDN、Windows 实机或 Unity 加载测试。140条 NONEDR 眼镜及人物93头部仍未解决；同版 unit.json 未提供，不伪造歌曲编队。永久保留旧版工程和全部历史。

# V0.3.2-dev 验证（2026-12-05）
- 20006600 原始文件端到端 13/13 项验证、旧 28 项单元测试、13 个确定性输出 SHA256 一致、Linux 真实数据 GUI 浏览通过。四样本为数据候选回归，不是 Unity 执行。参见 validation/v032-verification.log、v032-determinism.json、v032-gui.log、v032-unit-test.log。首次 CSV BOM 误报保留 v032-first-check.log。
- 独立复现：`python -m validation.v032_verify INDEX MASTER LOCALE WINDOWS_V031_OUTPUT_ZIP NEW_OUTPUT_DIR`，该脚本用于 20006600 样本，旧输出只在新输出生成后读取对照。无需 20006550 索引。新版本 Windows、实际 CDN、Unity 验证待完成；其他新资源版本自动结构检验政策不变。

# V0.3.3-dev 验证（2026-12-05）
- 真实输入：20006600 scsp-index.json / masterdata.bytes / localizetext.bytes / 用户实机 unit-output-20261205_122412_356924.zip。所有输入需由用户提供，软件工程不含原始游戏文件。
- 原始研究工具本地重放122/122一致；28项原单元测试通过；verify_v033.py 对 V0.3.2 Windows 输出与新输出执行旧核心数据及新增字段回归。13份确定性 CLI/GUI 文件逐字节一致。
- 编队 ZIP：错误版本、损坏 LZ4 拒绝；部分包118首+3 NPC 明确缺少1首；不选 ZIP 的完整流水线正常；错误 ZIP 完整流水线仍输出核心数据、CLI退出3、编队为空。
- Linux Tkinter/Xvfb 七标签、真实完整提取、183张表与119首402成员摘要验证通过，保留首次摘要不显示的失败日志。Windows新版本实机、实际新版CDN及Unity未验证。
- 验证脚本：`python validation/verify_v033.py --old <V0.3.2实机输出目录> --new <V0.3.3输出目录> --bundle <研究ZIP>`。普通 Python 不使用 -O。
- 日志：validation/v033-*.log；research/v033/UNIT_RESEARCH_SUMMARY.json 为本轮真实研究统计，不参与生产。

## V0.3.4-dev 本版验证
- `python -m unittest discover -s tests -v`：43/43（原28+新增15）。包含实际 build_exports 与模拟上游解析的流水线文件输出测试；不声称完整原始游戏数据解析重放。
- `python validation/headwear_downstream.py <解压后的 LRE V0.3.2 根目录>`：1项严格导入和构造 PNG 合成通过（需 Pillow；不加入软件依赖）。
- `PYTHONPATH=. python validation/headwear_audit.py --old-index <20006500索引> --old-wardrobe <同版历史装扮> --distribution <Downloader完整发行包> --master-source <V0.3.3原包> --output <审计JSON>`：双版本完整索引模拟映射2283/2293，全匹配；历史数据只作验证。
- Linux Xvfb 启动检查通过，七个标签页、版本号及报告摘要；未实际执行 GUI 游戏数据提取。日志见 validation/v034/。
- 当前未取得真实20006600原始文件与索引，Windows 真实提取及缓存 PNG 显示尚未验收。


## V0.3.4-dev Windows 实机验收补录（2026-12-10）
- 用户实际 20006600 输出：15 份标准文件、PASS_STRUCTURAL_SAMPLE、2293/2293 头饰封面映射；下游 V0.3.2 用户确认此前的 X 消失。详见永久开发档案新增验收章节。此次核查为实际输出审计与用户实机反馈，不是独立原始数据重放。
