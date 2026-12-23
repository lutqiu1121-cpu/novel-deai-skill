# 小说命名与术语治理

## 0. 适用场景与底线

只在以下任务中加载本模块：为人、地点、势力、功法、物品起名；修改已确认名称；统一别名与简称；检查撞名、近似名或跨章术语漂移。普通章节写作不加载，避免命名清单干扰叙事。

底线：**术语表只能建议，不能静默改写正文。** 已由用户确认的名称默认采用，不自动改名；新名必须能说明词根、语义和风格依据。检测与脚本负责发现可验证问题，不代替作者判断“好听”。

## 1. 先锚定，再生成

开始前读取项目世界书、已有术语表和本章资料包，输出一张简短锚定卡：

- 世界与文化圈：现实中国、架空东方、现代都市、西方奇幻等；
- 命名对象：人物、地点、组织、功法、物品；
- 读者一眼要读懂什么；
- 必须保留或避免的词根、字、后缀；
- 已有同族名称与家族相似规则；
- 名称首次出现的位置和作者确认状态。

信息不足时只问会改变命名方向的问题，不让用户填一张完整设定表。用户说“高级一点”“像海边城邦”时，把它转成可检查的约束，不把形容词当最终答案。

## 2. 术语注册表

推荐使用 JSON 注册表与 JSONL 变更日志。每条术语包含：

- `id`：稳定 ID，不因改名变化；
- `world_id`：项目 ID；
- `type`：person / place / organization / technique / item / title / other；
- `canonical`：唯一规范名；
- `aliases`：作者批准的合法别称；
- `rejected_variants`：草稿出现过但不允许继续使用的变体；
- `status`：candidate / approved / deprecated；
- `culture_profile`：命名风格 profile；
- `roots`：词根及语义；
- `gloss`：一句话释义；
- `first_seen`、`source_ref`、`checksum`。

改名不覆盖历史：旧名进入别名或弃用变体，并记录原因。未批准候选不进入正式术语表。

## 3. 硬校验与软提示

### 硬规则

出现即拒绝或审计报错：

- 字符集合非法，出现异常 CJK 新字；
- 长度、结构不符合 profile；
- 规范名或 ID 重复；
- 与已有术语完全同名；
- 命中禁用字符或禁用模式；
- 简称与全称冲突；
- 缺少指定词根；
- 正文出现已弃用变体。

### 软规则

只提示，不自动否决：

- 高频套路词根、俗套后缀；
- 声调单调、读音拗口；
- 生僻字比例偏高；
- 与既有术语编辑距离过近；
- 一批候选过度集中；
- 译名腔、日式助词、现代企业代号误入古风世界；
- 名称过于直白或解释过度。

可读性优先：常见字、日常词、清楚的结构比“显得高级”更重要。修仙专名可以保留，但应能在场景中用日常语言解释。

## 4. 候选生成

不要让模型只给一个“最好的名字”。按需要选择五条通道：

1. 词根 + 构词模板；
2. 地貌、职业、历史事件转喻；
3. 音系骨架生成后选字；
4. 外来借词按设定本地化；
5. 反俗套变换：换制度后缀、换命名主体、换语言层。

每通道先生成 5–10 倍候选，再去重、校验、排序。脚本提供确定性候选和集中度警报；模型负责语义贴合、解释和改写。最终候选必须由作者选定。

本地 `propose` 只是候选池起点，不是封闭词表。它支持 `template`（模板）、`compound`（词根组合）和 `brief`（从命名简报中提取语义片段）三条通道，默认 `mixed` 混用；`--max-per-root` 与 `--max-per-suffix` 限制单批候选的集中度。若候选仍然重复或语义贴合不足，应更换通道、补充简报语义或交给写作模型改写，不能继续只挖同一份静态词根表。

## 5. 动态集中追踪

同时检查注册表与历史候选中的：

- 高频词根；
- 高频后缀；
- 最近使用过的候选；
- 同族名称的家族相似度。

静态禁词表只是种子。若一批名字集中涌向“玄、渊、夜、殇、璃”或 Elara/Elias 式簇，应换通道或换命名主体，而不是继续 banned-word 打地鼠。目标是“有控制的家族相似”，不是每个名字都离群。

## 6. 跨章一致性审计

对章节目录运行审计，输出：

- 规范名、别名、弃用变体的出现位置；
- 已弃用变体的错误使用；
- 与规范名仅一字之差的疑似变体；
- 可选的大写拉丁字母未登记候选；
- 行号与上下文。

审计只报告，不自动替换。近似变体可能是普通词或合理变体，必须人工确认。

## 7. 命令

```bash
python3 novel-terms/scripts/namer.py init --world-id demo_world --profile sino_fantasy --output demo_terms.json
python3 novel-terms/scripts/namer.py adopt --registry demo_terms.json --name 林远 --type person --roots 林 远 --gloss 主角 --source-ref 用户确认
python3 novel-terms/scripts/namer.py validate --registry demo_terms.json
python3 novel-terms/scripts/namer.py propose --registry demo_terms.json --kind organization --brief 海边城邦同盟 --count 12 --seed 7 --channel mixed --max-per-root 2 --max-per-suffix 3
python3 novel-terms/scripts/namer.py concentration --registry demo_terms.json
python3 novel-terms/scripts/namer.py audit --registry demo_terms.json path/to/chapters/
python3 novel-terms/scripts/namer.py rename --registry demo_terms.json --old 临海联盟 --new-name 临海盟约 --keep-alias --reason 统一规范名
```

`propose` 不调用外部模型，结果是可复现的本地候选。需要语义生成时，把锚定卡、profile 和候选池交给写作模型，再把结果送回 `validate`。

## 8. 评测与验收

先维护 32 个 golden cases，覆盖多音字、同音不同字、全称简称、组织、地名、功法、生僻字、改名与别名迁移，以及简报语义通道和候选多样性配额。

验收优先级：

1. 硬约束通过率接近 100%，ID/规范名冲突为 0；
2. 未登记变体率持续下降；
3. 人类盲评贴合度、新颖度、可发音、可记忆、体系一致性与总体偏好；
4. distinct-n、Self-BLEU、词根集中度只作警报，不设审美及格线。

不让同一模型“生成后给自己打分”作为最终验收。每组实验保存模型、提示版本、profile、种子、词表版本和结果哈希。

## 9. 项目 profile 与公开仓库边界

项目需要独立命名风格时，复制最近的 profile，修改词根、后缀、禁用模式与长度约束，并保存在项目自己的目录中。profile 只描述可复用规则，不写具体未发布作品的专名、剧情或章节内容。

公开 skill 仓库不存放任何具体未发布项目的术语表、章节样例或项目专属 profile。项目注册表与私有 profile 留在项目目录，避免剧透和未授权公开。
