"""
评估指标计算模块
计算任务成功度、准确性、效率、意图理解等指标
"""
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import re


@dataclass
class MetricsResult:
    """指标计算结果"""
    # 任务成功度
    success_rate: float  # 0-1
    completion_status: str  # success, partial, failure, timeout

    # 准确性
    intent_match_score: float  # 0-100
    tool_selection_accuracy: float  # 0-1
    parameter_accuracy: float  # 0-1
    output_quality_score: float  # 0-100

    # 效率
    execution_time: int  # milliseconds
    tool_call_count: int
    redundant_operations: int
    response_time: int  # milliseconds

    # 可靠性
    error_count: int
    retry_count: int

    # 综合评分
    overall_score: float  # 0-100

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "successRate": self.success_rate,
            "completionStatus": self.completion_status,
            "intentMatchScore": self.intent_match_score,
            "toolSelectionAccuracy": self.tool_selection_accuracy,
            "parameterAccuracy": self.parameter_accuracy,
            "outputQualityScore": self.output_quality_score,
            "executionTime": self.execution_time,
            "toolCallCount": self.tool_call_count,
            "redundantOperations": self.redundant_operations,
            "responseTime": self.response_time,
            "errorCount": self.error_count,
            "retryCount": self.retry_count,
            "overallScore": self.overall_score
        }


class MetricsCalculator:
    """指标计算器"""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or {
            "success": 0.3,
            "accuracy": 0.3,
            "efficiency": 0.2,
            "reliability": 0.2
        }

    def calculate_metrics(
        self,
        execution_result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> MetricsResult:
        """计算完整的评估指标"""
        # 1. 任务成功度
        success_rate, completion_status = self._calculate_success_rate(
            execution_result, test_case
        )

        # 2. 准确性指标
        intent_match = self._calculate_intent_match(execution_result, test_case)
        tool_accuracy = self._calculate_tool_selection_accuracy(execution_result, test_case)
        param_accuracy = self._calculate_parameter_accuracy(execution_result, test_case)
        output_quality = self._calculate_output_quality(execution_result, test_case)

        # 3. 效率指标
        exec_time = execution_result.get("duration", 0)
        tool_count = len(execution_result.get("toolCalls", []))
        redundant = self._count_redundant_operations(execution_result, test_case)
        response_time = execution_result.get("responseTime", 0)

        # 4. 可靠性指标
        error_count = len(execution_result.get("errors", []))
        retry_count = execution_result.get("retryCount", 0)

        # 5. 计算综合评分
        overall = self._calculate_overall_score(
            success_rate, intent_match, tool_accuracy,
            exec_time, test_case, error_count
        )

        return MetricsResult(
            success_rate=success_rate,
            completion_status=completion_status,
            intent_match_score=intent_match,
            tool_selection_accuracy=tool_accuracy,
            parameter_accuracy=param_accuracy,
            output_quality_score=output_quality,
            execution_time=exec_time,
            tool_call_count=tool_count,
            redundant_operations=redundant,
            response_time=response_time,
            error_count=error_count,
            retry_count=retry_count,
            overall_score=overall
        )

    def _calculate_success_rate(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> tuple[float, str]:
        """计算任务成功率"""
        status = result.get("status", "failure")

        if status == "success":
            return 1.0, "success"
        elif status == "partial":
            return 0.5, "partial"
        elif status == "timeout":
            return 0.0, "timeout"
        else:
            return 0.0, "failure"

    def _calculate_intent_match(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> float:
        """计算意图匹配度"""
        expected_workflow = test_case.get("expected_workflow", [])
        actual_workflow = result.get("actualWorkflow", [])

        if not expected_workflow:
            return 100.0

        # 计算action序列匹配度
        expected_actions = [step.get("action") for step in expected_workflow]
        actual_actions = [step.get("action") for step in actual_workflow]

        similarity = self._sequence_similarity(expected_actions, actual_actions)
        return similarity * 100

    def _sequence_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """计算序列相似度（基于最长公共子序列）"""
        if not seq1 or not seq2:
            return 0.0

        m, n = len(seq1), len(seq2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i-1] == seq2[j-1]:
                    dp[i][j] = dp[i-1][j-1] + 1
                else:
                    dp[i][j] = max(dp[i-1][j], dp[i][j-1])

        lcs_length = dp[m][n]
        return lcs_length / max(m, n)

    def _calculate_tool_selection_accuracy(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> float:
        """计算工具选择准确率"""
        expected_tools = set(
            step.get("action") for step in test_case.get("expected_workflow", [])
        )
        actual_tools = set(
            call.get("name", "").replace("_", "").lower()
            for call in result.get("toolCalls", [])
        )

        if not expected_tools:
            return 1.0

        correct_tools = len(expected_tools & actual_tools)
        return correct_tools / len(expected_tools)

    def _calculate_parameter_accuracy(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> float:
        """计算参数准确性"""
        expected_workflow = test_case.get("expected_workflow", [])
        actual_workflow = result.get("actualWorkflow", [])

        if not expected_workflow:
            return 1.0

        correct_params = 0
        total_params = 0

        for expected_step in expected_workflow:
            expected_params = expected_step.get("params", {})
            action = expected_step.get("action")

            actual_step = next(
                (s for s in actual_workflow if s.get("action") == action),
                None
            )

            if actual_step:
                actual_params = actual_step.get("params", {})

                for key, expected_value in expected_params.items():
                    total_params += 1
                    actual_value = actual_params.get(key)

                    if self._params_match(expected_value, actual_value):
                        correct_params += 1

        return correct_params / total_params if total_params > 0 else 1.0

    def _params_match(self, expected: Any, actual: Any) -> bool:
        """检查参数是否匹配"""
        if expected == actual:
            return True

        if isinstance(expected, str) and isinstance(actual, str):
            return expected.lower() in actual.lower() or actual.lower() in expected.lower()

        return False

    def _calculate_output_quality(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> float:
        """计算输出质量"""
        validation_rules = test_case.get("validation_rules", [])
        output = result.get("output", {})

        if not validation_rules:
            return 100.0

        passed_rules = 0

        for rule in validation_rules:
            rule_type = rule.get("type")
            field = rule.get("field")
            value = self._get_nested_value(output, field)

            if rule_type == "contains":
                expected = rule.get("value")
                if expected and value and str(expected) in str(value):
                    passed_rules += 1

            elif rule_type == "regex":
                pattern = rule.get("pattern")
                if pattern and value and re.search(pattern, str(value)):
                    passed_rules += 1

            elif rule_type == "equals":
                expected = rule.get("value")
                if expected == value:
                    passed_rules += 1

            elif rule_type == "exists":
                if value is not None:
                    passed_rules += 1

        return (passed_rules / len(validation_rules)) * 100

    def _get_nested_value(self, obj: Dict, path: str) -> Any:
        """获取嵌套字典的值"""
        keys = path.split(".")
        current = obj

        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
            else:
                return None

        return current

    def _count_redundant_operations(
        self,
        result: Dict[str, Any],
        test_case: Dict[str, Any]
    ) -> int:
        """统计冗余操作次数"""
        expected_max = test_case.get("expected_outcome", {}).get("maxToolCalls", 999)
        actual_count = len(result.get("toolCalls", []))

        if actual_count > expected_max:
            return actual_count - expected_max

        return 0

    def _calculate_overall_score(
        self,
        success_rate: float,
        intent_match: float,
        tool_accuracy: float,
        exec_time: int,
        test_case: Dict[str, Any],
        error_count: int
    ) -> float:
        """计算综合评分"""
        # 成功度得分
        success_score = success_rate * 100

        # 准确性得分
        accuracy_score = (intent_match + tool_accuracy * 100) / 2

        # 效率得分
        max_duration = test_case.get("expected_outcome", {}).get("maxDuration", 60000)
        if exec_time <= max_duration:
            efficiency_score = 100 - (exec_time / max_duration) * 30
        else:
            efficiency_score = 70 - min((exec_time - max_duration) / 1000, 50)

        # 可靠性得分
        reliability_score = max(100 - error_count * 20, 0)

        # 加权计算
        overall = (
            success_score * self.weights["success"] +
            accuracy_score * self.weights["accuracy"] +
            efficiency_score * self.weights["efficiency"] +
            reliability_score * self.weights["reliability"]
        )

        return round(overall, 2)


def calculate_aggregate_metrics(results: List[MetricsResult]) -> Dict[str, Any]:
    """计算聚合指标"""
    if not results:
        return {}

    total = len(results)

    return {
        "totalTests": total,
        "averageScore": round(sum(r.overall_score for r in results) / total, 2),
        "successRate": round(sum(1 for r in results if r.completion_status == "success") / total, 2),
        "partialRate": round(sum(1 for r in results if r.completion_status == "partial") / total, 2),
        "failureRate": round(sum(1 for r in results if r.completion_status == "failure") / total, 2),
        "timeoutRate": round(sum(1 for r in results if r.completion_status == "timeout") / total, 2),
        "averageExecutionTime": round(sum(r.execution_time for r in results) / total, 2),
        "averageToolCalls": round(sum(r.tool_call_count for r in results) / total, 2),
        "totalErrors": sum(r.error_count for r in results),
        "averageIntentMatch": round(sum(r.intent_match_score for r in results) / total, 2),
        "averageToolAccuracy": round(sum(r.tool_selection_accuracy for r in results) / total, 2),
        "dimensionScores": {
            "successRate": round(sum(r.success_rate for r in results) / total * 100, 2),
            "accuracy": round(sum(r.intent_match_score for r in results) / total, 2),
            "efficiency": round(100 - (sum(r.execution_time for r in results) / total / 1000), 2),
            "reliability": round(sum(100 - r.error_count * 20 for r in results) / total, 2)
        }
    }
