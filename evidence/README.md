# 运行快照

本目录存放统计脚本在本仓库当前语料上的**真实输出**，用途是让「脚本版本 — 语料版本 — 输出数值」三者可对应，作为创作过程底稿的一部分。

| 文件 | 来源命令 |
|---|---|
| `recalc_output.txt` | `python3 recalc.py` |
| `measure_green.txt` | `python3 measure.py corpus/green/` |
| `measure_samples.txt` | `python3 measure.py samples/` |
| `overlap_check.txt` | 本地一次性逐字重合复核 |

**关于 `overlap_check.txt`**：该体检需要八个参考仓库的本地副本才能比对，而本仓库不包含这些目录（见 `.gitignore`）。所以它只是一条**历史快照**，不是本仓库内可复跑的脚本；在无上游目录的环境里重跑会得到空集结论，没有意义。核心交付物的逐字重合结论以 `NOTICE.md` 的体检说明为准。

重跑前三条命令，把输出与本目录快照逐项核对；若数值不一致，说明脚本或语料已变动，应连同改动一起提交并在 `EVIDENCE.md` 的提交信息里写明依据。
