"""
运行评估测试的主脚本
"""
import argparse
import sys
import os
import json
from datetime import datetime
from pathlib import Path

# 添加模块路径
sys.path.insert(0, os.path.dirname(__file__))

from loguru import logger
from test_cases import TestSuite
from executor import execute_tests_sync
from metrics import MetricsCalculator, calculate_aggregate_metrics
from storage import ResultStorage
from report import ReportGenerator

# 配置日志
logger.add("../logs/evaluation.log", rotation="10 MB", retention="7 days")


def load_config():
    """加载配置"""
    config_path = Path(__file__).parent.parent / "config" / "config.yaml"
    if config_path.exists():
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return {}


def main():
    parser = argparse.ArgumentParser(description="Noma Extension 评估工具")
    parser.add_argument("--all", action="store_true", help="运行所有测试")
    parser.add_argument("--test-id", type=str, help="运行指定ID的测试")
    parser.add_argument("--category", type=str, help="运行指定分类的测试")
    parser.add_argument("--priority", type=str, help="运行指定优先级的测试")
    parser.add_argument("--list", action="store_true", help="列出所有测试用例")
    parser.add_argument("--backend-url", type=str, help="后端URL", default="http://localhost:8000")
    parser.add_argument("--timeout", type=int, help="超时时间(ms)", default=60000)
    parser.add_argument("--output", type=str, help="输出目录", default="../results")

    args = parser.parse_args()

    # 加载配置
    config = load_config()
    backend_url = args.backend_url or config.get("noma_backend_url", "http://localhost:8000")
    timeout = args.timeout or config.get("execution", {}).get("timeout", 60000)

    # 加载测试用例
    test_suite = TestSuite()
    test_suite.load_test_cases()

    if args.list:
        # 列出所有测试用例
        print("\n可用测试用例:")
        print("=" * 80)
        for i, case in enumerate(test_suite.test_cases, 1):
            print(f"{i}. [{case.id}] {case.name}")
            print(f"   分类: {case.category} | 优先级: {case.priority} | 标签: {', '.join(case.tags)}")
            print(f"   描述: {case.description}")
            print()
        return

    # 选择要运行的测试用例
    test_cases_to_run = []

    if args.all:
        test_cases_to_run = test_suite.test_cases
        logger.info("运行所有测试用例")
    elif args.test_id:
        case = test_suite.get_test_case(args.test_id)
        if case:
            test_cases_to_run = [case]
            logger.info(f"运行单个测试: {args.test_id}")
        else:
            logger.error(f"未找到测试用例: {args.test_id}")
            return
    elif args.category:
        test_cases_to_run = test_suite.get_test_cases_by_category(args.category)
        logger.info(f"运行分类测试: {args.category}")
    elif args.priority:
        test_cases_to_run = test_suite.get_test_cases_by_priority(args.priority)
        logger.info(f"运行优先级测试: {args.priority}")
    else:
        print("请指定要运行的测试: --all, --test-id, --category, 或 --priority")
        print("使用 --help 查看帮助")
        return

    if not test_cases_to_run:
        logger.warning("没有找到符合条件的测试用例")
        return

    print(f"\n将运行 {len(test_cases_to_run)} 个测试用例")
    print(f"后端URL: {backend_url}")
    print(f"超时时间: {timeout}ms")
    print("=" * 80)

    # 执行测试
    test_cases_dict = [case.to_dict() for case in test_cases_to_run]
    execution_results = execute_tests_sync(
        test_cases_dict,
        backend_url=backend_url,
        timeout=timeout,
        delay=1000
    )

    # 计算指标
    calculator = MetricsCalculator()
    metrics_results = []

    for exec_result, test_case in zip(execution_results, test_cases_dict):
        metrics = calculator.calculate_metrics(exec_result, test_case)
        metrics_results.append(metrics)

        # 显示单个测试结果
        status_icon = "✓" if exec_result["status"] == "success" else "✗"
        print(f"{status_icon} {test_case['id']}: {metrics.overall_score:.1f}分 "
              f"({exec_result['duration']}ms)")

    # 计算聚合指标
    aggregate = calculate_aggregate_metrics(metrics_results)

    print("\n" + "=" * 80)
    print("评估摘要:")
    print(f"总测试数: {aggregate['totalTests']}")
    print(f"成功率: {aggregate['successRate'] * 100:.1f}%")
    print(f"平均评分: {aggregate['averageScore']:.1f}")
    print(f"平均执行时间: {aggregate['averageExecutionTime']:.0f}ms")
    print(f"总错误数: {aggregate['totalErrors']}")
    print("\n维度评分:")
    for dim, score in aggregate['dimensionScores'].items():
        print(f"  {dim}: {score:.1f}")

    # 保存结果
    storage = ResultStorage(args.output)
    execution_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 保存完整结果
    full_result = {
        "executionId": execution_id,
        "timestamp": datetime.now().isoformat(),
        "config": {
            "backend_url": backend_url,
            "timeout": timeout
        },
        "testCases": test_cases_dict,
        "executionResults": execution_results,
        "metrics": [m.to_dict() for m in metrics_results],
        "aggregate": aggregate
    }

    result_path = storage.save_result(execution_id, full_result)
    print(f"\n结果已保存到: {result_path}")

    # 生成报告
    report_gen = ReportGenerator(args.output)
    html_report = report_gen.generate_html_report(full_result)
    print(f"HTML报告: {html_report}")

    # 更新摘要
    storage.update_summary(aggregate, execution_id)

    print("\n评估完成!")


if __name__ == "__main__":
    main()
