# 小说活人感写作提示词（语料自算版）

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Release v1.0.0](https://img.shields.io/badge/release-v1.0.0-brightgreen.svg)](../../releases/tag/v1.0.0)
[![Agent Skills](https://img.shields.io/badge/Agent-Skills-8A2BE2.svg)](#怎么用)
[![Status: stable](https://img.shields.io/badge/status-stable-green.svg)](EVIDENCE.md)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](../../pulls)

一份写给中文小说 / 网文的写作提示词。它不靠禁用词表，也不靠「多用语气词、长短句交错」这类配方，而是把**该有的骨架守住、把不该改的字别改坏、把口癖按概率留住**。所有词表与数值区间都由仓库自带的脚本在自有语料上现场统计，可复算。

> 先看成稿：[口癖概率保留版](samples/xianxia_v5_tic.md) · [另一篇示例](samples/xianxia_v4.md)

## 快速开始

```bash
git clone https://github.com/lutqiu1121-cpu/novel-deai-skill.git
cd novel-deai-skill

python3 recalc.py                 # 重算词表与参考区间
python3 measure.py samples/       # 实测任一文本的各项密度
```

用法：把 `SKILL.md` 放进支持 Agent Skills 的工具的 skills 目录，或直接把它的正文作为系统提示词使用。推荐搭配旗舰级推理模型。

## 它解决什么

常见的「去 AI 味」做法有两个坑：一是列一张禁用词表，把原本正常的设问、小标题、口语连接词一起删掉；二是照着配额写（对话占多少、每段多长、每几段插一句抒情），写出来每段都均匀地体现技巧，反而更公式化。

这份提示词的做法是：

- **优先级写死**：先能过朱雀审核，其次才是 AI 味低与小说质量，保真高于一切。
- **骨架守卫**：叙事标签、顺气连接词、弱读与揣测、逻辑连词、引号密度有可核对的区间，是门票不是配方。
- **放行白名单**：设问、明喻、模糊量词、精确数字、「首先/其次/总之」、干净的语法等一律不因「像 AI」而删（来自配对复测的否决项）。
- **口癖按概率保留**：「是……的」「倒是」「其实」「也」这类词只在评断、核对、回想的句式上容易冒出来，成簇出现、大段留白，总密度没有及格线。
- **从简优先**：能直说就不加「是」「的」；为凑密度补进去的字一律撤销。
- **只别改坏**：不改信息顺序、不合并重复回环、不把主语补到句首、不把「4 版 / 10 分钟」规范成汉字、不加收尾姿态。
- **写时一并做**：诊断折叠进同一次生成的第二遍，不等待「出报告 → 等回复 → 再改写 → 复测」那套写后审流程，也不输出自检报告。

说话引号统一用 `“”`；原稿用 `「」` 时跟随原样。

## 怎么用

- **从零写**：给一句自己写的话当「原句保留」，模型只整理它周围的字；素材不足会先问，不硬造细节。
- **改写**：默认「改最少、就地改」，能改一个词就不改一句。
- **交付**：直接输出正文，不附指标、对比、规则说明或报告。

生成后请自己通读一遍，按手感做最后微调。

## 目录

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 提示词正文 |
| `语料与阈值表.md` | 自有语料构成、重算口径、27 项自有词表与参考区间 |
| `measure.py` / `recalc.py` | 逐项实测脚本 / 倍率 R 重算脚本 |
| `corpus/` | 复算语料：green / draft / degraded / human 四组 |
| `samples/` | 本项目自行生成的示例成稿 |
| `evidence/` · `EVIDENCE.md` | 运行快照 · 创作过程证据链索引 |
| `NOTICE.md` | 逐源许可、取用边界、发布排除清单 |
| `LICENSE` | MIT License |

## 复算

```bash
python3 recalc.py                  # 倍率 R 与词表筛选（读 corpus/ 四组）
python3 recalc.py --json out.json  # 可选导出
python3 measure.py samples/        # 任意文本/目录的逐项实测
```

`corpus/human/` 默认不含私人文字；放自己的口语文本进去即可复现人类锚一侧的对照数值。该列只用于展示，不影响词表筛选结果（倍率 R 只由绿区与退化侧决定）。

## 边界

- 本项目的词表与数值区间全部由自有语料重算，未引用任何外部项目的现成阈值表、词表或算子数值。
- 检测结果只当作读感的质量尺子，**不承诺分数、不判断文章是否 AI 所写、不伪装作者身份，也不协助规避平台或机构的内容政策**。
- 本项目不是通用 AI 检测器，不输出「AI 含量」。
- `corpus/` 与 `samples/` 内正文系借助 AI 自行生成的示例与统计语料，仅作演示与复算用途；面向公众发布前请按《人工智能生成合成内容标识办法》主动声明并添加显式标识。本项目不提供任何去标识功能或提示。
- 八个参考源中只有三个为 MIT，其余受非商业限制或未授予许可；本项目对它们零取用或仅参考不受保护的思想方法，MIT 声明不向下游转授其受许可材料。**若把本包集成进付费产品，应由集成方自行核对其独立权利来源。**
- 参考过的公开项目、各自许可、署名要素与逐源取用边界见 [NOTICE.md](NOTICE.md)；创作过程与结论演化见 [EVIDENCE.md](EVIDENCE.md)。

## 许可

MIT License，见 [LICENSE](LICENSE)。第三方署名与许可边界见 [NOTICE.md](NOTICE.md)。
