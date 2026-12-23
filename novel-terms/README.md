# novel-terms

`novel-deai-skill` 的可选伴随模块，用于小说命名、术语登记、硬校验、候选辅助和跨章一致性审计。它不参与普通章节写作，也不会自动修改正文。

## 快速开始

```bash
python3 novel-terms/scripts/namer.py init \
  --world-id demo_world --profile sino_fantasy --output demo_terms.json

python3 novel-terms/scripts/namer.py adopt \
  --registry demo_terms.json --name 林远 --type person \
  --roots 林 远 --gloss 主角 --source-ref 用户确认

python3 novel-terms/scripts/namer.py validate --registry demo_terms.json
python3 novel-terms/scripts/namer.py propose \
  --registry demo_terms.json --kind organization --brief 海边城邦同盟 \
  --count 12 --seed 7 --channel mixed --max-per-root 2 --max-per-suffix 3
python3 novel-terms/scripts/namer.py audit \
  --registry demo_terms.json path/to/chapters/
```

## 命令

| 命令 | 作用 | 是否写文件 |
|---|---|---|
| `init` | 创建注册表与变更日志 | 是 |
| `adopt` | 采用一个已确认术语 | 是 |
| `validate` | 校验注册表 | 否 |
| `propose` | 生成本地确定性候选 | 否 |
| `concentration` | 检查词根和后缀集中度 | 否 |
| `audit` | 审计章节术语变体 | 否 |
| `rename` | 重命名并保留历史 | 是 |

所有命令输出 JSON。`audit` 发现已弃用变体时以非零状态码退出；近似变体只产生 warning。

## 数据与 profile

- 注册表 schema：`schemas/registry.schema.json`
- 术语 schema：`schemas/term.schema.json`
- 请求 schema：`schemas/request.schema.json`
- 风格 profile schema：`schemas/style_profile.schema.json`
- 内置 profile：`sino_fantasy`、`modern_urban`

`propose` 不调用外部模型，使用 `template`、`compound`、`brief` 三类本地通道生成候选，并用同一套校验器过滤。`brief` 会从命名简报中提取语义片段，避免只挖静态词根表；词根和后缀配额用于减少单批重复。它适合作为候选池起点，不负责最终语义理解或审美。

公开 skill 仓库不存放具体未发布项目的专名、剧情或章节样例。项目专属 profile 与注册表保存在项目自己的目录中，不要提交到公开仓库。

## 测试

```bash
python3 -m unittest discover -s novel-terms/tests -v
```

评测样例见 `evals/golden_cases.json`，人类盲评口径见 `evals/blind_rubric.md`。
