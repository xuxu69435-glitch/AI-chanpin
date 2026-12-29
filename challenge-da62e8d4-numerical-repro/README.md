# 论文数值方法的运行与验算 (`numerical-method-repro-auditor`)

> 玻尔 AI 产品挑战赛（12 月赛：学术效率）参赛作品 · 赛题 `challenge-da62e8d4`（论文复现与方法验证）

面向科研论文复现中最易踩坑的“**参数 / 代码 / 指标验算与差异归因**”子场景：自动清点输入材料与缺失仓库/数据集、按页提取论文 PDF、静态解析两份候选数值方法的 Python AST 参数与代码差异、确定性实跑并留存带 SHA-256 的原始日志、按事前约定容差完成精确算术比对，输出**区分可解释偏差与证据不足项、严防把合成试验夸大为全量复现**的可核验报告。

## 目录结构

| 路径 | 说明 |
|---|---|
| `SKILL.md` | Agent Skill 入口（`name: numerical-method-repro-auditor`），定义四条核心铁律与 7 步标准工作流 |
| `scripts/repro_kit.py` | 零第三方强依赖核心工具链（`inspect` / `run-candidate` / `compare-metrics` / `render-report`） |
| `scripts/validate_repro_output.py` | 10 项门控自动校验脚本（契约对齐、参数溯源、双候选实跑、容差算术、防越界防火墙） |
| `resources/output-schema.md` | 自适应 `output_contract` 对齐规则与 `/app/output/result.json` 字段规范 |
| `resources/attribution-rules.md` | 参数来源四分类、伪复现（数字接近≠复现成功）识别、事前容差与二分归因准则 |
| `examples/` | 最小调用示例（`example_case.json`、`example_result.json` 及一键复跑说明） |
| `bench/` | 自建三类双候选数值方法基准（`V01–V03`）、自动评分脚本 `score_bench.py` 与 `results.md` |
| `runs/` | Skill 在 `V01–V03` 上的实际验算产物与同模型隔离 A/B 对照报告 `ab-comparison.md` |
| `SUBMISSION.md` | 赛题标准提交说明（好任务 / 好作品 / 好效果） |
| `ROADSHOW.md` | 5 分钟线上路演讲稿、现场演示命令与评委问答手册 |
| `GITHUB_URL.txt` | 公开 GitHub 作品目录链接 |

## 快速开始（仅需 Python 3.9+ 标准库）

```bash
# 1. 一键探查输入目录（环境快照 + PDF按页提取 + 候选代码AST/Diff + 早期partial骨架）
python3 -B scripts/repro_kit.py inspect --input-dir /input --work-dir /app/work --output-dir /app/output

# 2. 确定性实跑两份候选数值方法并捕获日志哈希与指标
python3 -B scripts/repro_kit.py run-candidate --id candidate_a --cmd "python3 /input/candidate_a.py" --cwd /app/work --log-dir /app/output/logs
python3 -B scripts/repro_kit.py run-candidate --id candidate_b --cmd "python3 /input/candidate_b.py" --cwd /app/work --log-dir /app/output/logs

# 3. 事前容差精确算术对比
python3 -B scripts/repro_kit.py compare-metrics --spec /app/work/metrics_spec.json --out /app/output/metric_comparison.json --csv /app/output/metric_comparison.csv

# 4. 渲染同步复现报告并执行 10 项门控自检
python3 -B scripts/repro_kit.py render-report --result /app/output/result.json --out /app/output/reproduction_report.md
python3 -B scripts/validate_repro_output.py --result /app/output/result.json --case /input/case.json --strict
```

## 依赖与维护说明

- **核心依赖**：Python 3.9+ 标准库即可完整运行全部四个子命令与十项门控校验。
- **可选增强**：当容器内预装 `pymupdf` / `pypdf` / `pdfplumber` / `pdfminer.six` / `pypdfium2` / `pdftotext`（及扫描件 `pdftoppm + tesseract`）时，`repro_kit.py inspect` 自动调用最优后端提取带 `[Page N]` 标记的论文全文。
- **许可证**：MIT License（见 `LICENSE`）。
