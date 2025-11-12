# 🚀 快速启动指南

## 5分钟上手 Noma 评估工具

### 第一步：安装依赖

```bash
cd noma-evaluation-tool
make install
```

或者手动安装：

```bash
pip3 install -r requirements.txt
```

### 第二步：配置后端地址

编辑 `config/config.yaml`，设置你的 Noma Extension 后端地址：

```yaml
noma_backend_url: "http://localhost:8000"  # 改为你的后端地址
```

### 第三步：运行第一个测试

```bash
# 列出所有可用测试
make list-tests

# 运行单个测试
make test-single TEST_ID=test_001

# 或直接运行
python backend/run_evaluation.py --test-id test_001
```

### 第四步：查看结果

测试完成后，查看生成的HTML报告：

```bash
# 在results目录找到最新的HTML文件
open results/report_*.html
```

## 完整评估流程

### 1. 运行所有测试

```bash
make evaluate
```

这会：
- ✅ 运行所有测试用例
- ✅ 计算各项指标
- ✅ 生成详细报告
- ✅ 自动打开报告

### 2. 启动可视化看板

**终端1 - 启动后端API:**
```bash
make start-api
```

**终端2 - 打开前端看板:**
```bash
# 使用Python简单HTTP服务器
cd frontend
python3 -m http.server 3001
```

然后访问: **http://localhost:3001**

### 3. 通过看板运行测试

在看板页面点击 "▶️ 运行所有测试" 按钮，等待测试完成后自动刷新数据。

## 自定义测试用例

### 创建测试用例

1. 在 `test_cases/custom/` 目录创建JSON文件：

```json
{
  "id": "my_test_001",
  "name": "我的测试",
  "category": "basic_operations",
  "description": "测试描述",
  "user_intent": "请打开百度并搜索天气",
  "expected_workflow": [
    {"action": "navigate", "params": {"url": "https://www.baidu.com"}},
    {"action": "fill", "params": {"selector": "#kw", "value": "天气"}},
    {"action": "click", "params": {"selector": "#su"}}
  ],
  "expected_outcome": {
    "success": true,
    "maxDuration": 15000
  },
  "validation_rules": [
    {"type": "contains", "field": "output.content", "value": "天气"}
  ]
}
```

2. 运行你的测试：

```bash
python backend/run_evaluation.py --test-id my_test_001
```

## 测试分类

按分类运行测试：

```bash
# 基础操作测试
make test-basic

# 复杂工作流测试
make test-complex

# 错误处理测试
make test-error

# 意图理解测试
make test-intent
```

## 常见问题

### Q: 连接后端失败怎么办？

A: 检查以下几点：
1. Noma Extension 后端是否正在运行
2. `config/config.yaml` 中的URL是否正确
3. 防火墙是否阻止连接

```bash
# 测试后端连接
curl http://localhost:8000/health
```

### Q: 测试超时怎么办？

A: 增加超时时间：

```bash
python backend/run_evaluation.py --test-id test_001 --timeout 120000
```

或修改 `config/config.yaml`:

```yaml
execution:
  timeout: 120000  # 120秒
```

### Q: 如何查看详细日志？

A: 日志文件位于 `logs/evaluation.log`

```bash
tail -f logs/evaluation.log
```

### Q: 如何清理旧结果？

A: 使用清理命令：

```bash
make clean-results
```

## 下一步

- 📖 阅读完整文档：`README.md`
- 🎯 查看测试用例定义：`backend/test_cases.py`
- 📊 探索评估指标：`backend/metrics.py`
- 🎨 自定义看板：`frontend/index.html`

## 实用命令速查

| 命令 | 说明 |
|------|------|
| `make help` | 显示所有命令 |
| `make test-all` | 运行所有测试 |
| `make evaluate` | 完整评估+报告 |
| `make start-api` | 启动API服务 |
| `make show-report` | 查看最新报告 |
| `make clean` | 清理临时文件 |
| `make status` | 查看系统状态 |

## 集成到主项目

在主项目的 Makefile 中添加：

```makefile
evaluate:
	@cd noma-evaluation-tool && make evaluate

test-workflow:
	@cd noma-evaluation-tool && make test-all
```

然后就可以在主项目目录运行：

```bash
make evaluate
```

---

**需要帮助？** 查看 `README.md` 或提交 Issue

**开始评估吧！** 🎉
