# 复现验证
`regression-report.json` 为实际新引擎的回归结果；`unit-test.log` / `gui-smoke.log` 为实际测试日志。原始游戏输入与历史基准需从私人交接包自行提供。

在工程根目录执行（参数为已解压交接包，内部 master-raw.zip 和研究成果 ZIP 不必预先解压）：
```bat
.venv\Scripts\python.exe -m validation.regression "D:\SCSP_开发交接包" "D:\new-regression-output"
```
旧 JSON 仅在 extract 完成后比较，不进入解析引擎。断言针对本次资源版本；其他版本不能使用相同基准数值直接认证。

## V0.1.1
保留 V0.1.0 历史验证文件；新增 v011-* 文件记录真实回归、11 项单元测试与 GUI 测试。GUI 测试需要显示环境；Linux 下可运行 `xvfb-run -a python -m validation.gui_smoke HANDOFF_DIR NEW_OUTPUT_DIR`。该脚本使用 Linux 打开目录分支的 mock，不适用于直接测试 Windows 文件管理器。v011-comparison.json 记录新旧文件 SHA256 与三份解析器一致性检查。

## V0.2.0
`python -m validation.acquisition_smoke HANDOFF_DIR NEW_OUTPUT_DIR`：新 GUI 六页、真实输入重建缓存、注入 CDN 响应、路径转入与真实提取。需 Tk 显示环境；Linux 可加 `xvfb-run -a`。不联网，输出目录需不存在。实际 CDN 尝试日志单列（DNS 失败）。`v020-comparison.json` 记录三条提取路径的标准数据哈希比较。

## V0.2.1
`python -m validation.acquisition_smoke HANDOFF_DIR NEW_OUTPUT_DIR` 现在测试仅 CDN 的六页 GUI、注入真实交接文件、转入及真实解析、二文件失败与临时清理；旧 V0.2.0 本地测试脚本保留于旧版 ZIP。本次 27 项单元测试、回归及 GUI 日志为 v021-*；v021-comparison.json 比较五份标准输出和源码哈希。v021-cdn-preflight.log 仅 DNS 预检，不是实网下载成功。复现方法同上；需本地交接包，Linux 可使用 xvfb-run。

## V0.3.0-dev
新增真实数据 GUI 测试（183 表、106258 记录，搜索/排序/复制/导出/输入输出保护），旧 regression 7项及模拟 CDN 获取后提取仍适用。`v030-verify.json` 记录两次独立真实提取的确定性输出、同版资源候选验证、四样本及负对照。复现：
```
python -m validation.v030_verify NEW_INDEX MASTER_BYTES LOCALE_BYTES OLD_INDEX OUTPUT_ONE OUTPUT_TWO REPORT_JSON
python -m validation.compare_history --results NEW_OUTPUT --old-character OLD_CHARACTER --old-wardrobe OLD_WARDROBE --old-index OLD_INDEX --new-index NEW_INDEX
```
第二个命令仅比较，必须在生成后执行。历史 JSON 和官方数据不随工程分发。GUI测试需显示环境；模拟 CDN 不代表真实网络通过。旧验证记录保留。


V0.3.1: `python -m validation.v031_verify HANDOFF_DIR NEW_INDEX NEW_MASTER NEW_LOCALE NEW_WORK_DIR` (fresh directory). `python -m validation.v031_gui_check NEW_OUTPUT_DIR` (graphical display; genuine extraction output).
