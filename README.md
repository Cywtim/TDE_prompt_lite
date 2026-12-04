# prompt_lite

用于 WFST 日批光变初筛和分类的独立 Python 包。CPU 负责逐夜合并、筛选和特征提取，远程 chat completions 接口接收入选源的文本，可选附上光变图。需要 Python 3.10 或更高版本。

## 安装和第一次运行

将整个 `prompt_lite/` 目录复制到服务器，在其根目录执行：

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install .
prompt-lite inspect /path/to/one_source.csv --object-id target
```

CSV 表头为 `mjd,band,psf_flux,psf_flux_err`。流量和误差默认以 mJy 输入，程序统一转为 μJy。输入已经是 μJy 时，CSV 命令加 `--flux-unit uJy`，Python 调用传 `flux_unit="uJy"`。支持 u/g/r 与 WFST-u/g/r。天体 ID 使用精确整数或字符串。数据来源确认测光类型后，可指定 `photometry_kind="total"` 或 `"difference"`。

`inspect` 可离线运行，输出质量计数、触发原因、入选源的 prompt 文本和启用图文模式时的 PNG 摘要。可用 `--markdown review.md` 导出供审稿复查的记录，安装 `pip install '.[plots]'` 后可用 `--png curve.png` 导出截至指定夜的光变图。日批默认使用纯文本。

## 在服务器脚本中调用

正式和测试回调都从 `/home/wfstextension/prompt_lite/config.toml` 的 `[model].api_keys` 数组读取密钥。部署时单独复制这份私有配置，并给实际运行 WFST worker 的账号读取权限。Git 和发行包只提供无密钥的配置示例。

每个密钥最多同时处理 5 个请求（`batch.per_key_concurrency = 5`）。5 个不同的 key 配合 25 个 worker 最多同时分类 25 个源，多出的请求等待空位。Linux 上同一账号、同一台服务器且共用临时目录的 WFST worker 通过文件锁共享每个 key 的名额。HTTP 429 会让对应 key 等待重试，其他空闲 key 可继续处理。HTTP 401 会在当前客户端停用被拒的 key。每个源的请求仍受 `max_attempts` 限制。`batch.concurrency`、RPM 和 TPM 限制每个客户端的总请求。只设置单个 `PROMPT_LITE_API_KEY` 时也使用相同的单密钥上限。非空 `api_keys` 优先；未配置时仍兼容旧的环境变量和显式 `env_file`。

逐源日志中的 `api_elapsed_seconds` 是当前源各次 HTTP 请求耗时之和（秒），包括失败的请求。等待密钥、重试退避和画图用时不计入；本次没有发请求时记为 `null`。

像 `TransientsFilterParser_Curvefit_ver.py` 这样收到内存中的 `candidate_source` 时，可直接传入 `candidate_source["objectID"]` 和 `candidate_source["sources"]`。后一项以 alert ID 为键，每条测光使用 `mjd`、`band`、`psf_flux` 和 `psf_flux_err`。请传入完整测光历史，让 MAD 有较早的参照夜。此入口按字段及测量有效性筛选记录，旧脚本的每条 alert 至少 24 个字段和三波段 S/N 点数门槛属于旧流程。若希望 lite 独立预筛选，在旧流程的提前返回之前分出候选。

服务器根目录的 `config.toml` 已启用 `include_lightcurve_image = true`。使用该配置时，在 lite 包目录运行 `python -m pip install '.[plots]'`，并选择支持多张内嵌 PNG 的视觉模型。通过预筛选后，lite 按示例依次发送标签、光变图和报告，再发送目标截至参考夜的 u/g/r 光变图和 v2 Markdown 报告。目标图在内存中绘制。SQLite 记录目标文本和图像摘要，纯文本和图文请求分别缓存。配置了 TPM 限额时，本地按请求字节数（含 Base64）保守预留额度。

```python
from prompt_lite import Config, Pipeline, from_wfst_sources

async def classify_docs(documents, sink, reference_night, *, flux_unit="mJy"):
    config = Config.from_toml("config.toml")
    def curves():
        for doc in documents:
            yield from_wfst_sources(
                doc["objectID"], doc["sources"], config=config, flux_unit=flux_unit,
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

- 默认 `[selection].mode = "mad_active"`。同波段同夜测光按逆方差合并。单波段规则要求参考夜有更新。留出最近两个观测夜，用此前同波段的静稳测量估计基线和散布（1.4826 × MAD）。最近两夜都高于基线至少 `activity_sigma` 倍综合误差时入选，默认 3 倍。综合误差按平方和合并当夜测光误差、基线散布和基线估计误差。正在上升、亮平台、峰后仍亮均可触发。
- 跨波段规则 `mad_cross_band` 检查每个波段的最新有效观测。至少一个波段当晚有更新，两个不同波段各自相对本波段参照达到 3σ，最新观测的实际 MJD 差不超过 `cross_band_max_days`（默认 14 天）。同夜双波段也可互证；支持波段若最新一次已变暗，早先亮点不会替代它。联合规则最多允许一侧用单夜参照，至少一侧须有 MAD 基线。
- 两条规则共用同波段参照。缺少静稳基线时用倒数第三夜作参照；仅有两夜时，跨波段规则可用第一夜作参照。差值误差计入两夜各自的测光误差。触发证据记录各波段的实测值和 `significance_sigma`，联合触发另存 `current_bands`、`support_bands` 和 `cross_band_gap_days`。
- 默认 `max_event_span_days = 500`。从触发证据中最早到最晚的夜均 MJD 计算实际相隔天数，含恰好 500 天；单夜参照计入跨度，历史 MAD 基线可更早。此设置独立于跨波段的 14 天配对间隔及颜色测量的时间限制。
- 旧 `max_missing_nights` 仅用于 `mode = "rising"` 的缺夜计数；已有 `mad_active` 配置可将该项替换为 `max_event_span_days = 500`。缺省配置自动使用新版。
- 模型回答 `TDE`，或回答 `Unsure` 且 `unsure_preference=TDE` 时，`tde_candidate` 为真。筛选未通过和请求失败均保留处理状态。用全部标注天体计算端到端召回率。
- 分类采用原版 `system_v2.txt` 和默认的 12 个 WFST 示例（TDE 2、SN 2、AGN 2、Others 6）。每个示例在 user 消息中按标签标题、光变图、报告的顺序拼接。报告保留第 1、2、4 节；与目标同 ID 的示例整组剔除。目标报告和光变图在内存中生成。所有示例和模板都在包内，图文模式只发送光变图。
- `build_messages(target_md, *, object_id="", image_png=None)` 接收 v2 Markdown。回复使用嵌套的 `classification`、`reasoning`、`host_galaxy` 和 `quality`，完整解析结果保存在 `model_output`。默认每次请求的输出上限为 12000 tokens。

## 验证与容量

源码发行包 `prompt_lite-0.1.14.tar.gz` 和 wheel 都包含全部 12 套 few-shot 图文。源码包还包含 `examples/config.example.toml`、日批示例和测试。WFST 平台回调脚本单独部署。wheel 提供可导入的库和 `prompt-lite` 命令。

```sh
python examples/benchmark.py --objects 10000 --history-nights 50 --workers 2
```

基准为每个源生成两个波段的 50 夜测光，以模拟接口执行分类，并将任务状态写入临时 SQLite。报告分别列出历史点数、当夜新增点数、入选数和耗时。上线前，用一份真实日清单运行 `--dry-run`，记录独立更新源数、筛选通过数、CPU 与数据库耗时。模型阶段所需秒数可用“入选源数 × 实测平均请求秒数 / 可持续并发数”估算。WFST 数据上的模型召回率和误报率需要按天回放标注样本验证。
