"""
测试用例管理模块
"""
import json
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict, field


@dataclass
class TestCase:
    """测试用例数据结构"""
    id: str
    name: str
    category: str
    description: str
    user_intent: str
    expected_workflow: List[Dict[str, Any]]
    expected_outcome: Dict[str, Any]
    validation_rules: List[Dict[str, Any]]
    priority: str = "medium"
    timeout: int = 60000
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestCase':
        """从字典创建测试用例"""
        return cls(**data)


class TestSuite:
    """测试套件管理器"""

    def __init__(self, test_cases_dir: str = "../test_cases"):
        self.test_cases_dir = test_cases_dir
        self.test_cases: List[TestCase] = []
        self._ensure_test_dir()

    def _ensure_test_dir(self):
        """确保测试用例目录存在"""
        if not os.path.exists(self.test_cases_dir):
            os.makedirs(self.test_cases_dir)

    def load_test_cases(self) -> List[TestCase]:
        """加载所有测试用例"""
        self.test_cases = []

        # 加载默认测试用例
        default_cases = self._create_default_test_cases()
        for case in default_cases:
            self.test_cases.append(case)

        # 加载文件中的测试用例
        if os.path.exists(self.test_cases_dir):
            for root, dirs, files in os.walk(self.test_cases_dir):
                for filename in files:
                    if filename.endswith('.json'):
                        filepath = os.path.join(root, filename)
                        try:
                            with open(filepath, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for case_data in data:
                                        self.test_cases.append(TestCase.from_dict(case_data))
                                else:
                                    self.test_cases.append(TestCase.from_dict(data))
                        except Exception as e:
                            print(f"Error loading test case from {filepath}: {e}")

        return self.test_cases

    def get_test_case(self, test_id: str) -> Optional[TestCase]:
        """根据ID获取测试用例"""
        return next((case for case in self.test_cases if case.id == test_id), None)

    def get_test_cases_by_category(self, category: str) -> List[TestCase]:
        """根据分类获取测试用例"""
        return [case for case in self.test_cases if case.category == category]

    def get_test_cases_by_priority(self, priority: str) -> List[TestCase]:
        """根据优先级获取测试用例"""
        return [case for case in self.test_cases if case.priority == priority]

    def save_test_case(self, test_case: TestCase):
        """保存测试用例到文件"""
        category_dir = os.path.join(self.test_cases_dir, test_case.category)
        os.makedirs(category_dir, exist_ok=True)

        filename = f"{test_case.id}.json"
        filepath = os.path.join(category_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(test_case.to_dict(), f, indent=2, ensure_ascii=False)

    def _create_default_test_cases(self) -> List[TestCase]:
        """创建默认测试用例"""
        return [
            # ========== 基础操作类 ==========
            TestCase(
                id="test_001",
                name="简单网页导航",
                category="basic_operations",
                description="测试基本的网页导航功能",
                user_intent="请打开百度首页",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 1,
                    "maxToolCalls": 2,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.title", "value": "百度"},
                ],
                tags=["navigation", "basic"]
            ),

            TestCase(
                id="test_002",
                name="搜索表单填写",
                category="basic_operations",
                description="测试搜索框填写和提交",
                user_intent="在百度搜索'人工智能'",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "人工智能"}},
                    {"action": "click", "params": {"selector": "#su"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.content", "value": "人工智能"}
                ],
                tags=["search", "form", "basic"]
            ),

            TestCase(
                id="test_004",
                name="页面元素点击",
                category="basic_operations",
                description="测试点击页面上的链接或按钮",
                user_intent="打开GitHub首页并点击登录按钮",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://github.com"}},
                    {"action": "click", "params": {"selector": "a[href='/login']"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 12000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "login"}
                ],
                tags=["click", "navigation", "basic"]
            ),

            TestCase(
                id="test_005",
                name="页面内容提取",
                category="basic_operations",
                description="测试从页面提取文本内容",
                user_intent="打开百度首页并获取页面标题",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "extract", "params": {"selector": "title"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["extract", "content", "basic"]
            ),

            TestCase(
                id="test_006",
                name="页面滚动",
                category="basic_operations",
                description="测试页面滚动操作",
                user_intent="打开一个长页面并向下滚动",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com"}},
                    {"action": "scroll", "params": {"direction": "down", "pixels": 500}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 8000
                },
                validation_rules=[],
                tags=["scroll", "interaction", "basic"]
            ),

            # ========== 复杂工作流类 ==========
            TestCase(
                id="test_003",
                name="多步骤电商搜索",
                category="complex_workflow",
                description="模拟在电商网站搜索商品的完整流程",
                user_intent="在淘宝搜索手机并查看第一个商品",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.taobao.com"}},
                    {"action": "fill", "params": {"selector": ".search-input", "value": "手机"}},
                    {"action": "click", "params": {"selector": ".search-button"}},
                    {"action": "wait", "params": {"selector": ".item"}},
                    {"action": "extract", "params": {"selector": ".item:first-child"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 30000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["ecommerce", "complex", "search"],
                priority="high"
            ),

            TestCase(
                id="test_007",
                name="多表单填写流程",
                category="complex_workflow",
                description="测试填写多个表单字段的复杂流程",
                user_intent="打开一个表单页面，填写姓名、邮箱和电话，然后提交",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/form"}},
                    {"action": "fill", "params": {"selector": "#name", "value": "张三"}},
                    {"action": "fill", "params": {"selector": "#email", "value": "test@example.com"}},
                    {"action": "fill", "params": {"selector": "#phone", "value": "13800138000"}},
                    {"action": "click", "params": {"selector": "#submit"}},
                    {"action": "wait", "params": {"selector": ".success-message"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 6,
                    "maxToolCalls": 10,
                    "maxDuration": 25000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["form", "multi-step", "complex"]
            ),

            TestCase(
                id="test_008",
                name="多标签页操作",
                category="complex_workflow",
                description="测试打开多个标签页并进行操作",
                user_intent="打开百度，然后在新标签页打开GitHub",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "navigate", "params": {"url": "https://github.com", "new_tab": True}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["tabs", "multi-page", "complex"]
            ),

            TestCase(
                id="test_009",
                name="条件等待操作",
                category="complex_workflow",
                description="测试等待页面元素出现后再操作",
                user_intent="打开一个动态加载的页面，等待内容加载完成后提取信息",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/dynamic"}},
                    {"action": "wait", "params": {"selector": ".content-loaded", "timeout": 10000}},
                    {"action": "extract", "params": {"selector": ".main-content"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["wait", "async", "complex"]
            ),

            TestCase(
                id="test_010",
                name="多步骤信息收集",
                category="complex_workflow",
                description="测试从多个页面收集信息",
                user_intent="打开百度搜索Python，然后打开第一个搜索结果，提取页面标题",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "click", "params": {"selector": ".result:first-child a"}},
                    {"action": "wait", "params": {"selector": "body"}},
                    {"action": "extract", "params": {"selector": "title"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 7,
                    "maxToolCalls": 12,
                    "maxDuration": 35000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["multi-page", "extract", "complex"],
                priority="high"
            ),

            # ========== 错误处理类 ==========
            TestCase(
                id="test_011",
                name="无效URL处理",
                category="error_handling",
                description="测试访问无效URL时的错误处理",
                user_intent="打开一个不存在的网页",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.invalid-domain-12345.com"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 1,
                    "maxToolCalls": 2,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["error", "navigation", "handling"]
            ),

            TestCase(
                id="test_012",
                name="元素不存在处理",
                category="error_handling",
                description="测试点击不存在的元素时的错误处理",
                user_intent="打开百度首页，点击一个不存在的按钮",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "click", "params": {"selector": "#non-existent-button"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 12000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["error", "element", "handling"]
            ),

            TestCase(
                id="test_013",
                name="超时处理",
                category="error_handling",
                description="测试操作超时时的错误处理",
                user_intent="等待一个永远不会出现的元素",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "wait", "params": {"selector": "#never-appears", "timeout": 5000}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["timeout", "error", "handling"]
            ),

            TestCase(
                id="test_014",
                name="表单验证错误",
                category="error_handling",
                description="测试提交无效表单时的错误处理",
                user_intent="打开一个表单，不填写必填字段直接提交",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/form"}},
                    {"action": "click", "params": {"selector": "#submit"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["form", "validation", "error"]
            ),

            # ========== 意图理解类 ==========
            TestCase(
                id="test_015",
                name="模糊意图理解",
                category="intent_understanding",
                description="测试理解模糊的用户意图",
                user_intent="我想看看新闻",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://news.baidu.com"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 1,
                    "maxToolCalls": 3,
                    "maxDuration": 12000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "news"}
                ],
                tags=["intent", "fuzzy", "understanding"]
            ),

            TestCase(
                id="test_016",
                name="多步骤意图理解",
                category="intent_understanding",
                description="测试理解包含多个步骤的复杂意图",
                user_intent="帮我找一下Python的教程，然后告诉我第一个教程的标题",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python教程"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "extract", "params": {"selector": ".result:first-child h3"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "multi-step", "understanding"]
            ),

            TestCase(
                id="test_017",
                name="上下文意图理解",
                category="intent_understanding",
                description="测试理解需要上下文信息的意图",
                user_intent="打开刚才搜索的结果页面",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "test"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "click", "params": {"selector": ".result:first-child a"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 7,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "context", "understanding"]
            ),

            TestCase(
                id="test_018",
                name="自然语言指令理解",
                category="intent_understanding",
                description="测试理解自然语言形式的指令",
                user_intent="能不能帮我打开GitHub，我想看看有什么开源项目",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://github.com"}},
                    {"action": "extract", "params": {"selector": ".repo-list"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "github"}
                ],
                tags=["intent", "natural-language", "understanding"]
            ),

            TestCase(
                id="test_019",
                name="隐含意图推断",
                category="intent_understanding",
                description="测试推断用户的隐含意图",
                user_intent="我想学编程",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "编程教程"}},
                    {"action": "click", "params": {"selector": "#su"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.content", "value": "编程"}
                ],
                tags=["intent", "inference", "understanding"]
            ),

            TestCase(
                id="test_020",
                name="多目标意图理解",
                category="intent_understanding",
                description="测试理解包含多个目标的意图",
                user_intent="打开百度，搜索Python和JavaScript的区别，然后告诉我结果",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python和JavaScript的区别"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "extract", "params": {"selector": ".result"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "multi-goal", "understanding"],
                priority="high"
            ),

            # ========== 更多基础操作测试 ==========
            TestCase(
                id="test_021",
                name="多标签页切换",
                category="basic_operations",
                description="测试打开多个标签页并切换",
                user_intent="打开百度，然后在新标签页打开GitHub，再切换回第一个标签",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "navigate", "params": {"url": "https://github.com", "new_tab": True}},
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "baidu"}
                ],
                tags=["tabs", "navigation", "basic"]
            ),

            TestCase(
                id="test_022",
                name="表单下拉选择",
                category="basic_operations",
                description="测试选择下拉框选项",
                user_intent="打开一个包含下拉框的页面，选择第一个选项",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/form"}},
                    {"action": "click", "params": {"selector": "select"}},
                    {"action": "click", "params": {"selector": "select option:first-child"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 12000
                },
                validation_rules=[],
                tags=["form", "select", "basic"]
            ),

            TestCase(
                id="test_023",
                name="页面刷新",
                category="basic_operations",
                description="测试页面刷新操作",
                user_intent="打开百度首页，然后刷新页面",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "navigate", "params": {"url": "https://www.baidu.com", "reload": True}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "baidu"}
                ],
                tags=["refresh", "navigation", "basic"]
            ),

            TestCase(
                id="test_024",
                name="元素悬停",
                category="basic_operations",
                description="测试鼠标悬停操作",
                user_intent="打开一个页面，将鼠标悬停在某个按钮上",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com"}},
                    {"action": "hover", "params": {"selector": ".hover-button"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 8000
                },
                validation_rules=[],
                tags=["hover", "interaction", "basic"]
            ),

            TestCase(
                id="test_025",
                name="获取页面URL",
                category="basic_operations",
                description="测试获取当前页面URL",
                user_intent="打开百度首页，然后告诉我当前页面的URL",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "get_info", "params": {}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 3,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "baidu"}
                ],
                tags=["info", "extract", "basic"]
            ),

            # ========== 更多复杂工作流测试 ==========
            TestCase(
                id="test_026",
                name="登录流程模拟",
                category="complex_workflow",
                description="模拟完整的登录流程",
                user_intent="打开登录页面，输入用户名和密码，然后点击登录按钮",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/login"}},
                    {"action": "fill", "params": {"selector": "#username", "value": "testuser"}},
                    {"action": "fill", "params": {"selector": "#password", "value": "testpass"}},
                    {"action": "click", "params": {"selector": "#login-button"}},
                    {"action": "wait", "params": {"selector": ".dashboard"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["login", "form", "complex"]
            ),

            TestCase(
                id="test_027",
                name="多步骤数据提取",
                category="complex_workflow",
                description="从多个页面提取数据",
                user_intent="打开百度搜索Python，然后打开前三个搜索结果，提取每个页面的标题",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "click", "params": {"selector": ".result:nth-child(1) a"}},
                    {"action": "extract", "params": {"selector": "title"}},
                    {"action": "navigate", "params": {"url": "back"}},
                    {"action": "click", "params": {"selector": ".result:nth-child(2) a"}},
                    {"action": "extract", "params": {"selector": "title"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 9,
                    "maxToolCalls": 15,
                    "maxDuration": 40000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["multi-page", "extract", "complex"],
                priority="high"
            ),

            TestCase(
                id="test_028",
                name="文件上传模拟",
                category="complex_workflow",
                description="模拟文件上传操作",
                user_intent="打开一个文件上传页面，选择一个文件并上传",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/upload"}},
                    {"action": "fill", "params": {"selector": "input[type='file']", "value": "/path/to/file"}},
                    {"action": "click", "params": {"selector": "#upload-button"}},
                    {"action": "wait", "params": {"selector": ".success-message"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 4,
                    "maxToolCalls": 6,
                    "maxDuration": 25000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["upload", "file", "complex"]
            ),

            TestCase(
                id="test_029",
                name="购物车操作流程",
                category="complex_workflow",
                description="模拟电商购物车操作",
                user_intent="打开电商网站，搜索商品，添加到购物车，然后查看购物车",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/shop"}},
                    {"action": "fill", "params": {"selector": ".search-input", "value": "商品"}},
                    {"action": "click", "params": {"selector": ".search-button"}},
                    {"action": "wait", "params": {"selector": ".product-item"}},
                    {"action": "click", "params": {"selector": ".product-item:first-child .add-to-cart"}},
                    {"action": "click", "params": {"selector": ".cart-icon"}},
                    {"action": "wait", "params": {"selector": ".cart-items"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 7,
                    "maxToolCalls": 12,
                    "maxDuration": 35000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["ecommerce", "cart", "complex"],
                priority="high"
            ),

            TestCase(
                id="test_030",
                name="动态内容交互",
                category="complex_workflow",
                description="测试与动态加载内容的交互",
                user_intent="打开一个动态加载的页面，等待内容加载，然后点击第一个动态元素",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/dynamic"}},
                    {"action": "wait", "params": {"selector": ".dynamic-content", "timeout": 10000}},
                    {"action": "click", "params": {"selector": ".dynamic-content:first-child"}},
                    {"action": "wait", "params": {"selector": ".result"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 4,
                    "maxToolCalls": 6,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["dynamic", "async", "complex"]
            ),

            # ========== 更多错误处理测试 ==========
            TestCase(
                id="test_031",
                name="网络超时处理",
                category="error_handling",
                description="测试网络请求超时的处理",
                user_intent="访问一个响应很慢的网站",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.slow-website.com"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 1,
                    "maxToolCalls": 2,
                    "maxDuration": 30000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["timeout", "network", "error"]
            ),

            TestCase(
                id="test_032",
                name="权限拒绝处理",
                category="error_handling",
                description="测试访问受限资源的错误处理",
                user_intent="访问一个需要登录才能查看的页面",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/protected"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 1,
                    "maxToolCalls": 3,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["permission", "error", "handling"]
            ),

            TestCase(
                id="test_033",
                name="表单提交错误",
                category="error_handling",
                description="测试提交无效表单时的错误处理",
                user_intent="打开一个表单，输入无效数据并提交",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.example.com/form"}},
                    {"action": "fill", "params": {"selector": "#email", "value": "invalid-email"}},
                    {"action": "click", "params": {"selector": "#submit"}}
                ],
                expected_outcome={
                    "success": False,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 12000
                },
                validation_rules=[
                    {"type": "exists", "field": "errors", "value": None}
                ],
                tags=["form", "validation", "error"]
            ),

            # ========== 更多意图理解测试 ==========
            TestCase(
                id="test_034",
                name="口语化指令理解",
                category="intent_understanding",
                description="测试理解口语化的用户指令",
                user_intent="帮我看看百度上有什么新闻",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://news.baidu.com"}},
                    {"action": "extract", "params": {"selector": ".news-list"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "news"}
                ],
                tags=["intent", "colloquial", "understanding"]
            ),

            TestCase(
                id="test_035",
                name="疑问句意图理解",
                category="intent_understanding",
                description="测试理解疑问句形式的意图",
                user_intent="你能帮我打开GitHub吗？",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://github.com"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 1,
                    "maxToolCalls": 2,
                    "maxDuration": 10000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "github"}
                ],
                tags=["intent", "question", "understanding"]
            ),

            TestCase(
                id="test_036",
                name="省略主语的指令理解",
                category="intent_understanding",
                description="测试理解省略主语的指令",
                user_intent="搜索一下机器学习的最新进展",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "机器学习的最新进展"}},
                    {"action": "click", "params": {"selector": "#su"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.content", "value": "机器学习"}
                ],
                tags=["intent", "ellipsis", "understanding"]
            ),

            TestCase(
                id="test_037",
                name="复合指令理解",
                category="intent_understanding",
                description="测试理解包含多个动作的复合指令",
                user_intent="先打开百度，搜索Python教程，然后打开第一个结果",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python教程"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "click", "params": {"selector": ".result:first-child a"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "compound", "understanding"]
            ),

            TestCase(
                id="test_038",
                name="时间相关意图理解",
                category="intent_understanding",
                description="测试理解包含时间概念的意图",
                user_intent="查看今天的新闻",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://news.baidu.com"}},
                    {"action": "extract", "params": {"selector": ".today-news"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 2,
                    "maxToolCalls": 4,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "contains", "field": "output.url", "value": "news"}
                ],
                tags=["intent", "temporal", "understanding"]
            ),

            TestCase(
                id="test_039",
                name="比较类意图理解",
                category="intent_understanding",
                description="测试理解比较类的意图",
                user_intent="帮我比较一下Python和Java的区别",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "fill", "params": {"selector": "#kw", "value": "Python和Java的区别"}},
                    {"action": "click", "params": {"selector": "#su"}},
                    {"action": "wait", "params": {"selector": ".result"}},
                    {"action": "extract", "params": {"selector": ".result"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 5,
                    "maxToolCalls": 8,
                    "maxDuration": 20000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "comparison", "understanding"]
            ),

            TestCase(
                id="test_040",
                name="条件指令理解",
                category="intent_understanding",
                description="测试理解条件语句形式的指令",
                user_intent="如果页面加载完成，就提取标题",
                expected_workflow=[
                    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
                    {"action": "wait", "params": {"selector": "body"}},
                    {"action": "extract", "params": {"selector": "title"}}
                ],
                expected_outcome={
                    "success": True,
                    "minToolCalls": 3,
                    "maxToolCalls": 5,
                    "maxDuration": 15000
                },
                validation_rules=[
                    {"type": "exists", "field": "output", "value": None}
                ],
                tags=["intent", "conditional", "understanding"]
            ),
        ]
