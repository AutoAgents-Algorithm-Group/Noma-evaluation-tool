# Noma 评估工具架构文档

## 📋 目录
1. [系统架构概览](#系统架构概览)
2. [核心组件](#核心组件)
3. [自动化测试流程](#自动化测试流程)
4. [与Noma Extension的交互](#与noma-extension的交互)
5. [数据流](#数据流)
6. [技术实现细节](#技术实现细节)

---

## 系统架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│                    Noma 评估工具架构                             │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐         ┌──────────────────┐
│   Web Dashboard  │◄───────►│   Evaluation API │
│   (Frontend)     │  HTTP   │   (FastAPI)      │
│   Port: 3001     │         │   Port: 5001     │
└──────────────────┘         └──────────────────┘
                                      │
                                      │ HTTP/REST
                                      ▼
┌──────────────────────────────────────────────────────────────┐
│              Evaluation Engine (评估引擎)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Test Suite   │  │  Executor   │  │   Metrics    │      │
│  │ (测试用例)   │─►│  (执行器)   │─►│  (指标计算)  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                 │                    │             │
│         │                 │                    │             │
│         └─────────────────┴────────────────────┘             │
│                            │                                  │
│                            ▼                                  │
│                   ┌──────────────┐                           │
│                   │   Storage    │                           │
│                   │  (结果存储)  │                           │
│                   └──────────────┘                           │
└──────────────────────────────────────────────────────────────┘
                                      │
                                      │ HTTP POST
                                      │ /api/chat
                                      ▼
┌──────────────────────────────────────────────────────────────┐
│            Noma Extension Backend (主项目后端)                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  FastAPI     │  │  NomaAgent   │  │ Chrome Tools │      │
│  │  Server      │─►│  (AI Agent)  │─►│  (浏览器工具)│      │
│  │  Port: 8000  │  └──────────────┘  └──────────────┘      │
│  └──────────────┘         │                    │             │
│                           │                    │             │
│                           └────────────────────┘             │
│                                    │                         │
│                                    ▼                         │
│                          ┌──────────────┐                    │
│                          │ Chrome Ext   │                    │
│                          │ (浏览器扩展) │                    │
│                          └──────────────┘                    │
└──────────────────────────────────────────────────────────────┘
```

---

## 核心组件

### 1. **测试用例管理 (TestSuite)**

**文件**: `backend/test_cases.py`

**职责**:
- 加载和管理测试用例（从代码和JSON文件）
- 按分类、优先级、标签过滤测试用例
- 提供测试用例的CRUD操作

**关键方法**:
```python
class TestSuite:
    def load_test_cases() -> List[TestCase]  # 加载所有测试用例
    def get_test_case(test_id: str) -> TestCase  # 获取单个测试用例
    def save_test_case(test_case: TestCase)  # 保存测试用例
```

**测试用例结构**:
```python
@dataclass
class TestCase:
    id: str                    # 测试ID
    name: str                  # 测试名称
    category: str              # 分类 (basic_operations, complex_workflow, etc.)
    description: str           # 描述
    user_intent: str           # 用户意图（发送给后端的指令）
    expected_workflow: List    # 预期工作流步骤
    expected_outcome: Dict     # 预期结果
    validation_rules: List     # 验证规则
    priority: str              # 优先级
    timeout: int              # 超时时间
    tags: List[str]            # 标签
```

---

### 2. **测试执行器 (TestExecutor)**

**文件**: `backend/executor.py`

**职责**:
- 执行单个测试用例
- 与Noma Extension后端通信
- 收集执行结果和工具调用
- 处理超时和错误

**执行流程**:
```python
async def execute_test(test_case):
    1. 生成会话ID (eval_xxxxx)
    2. 发送用户意图到后端 /api/chat
    3. 收集响应数据（工具调用、输出等）
    4. 等待执行完成
    5. 验证结果是否符合预期
    6. 清理会话
    7. 返回执行结果
```

**关键方法**:
```python
class TestExecutor:
    async def execute_test(test_case) -> Dict  # 执行单个测试
    async def _send_chat_request(message) -> Dict  # 发送请求到后端
    def _extract_workflow(response_data) -> List  # 提取工作流
    def _validate_result(result, test_case) -> bool  # 验证结果
    async def _cleanup_session()  # 清理会话
```

**与后端交互**:
```python
# 发送请求
POST {backend_url}/api/chat
{
    "message": "请打开百度首页",  # 来自test_case.user_intent
    "session_id": "eval_abc123",
    "model": "gemini-2.5-pro",
    "mode": "workflow",
    "history": []
}

# 接收响应
{
    "message": "...",
    "tool_calls": [
        {
            "name": "navigate_to_url",
            "args": {"url": "https://www.baidu.com"}
        }
    ],
    "output": {...}
}
```

---

### 3. **指标计算器 (MetricsCalculator)**

**文件**: `backend/metrics.py`

**职责**:
- 计算多维度评估指标
- 生成综合评分
- 验证结果质量

**评估维度**:

#### 3.1 任务成功度 (30%)
- `success_rate`: 0-1，基于执行状态
- `completion_status`: success/partial/failure/timeout

#### 3.2 准确性 (30%)
- `intent_match_score`: 0-100，使用LCS算法比较预期和实际工作流
- `tool_selection_accuracy`: 0-1，工具选择准确率
- `parameter_accuracy`: 0-1，参数准确性
- `output_quality_score`: 0-100，基于验证规则

#### 3.3 效率 (20%)
- `execution_time`: 执行时间（毫秒）
- `tool_call_count`: 工具调用次数
- `redundant_operations`: 冗余操作数
- `response_time`: 响应时间

#### 3.4 可靠性 (20%)
- `error_count`: 错误数量
- `retry_count`: 重试次数

**综合评分计算**:
```python
overall_score = (
    success_rate * 100 * 0.3 +      # 成功度权重30%
    accuracy_score * 0.3 +          # 准确性权重30%
    efficiency_score * 0.2 +        # 效率权重20%
    reliability_score * 0.2          # 可靠性权重20%
)
```

---

### 4. **数据存储 (ResultStorage)**

**文件**: `backend/storage.py`

**职责**:
- 保存测试结果到JSON文件
- 管理历史记录
- 生成摘要数据

**存储结构**:
```
results/
├── result_20250112_143000.json  # 详细结果
├── result_20250112_150000.json
└── summary.json                 # 最新摘要
```

---

### 5. **API服务 (FastAPI)**

**文件**: `backend/api.py`

**职责**:
- 提供RESTful API接口
- 处理测试执行请求
- 支持SSE流式响应
- 管理CORS

**主要接口**:

| 接口 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/evaluate/test-cases` | GET | 获取所有测试用例 |
| `/api/evaluate/test-cases` | POST | 创建测试用例 |
| `/api/evaluate/test-cases/{id}` | DELETE | 删除测试用例 |
| `/api/evaluate/run` | POST | 运行测试（同步） |
| `/api/evaluate/run/stream` | POST | 运行测试（SSE流式） |
| `/api/evaluate/results/{id}` | GET | 获取执行结果 |
| `/api/evaluate/history` | GET | 获取历史记录 |
| `/api/evaluate/summary` | GET | 获取最新摘要 |

---

## 自动化测试流程

### 完整测试执行流程

```
1. 用户触发测试
   │
   ├─► 通过Web看板点击"运行所有测试"
   └─► 或通过API POST /api/evaluate/run
   
2. API接收请求
   │
   ├─► 加载测试用例 (TestSuite.load_test_cases)
   ├─► 筛选测试用例 (按ID/分类/优先级)
   └─► 准备执行
   
3. 批量执行测试
   │
   ├─► 对每个测试用例:
   │   ├─► TestExecutor.execute_test()
   │   │   ├─► 生成会话ID
   │   │   ├─► POST /api/chat 到Noma后端
   │   │   ├─► 收集响应数据
   │   │   ├─► 等待执行完成
   │   │   ├─► 验证结果
   │   │   └─► 清理会话
   │   │
   │   └─► 计算指标 (MetricsCalculator.calculate_metrics)
   │       ├─► 任务成功度
   │       ├─► 准确性评分
   │       ├─► 效率指标
   │       └─► 可靠性评分
   │
   └─► 计算聚合指标 (calculate_aggregate_metrics)
   
4. 保存结果
   │
   ├─► 保存详细结果 (Storage.save_result)
   ├─► 更新摘要 (Storage.update_summary)
   └─► 返回执行ID和摘要
   
5. 前端更新
   │
   └─► 刷新看板数据
       ├─► 更新指标卡片
       ├─► 更新图表
       └─► 更新历史记录
```

### SSE流式执行流程

```
1. 前端发起SSE请求
   POST /api/evaluate/run/stream
   
2. 后端开始流式响应
   │
   ├─► 发送 start 事件
   │   {"type": "start", "executionId": "...", "total": 20}
   │
   ├─► 对每个测试用例:
   │   ├─► 发送 test_start 事件
   │   │   {"type": "test_start", "testId": "...", "index": 1}
   │   │
   │   ├─► 执行测试
   │   │
   │   ├─► 发送 test_complete 事件
   │   │   {"type": "test_complete", "testId": "...", "result": {...}}
   │   │
   │   └─► 或发送 test_error 事件
   │       {"type": "test_error", "testId": "...", "error": "..."}
   │
   └─► 发送 complete 事件
       {"type": "complete", "executionId": "...", "summary": {...}}
```

---

## 与Noma Extension的交互

### 1. 连接配置

**配置文件**: `config/config.yaml`
```yaml
noma_backend_url: "http://localhost:8000"  # Noma后端地址
```

### 2. 通信协议

#### 2.1 发送测试请求

**端点**: `POST {noma_backend_url}/api/chat`

**请求格式**:
```json
{
    "message": "请打开百度首页",           // 来自test_case.user_intent
    "session_id": "eval_abc123def456",     // 评估工具生成的会话ID
    "model": "gemini-2.5-pro",             // 使用的AI模型
    "mode": "workflow",                    // 工作流模式
    "history": []                          // 对话历史（评估时为空）
}
```

#### 2.2 接收响应

**响应格式**:
```json
{
    "message": "我已经打开了百度首页",
    "tool_calls": [
        {
            "name": "navigate_to_url",
            "args": {
                "url": "https://www.baidu.com"
            }
        }
    ],
    "output": {
        "url": "https://www.baidu.com",
        "title": "百度一下，你就知道"
    },
    "session_id": "eval_abc123def456"
}
```

#### 2.3 工具调用映射

评估工具将Noma后端的工具名映射到标准action:

```python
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
```

### 3. 会话管理

**创建会话**:
- 每个测试用例执行时生成唯一的会话ID
- 格式: `eval_{uuid}`

**清理会话**:
- 测试完成后调用 `DELETE /api/session/{session_id}`
- 确保资源释放

### 4. 错误处理

**超时处理**:
- 如果测试执行超过 `timeout` 时间，标记为 `timeout` 状态

**HTTP错误**:
- 捕获 `httpx.HTTPStatusError` 和 `httpx.RequestError`
- 记录错误信息到结果中

**后端不可用**:
- 连接失败时，测试标记为 `failure` 状态
- 记录错误信息

---

## 数据流

### 测试执行数据流

```
测试用例 (TestCase)
    │
    ├─► user_intent: "请打开百度首页"
    │
    ▼
TestExecutor.execute_test()
    │
    ├─► 生成 session_id: "eval_abc123"
    │
    ▼
POST /api/chat → Noma Backend
    │
    ├─► NomaAgent 处理意图
    ├─► 调用 Chrome Tools
    ├─► 执行浏览器操作
    │
    ▼
响应数据
    │
    ├─► tool_calls: [{name: "navigate_to_url", args: {...}}]
    ├─► output: {url: "...", title: "..."}
    │
    ▼
提取工作流
    │
    ├─► actualWorkflow: [{action: "navigate", params: {...}}]
    │
    ▼
验证结果
    │
    ├─► 比较 expected_workflow vs actualWorkflow
    ├─► 检查工具调用数量
    ├─► 检查执行时间
    │
    ▼
计算指标
    │
    ├─► MetricsCalculator.calculate_metrics()
    ├─► 成功度、准确性、效率、可靠性
    │
    ▼
保存结果
    │
    ├─► Storage.save_result()
    ├─► JSON文件: result_{execution_id}.json
    │
    ▼
返回结果
    │
    └─► 执行结果字典
```

### 指标计算数据流

```
执行结果 (execution_result)
    │
    ├─► status: "success" | "partial" | "failure" | "timeout"
    ├─► toolCalls: [...]
    ├─► actualWorkflow: [...]
    ├─► duration: 1234
    ├─► errors: []
    │
    ▼
MetricsCalculator
    │
    ├─► _calculate_success_rate()
    │   └─► success_rate: 1.0, completion_status: "success"
    │
    ├─► _calculate_intent_match()
    │   └─► 使用LCS算法比较预期和实际工作流
    │   └─► intent_match_score: 85.0
    │
    ├─► _calculate_tool_selection_accuracy()
    │   └─► tool_selection_accuracy: 0.9
    │
    ├─► _calculate_parameter_accuracy()
    │   └─► parameter_accuracy: 0.95
    │
    ├─► _calculate_output_quality()
    │   └─► 基于validation_rules验证
    │   └─► output_quality_score: 90.0
    │
    ├─► _count_redundant_operations()
    │   └─► redundant_operations: 0
    │
    └─► _calculate_overall_score()
        └─► overall_score: 92.5
        │
        ▼
MetricsResult
    └─► 包含所有计算出的指标
```

---

## 技术实现细节

### 1. 异步执行

**使用 asyncio 和 httpx**:
```python
async def execute_test(test_case):
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        return response.json()
```

**优势**:
- 非阻塞IO操作
- 支持并发执行（未来可扩展）
- 更好的性能

### 2. 会话隔离

**每个测试用例使用独立会话**:
- 避免测试之间的状态污染
- 支持并行执行（未来）
- 便于调试和追踪

### 3. 结果验证

**多维度验证**:
1. **工具调用数量**: 检查是否在预期范围内
2. **执行时间**: 检查是否超过最大时长
3. **工作流匹配**: 使用LCS算法比较预期和实际
4. **错误检查**: 确保没有错误发生

### 4. 错误恢复

**错误处理策略**:
- 捕获所有异常
- 记录详细错误信息
- 继续执行后续测试
- 生成错误报告

### 5. 配置管理

**YAML配置文件**:
- 后端URL配置
- 超时设置
- 评估权重
- 告警阈值

---

## 总结

### 核心特点

1. **独立部署**: 评估工具独立于主项目，通过HTTP API交互
2. **自动化**: 完全自动化的测试执行和评估
3. **多维度**: 从成功度、准确性、效率、可靠性四个维度评估
4. **实时反馈**: 支持SSE流式响应，实时显示测试进度
5. **可扩展**: 易于添加新的测试用例和评估指标

### 工作流程

1. **准备阶段**: 加载测试用例，配置连接
2. **执行阶段**: 发送用户意图到Noma后端，收集执行结果
3. **评估阶段**: 计算多维度指标，生成综合评分
4. **存储阶段**: 保存结果到文件系统
5. **展示阶段**: 通过Web看板可视化展示

### 与主项目的关系

- **评估工具**: 独立的测试和评估系统
- **Noma Extension**: 被测试的目标系统
- **交互方式**: HTTP REST API
- **数据流向**: 评估工具 → Noma后端 → Chrome扩展 → 浏览器

---

**文档版本**: 1.0  
**最后更新**: 2025-01-12

