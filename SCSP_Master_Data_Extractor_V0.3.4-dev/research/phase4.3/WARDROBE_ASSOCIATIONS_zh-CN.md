# V0.3.0-dev 装扮关联与回归验收

本次在 V0.3.0-dev 研究快照的独立工作副本中继续开发。原压缩包和备份目录保持原样。基线压缩包的 SHA-256 为 `a58dd6fa5468280c0b148053807cddac98fe1497b5e2c2b2c37e71e911bde25e`。基线清单中的 28 个文件经过复核，工作副本只有 `research_v030.py` 的内容与原文件不同，其余原文件哈希一致。原清单继续用于比对快照。

## 导出接口

`research_v030.build_exports` 调用 `wardrobe_contract.add_wardrobe_evidence`。接口保留既有的 `records`、`sets`、`resource`、`models`、`alternative_models`、`parts`、`dress_id`、`hair_id` 和 `accessory_ids` 等字段。原有 `parts` 列表的顺序和值均保留。装扮关联以新增字段提供，现有消费者可以继续使用旧字段。

| 新增字段 | 含义 |
| --- | --- |
| `association_schema` | 定义键的版本范围、来源字段和候选覆盖范围。身份限定于顶层的完整 `resource_version`。 |
| `records[].identity`、`sets[].identity` | 由 `group`、字符串 `id`、保留前导零的 `character` 组成。套装使用 `costume_set` 分组。重复完整键会报错。 |
| `sets[].associations.explicit_accessory_slots` | `CostumeSets.MstAccessoryIdList` 的原值和零起始槽位。保留 `0`、重复值及空数组。返回同人物匹配、空槽、人物不一致或缺失目标。 |
| `sets[].associations.hairstyle_derived_headwear` | 从当前发型记录的 `Hairstyles.HairAccessoryResourceIdListForClient` 派生的非零资源关系。同一资源值只生成一条关联，并核对目标记录对原发型的反向引用。 |
| `records[].hair_models` | 发型的完整已知候选列表。原精确候选、原基础候选和同版本索引中的同人物同 `HairId` 命名族候选分别标注。`official_default` 为 `null`。 |
| `research-report.json` 的 `wardrobe_associations` | 新版完整导出入口记录的碰撞数、显式槽状态、派生关联状态及多候选数。 |

导出关联按身份精确查找。仅找到其他人物时提供诊断，自动选择仍留给后续有真实证据的规则。同版本索引中的命名族候选保留索引 `id`、`file` 和已有 `label`，三种字段各有用途。命名族候选可能来自同一头发模型的不同变体，适用装扮、官方默认、素材驻留和 Unity 加载状态均须另外验证。

## 证据与验收

- **V0.3.0-dev 已解析结果 `20006550`**。通过 `results/master-tables.json` 核对 3,260 套装扮，覆盖 6,344 个显式槽，其中 3,773 个为零，2,571 个匹配同人物的记录。2,183 条派生头饰关联均找到同人物目标及反向引用。保留全部 13,127 条记录的旧字段及 3,260 套装扮的旧字段。检测到 2,320 个跨类别数字 ID 冲突。
- **历史 JSON `20006500`**。输入 SHA-256 与 Phase 4.3 增量证据一致。独立重算 2,320 个跨类别数字 ID 冲突、2,183 条派生头饰成员关系、1,497 条已有多模型的发型记录。V1.0 的数据契约和 Phase 4.3 的四组样本均纳入回归。实际槽值、服装资源号和派生头饰在两个版本的样本中一致。真乃 1001 的历史索引含 `m_hair_01_001_00000.prefab` 和 `m_hair_01_001_42030.prefab`。这两条历史索引记录的覆盖范围为 `20006500`。
- **与同版本索引的集成**。测试覆盖标准导出入口、发型命名族扩展、不同人物隔离、ID 冲突、空槽、缺失记录及拒绝错误资源版本。集成测试使用明确构造的小型输入。`20006550` 实际档案已有 294 条多候选发型记录，通过保留检查。当前仅找到哈希匹配的 `20006550` 原始主数据和本地化文件，采集报告记录的原始索引文件已不在原位置。缺少 SHA-256 为 `6d3bb91ce1d8505dc5dd19f452ce2d0ae25c7dece1536139c3db879c922538fc` 的同版本完整索引。实际重放输出标记为 `archived_export`，全量补齐候选和从原始文件到新版导出的端到端验证仍待完成。
- **可复核性**。两次重放的装扮 JSON 逐字节一致。另将 `20006500` 索引用作 `--index`，测试在写入输出前拒绝该文件。完整输入和产出哈希见 `wardrobe-regression/wardrobe-associations-verification.json`。

本轮验证的是上层数据模型、导出兼容性与关联证据。沿用已有解析结果和候选布局。本轮没有新验证的 Master Data 反序列化规则，没有新取得的 SCSP 完整 IL2CPP Dump、游戏业务函数汇编或 Hex-Rays 伪代码。人物有效性和官方装扮搭配规则仍需运行时或其它独立证据。

## 重放命令

于此工作副本中运行。`fresh-replay` 必须是新目录。指定同版原索引时，脚本会校验完整版本及基线记录的索引哈希。

```powershell
$v1 = 'G:/branch/SCSP Master Data Extractor/跨项目技术研究交接/SCSP_Viewer_to_Master_Data_Extractor_Handoff_V1.0.zip'
$update = '../../phase4.3/SCSP_Viewer_to_Master_Data_Extractor_Phase4.3_Research_Update.zip'
python -B -X utf8 verify_wardrobe_associations.py --results results --v1 $v1 --increment $update `
  --historical-wardrobe 'G:/SCSPDownloader/wardrobe-data.json' `
  --historical-catalog 'G:/SCSPDownloader/official-current-index.json' --out fresh-replay
```

实际运行使用本机 Codex 随附 Python 3.12，命令所用的 `python` 可替换为此解释器的绝对路径。正式完整导出仍使用 `README_研究报告.md` 中的 `research_v030.py` 命令。新增字段随完整导出入口生成。
