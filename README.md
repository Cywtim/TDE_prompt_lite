# prompt_lite

用于 WFST 日批光变初筛和分类的独立 Python 包。CPU 负责逐夜合并、筛选和特征提取，远程 chat completions 接口只接收入选源的文本。需要 Python 3.11 或更高版本。

## 安装和第一次运行

将整个 `prompt_lite/` 目录复制到服务器，在其根目录执行：

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install .
prompt-lite inspect /path/to/one_source.csv --object-id target
```

CSV 表头为 `mjd,band,psf_flux,psf_flux_err`。流量和误差单位是 mJy，程序统一转为 μJy。支持 u/g/r 与 WFST-u/g/r。MongoDB 文档可通过 `from_wfst_sources` 直接输入 `sources` 映射。天体 ID 使用精确整数或字符串。数据来源确认测光类型后，可指定 `photometry_kind="total"` 或 `"difference"`。

`inspect` 可离线运行，输出质量计数、触发原因以及入选源的真实 prompt。可用 `--markdown review.md` 导出供审稿复查的记录，安装 `pip install '.[plots]'` 后可用 `--png curve.png` 导出截至指定夜的光变图。日批默认使用纯文本。

## 在服务器脚本中调用

```python
from prompt_lite import Config, Pipeline, from_wfst_sources

async def classify_docs(documents, sink, reference_night):
    config = Config.from_toml("config.toml")
    def curves():
        for doc in documents:
            yield from_wfst_sources(
                doc["objectID"], doc["sources"], config=config,
                context={"ra": doc.get("ra"), "dec": doc.get("dec"),
                         "reference": doc.get("reference") or {}},
                source_revision=doc.get("revision"),
            )

    async with Pipeline(config) as pipeline:
        async for record in pipeline.classify_many(curves(), as_of_night=reference_night):
            await sink.add(record)
    await sink.flush()
```

`reference_night` 表示已结束的观测夜，以整数 MJD 编号。默认采用北京时间中午换日，显式 `night_id` 优先。首次接入应与台站的观测夜定义核对。单个 CSV 的 `inspect` 默认以最后一个有效观测夜为参考，可通过 `--as-of-night` 指定。服务器提供日更新清单，按天体读取和去重，并传入明确的参考夜。生产入口、离线演练和数据库配置见 [运行说明](examples/README.md) 和 [配置示例](examples/config.example.toml)。

## 科学口径

- 默认 `[selection].mode = "mad_active"`。每个当晚有有效更新的波段独立判断，同夜测光按逆方差合并。留出最近两个观测夜，用此前同波段的静稳测量估计基线和散布（1.4826 × MAD）。最近两夜都高于基线至少 `activity_sigma` 倍综合误差时入选，默认 3 倍。综合误差按平方和合并当夜测光误差、基线散布和基线估计误差。正在上升、亮平台、峰后仍亮均可触发。
- 缺少可估计的静稳基线时，改用倒数第三个观测夜作参照。末两夜都须比参照夜显著偏亮，以两夜测光误差的平方和开根号判断；此时只记录相对变化。至少需要同波段三个观测夜。两晚支持点之间（回退时为三晚证据区间）默认最多缺 100 夜（含 100）。历史静稳基线可以更早。
- 原有单波段三夜或双波段各两夜连续上升的规则可用 `mode = "rising"`。已有配置若显式指定了该模式，切换到 `mad_active` 即使用新规则。
- 模型回答 `TDE`，或回答 `Unsure` 且 `unsure_preference=TDE` 时，`tde_candidate` 为真。筛选未通过和请求失败均保留处理状态。用全部标注天体计算端到端召回率。
- 内置 `lite_v4` 按远端默认模板的顺序使用 12 个 WFST 文本示例（TDE 2、SN 2、AGN 2、Others 6）。源 ID 和标签取自固定提交，测光元数据和派生特征取自本地对应的 `analysis.md` 第 1、2 节，报告中的 Label 行由模板标签取代。包内自带这些文本。待分类天体与某个示例同 ID 时，自动剔除该例；直接调用 `build_messages` 时可传 `object_id`。可用 `prompt-lite inspect` 查看实际请求，用 `prompt-lite reference` 查看旧 ZTF 实验对 C0626 的冻结请求。[远端默认模板](https://github.com/Cywtim/TDE_prompt/blob/9e886f195674591f2d5e6ae39461b3527aa381a8/templates/fewshot.json)

## 验证与容量

源码发行包 `prompt_lite-0.1.4.tar.gz` 含服务器脚本、配置、运行说明与测试。解压后在该目录安装即可。wheel 提供可导入的库和 `prompt-lite` 命令。

```sh
python examples/benchmark.py --objects 10000 --history-nights 50 --workers 2
```

基准为每个源生成两个波段的 50 夜测光，以模拟接口执行分类，并将任务状态写入临时 SQLite。报告分别列出历史点数、当夜新增点数、入选数和耗时。上线前，用一份真实日清单运行 `--dry-run`，记录独立更新源数、筛选通过数、CPU 与数据库耗时。模型阶段所需秒数可用“入选源数 × 实测平均请求秒数 / 可持续并发数”估算。WFST 数据上的模型召回率和误报率需要按天回放标注样本验证。
