# 小说活人感写作提示词

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Release v1.0.0](https://img.shields.io/badge/release-v1.0.0-brightgreen.svg)](../../releases/tag/v1.0.0)
[![Agent Skills](https://img.shields.io/badge/Agent-Skills-8A2BE2.svg)](#使用)
[![Status: stable](https://img.shields.io/badge/status-stable-green.svg)](EVIDENCE.md)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](../../pulls)

面向中文小说和网文写作的提示词。重点是保留作者原意与人物声音，避免为了降低检测值而把文本改成统一腔调。

[查看提示词](SKILL.md) · [看示例一](samples/xianxia_v5_tic.md) · [看示例二](samples/xianxia_v4.md)

## 使用

把 `SKILL.md` 放进支持 Agent Skills 的工具的 skills 目录，或将正文作为系统提示词使用。推荐搭配旗舰级推理模型。

从零写作时，提供已有设定、剧情和一两句自己的原文作为风格锚；修改已有文本时，说明修改范围和必须保留的内容。提示词会要求模型先锁定材料，再写作并复核。最后仍应由作者检查事实、人物声音与剧情连续性。

## 检测与指标

仓库附带词频测量和语料重算脚本，可用于比较文本版本。数值区间来自本项目现有语料，样本有限，只适合观察较长文本中的分布；短片段、对白和单一场景不宜按每千字凑数。检测分数不能判断文本来源，也不能代替作者对读感和质量的判断。

```bash
python3 measure.py samples/
python3 recalc.py
```

## 文件

- `SKILL.md`：提示词
- `samples/`：示例文本
- `corpus/`、`语料与阈值表.md`：复算用语料及统计口径
- `measure.py`、`recalc.py`：测量与重算脚本
- `EVIDENCE.md`：规则取舍记录
- `NOTICE.md`：第三方来源与许可边界
- `LICENSE`：MIT License

示例与复算语料由本项目制作，使用或公开发布时请自行核对适用的内容标识要求。完整许可说明见 [NOTICE.md](NOTICE.md)。
