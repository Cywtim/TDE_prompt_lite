# WFST 日批脚本

将整个 `prompt_lite` 目录复制到服务器，在目录内运行以下命令。独立安装 wheel 时另带本目录的脚本和配置。普通文件输入需要 NumPy、HTTPX，直读 MongoDB 时使用 `python -m pip install '.[mongo]'`。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
cp -n examples/config.example.toml ./config.toml
```

在配置中填写实际的模型接口，并在 [model] 的 api_keys 数组填写密钥。配置示例使用以北京时间中午划分的观测夜，`--as-of-night` 传整数 MJD 夜编号。生产接入时需与台站约定一致。日批以已经结束的一晚为单位，每个数据分区和输出目录安排一个运行进程。默认测光类型是 `unknown`，确认口径后可加 `--photometry-kind difference` 或 `total`。

## 离线演练

以下示例以三个同波段观测夜触发。ID 可为字符串或整型。

```sh
python - <<'PY'
import json
from pathlib import Path
samples = {str(n): {"mjd": n + 0.7, "night_id": n, "band": "g",
                     "psf_flux": flux, "psf_flux_err": 0.001}
           for n, flux in [(61000, 0.010), (61001, 0.018), (61002, 0.032)]}
Path("demo.jsonl").write_text(json.dumps({"objectID":"wf-demo","sources":samples}) + "\n")
PY
python examples/run_wfst_daily.py --config config.toml --as-of-night 61002 --documents demo.jsonl --dry-run --out results/demo
cat results/demo/manifest.json
```

`--documents` 的每行是该天体一个完整的 WFST 文档快照，`sources` 接受逐曝光字典或记录数组。若只修订了个别波段，可提供 `updated_bands` 列表。它限定哪些波段的当晚测量能触发任务。其余可选字段包括 `revision`、`ra`、`dec`、`reference`。重复的相同快照会合并，内容冲突时报错。对逐夜回放，应提供该夜冻结的测光和星表上下文。去掉 `--dry-run` 后，脚本按筛选结果调用配置的模型。

## MongoDB 批量读取

`updated_ids.txt` 每行写一个该夜有测光更新的完整 objectID，不含表头。ID 模式约定清单覆盖该夜完整的新观测，参考夜有测量的波段均参与初筛。需要限定本次真正改动的波段时，使用逐曝光变更输入或带 `updated_bands` 的冻结文档。脚本在本地临时 SQLite 上去重，再按批查询映射表和 Tract 分区。请由入库流程冻结每天完整的更新清单；WFST 的 `Date_daily` 含有点数门槛，会漏掉稀疏源。数据库名和集合可调整，`objectID` 默认用 BSON 整数查询，字符串型字段用 `--id-type str`。

```sh
python examples/run_wfst_daily.py --config config.toml --as-of-night 61002 \
  --ids updated_ids.txt --out results/61002 --batch-size 256
```

连接串取自环境变量 `WFST_MONGO_URI`，模型密钥取自私有配置。脚本只读数据库。按本工作区 WFSTFetch 的新库默认值查 `Amap.Skymap`；旧库可指定 `--map-db Task --map-collection ALLmap`。例如 NSIDE=64、ipix=23 对应 `Tract.N64T00023`。完整文档模式读入所有更新源的光变，随后在本地筛选；只投影测光和所需上下文字段。运行时需在已存在索引的 `objectID` 上查询。丢失映射或测光文档会为该源记录 `input_error`。

## 用每日新增点驱动

服务器若已输出逐曝光变更文件，可使用 `--changes` 在本地磁盘维护可修订的历史测光缓存。文件可为 JSONL 或 gzip 压缩 JSONL，每行含 `objectID`、稳定且在源内唯一的 `observation_id`、整数 `night_id`、WFST 四字段的 `measurement`。本地增量模式依赖此稳定键与台站提供的观测夜编号。更新已有曝光沿用同一 `observation_id`，删除使用 `op="delete"`，可附带一次完整的 `context` 对象用于更新星表信息。

```json
{"objectID":"wf-1","observation_id":"exp-12","night_id":61002,"measurement":{"mjd":61002.7,"band":"r","psf_flux":0.018,"psf_flux_err":0.001}}
```

首次用截至参考夜的完整历史快照初始化缓存。之后按夜依次应用冻结的变更文件，空白夜可提交空文件使水位前进。若上游输出自上次水位以来的完整累计变更，可加 `--since-night 上次水位` 跳过空白日；这种模式只对目标参考夜执行分类。

```sh
python examples/run_wfst_daily.py --config config.toml --as-of-night 61001 \
  --changes historical_observations.jsonl.gz --point-cache work/points.db --seed-only
python examples/run_wfst_daily.py --config config.toml --as-of-night 61002 \
  --changes updates_61002.jsonl.gz --point-cache work/points.db --out results/61002
```

缓存按天体和观测夜索引保存各夜的曝光原值。默认 MAD 模式按更新天体读取截至参考夜的完整历史，使用更早的静稳观测估计基线。`rising` 模式先在近期窗口初筛，入选后再读取完整历史。磁盘空间按实际历史总曝光数规划；重复提交同一夜只允许完全相同的记录和顺序，晚到修订通过下个日文件提交。仅修订历史且当晚无新增曝光的源记录为 `historical_update`。每个缓存只服务一个分区和一套夜编号定义，待本夜处理与补跑完成后再推进到下一夜。

## 结果与恢复

输出目录的 `manifest.json` 列出本次运行的处理状态计数和压缩 JSONL 分片相对路径。消费者应只读取该清单所列分片。所有分片写完后原子替换清单。重新处理同一批数据会发布一份新的清单，老版本或中断任务中的孤立分片目录可在确认无读者后手工清理。不同日期、运行模式（离线或正式）和分区各用独立输出目录。脚本使用本地 POSIX 文件锁限制同一输出目录或测光缓存的并发写入。API 失败保留错误行，脚本以非零状态退出；原样重跑，成功分类可从配置的本地 SQLite 状态库复用。断电可能使服务端已接收的请求再次提交。每晚按数据规模配置状态库、测光缓存、临时去重文件和输出分片所需的本地磁盘空间。
