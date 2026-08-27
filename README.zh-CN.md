# FundRoute 中文说明

**一个离线、精确、可复算的非营利组织受限资金分配规划器。**

[English README](README.md) · [完整规格](docs/SPEC.md) ·
[差异化调研](docs/RESEARCH.md) · [故障修复](docs/REPAIR.md)

FundRoute 只解决一个入账前问题：输入已经人工确认的资金余额、用途/类别/日期限制和费用，
计算最多能有多少费用被合资格资金覆盖，并明确列出仍未覆盖的部分。

它不是只有界面的空壳。核心会先用确定性的最大流算法精确安排受限资金，再用非受限资金填补
剩余费用。每次规划都会生成 JSON、对电子表格安全的 CSV，以及完全离线、无脚本的 HTML 报告；
`verify` 会重新计算并拒绝哪怕只改动 1 分钱的结果。

> FundRoute 只提供供人工复核的规划证据。它不会解释协议、记账、转账，也不会判断会计、税务、
> 法律、资助合规或审计结论。

## 无需安装，直接试用

从 [最新 Release](https://github.com/KanadeK/fundroute/releases/latest) 下载
`fundroute-0.1.0.pyz`：

```console
python fundroute-0.1.0.pyz demo --out fundroute-demo
python fundroute-0.1.0.pyz verify fundroute-demo/scenario.json fundroute-demo/allocation.json
```

演示案例故意包含一个贪心陷阱：一笔灵活的青年项目资金既能付交通也能付物资，另一笔资金只能
付交通。简单的“见到就分”会导致物资费用落空；FundRoute 能找到覆盖全部 `15,500` 分的方案。

## 从源码运行

需要 Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)：

```console
git clone https://github.com/KanadeK/fundroute.git
cd fundroute
uv sync --locked --dev
uv run --no-sync fundroute validate examples/overlap-trap.json
uv run --no-sync fundroute plan examples/overlap-trap.json --out plan-complete
uv run --no-sync fundroute verify examples/overlap-trap.json plan-complete/allocation.json
```

下面的案例有真实的资金缺口，会保留诊断产物并以 `1` 退出：

```console
uv run --no-sync fundroute plan examples/restriction-conflict.json --out plan-conflict
```

`plan-conflict/allocation.json` 会列出未覆盖费用、容量缺口以及各项声明限制的拒绝计数。

## 命令与退出码

```text
fundroute validate CASE.json
fundroute plan CASE.json --out 新目录
fundroute verify CASE.json ALLOCATION.json
fundroute demo --out 新目录
fundroute --version
```

| 退出码 | 含义 |
| ---: | --- |
| `0` | 输入有效，或规划/复核完整且规范 |
| `1` | 输入有效但存在未覆盖费用，或规范结果复核不一致 |
| `2` | 命令用法、JSON/结构或文件系统边界错误 |

`plan` 不会覆盖已有目录。成功后生成：

- `allocation.json`：带版本、余额、诊断和输入字节摘要的机器结果；
- `allocations.csv`：已消除公式注入风险的明细；
- `report.html`：文本已转义、可直接离线打开、没有 JavaScript 的复核报告。

`demo` 还会加入 `scenario.json`，因此整个演示可独立复算。

## 输入边界

完整定义见 [v1 规格](docs/SPEC.md) 和两个[示例](examples)：

- 金额必须是正整数“分”，拒绝浮点数；
- 币种必须显式填写为三个大写字母的 ISO 4217 代码；
- 受限资金至少声明一条项目、类别、起始日期或截止日期规则；
- 对某笔费用，声明的每条规则都必须匹配；
- 重复 JSON 键/ID、无效日期、未知字段以及超过 1 MiB 的案例输入会立即失败；
- 工具没有网络请求、账户、遥测或数据上传。

## 一键验收

本地与 GitHub Actions 使用同一条发布门禁：

```console
uv run --no-sync python scripts/check.py
```

它会验证锁文件、格式、静态检查、严格类型、至少 90% 分支覆盖率、完整/缺口案例、规范复算、
wheel/sdist、独立 `.pyz`、干净环境安装以及发布资产清单。失败时按
[故障修复手册](docs/REPAIR.md)处理。

## 明确不做

FundRoute 不是总账、财务软件、银行或支付连接器，也不做 OCR、LLM 分类、协议解释或合规认证。
这些边界使它能保持离线、可解释、可复算，并忠实反映用户已经确认的事实。

架构见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)，安全边界见
[docs/SECURITY.md](docs/SECURITY.md)。项目采用 MIT 许可证。
