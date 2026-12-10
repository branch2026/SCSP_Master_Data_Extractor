# SCSP Viewer → SCSP Master Data Extractor 补充研究交接
日期：2026-12-05
本包为前次跨项目交接 V1.0 的补充，不替代原包。七份用户提供的原件均按原文件名、原字节保留；另附原始两个 ZIP 的校验文件及本包清单。

## 阅读顺序
1. SCSP_Viewer_Phase4.3_专项技术研究报告.txt：Phase 4.3 实际成果及限制。
2. SCSP_Viewer_to_Master_Data_Extractor_Phase4.3_Research_Update.zip：Extractor 专项增量证据。
3. SCSP_Viewer_Phase4.3_Research_Handoff.zip：完整 Phase 4.3 研究交接。
4. WARDROBE_ASSOCIATIONS_zh-CN.md、wardrobe_contract.py、wardrobe-associations-verification.json：Extractor V0.3.0-dev 已有装扮关联层成果。
5. scsp-index.json：用户通过 SCSP Resource Indexer 获取的新研究输入。

## 发给接收项目的指令
请联合阅读本包与此前 V1.0，纳入项目知识体系和永久开发档案（追加，不覆盖历史）。不要重复开发已经实现的关联层功能。
Phase 4.3 核验了历史数据的 2,320 个跨类别数字 ID 冲突、2,183 条派生头饰关联、23 个主数据及嵌套类型、18 个候选业务方法声明。没有取得新的完整 IL2CPP Dump、游戏业务方法地址、IDA 汇编、Hex-Rays 伪代码或新底层反序列化规则。
V0.3.0-dev 关联层研究已使用 20006550 归档解析结果重放，尚未完成该版本原始文件到新版导出的完整端到端验收。保留组合身份（group/id/character）、显式饰品槽、派生头饰、多发型候选、旧字段兼容和版本隔离。官方默认模型仍未知。
最新索引：游戏 2.20.0，完整资源版本 20006600@cvylmmLAvxVozqD8Vb6jQWo=，195,513 条资源记录。
SHA-256：788b75236734765c5b029eb926a9fc7a81477df908016558eb98104028d0cded。
不再将寻找 20006550 历史索引作为当前开发前置条件。使用 Extractor 现有获取功能取得与 20006600 一致的 masterdata.bytes、localizetext.bytes，核验版本及文件身份，再实际解码、解析、关联、导出并回归。不得使用归档 JSON 代替新版本原始解析，不得混用资源版本或修改版本标签来绕过检查。旧版本只作独立历史回归。生成供 Viewer 使用的完整 character-data.json、wardrobe-data.json，保持既有歌曲导出兼容。先验证真实成果，再集成现有 GUI。
本包未包含 20006600 的两份原始主数据文件，也未包含完整新版 Extractor 工程；请在本机获取并验证。包内索引并不包含实际模型或主数据内容。

## 校验
FILES.sha256 记录除自身外全部成员的 SHA-256。解压后可使用 PowerShell Get-FileHash -Algorithm SHA256 对照。两个原始研究 ZIP 的外置校验文件原样保留。
