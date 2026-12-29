# 最小调用示例（`examples/`）

> **重要声明**：本目录中的 `example_case.json` 与 `example_result.json` 为**最小调用示例**，由自建合成验证案例 `bench/cases/V01` 实际运行 `scripts/repro_kit.py` 与本 Skill 工作流生成，仅用于展示接口、命令与完整输出结构，**绝不冒充平台正式测试案例答案**。

## 1. 一键复跑最小示例（仅需 Python 3 标准库）

在仓库根目录下依次执行：

```bash
# 1) 探查输入目录、生成环境快照、解析候选脚本 AST/Diff 并建立早期诚实骨架
python3 -B scripts/repro_kit.py inspect \
  --input-dir bench/cases/V01 \
  --work-dir /tmp/repro_demo/work \
  --output-dir /tmp/repro_demo/output

# 2) 确定性运行包内两份候选数值方法并留存带 SHA-256 的原始日志
python3 -B scripts/repro_kit.py run-candidate \
  --id candidate_a \
  --cmd "python3 -B bench/cases/V01/materials/candidate_a.py" \
  --cwd /tmp/repro_demo/work \
  --log-dir /tmp/repro_demo/output/logs

python3 -B scripts/repro_kit.py run-candidate \
  --id candidate_b \
  --cmd "python3 -B bench/cases/V01/materials/candidate_b.py" \
  --cwd /tmp/repro_demo/work \
  --log-dir /tmp/repro_demo/output/logs

# 3) 对示例输出执行十项门控严格校验
python3 -B scripts/validate_repro_output.py \
  --result examples/example_result.json \
  --case examples/example_case.json \
  --strict
```

## 2. 示例文件说明

- `example_case.json`：输入契约示例（含事前约定容差 `tolerances`、`output_contract` 及故意植入的错误领域标签 `"天体物理流体力学"` 用于测试防标签误导能力）。
- `example_result.json`：实际验算落盘产物（顶部含 `example_notice` 示例标识，完整包含 `scope_boundary`、`missing_materials`、`parameter_alignment`、`candidate_runs`、`tolerance_comparisons`、`discrepancy_attributions`、`uncertainty` 与 `change_records`）。
