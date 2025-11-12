"""
评估工具API服务
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, AsyncIterator, Dict, Any
import uvicorn
import yaml
import json
from pathlib import Path

from test_cases import TestSuite, TestCase
from executor import execute_tests_sync, TestExecutor
from metrics import MetricsCalculator, calculate_aggregate_metrics
from storage import ResultStorage

app = FastAPI(title="Noma Evaluation API", version="1.0.0")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 加载配置
config_path = Path(__file__).parent.parent / "config" / "config.yaml"
if config_path.exists():
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
else:
    config = {}

# 初始化组件
test_suite = TestSuite(test_cases_dir=str(Path(__file__).parent.parent / "test_cases"))
storage = ResultStorage(results_dir=Path(__file__).parent.parent / "results")


class RunTestRequest(BaseModel):
    """运行测试请求"""
    test_ids: Optional[List[str]] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    run_all: bool = False


class CreateTestCaseRequest(BaseModel):
    """创建测试用例请求"""
    id: str
    name: str
    category: str
    description: str
    user_intent: str
    expected_workflow: List[Dict[str, Any]]
    expected_outcome: Dict[str, Any]
    validation_rules: List[Dict[str, Any]] = []
    priority: str = "medium"
    timeout: int = 60000
    tags: List[str] = []


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "noma-evaluation-api"}


@app.get("/api/evaluate/test-cases")
async def get_test_cases():
    """获取所有测试用例"""
    test_suite.load_test_cases()
    return {
        "test_cases": [case.to_dict() for case in test_suite.test_cases],
        "total": len(test_suite.test_cases)
    }


@app.get("/api/evaluate/test-cases/{test_id}")
async def get_test_case(test_id: str):
    """获取单个测试用例"""
    test_suite.load_test_cases()
    case = test_suite.get_test_case(test_id)

    if not case:
        raise HTTPException(status_code=404, detail="Test case not found")

    return case.to_dict()


@app.post("/api/evaluate/run")
async def run_tests(request: RunTestRequest):
    """运行测试（同步版本，保持向后兼容）"""
    test_suite.load_test_cases()

    # 选择测试用例
    test_cases_to_run = []

    if request.run_all:
        test_cases_to_run = test_suite.test_cases
    elif request.test_ids:
        for test_id in request.test_ids:
            case = test_suite.get_test_case(test_id)
            if case:
                test_cases_to_run.append(case)
    elif request.category:
        test_cases_to_run = test_suite.get_test_cases_by_category(request.category)
    elif request.priority:
        test_cases_to_run = test_suite.get_test_cases_by_priority(request.priority)
    else:
        raise HTTPException(status_code=400, detail="No test selection criteria provided")

    if not test_cases_to_run:
        raise HTTPException(status_code=404, detail="No matching test cases found")

    # 执行测试
    backend_url = config.get("noma_backend_url", "http://localhost:8000")
    timeout = config.get("execution", {}).get("timeout", 60000)

    test_cases_dict = [case.to_dict() for case in test_cases_to_run]
    execution_results = execute_tests_sync(
        test_cases_dict,
        backend_url=backend_url,
        timeout=timeout
    )

    # 计算指标
    calculator = MetricsCalculator()
    metrics_results = []

    for exec_result, test_case in zip(execution_results, test_cases_dict):
        metrics = calculator.calculate_metrics(exec_result, test_case)
        metrics_results.append(metrics)

    # 计算聚合指标
    aggregate = calculate_aggregate_metrics(metrics_results)

    # 保存结果
    from datetime import datetime
    execution_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    full_result = {
        "executionId": execution_id,
        "timestamp": datetime.now().isoformat(),
        "testCases": test_cases_dict,
        "executionResults": execution_results,
        "metrics": [m.to_dict() for m in metrics_results],
        "aggregate": aggregate
    }

    storage.save_result(execution_id, full_result)
    storage.update_summary(aggregate, execution_id)

    return {
        "executionId": execution_id,
        "summary": aggregate,
        "total_tests": len(test_cases_to_run)
    }


@app.post("/api/evaluate/run/stream")
async def run_tests_stream(request: RunTestRequest):
    """运行测试（SSE流式版本）"""
    test_suite.load_test_cases()

    # 选择测试用例
    test_cases_to_run = []

    if request.run_all:
        test_cases_to_run = test_suite.test_cases
    elif request.test_ids:
        for test_id in request.test_ids:
            case = test_suite.get_test_case(test_id)
            if case:
                test_cases_to_run.append(case)
    elif request.category:
        test_cases_to_run = test_suite.get_test_cases_by_category(request.category)
    elif request.priority:
        test_cases_to_run = test_suite.get_test_cases_by_priority(request.priority)
    else:
        raise HTTPException(status_code=400, detail="No test selection criteria provided")

    if not test_cases_to_run:
        raise HTTPException(status_code=404, detail="No matching test cases found")

    backend_url = config.get("noma_backend_url", "http://localhost:8000")
    timeout = config.get("execution", {}).get("timeout", 60000)
    test_cases_dict = [case.to_dict() for case in test_cases_to_run]

    async def stream_generator() -> AsyncIterator[str]:
        """SSE流生成器"""
        from datetime import datetime
        execution_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        calculator = MetricsCalculator()
        execution_results = []
        metrics_results = []

        # 发送开始事件
        yield f"data: {json.dumps({'type': 'start', 'executionId': execution_id, 'total': len(test_cases_to_run)})}\n\n"

        # 执行测试并流式发送进度
        for i, test_case in enumerate(test_cases_dict, 1):
            # 发送测试开始事件
            yield f"data: {json.dumps({'type': 'test_start', 'testId': test_case['id'], 'index': i, 'total': len(test_cases_dict)})}\n\n"
            
            try:
                # 执行单个测试
                executor = TestExecutor(backend_url, timeout)
                result = await executor.execute_test(test_case)
                execution_results.append(result)

                # 计算指标
                metrics = calculator.calculate_metrics(result, test_case)
                metrics_results.append(metrics)

                # 发送测试完成事件
                yield f"data: {json.dumps({'type': 'test_complete', 'testId': test_case['id'], 'index': i, 'total': len(test_cases_dict), 'result': result, 'metrics': metrics.to_dict()})}\n\n"
            except Exception as e:
                # 发送测试错误事件
                error_result = {
                    "testCaseId": test_case['id'],
                    "status": "failure",
                    "errors": [{"type": "error", "message": str(e)}]
                }
                execution_results.append(error_result)
                yield f"data: {json.dumps({'type': 'test_error', 'testId': test_case['id'], 'index': i, 'total': len(test_cases_dict), 'error': str(e)})}\n\n"

        # 计算聚合指标
        aggregate = calculate_aggregate_metrics(metrics_results)

        # 保存结果
        full_result = {
            "executionId": execution_id,
            "timestamp": datetime.now().isoformat(),
            "testCases": test_cases_dict,
            "executionResults": execution_results,
            "metrics": [m.to_dict() for m in metrics_results],
            "aggregate": aggregate
        }

        storage.save_result(execution_id, full_result)
        storage.update_summary(aggregate, execution_id)

        # 发送完成事件
        yield f"data: {json.dumps({'type': 'complete', 'executionId': execution_id, 'summary': aggregate})}\n\n"

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/api/evaluate/results/{execution_id}")
async def get_result(execution_id: str):
    """获取执行结果"""
    try:
        result = storage.load_result(execution_id)
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Result not found")


@app.get("/api/evaluate/history")
async def get_history(limit: int = 10):
    """获取历史记录"""
    results = storage.get_all_results(limit=limit)
    return {"history": results, "total": len(results)}


@app.get("/api/evaluate/summary")
async def get_summary():
    """获取最新摘要"""
    summary_path = Path(__file__).parent.parent / "results" / "summary.json"

    if not summary_path.exists():
        return {"message": "No evaluation results yet", "metrics": {}}

    with open(summary_path, 'r', encoding='utf-8') as f:
        return json.load(f)


@app.get("/api/evaluate/stats")
async def get_stats():
    """获取统计数据"""
    test_suite.load_test_cases()
    results = storage.get_all_results()

    # 按分类统计测试用例数
    category_stats = {}
    for case in test_suite.test_cases:
        cat = case.category
        category_stats[cat] = category_stats.get(cat, 0) + 1

    return {
        "total_test_cases": len(test_suite.test_cases),
        "category_breakdown": category_stats,
        "total_executions": len(results),
        "last_execution": results[0] if results else None
    }


@app.post("/api/evaluate/test-cases")
async def create_test_case(request: CreateTestCaseRequest):
    """创建新的测试用例"""
    test_suite.load_test_cases()
    
    # 检查ID是否已存在
    existing = test_suite.get_test_case(request.id)
    if existing:
        raise HTTPException(status_code=400, detail=f"Test case with ID '{request.id}' already exists")
    
    # 创建测试用例对象
    test_case = TestCase(
        id=request.id,
        name=request.name,
        category=request.category,
        description=request.description,
        user_intent=request.user_intent,
        expected_workflow=request.expected_workflow,
        expected_outcome=request.expected_outcome,
        validation_rules=request.validation_rules,
        priority=request.priority,
        timeout=request.timeout,
        tags=request.tags
    )
    
    # 保存测试用例
    test_suite.save_test_case(test_case)
    
    # 重新加载测试用例列表
    test_suite.load_test_cases()
    
    return {
        "message": "Test case created successfully",
        "test_case": test_case.to_dict()
    }


@app.delete("/api/evaluate/test-cases/{test_id}")
async def delete_test_case(test_id: str):
    """删除测试用例"""
    from pathlib import Path
    import os
    
    test_suite.load_test_cases()
    test_case = test_suite.get_test_case(test_id)
    
    if not test_case:
        raise HTTPException(status_code=404, detail="Test case not found")
    
    # 删除文件
    test_cases_dir = Path(__file__).parent.parent / "test_cases"
    category_dir = test_cases_dir / test_case.category
    filepath = category_dir / f"{test_id}.json"
    
    if filepath.exists():
        os.remove(filepath)
        test_suite.load_test_cases()
        return {"message": "Test case deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Test case file not found")


if __name__ == "__main__":
    port = config.get("api", {}).get("port", 5001)
    host = config.get("api", {}).get("host", "0.0.0.0")

    print(f"Starting Noma Evaluation API on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
