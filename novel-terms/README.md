# novel-terms

`novel-deai-skill` 的可选伴随模块，用于小说命名、术语登记、硬校验、候选辅助和跨章一致性审计。它不参与普通章节写作，也不会自动修改正文。

## 快速开始

```bash
python3 novel-terms/scripts/namer.py init \
  --world-id shichen --profile shichen --output shichen_terms.json

python3 novel-terms/scripts/namer.py adopt \
  --registry shichen_terms.json --name 石尘 --type person \
  --roots 石 尘 --gloss 主角 --source-ref 用户确认

python3 novel-terms/scripts/namer.py validate --registry shichen_terms.json
python3 novel-terms/scripts/namer.py propose \
  --registry shichen_terms.json --kind organization --count 12 --seed 7
python3 novel-terms/scripts/namer.py audit \
  --registry shichen_terms.json path/to/chapters/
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
- 内置 profile：`sino_fantasy`、`modern_urban`、`shichen`

`propose` 不调用外部模型，只组合 profile 中的词根、前缀、后缀和模板，并用同一套校验器过滤。它适合作为候选池起点，不负责语义理解或最终审美。

## 测试

```bash
python3 -m unittest discover -s novel-terms/tests -v
```

评测样例见 `evals/golden_cases.json`，人类盲评口径见 `evals/blind_rubric.md`。
