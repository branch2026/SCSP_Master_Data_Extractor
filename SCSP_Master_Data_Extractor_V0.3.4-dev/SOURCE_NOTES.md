# 源码来源与许可
- 参考：patchouliwxy / SCSP-Resource-Downloader V0.1.6，https://github.com/patchouliwxy/SCSP-Resource-Downloader 。来自用户交接包，原始 LICENSE 为 GNU GPL Version 3。原始 ZIP SHA256: 95ce57998ee2f8684a3677ecfe5d1129ddd67c6532ff291d1b3e37d521e32bfa。
- `scsp_engine/codec.py`：从 `source/scsp_download.py` 选取 DownloadError、varuint、real_name、crypt、decompress、decode_asset，保留函数实现，删除网络、命令行与无关功能；原文件说明协议参考 LukeFZ/PrismCatalogDownloader (2023-12-12)。
- `scsp_engine/songs.py`：从 `source/build_song_names.py` 选取 read_text_tables、song_records、build，保留函数实现，移除原 runtime_paths 与固定入口路径。
- `scsp_engine/runway.py`：本次依据交接报告及真实字节结构重新实现。非旧 RUNWAY 脚本复制；结构推断，不是官方类型定义。
- `scsp_engine/pipeline.py`：新建版本/索引核验、调用、输出、报告流程。
- `common/`、`app.py`：新编写通用表格浏览、导出、任务 GUI。参考 SCSP Music Player V0.4.2.5.1-dev 的索引版本校验思想、PortablePaths.cs 的相对工程路径与局部环境思路；未复制 C# GUI 源码。Gakumas Master Data Extractor 源码缺失，尚未直接复用其实现。
- 由于直接复用 GPL 代码，本版本按 GPL-3.0 分发完整对应源码；LICENSE 为原 GPL v3 文本。保留此来源说明，衍生修改和分发应遵循相应许可。游戏数据及第三方素材不因本工具的 GPL 许可而自动获授权。依赖各自适用原许可证；未在 ZIP 中打包第三方 wheel。
- 开发日期 2026-12-02。此工具不代表官方项目。

## V0.1.1-dev 增量
- 以 V0.1.0 完整源码 ZIP 为基线；三个核心解析器完全不变。
- 修改 app.py、common/table_view.py，新增 common/report_view.py、通用模块单元测试及可重复 GUI 验证脚本；pipeline.py 仅增加进度接口与版本号，不改变数据算法。
- 原有 GPL-3.0、来源说明、依赖和 BAT 保留。未引用新的外部代码或 Gakumas 源码。

## V0.2.0-dev 增量（2026-12-02）
- 基于用户确认 13/13 Windows 功能通过的 V0.1.1-dev；保留 GPL-3.0。`codec.py`、`songs.py`、`runway.py` 完全未修改；`pipeline.py` 仅改 VERSION。
- 直接审查交接包 Music Player V0.4.2.5.1-dev `engine/download_transport.py`、`target_download.py`、`music_index.py`、`scsp_download.py`、`bgm_research.py`。Music Player GPL-3.0，项目 https://github.com/branch2026/SCSP_Music_Player 。
- `scsp_engine/download_transport.py`：直接复用 Music Player `engine/download_transport.py`（仅增加来源注释）；固定 HTTPS origin/prefix、默认证书验证、拒绝重定向、系统/环境代理分支。`scsp_engine/acquisition.py`：参考 target_download 的 path/entry 检查、固定 CDN 路径、分块读取、有界重试、无覆盖发布思想，以及 music_index.local_path 的 D/前两位/key 布局。CDN 常量来自 scsp_download.py；仅定位两个 root/raw ID，不复制歌曲/封面分类或音频资源校验逻辑。bgm_research 对 type 66 仅标记 located_raw_not_decoded，不直接导出；本版专门保存原始 bytes。type 66 校验改为实际 decode_asset 帧验证而非音频/图像签名；本地模式同样校验。先获取并校验两份，随后独占创建三份产物，正常异常时回滚本次创建的文件（非崩溃事务）。
- `app.py` 新增独立一级页，原五页及提取逻辑保留；后台事件、禁止并行提取/获取、进度、打开目录、手动转入提取任务。未引入 Music Player 运行依赖，不修改其他项目。不附带原始游戏数据、完整索引或完整提取内容。无新增第三方依赖。
- 测试新增 tests/test_acquisition.py、validation/acquisition_smoke.py；真实 CDN DNS 失败，未声称下载通过。

## V0.2.1-dev 增量（2026-12-03）
- 基于交付的 V0.2.0 ZIP。再次直接审查交接包 Music Player V0.4.2.5.1-dev 的 `engine/target_download.py` 中 `stream_publish()`：其注释注明流式模式来自 Gakumas Music Player V0.1.4.3-dev `engine/gakumas_download.py`（GPL-3.0）。本次参考其 read1 优先/128KiB 分块、.part、有限重试、Retry-After 与清理模式；不直接复制针对 ACB/PNG 的签名验证、批量任务、并行调度或取消接口。
- acquisition.py 适配主数据两份资源的 staging、解码校验与独占发布；移除 local 分支。底层 download_transport.py 逐字节保留。app.py 只改获取页面及事件；pipeline.py 仅版本号。codec/songs/runway/common、BAT、依赖未改。GPL-3.0 与所有原来源声明保留，未修改 Music Player 或 Gakumas 项目。

## V0.2.2-dev 增量（2026-12-03）
- 按用户要求，仅将 acquisition.py 的下载暂存恢复为 V0.2.0 的内存方案，保留 V0.2.1 的 read1、进度、速度、重试、日志及校验；底层传输不变。

## V0.3.0-dev
- 新增 master_reader.py、master_parser.py、master-schema.json，来自本项目 V0.3.0-dev 专项研究检查点，候选布局源于 Viewer Handoff V1.0 的真实 Metadata 与同版原始 bytes 验证。未直接复制历史 Downloader 业务 JSON；同版索引名称规则为候选，不声称官方 GetPrefabPath 实现。新增 viewer_export.py 与 common/master_view.py；pipeline.py 接入新增流程，app.py 和 report_view.py 增量修改。原有核心模块、依赖、BAT 逐字节一致，见 validation/v030-source-comparison.json。保留原 GPL-3.0 及来源说明。

## V0.3.2-dev
- 用户提供 Codex 已有 `wardrobe_contract.py`，保留原件于 research/phase4.3；运行副本仅适配 V0.3.1 中 preferred_models 与 models 的语义差异。原文档及嵌套研究 ZIP 保留，不重复开发。运行代码基于 V0.3.1 增量接入，不从 Codex V0.3.0 研究副本覆盖正式工程；无第三方新依赖。

## V0.3.3-dev
- formation_evidence.py is data-layer code written for this project; uses existing codec/metadata-derived candidate layout and real unitIdolData arrays obtained by the user. Prior collect_units.py and phase1 study preserved as research, not production data. No new external runtime dependency.
- No historical formation JSON used in generation.

## V0.3.4-dev
- `scsp_engine/headwear_icons.py`：基于 patchouliwxy 的 [SCSP-Resource-Downloader v0.1.8](https://github.com/patchouliwxy/SCSP-Resource-Downloader/releases/tag/v0.1.8) `wardrobe_headwear.py` 的发型图标继承方案，增加同版本索引与双向关联验证及文件键重新计算；保留 GPL-3.0 和作者署名。
- `master_parser.py` 接入封面补充；`pipeline.py`、`common/report_view.py` 增量报告。其余核心模块及依赖不变。
