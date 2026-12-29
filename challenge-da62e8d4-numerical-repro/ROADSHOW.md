# 5 分钟线上路演讲稿与现场演示手册（`ROADSHOW.md`）

> 面向玻尔 AI 产品挑战赛「优秀作品奖（1,000 元）」线上路演 · 作品：`numerical-method-repro-auditor`（论文数值方法的运行与验算，`challenge-da62e8d4`）

---

## 一、为什么这个作品真正“好用”（评委最关心的产品价值）

科研人员和课题组复现论文代码时，最怕的不是“代码报错跑不通”，而是**“代码不报错、跑出来的数字看着还挺像，结果写进自己论文才发现参数用成了库默认值、归一化泄漏了测试集，或者两个 bug 刚好正负抵消”**。

目前全平台在这道题上 546 次提交无人超过 75 分，核心痛点就在于通用大模型习惯“跑出数字差不多就宣布复现成功”，既不留可重算的日志哈希，也分不清“合成小试验验算通过”与“原论文全量复现”的边界。

我们把这套严谨科研验算流程做成了**零第三方强依赖、一条命令启动**的 `numerical-method-repro-auditor` Skill。

---

## 二、5 分钟路演逐段讲稿

### 1. 真实痛点切入（0:00 – 0:50）
- 「各位评委老师好！今天展示的是我们针对**论文数值方法运行与验算**开发的复用型 Skill `numerical-method-repro-auditor`。在科研复现里有两个最隐蔽的坑：第一，**数字接近不代表复现成功**——耦合正则写错了、动量系数改小了，误差一抵消可能刚好落在容差里；第二，**局部合成试验通过不代表全量基准（比如 120 个 PMLB 数据集）复现完成**。我们的工具专门用来把这件事查清、跑实、留痕。」

### 2. 四步核心工具链设计（0:50 – 2:10）
展示 `scripts/repro_kit.py` + `scripts/validate_repro_output.py` 的四个硬核抓手：
1. **一键探查（`inspect`）**：1 秒扫完输入目录文件 SHA-256、采集运行环境科学包快照、自适应 6 种后端按页提取论文 PDF（支持扫描件 OCR 回退），并用 **Python AST 语法树**直接抽出两份候选代码的全部函数默认参数、随机种子和代码 Diff，同时立刻落盘诚实的 `partial` 骨架防止长任务超时；
2. **确定性双候选实跑（`run-candidate`）**：锁死 `PYTHONHASHSEED` 与单线程数，把两份候选方法的完整命令行、退出码、`stdout/stderr` 日志及 SHA-256 全部归档，杜绝大模型“心算编日志”；
3. **事前容差精确算术 + 参数来源四分类（`compare-metrics`）**：把所有参数强制区分为*论文明确给出 / 代码默认值推断 / 试验配置设定 / 原文漏报*四类，按事前容差算准绝对/相对偏差；
4. **十项门控防越界自检（`validate_repro_output.py`）**：专门设置**防越界防火墙**，拦截任何把合成试验夸大为原作者代码或全量 PMLB 复现的表述，并强制区分“有代码+原文铁证的可解释偏差”与“缺少原文依据的 `insufficient_evidence`”。

### 3. 现场 60 秒实操演示（2:10 – 3:30）
现场跑最具戏剧性的 **`V03-PSEUDO-REPRO`（识破误差抵消伪复现）**：
- 论文要求解耦权重衰减（Eq. 6，$\beta=0.90$），目标值 `0.2236 ± 0.008`；
- 现场运行 `candidate_a.py`：输出 **`0.224608`**——偏差仅 `0.001`，完全落在 `±0.008` 容差内！普通工具当场就会判它复现成功；
- 运行我们的 `repro_kit.py inspect` 与 Skill 验算：AST 和 Diff 当场抓出 `candidate_a.py` 偷偷用了**耦合 $L_2$ 动量 + 非论文参数 $\beta=0.563$**，两个错误刚好正负抵消！而真正忠实实现 Eq. 6 的 `candidate_b.py` 跑出 `0.391471`，超容差的原因是论文附录漏报了初始化方差 $\sigma_0$，工具诚实输出 `insufficient_evidence` 并生成一目了然的 Markdown 审计报告。

### 4. 量化实测与同模型 A/B 增益（3:30 – 4:25）
- **三类数值基准（ML 岭回归泄漏 / PDE 显式失稳与诺伊曼边界 / 优化器误差抵消伪复现）**：十项严格门控 **`30 / 30`（100%）** 通过，科学判定 **`11 / 11`（100%）** 命中，且完全免疫错误领域标签误导；
- **同 `flash` 模型隔离 A/B 对照**：
  - Baseline 组只产出 **3 个裸 JSON**（0 原始日志、0 哈希、0 环境快照、自创混乱状态码），可复核门控仅过 **`9 / 30`（30%）**；
  - 加载本 Skill 后，单案平均仅需 **`~50 秒`、5 轮模型请求**，自动交付 **33 份**带 SHA-256 的日志、CSV 容差表、环境快照与复现报告，可复核门控跃升至 **`30 / 30`（100%）**。

### 5. 收尾总结（4:25 – 5:00）
- 「科研复现需要的不是一段漂亮的总结话术，而是**换一个人按记录重跑能拿到一模一样的数字，且绝不越出材料边界半步**。`numerical-method-repro-auditor` 把这套科研纪律变成了开箱即用的工具。」

---

## 三、路演现场复制即跑命令

```bash
# 1. 现场演示 V03：一键提取双候选 AST 参数与代码差异（当场看到 coupled L2 vs decoupled SGDW 与 beta=0.563 vs 0.90）
python3 -B scripts/repro_kit.py inspect \
  --input-dir bench/cases/V03 \
  --work-dir /tmp/demo_v03/work \
  --output-dir /tmp/demo_v03/out

# 2. 现场确定性实跑两份候选优化器并留存带 SHA-256 的日志
python3 -B scripts/repro_kit.py run-candidate --id candidate_a --cmd "python3 -B bench/cases/V03/materials/candidate_a.py" --cwd /tmp/demo_v03/work --log-dir /tmp/demo_v03/out/logs
python3 -B scripts/repro_kit.py run-candidate --id candidate_b --cmd "python3 -B bench/cases/V03/materials/candidate_b.py" --cwd /tmp/demo_v03/work --log-dir /tmp/demo_v03/out/logs

# 3. 展示已生成的完整归因报告与 30/30 十项门控全绿成绩单
python3 -B bench/score_bench.py --cases bench/cases --outputs runs
```

---

## 四、评委预期提问与回答要点

1. **Q：平时读真实论文没有预先整理好的 Markdown，直接丢一篇 PDF 和一个代码目录进来能用吗？**
   - **A**：完全可以。`repro_kit.py inspect` 内置了 6 种 PDF 提取后端（`pymupdf`、`pypdf`、`pdfplumber`、`pdfminer.six`、`pypdfium2`、`pdftotext`）加上扫描件 `pdftoppm + tesseract` OCR 回退，自动输出带 `[Page N]` 页码定位的全文供 Agent 逐条对齐代码行号。
2. **Q：为什么你们特别强调“不能把合成试验说成全量 PMLB 复现”？**
   - **A**：在真实科研审稿与复现验证中，用 200 行合成数据跑通方程，只能证明“局部数值实现无误（Code Verification）”，不能证明原作者在 120 个真实数据集上的预处理、缺失值填补和泛化结论全部成立。显式保留 `missing_materials` 和 `scope_boundary` 是科学严谨性的底线。
3. **Q：如果两个候选方法都不是 Python 写的（比如 C++ 或 R 脚本）怎么办？**
   - **A**：`run-candidate`、`compare-metrics`、`render-report` 和 10 项门控校验对任何可执行命令完全通用（不限语言）；只是 `inspect` 阶段的 AST 语法树提取会平滑退化为源码文件哈希清点与文本 Diff。
