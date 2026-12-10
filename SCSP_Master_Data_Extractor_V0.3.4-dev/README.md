# SCSP Master Data Extractor

SCSP Master Data Extractor是《アイドルマスター シャイニーカラーズ Song for Prism》DMM 版的主数据获取工具。

支持 Master Data、Localize Text 的获取、解密、解压、结构解析及数据关联，并以 JSON 和 CSV 格式导出解析结果。

## 主要功能

- 根据 `scsp-index.json` 获取 CDN 上的 `masterdata.bytes` 和 `localizetext.bytes`。
- 解析主数据与本地化文本，验证候选结构、关键引用及同版本资源关联。
- 提取人物资料、服装、发型、饰品、套装、官方名称及模型资源候选。
- 为发型附带的派生头饰关联发型代用封面，并记录封面来源及验证状态。
- 提取歌曲身份、官方歌曲名称及 SHINY RUNWAY 音乐映射。
- 可选导入同版本编队研究 ZIP，提取歌曲成员配置。
- 支持数据表浏览、搜索、排序、分页、复制及 JSON / CSV 导出。
- 生成数据来源清单、覆盖报告、未解决关联报告及运行日志。

## 运行环境

- Windows，Python 3.14 x64（包含 Tkinter、venv 和 pip）。
- 首次启动自动创建独立 Python 虚拟环境并安装依赖。
- CDN 获取及首次安装依赖需要网络连接。

## 使用方法

### 1. 启动软件

在 [Releases](https://github.com/branch2026/SCSP_Master_Data_Extractor/releases) 下载 `SCSP_Master_Data_Extractor_V0.3.4-dev.zip`，解压后双击 `Start.bat`。

### 2. 获取主数据

在「主数据获取」页面导入 [SCSP Resource Indexer](https://github.com/branch2026/SCSP_Resource_Indexer) 生成的 `scsp-index.json`，点击「开始获取主数据」，完成后点击「转到提取任务」。

已有原始主数据时，可直接在「提取任务」页面选择同版本文件：

- `scsp-index.json`：资源索引。
- `masterdata.bytes`：原始主数据。
- `localizetext.bytes`：原始本地化文本。

### 3. 提取数据

在「提取任务」页面设置新的空输出目录。需要歌曲编队数据时，可选导入同版本编队研究 ZIP，无需预先解压。

点击「开始解码与提取」。完成后可以浏览、搜索及导出数据，也可以点击「打开输出目录」查看生成文件。

如需使用新版头饰封面关联，在 SCSP Local Resource Extractor V0.3.2 中重新导入本次生成的完整主数据目录即可，无需修改下游程序。

## 输出文件及用途

| 文件名称 | 用途 |
| --- | --- |
| `character-data.json` | 人物身份、名称、体型外观候选、默认装扮、头部资源候选及歌曲成员配置。 |
| `coverage.json` | 解析覆盖率、数据表与记录数量、关联统计及头饰封面证据。 |
| `export-manifest.json` | 游戏及资源版本、输入哈希、数据来源和接口契约。 |
| `extraction.log` | 提取过程、运行状态和异常日志。 |
| `extraction-report.json` | 软件版本、运行环境、解析结果、完整性及关联校验统计。 |
| `localize-tables.json` | 人物、歌曲、装扮名称及其他本地化文本。 |
| `master-schema.json` | 主数据表、字段顺序及候选序列化结构。 |
| `master-tables.json` | 已解析的主数据表、记录、字段值及解码后字节偏移。 |
| `runway_mapping.csv` | SHINY RUNWAY 音乐映射表，供表格软件使用。 |
| `runway_mapping.json` | SHINY RUNWAY 音乐身份、名称及歌曲与资源关联。 |
| `song-identities.json` | 游戏歌曲 ID 与资源标识的关联。 |
| `song-names.json` | 歌曲名称及相关本地化信息。 |
| `unresolved.json` | 尚未确认的数据与资源关联及研究证据。 |
| `viewer-catalog-candidates.json` | 人物、套装及头部、服装、发型、饰品、派生头饰模型候选目录。 |
| `wardrobe-data.json` | 装扮、套装、官方名称、组合身份、饰品槽、标签、替换关系、模型候选及派生头饰封面映射。 |

## 使用场景

| 使用场景 | 主要参考文件 |
| --- | --- |
| 人物资料、装扮选择、套装封面及歌曲成员配置 | `character-data.json`、`wardrobe-data.json`、`viewer-catalog-candidates.json` |
| 曲名显示、歌曲识别及 SHINY RUNWAY 关联 | `song-identities.json`、`song-names.json`、`runway_mapping.json` |
| 主数据结构与本地化研究 | `master-schema.json`、`master-tables.json`、`localize-tables.json` |
| 数据版本与解析验证 | `export-manifest.json`、`coverage.json`、`extraction-report.json` |
| 故障排查及未解决关联 | `extraction.log`、`unresolved.json` |

`song-names.json` 可供 [SCSP Music Player](https://github.com/branch2026/SCSP_Music_Player) 使用。

## V0.3.4-dev 更新说明

**头饰封面关联完善版：实机验收通过。**

- 参考 [SCSP-Resource-Downloader v0.1.8](https://github.com/patchouliwxy/SCSP-Resource-Downloader/releases/tag/v0.1.8) 的关联发型图标机制，补充派生头饰代用封面。
- 新增同角色双向关联、同版索引、唯一 PNG 及文件键校验，记录图标来源发型。
- 保留原有 `v030-1` 数据契约、15 份标准输出、GUI 操作和模型候选。
- 43 项单元测试通过；实际 Windows 20006600 输出中 2,293 条派生头饰封面映射全部生成。
- 未修改的 SCSP Local Resource Extractor V0.3.2 重新导入后，用户确认此前出现的套装小封面 X 已消失。

## 注意事项

- 资源索引和两份原始数据必须来自同一资源版本；编队研究 ZIP 为可选输入。
- 提取时使用新建或空输出目录。完整结构验证成功时生成 15 份标准文件；不兼容时以提取报告中的有限输出及状态为准。
- 记录数量随版本变化，请核对 `export-manifest.json`。结构验证和模型候选不代表游戏运行时规则全部还原。
- 派生头饰使用关联发型的代用图标，并非头饰独立官方封面。共用头饰可能采用其他关联发型的图标；缺本地缓存、损坏及解码失败仍可能造成缺图。
- 本次实机样本未提供编队 ZIP，未生成 formations；140 条美瞳实际绑定及 ID93 标准头部候选仍未解决。

## 开发档案

详见 [DEVELOPMENT_HISTORY_zh-CN.md](DEVELOPMENT_HISTORY_zh-CN.md)。

## 许可证

本项目源码采用 GPL-3.0 许可证，详见 [LICENSE](LICENSE)。感谢 [patchouliwxy / SCSP-Resource-Downloader](https://github.com/patchouliwxy/SCSP-Resource-Downloader) 提供的技术参考。游戏资源不随发行包分发，本项目为非官方工具。
