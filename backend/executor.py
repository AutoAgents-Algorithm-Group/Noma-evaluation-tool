"""
测试执行器
连接到Noma Extension后端并执行测试用例
"""
import httpx
import asyncio
import time
from typing import Dict, List, Any, Optional
from loguru import logger
from datetime import datetime


class TestExecutor:
    """测试执行器"""

    def __init__(self, backend_url: str, timeout: int = 60000):
        self.backend_url = backend_url.rstrip("/")
        self.timeout = timeout / 1000  # 转换为秒
        self.session_id = None

    async def execute_test(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行单个测试用例

        Args:
            test_case: 测试用例定义

        Returns:
            执行结果字典
        """
        test_id = test_case.get("id")
        user_intent = test_case.get("user_intent")

        logger.info(f"开始执行测试: {test_id} - {test_case.get('name')}")
        logger.debug(f"用户意图: {user_intent}")

        start_time = time.time()
        result = {
            "testCaseId": test_id,
            "status": "failure",
            "duration": 0,
            "actualWorkflow": [],
            "toolCalls": [],
            "output": {},
            "errors": [],
            "retryCount": 0
        }

        try:
            # 创建会话
            self.session_id = self._generate_session_id()

            # 发送用户意图到后端
            response_time = time.time()
            response_data = await self._send_chat_request(user_intent)
            response_time = int((time.time() - response_time) * 1000)

            # 收集执行结果
            result["responseTime"] = response_time
            result["output"] = response_data.get("output", {})
            result["toolCalls"] = response_data.get("tool_calls", [])
            result["actualWorkflow"] = self._extract_workflow(response_data)

            # 等待执行完成
            await self._wait_for_completion(test_case.get("timeout", self.timeout * 1000))

            # 验证结果
            if self._validate_result(result, test_case):
                result["status"] = "success"
            else:
                result["status"] = "partial"

        except asyncio.TimeoutError:
            logger.warning(f"测试 {test_id} 执行超时")
            result["status"] = "timeout"
            result["errors"].append({"type": "timeout", "message": "Test execution timeout"})

        except Exception as e:
            logger.error(f"测试 {test_id} 执行失败: {str(e)}")
            result["status"] = "failure"
            result["errors"].append({"type": "error", "message": str(e)})

        finally:
            # 清理会话
            if self.session_id:
                await self._cleanup_session()

        result["duration"] = int((time.time() - start_time) * 1000)
        logger.info(f"测试 {test_id} 完成: {result['status']} (耗时: {result['duration']}ms)")

        return result

    async def _send_chat_request(self, message: str) -> Dict[str, Any]:
        """发送聊天请求到后端"""
        url = f"{self.backend_url}/api/chat"

        payload = {
            "message": message,
            "session_id": self.session_id,
            "model": "gemini-2.5-pro",
            "mode": "workflow",
            "history": []
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    url,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()

            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
                raise

            except httpx.RequestError as e:
                logger.error(f"Request error: {str(e)}")
                raise

    async def _wait_for_completion(self, timeout: int):
        """等待任务完成"""
        await asyncio.sleep(timeout / 1000)

    async def _cleanup_session(self):
        """清理会话"""
        url = f"{self.backend_url}/api/session/{self.session_id}"

        async with httpx.AsyncClient() as client:
            try:
                await client.delete(url, timeout=10)
                logger.debug(f"Session {self.session_id} cleaned up")
            except Exception as e:
                logger.warning(f"Failed to cleanup session: {str(e)}")

    def _generate_session_id(self) -> str:
        """生成会话ID"""
        import uuid
        return f"eval_{uuid.uuid4().hex[:16]}"

    def _extract_workflow(self, response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从响应中提取实际执行的工作流"""
        workflow = []
        tool_calls = response_data.get("tool_calls", [])

        for tool_call in tool_calls:
            name = tool_call.get("name", "")
            args = tool_call.get("args", {})

            # 映射工具名到action
            action = self._map_tool_to_action(name)
            if action:
                workflow.append({
                    "action": action,
                    "params": args,
                    "tool_name": name
                })

        return workflow

    def _map_tool_to_action(self, tool_name: str) -> Optional[str]:
        """将工具名映射到action类型"""
        tool_map = {
            "navigate_to_url": "navigate",
            "click_element": "click",
            "fill_input": "fill",
            "get_page_content": "extract",
            "capture_screenshot": "screenshot",
            "wait_for_element": "wait",
            "scroll_page": "scroll",
            "get_page_info": "get_info"
        }
        return tool_map.get(tool_name.lower())

    def _validate_result(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """验证执行结果是否符合预期"""
        expected_outcome = test_case.get("expected_outcome", {})

        # 检查工具调用数量
        min_calls = expected_outcome.get("minToolCalls", 0)
        max_calls = expected_outcome.get("maxToolCalls", 999)
        actual_calls = len(result.get("toolCalls", []))

        if not (min_calls <= actual_calls <= max_calls):
            logger.debug(f"Tool calls out of range: {actual_calls} not in [{min_calls}, {max_calls}]")
            return False

        # 检查执行时间
        max_duration = expected_outcome.get("maxDuration", 999999)
        if result.get("duration", 0) > max_duration:
            logger.debug(f"Duration exceeded: {result['duration']} > {max_duration}")
            return False

        # 检查是否有错误
        if result.get("errors"):
            return False

        return True


class BatchExecutor:
    """批量测试执行器"""

    def __init__(self, backend_url: str, timeout: int = 60000, parallel: int = 1):
        self.backend_url = backend_url
        self.timeout = timeout
        self.parallel = parallel
        self.executor = TestExecutor(backend_url, timeout)

    async def execute_tests(
        self,
        test_cases: List[Dict[str, Any]],
        delay_between_tests: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        批量执行测试用例

        Args:
            test_cases: 测试用例列表
            delay_between_tests: 测试之间的延迟（毫秒）

        Returns:
            执行结果列表
        """
        logger.info(f"开始批量执行 {len(test_cases)} 个测试用例")

        results = []

        # 顺序执行（避免并发导致的状态混乱）
        for i, test_case in enumerate(test_cases, 1):
            logger.info(f"执行进度: {i}/{len(test_cases)}")

            executor = TestExecutor(self.backend_url, self.timeout)
            result = await executor.execute_test(test_case)
            results.append(result)

            # 测试之间的延迟
            if i < len(test_cases):
                await asyncio.sleep(delay_between_tests / 1000)

        logger.info(f"批量执行完成，成功: {sum(1 for r in results if r['status'] == 'success')}/{len(results)}")

        return results


# 同步包装器
def execute_test_sync(test_case: Dict[str, Any], backend_url: str, timeout: int = 60000) -> Dict[str, Any]:
    """同步执行单个测试"""
    executor = TestExecutor(backend_url, timeout)
    return asyncio.run(executor.execute_test(test_case))


def execute_tests_sync(
    test_cases: List[Dict[str, Any]],
    backend_url: str,
    timeout: int = 60000,
    parallel: int = 1,
    delay: int = 1000
) -> List[Dict[str, Any]]:
    """同步批量执行测试"""
    batch_executor = BatchExecutor(backend_url, timeout, parallel)
    return asyncio.run(batch_executor.execute_tests(test_cases, delay))
