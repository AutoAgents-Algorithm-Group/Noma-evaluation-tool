.PHONY: help install test-all test-basic test-complex test-error test-intent evaluate start-api start-dashboard start-all show-report clean clean-results dev-api dev-dashboard unit-test lint export-csv export-excel export-pdf

# 默认目标
.DEFAULT_GOAL := help

# Python和Node命令
PYTHON := python3
PIP := pip3
NPM := npm

# 目录
BACKEND_DIR := backend
FRONTEND_DIR := frontend
RESULTS_DIR := results
TEST_CASES_DIR := test_cases
CONFIG_DIR := config

# 颜色输出
COLOR_RESET := \033[0m
COLOR_INFO := \033[36m
COLOR_SUCCESS := \033[32m
COLOR_WARNING := \033[33m

help: ## 显示帮助信息
	@echo "$(COLOR_INFO)Noma Extension 评估工具 - 可用命令:$(COLOR_RESET)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(COLOR_SUCCESS)%-20s$(COLOR_RESET) %s\n", $$1, $$2}'

install: ## 安装所有依赖
	@echo "$(COLOR_INFO)创建Python虚拟环境...$(COLOR_RESET)"
	@if [ ! -d "noma-eval-env" ]; then \
		python3 -m venv noma-eval-env; \
	fi
	@echo "$(COLOR_INFO)安装Python依赖...$(COLOR_RESET)"
	@bash -c "source noma-eval-env/bin/activate && pip install --upgrade pip && pip install -r requirements.txt"
	@echo "$(COLOR_SUCCESS)依赖安装完成！使用虚拟环境: source noma-eval-env/bin/activate$(COLOR_RESET)"
	@if [ -d "$(FRONTEND_DIR)" ]; then \
		echo "$(COLOR_INFO)安装前端依赖...$(COLOR_RESET)"; \
		cd $(FRONTEND_DIR) && $(NPM) install; \
	fi
	@echo "$(COLOR_SUCCESS)✓ 依赖安装完成$(COLOR_RESET)"

setup-dirs: ## 创建必要的目录结构
	@mkdir -p $(RESULTS_DIR)
	@mkdir -p $(TEST_CASES_DIR)/{basic,complex,error,intent,custom}
	@mkdir -p $(CONFIG_DIR)
	@mkdir -p logs
	@echo "$(COLOR_SUCCESS)✓ 目录结构创建完成$(COLOR_RESET)"

test-all: ## 运行所有测试
	@echo "$(COLOR_INFO)运行所有测试用例...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --all
	@echo "$(COLOR_SUCCESS)✓ 测试执行完成$(COLOR_RESET)"

test-basic: ## 运行基础操作测试
	@echo "$(COLOR_INFO)运行基础操作测试...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --category basic_operations

test-complex: ## 运行复杂工作流测试
	@echo "$(COLOR_INFO)运行复杂工作流测试...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --category complex_workflow

test-error: ## 运行错误处理测试
	@echo "$(COLOR_INFO)运行错误处理测试...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --category error_handling

test-intent: ## 运行意图理解测试
	@echo "$(COLOR_INFO)运行意图理解测试...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --category intent_understanding

test-single: ## 运行单个测试 (使用: make test-single TEST_ID=test_001)
	@if [ -z "$(TEST_ID)" ]; then \
		echo "$(COLOR_WARNING)请指定TEST_ID, 例如: make test-single TEST_ID=test_001$(COLOR_RESET)"; \
		exit 1; \
	fi
	@echo "$(COLOR_INFO)运行测试: $(TEST_ID)...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --test-id $(TEST_ID)

evaluate: setup-dirs ## 运行完整评估并生成报告
	@echo "$(COLOR_INFO)开始完整评估...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_evaluation.py
	@echo "$(COLOR_SUCCESS)✓ 评估完成，报告已生成$(COLOR_RESET)"
	@$(MAKE) show-report

start-api: setup-dirs ## 启动评估API服务
	@echo "$(COLOR_INFO)检查并释放端口 5001...$(COLOR_RESET)"
	@lsof -ti:5001 | xargs kill -9 2>/dev/null || true
	@sleep 1
	@echo "$(COLOR_INFO)启动评估API服务 (端口: 5001)...$(COLOR_RESET)"
	@bash -c "source noma-eval-env/bin/activate && cd $(BACKEND_DIR) && $(PYTHON) api.py"

start-dashboard: ## 启动评估看板前端
	@if [ ! -d "$(FRONTEND_DIR)" ]; then \
		echo "$(COLOR_WARNING)前端目录不存在，跳过启动$(COLOR_RESET)"; \
		exit 0; \
	fi
	@echo "$(COLOR_INFO)检查并释放端口 3001...$(COLOR_RESET)"
	@lsof -ti:3001 | xargs kill -9 2>/dev/null || true
	@sleep 1
	@echo "$(COLOR_INFO)启动评估看板 (端口: 3001)...$(COLOR_RESET)"
	@if [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		cd $(FRONTEND_DIR) && $(NPM) start; \
	else \
		echo "$(COLOR_INFO)使用Python静态服务器启动前端...$(COLOR_RESET)"; \
		cd $(FRONTEND_DIR) && $(PYTHON) -m http.server 3001; \
	fi

start-all: ## 同时启动API和看板
	@echo "$(COLOR_INFO)启动所有服务...$(COLOR_RESET)"
	@$(MAKE) -j2 start-api start-dashboard

dev-api: setup-dirs ## 开发模式启动API (热重载)
	@echo "$(COLOR_INFO)开发模式启动API服务...$(COLOR_RESET)"
	cd $(BACKEND_DIR) && uvicorn api:app --reload --port 5001

dev-dashboard: ## 开发模式启动看板
	@if [ ! -d "$(FRONTEND_DIR)" ]; then \
		echo "$(COLOR_WARNING)前端目录不存在$(COLOR_RESET)"; \
		exit 0; \
	fi
	@echo "$(COLOR_INFO)开发模式启动看板...$(COLOR_RESET)"
	cd $(FRONTEND_DIR) && $(NPM) run dev

show-report: ## 显示最新评估报告
	@if [ -f "$(RESULTS_DIR)/summary.json" ]; then \
		echo "$(COLOR_INFO)最新评估报告:$(COLOR_RESET)"; \
		cat $(RESULTS_DIR)/summary.json | $(PYTHON) -m json.tool; \
	else \
		echo "$(COLOR_WARNING)未找到评估报告，请先运行评估$(COLOR_RESET)"; \
	fi

list-tests: ## 列出所有可用测试
	@echo "$(COLOR_INFO)可用测试用例:$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --list

export-csv: ## 导出结果为CSV
	@echo "$(COLOR_INFO)导出结果为CSV...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/export.py --format csv

export-excel: ## 导出结果为Excel
	@echo "$(COLOR_INFO)导出结果为Excel...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/export.py --format excel

export-pdf: ## 导出结果为PDF报告
	@echo "$(COLOR_INFO)导出结果为PDF报告...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/export.py --format pdf

unit-test: ## 运行单元测试
	@echo "$(COLOR_INFO)运行单元测试...$(COLOR_RESET)"
	$(PYTHON) -m pytest tests/ -v

lint: ## 代码检查
	@echo "$(COLOR_INFO)运行代码检查...$(COLOR_RESET)"
	$(PYTHON) -m flake8 $(BACKEND_DIR) --max-line-length=120
	$(PYTHON) -m black $(BACKEND_DIR) --check

format: ## 格式化代码
	@echo "$(COLOR_INFO)格式化代码...$(COLOR_RESET)"
	$(PYTHON) -m black $(BACKEND_DIR)

clean: ## 清理临时文件
	@echo "$(COLOR_INFO)清理临时文件...$(COLOR_RESET)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
	rm -rf logs/*.log
	@echo "$(COLOR_SUCCESS)✓ 清理完成$(COLOR_RESET)"

clean-results: ## 清理测试结果
	@echo "$(COLOR_WARNING)清理所有测试结果...$(COLOR_RESET)"
	rm -rf $(RESULTS_DIR)/*
	@echo "$(COLOR_SUCCESS)✓ 结果清理完成$(COLOR_RESET)"

status: ## 显示系统状态
	@echo "$(COLOR_INFO)系统状态:$(COLOR_RESET)"
	@echo "Python版本: $$($(PYTHON) --version)"
	@echo "测试用例数: $$(find $(TEST_CASES_DIR) -name "*.json" | wc -l)"
	@echo "历史结果数: $$(find $(RESULTS_DIR) -name "*.json" | wc -l)"
	@if [ -f "$(RESULTS_DIR)/summary.json" ]; then \
		echo "最新评估: $$(cat $(RESULTS_DIR)/summary.json | $(PYTHON) -c 'import sys, json; print(json.load(sys.stdin).get("timestamp", "N/A"))')"; \
	fi

watch: ## 监控模式 - 自动运行测试
	@echo "$(COLOR_INFO)进入监控模式 (每60秒运行一次测试)...$(COLOR_RESET)"
	@while true; do \
		$(MAKE) test-all; \
		sleep 60; \
	done

quick-test: ## 快速测试 (仅运行高优先级测试)
	@echo "$(COLOR_INFO)运行快速测试...$(COLOR_RESET)"
	$(PYTHON) $(BACKEND_DIR)/run_test.py --priority high

# 安装为系统服务 (可选)
install-service: ## 安装为系统服务
	@echo "$(COLOR_WARNING)此功能需要root权限$(COLOR_RESET)"
	@echo "创建systemd服务文件..."
	@echo "请手动配置服务"

# 健康检查
health: ## 检查服务健康状态
	@echo "$(COLOR_INFO)检查服务状态...$(COLOR_RESET)"
	@curl -f http://localhost:5001/health 2>/dev/null && echo "$(COLOR_SUCCESS)✓ API服务正常$(COLOR_RESET)" || echo "$(COLOR_WARNING)✗ API服务未运行$(COLOR_RESET)"

# Docker支持 (可选)
docker-build: ## 构建Docker镜像
	@echo "$(COLOR_INFO)构建Docker镜像...$(COLOR_RESET)"
	docker build -t noma-evaluation-tool .

docker-run: ## 运行Docker容器
	@echo "$(COLOR_INFO)运行Docker容器...$(COLOR_RESET)"
	docker run -p 5001:5001 -v $(PWD)/results:/app/results noma-evaluation-tool

# 显示配置
show-config: ## 显示当前配置
	@if [ -f "$(CONFIG_DIR)/config.yaml" ]; then \
		echo "$(COLOR_INFO)当前配置:$(COLOR_RESET)"; \
		cat $(CONFIG_DIR)/config.yaml; \
	else \
		echo "$(COLOR_WARNING)配置文件不存在$(COLOR_RESET)"; \
	fi
