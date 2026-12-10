# SCSP Master Data Extractor V0.3.3 头饰封面关联专项研究

## 结论
V0.3.3 `scsp_engine/master_parser.py::build_exports` 正确生成派生头饰、source_hair_ids、headwear_refs，但没有为派生记录写入 icon/icon_hash。上游 Downloader v0.1.8 `source/wardrobe_headwear.py::attach_headwear` 使用首次关联发型图标并标注 `icon_basis='linked hairstyle thumbnail'`。LRE V0.3.2 `catalog_db.py::build` 校验 icon 指向同版本索引、icon_hash 与 file 字段相同，然后 `integration.py::cover_info` 读取 asset_ref；`outfit.py::set_cover` 和 `set_preview.py::compose` 遇缺失图标绘制 X。

## 原型
`headwear_icons.py` 只增加派生头饰的图标字段，按同角色、正反向头饰引用、原版发型图标文件名、唯一 PNG、文件键、完整资源版本校验。按 source_hair_ids 的原顺序选择首个有效图标；区别于原作者仅取首个来源，无有效候选时保持缺图，不猜测。`icon_source_hair_id` 与 `icon_status` 为新增证据字段，代用封面并不等于独立头饰官方封面。重复运行结果相同；原始记录、套装、模型、所有引用及计数不变。建议生产集成点在 pipeline.py 的 build_exports 后、序列化前，同时将汇总证据写入 coverage、manifest、report；保留 v030-1 和现有 association_schema 版本。本原型没有集成生产 pipeline 或更改版本。

## 真实历史索引模拟
对历史 20006500 与发行包 20006650 的同版旧格式装扮数据先移除派生头饰图标字段，模拟 V0.3.3 缺图，再调用研究原型。不是重新解析原始 masterdata。

| 指标 | 20006500 | 20006650 |
|---|---:|---:|
| 索引 |194507|195550|
| 装扮 |13127|13206|
| 套装 |3260|3271|
| 头饰映射成功 |2283/2283|2293/2293|
| 与上游 icon/file 一致 |2283|2293|
| 涉及套装 |2164|2174|
| 套装头饰槽 |2183|2193|
| 共用头饰（多个有效不同图标） |12|12|
| 通用头饰图标来源不同于当前套装发型 |58|58|

共用头饰可保留一个通用代表图标；若要求套装准确呈现当前发型图标，应在之后的 LRE 展示层按同角色和已证实关联选择当前套装发型图标，而非改模型身份。上游可提供候选证据，但本轮仅实现通用映射和审计。

## 20006600 证据
V0.3.3 源码包内嵌 research/v033/SCSP_Master_Data_Research_V0.3.3-dev.zip 的 hair-variant-evidence.json 与 summary.json 包含此前从 20006600 主数据取得的 4059 条发型记录。重新统计得 2293 个派生头饰、2319 条发型-头饰关联、12 个共用头饰。与 20006650 比较，2293 个头饰身份与来源集合均一致。这是跨版关联比对，不是 20006600 图标文件键验证。

## 测试
原 V0.3.3 `python -m unittest discover -s tests -v` 28 项通过。研究测试 12 项通过，包括调用实际 build_exports 生成构造数据、严格版本及文件键校验、同角色双向关联、歧义、首个缺图回退、重复执行、V0.3.2 实际严格导入及构造 PNG 合成、Viewer 候选目录不变。没有真实游戏 PNG 解码或 Windows 验收。当前未取得可直接读取的完整 20006600 原始 masterdata.bytes、localizetext.bytes 和同版索引，因此未重新完成真实主数据全文件提取；旧格式历史 JSON 仅用于研究测试，不是生产输入。

## 复现
先解压原 Master Data Extractor V0.3.3 与 LRE V0.3.2 包；环境变量 MASTER_SOURCE 和 LRE_SOURCE 指向各自解压后的根目录，运行 `python test_research.py`（需 Pillow、原项目依赖）。`python audit.py --help` 查看旧版索引、旧版装扮、Downloader 发行包、Master 源码包和报告路径参数。所有审计均只读输入；不附带游戏数据本体。日志和 audit-results.json 保留本轮实际结果。

## 下一阶段
建议 Master Data Extractor V0.3.4 仅增加头饰封面关联及证据，保留原导出契约，实机重新提取同版本主数据后导入未改动的 LRE V0.3.2 验证；剩余 X 再区分缓存缺失和解码失败。不要宣称全部 X 均消失。保留 V0.3.3 为基线，不提前发布新版本。原作者项目：https://github.com/patchouliwxy/SCSP-Resource-Downloader （继承关联发型图标的方案）。
