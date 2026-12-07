# SCSP Master Data Extractor

SCSP Master Data Extractor是《アイドルマスター シャイニーカラーズ Song for Prism》DMM 版的 主数据获取工具。

支持 Master Data 、 Localize Text 的获取、解密、解压、结构解析及数据关联，并以 JSON 和 CSV 格式导出解析结果。


## 主要功能

- 根据 `scsp-index.json` 从 CDN 获取 `masterdata.bytes` 和 `localizetext.bytes`。
- 解析游戏主数据和本地化文本，验证候选数据结构及关键关联。
- 提取人物资料、服装、发型、饰品、套装、官方名称及模型资源候选。
- 提取歌曲身份、官方歌曲名称及 SHINY RUNWAY 音乐映射。
- 支持导入同版本编队研究 ZIP，提取真实歌曲成员配置。
- 提供数据表浏览、搜索、排序、分页、复制及 JSON / CSV 导出。
- 生成数据来源清单、解析覆盖报告、未解决关联报告及运行日志。

## 运行环境

- Python 3.14 x64（包含 Tkinter、venv 和 pip）
- 首次启动会自动创建独立的 Python 虚拟环境并安装运行依赖。
- CDN 获取功能需要网络连接。

## 使用方法

### 1. 启动软件

解压软件，双击 `Start.bat`。首次启动会自动创建独立的 Python 虚拟环境并安装运行依赖。

### 2. 获取主数据

在「主数据获取」页面导入 [SCSP Resource Indexer](https://github.com/branch2026/SCSP_Resource_Indexer)  生成的 scsp-index.json，导入资源索引文件后，
点击「开始获取主数据」→「转到提取任务」。

如果已经拥有原始主数据，可跳过获取步骤，直接在「提取任务」页面导入以下文件：

- `scsp-index.json`：资源索引。
- `masterdata.bytes`：原始主数据。
- `localizetext.bytes`：原始本地化文本。

### 3. 提取数据

在「提取任务」页面设置输出目录。如需提取歌曲编队信息，可同时导入对应资源版本的编队研究 ZIP（无需解压）。

点击「开始解码与提取」。任务完成后，可在软件中浏览、搜索及导出数据，也可点击「打开输出目录」查看生成的文件。

## 输出文件及用途

| 文件名称 | 用途 |
| --- | --- |
| `character-data.json` | 人物资料及歌曲编队数据，包含人物身份、名称、体型参数、默认装扮、头部资源候选及歌曲成员配置。 |
| `coverage.json` | 数据解析覆盖报告，记录数据表数量、记录数量、字节覆盖率及数据关联统计。 |
| `export-manifest.json` | 数据导出清单，记录游戏版本、资源版本、输入文件哈希、数据来源及接口契约信息，用于版本核对和数据追溯。 |
| `extraction.log` | 数据提取运行日志，记录处理过程、运行状态及异常信息，用于故障排查。 |
| `extraction-report.json` | 数据提取结果报告，包含软件版本、运行环境、解析统计、完整性校验及数据关联验证结果。 |
| `localize-tables.json` | 游戏本地化文本数据，包含人物名称、歌曲名称、装扮名称、道具说明及其他本地化文本。 |
| `master-schema.json` | 主数据结构定义，记录数据表名称、字段名称、字段顺序及候选序列化类型，供数据解析和结构研究参考。 |
| `master-tables.json` | 结构化主数据，包含已解析的游戏主数据表、记录、字段值及解码后数据中的字节偏移。 |
| `runway_mapping.csv` | SHINY RUNWAY 音乐映射的 CSV 格式输出，适用于 Excel 等表格软件的浏览、筛选及数据分析。 |
| `runway_mapping.json` | SHINY RUNWAY 音乐映射数据，包含音乐身份、名称、原歌曲关联及相关资源信息，供其他程序读取。 |
| `song-identities.json` | 歌曲身份数据，用于建立游戏歌曲 ID 与歌曲资源标识之间的关联。 |
| `song-names.json` | 官方歌曲名称及相关本地化信息，适用于音乐播放器和资源管理工具。 |
| `unresolved.json` | 未解决的数据及资源关联报告，记录尚未确认的关联项目及相关研究证据。 |
| `viewer-catalog-candidates.json` | 面向人物查看器的资源候选目录，提供人物、服装套装及头部、服装、发型、饰品、派生头饰等模型资源的候选关联。 |
| `wardrobe-data.json` | 装扮数据，包含服装、发型、饰品、派生头饰、服装套装、官方名称、组合身份、显式饰品槽、服装标签、替换关系及模型候选信息。 |

## 使用场景

| 使用场景 | 主要参考文件 |
| --- | --- |
| 人物资料、装扮选择及歌曲成员配置 | `character-data.json`、`wardrobe-data.json`、`viewer-catalog-candidates.json` |
| 歌曲识别、曲名显示及 SHINY RUNWAY 音乐关联 | `song-identities.json`、`song-names.json`、`runway_mapping.json` |
| 主数据结构及本地化文本研究 | `master-schema.json`、`master-tables.json`、`localize-tables.json` |
| 数据版本核对及解析验证 | `export-manifest.json`、`coverage.json`、`extraction-report.json` |
| 故障排查及未解决关联研究 | `extraction.log`、`unresolved.json` |

## 注意事项

- 资源索引、原始主数据及本地化文本应来自同一资源版本。
- 编队研究 ZIP 为可选输入，仅在需要歌曲编队数据时导入。
- 提取任务应使用新建或空的输出目录，避免与既有结果混用。
- 完整解析成功时生成上述 15 份标准输出文件。若数据结构不兼容，程序将保留有限解析结果，具体状态以提取报告为准。
- 输出内容及记录数量随游戏版本和资源版本而变化。使用导出数据时，请核对 `export-manifest.json` 中的版本信息。
- 模型资源候选及部分字段的业务含义仍需进一步验证，不代表游戏运行时行为已完全还原。

## 许可证

本项目源码采用 GPL-3.0 许可证，详见仓库中的 `LICENSE`。
