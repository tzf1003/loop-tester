# Loop Tester

`loop-tester` 是一个面向 Codex 的持续自主测试 Skill。它把一次性测试清单扩展为可恢复、可递进、带证据链的长期测试活动，持续执行手动测试、探索性测试、异常与边界测试、回归测试和稳定性测试，直到用户明确停止。

## 主要能力

- 跨轮次保存测试计划、当前状态、覆盖率、历史、发现、回归队列和阻塞项。
- 根据代码变化、风险、覆盖缺口和历史问题动态选择下一批测试。
- 通过 UI、API、CLI、日志和持久化数据进行交叉验证。
- 为每个问题分配稳定编号并关联截图、日志、请求响应和数据证据。
- 在崩溃、服务退出、浏览器断开或局部阻塞后恢复测试。
- 防止机械重复、失控忙等、越权测试和不可恢复的破坏性操作。

## 安装

将仓库克隆到 Codex Skills 目录：

```bash
git clone https://github.com/tzf1003/loop-tester.git ~/.codex/skills/loop-tester
```

然后在请求中调用：

```text
使用 $loop-tester 持续测试当前应用，保存证据和进度，直到我明确停止。
```

## 目录

```text
loop-tester/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── evidence-and-triage.md
│   ├── state-contract.md
│   └── test-catalog.md
└── scripts/
    ├── create_finding.py
    ├── init_testing_loop.py
    └── validate_testing_loop.py
```

## 状态工具

初始化项目的持久测试状态：

```bash
python3 scripts/init_testing_loop.py /path/to/project
```

创建问题记录：

```bash
python3 scripts/create_finding.py /path/to/project \
  --title "问题标题" \
  --module "模块名称" \
  --severity Medium
```

校验状态目录及跨文件一致性：

```bash
python3 scripts/validate_testing_loop.py /path/to/project
```

初始化脚本不会覆盖既有历史；问题创建支持并发安全编号；校验脚本会检查状态结构、类型、时间戳、证据链接、批次关联、问题索引、阻塞条件和统计一致性。
