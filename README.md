# 小说活人感写作提示词

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Release v1.0.0](https://img.shields.io/badge/release-v1.0.0-brightgreen.svg)](../../releases/tag/v1.0.0)
[![Agent Skills](https://img.shields.io/badge/Agent-Skills-8A2BE2.svg)](#使用)
[![Status: stable](https://img.shields.io/badge/status-stable-green.svg)](EVIDENCE.md)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](../../pulls)

面向中文小说和网文写作的提示词。重点是把人物、情节和情绪写实写足，保留作者的审美与人物声音，兼顾原创、易读和平台合规。

[查看提示词](SKILL.md) · [看示例一](samples/xianxia_v5_tic.md) · [看示例二](samples/xianxia_v4.md)

## 使用

把 `SKILL.md` 放进支持 Agent Skills 的工具的 skills 目录，或将正文作为系统提示词使用。推荐搭配旗舰级推理模型。

从零写作时，提供已有设定、剧情和一两句自己的原文作为风格锚；修改已有文本时，说明修改范围和必须保留的内容。提示词会要求模型先锁定材料，再写作并复核。最后仍应由作者检查事实、人物声音与剧情连续性。

## 长篇创作与运营

`SKILL.md` 第 5 节把长篇写成可执行的三步：先建项目档案（世界书、人物、时间线、伏笔台账），把世界观写成能约束情节的规则，再用四级大纲（总纲—卷纲—章纲—场景草稿）推进，然后一章一章写（章卡、单章结构、写后入档）。流程按卷滚动，能支撑几十章到上千章；单章改写也走同一套章级流程，不另起一套。另附漏斗式数据诊断、每卷末检查与完本前核对。可从 [`templates/长篇项目起步模板.md`](templates/长篇项目起步模板.md) 复制单文件项目档案，规模变大后再拆分。

## 字数与文本统计

仓库附带词频测量和语料重算脚本，可用于比较文本版本。数值区间来自本项目现有语料，样本有限，只适合观察较长文本中的分布；短片段、对白和单一场景不宜按每千字凑数。统计不能代替作者对读感和质量的判断。

`measure.py` 和 `recalc.py` 用于词频与语料统计。章节纯文字字数用 `wordcount.py` 检查：默认目标为 3000 字；统计时忽略空白、标点、Markdown 标题/格式符号和代码块，保留正文中的文字与数字。目录模式会递归统计 `.txt`、`.md`、`.markdown` 和 `.rst` 文件；低于目标会显示“未达标”，并以非零状态码退出，方便接入自动检查。

每章交付前用 `checks/format_lint.py` 做标点、引号和文件格式预检，并用 `measure.py` 看分布；`style_audit.py` 用来建立本书文风基线并检查跨章漂移。这些只报告，不自动改正文；平台相关说法放在 `platform_profiles/`，并区分已验证与待验证。

```bash
python3 measure.py samples/
python3 recalc.py
python3 wordcount.py path/to/chapter.txt
python3 wordcount.py path/to/chapters/ --min 3000
python3 checks/format_lint.py path/to/chapters/
python3 style_audit.py baseline path/to/chapters/ --chapters 5
python3 style_audit.py audit path/to/chapters/ --window 5
python3 tests/test_checks.py
```

## 文件

- [主 Skill](SKILL.md)：写前准备、写作、回读与交付；长篇另按建档、章纲和伏笔台账执行
- [整章修订与文风校准](references/整章修订与文风校准.md)：改成稿、修局部措辞或校准作者文风时按需读
- [连载诊断与网文技法](references/连载诊断与网文技法.md)：有连载反馈、网文专项需求或多卷管理任务时按需读
- [命名与术语模块](novel-terms/SKILL.md)：起名、改名及术语一致性检查时按需读
- `samples/`：示例文本
- `corpus/`、`语料与阈值表.md`：复算用语料及统计口径
- `measure.py`、`recalc.py`：词频测量与语料重算脚本
- `wordcount.py`：纯文字字数与目标达标检查
- `checks/format_lint.py`：章节交付前标点、引号与文件格式预检
- `style_audit.py`：本书文风基线与跨章漂移审计
- `platform_profiles/`：平台规则与验证状态
- `references/对白与场景检查.md`：对白比例、场景四件套、视角与信息释放的自检参考
- `references/伏笔埋设与回收.md`：伏笔分类、埋设/推进/回收检查表与样例
- `EVIDENCE.md`：规则取舍记录
- `NOTICE.md`：第三方来源与许可边界
- `LICENSE`：MIT License

示例与复算语料由本项目制作，使用或公开发布时请自行核对适用的内容标识要求。完整许可说明见 [NOTICE.md](NOTICE.md)。
