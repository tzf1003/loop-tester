#!/usr/bin/env python3
"""Initialize persistent state for a continuous testing loop without overwriting history."""

from __future__ import annotations

import argparse
from pathlib import Path


TEMPLATES = {
    "TEST_PLAN.md": """# 测试计划

## 目标与范围

## 授权与安全边界

## 环境与启动方式

## 测试地图

## 风险排序

## 当前轮次计划
""",
    "PROGRESS.md": """# 测试进度

- 当前轮次：1
- 累计测试数量：0
- 累计发现问题数量：0
- 最后更新时间：待更新

## 轮次摘要
""",
    "CURRENT_STATE.md": """# 当前状态

- 当前轮次：1
- 当前阶段：初始化
- 当前模块：待选择
- 当前测试用例：待设计
- 本轮已完成数量：0
- 累计测试数量：0
- 累计发现问题数量：0
- 当前阻塞项：无
- 下一步动作：建立测试地图并选择首个测试批次
- 最后更新时间：待更新
""",
    "COVERAGE.md": """# 覆盖率

| 模块 | 正常功能 | 输入边界 | 异常恢复 | 组合竞态 | 权限隔离 | 稳定性 | 最近测试 | 证据与缺口 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
""",
    "FINDINGS.md": """# 问题索引

| 编号 | 标题 | 严重程度 | 模块 | 状态 | 证据 |
| --- | --- | --- | --- | --- | --- |
""",
    "TEST_HISTORY.md": """# 测试历史

| 时间 | 轮次 | 批次 | 模块 | 版本/环境 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- | --- |
""",
    "REGRESSION_QUEUE.md": """# 回归队列

| 问题编号 | 优先级 | 触发条件 | 最近结果 | 下次动作 |
| --- | --- | --- | --- | --- |
""",
    "BLOCKED_ITEMS.md": """# 阻塞项

| 编号 | 测试项 | 阻塞原因 | 已尝试恢复 | 解除条件 | 下次复查 |
| --- | --- | --- | --- | --- | --- |
""",
}

DIRECTORIES = ("screenshots", "evidence", "findings")


def initialize(project_root: Path) -> tuple[list[Path], list[Path]]:
    state_root = project_root.resolve() / ".testing-loop"
    state_root.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []
    existing: list[Path] = []

    for directory in DIRECTORIES:
        path = state_root / directory
        if path.exists():
            existing.append(path)
        else:
            path.mkdir()
            created.append(path)

    for filename, content in TEMPLATES.items():
        path = state_root / filename
        if path.exists():
            existing.append(path)
        else:
            path.write_text(content, encoding="utf-8")
            created.append(path)

    return created, existing


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create missing .testing-loop state files without overwriting history."
    )
    parser.add_argument(
        "project_root",
        nargs="?",
        default=".",
        type=Path,
        help="Project root that should contain .testing-loop (default: current directory).",
    )
    args = parser.parse_args()

    if not args.project_root.exists() or not args.project_root.is_dir():
        parser.error(f"project root is not a directory: {args.project_root}")

    created, existing = initialize(args.project_root)
    print(f"Created {len(created)} item(s); preserved {len(existing)} existing item(s).")
    for path in created:
        print(f"created: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
