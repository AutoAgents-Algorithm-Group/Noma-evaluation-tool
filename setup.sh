#!/bin/bash

# Noma 评估工具初始化脚本

set -e

COLOR_RESET='\033[0m'
COLOR_INFO='\033[36m'
COLOR_SUCCESS='\033[32m'
COLOR_WARNING='\033[33m'
COLOR_ERROR='\033[31m'

echo -e "${COLOR_INFO}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "   🎯 Noma Extension 评估工具 - 初始化向导"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${COLOR_RESET}"

# 检查Python版本
echo -e "${COLOR_INFO}检查Python版本...${COLOR_RESET}"
if ! command -v python3 &> /dev/null; then
    echo -e "${COLOR_ERROR}❌ 未找到Python3，请先安装Python 3.8+${COLOR_RESET}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | grep -oE '[0-9]+\.[0-9]+' | head -1)
echo -e "${COLOR_SUCCESS}✓ Python $PYTHON_VERSION${COLOR_RESET}"

# 创建目录结构
echo -e "\n${COLOR_INFO}创建目录结构...${COLOR_RESET}"
mkdir -p results
mkdir -p test_cases/{basic,complex,error,intent,custom}
mkdir -p config
mkdir -p logs
echo -e "${COLOR_SUCCESS}✓ 目录创建完成${COLOR_RESET}"

# 安装依赖
echo -e "\n${COLOR_INFO}安装Python依赖...${COLOR_RESET}"
if [ -f "requirements.txt" ]; then
    pip3 install -r requirements.txt -q
    echo -e "${COLOR_SUCCESS}✓ 依赖安装完成${COLOR_RESET}"
else
    echo -e "${COLOR_WARNING}⚠ 未找到requirements.txt${COLOR_RESET}"
fi

# 配置后端URL
echo -e "\n${COLOR_INFO}配置Noma Extension后端地址${COLOR_RESET}"
read -p "请输入后端URL [http://localhost:8000]: " BACKEND_URL
BACKEND_URL=${BACKEND_URL:-http://localhost:8000}

# 测试后端连接
echo -e "${COLOR_INFO}测试后端连接...${COLOR_RESET}"
if curl -s -f "$BACKEND_URL/health" > /dev/null 2>&1; then
    echo -e "${COLOR_SUCCESS}✓ 后端连接成功${COLOR_RESET}"
else
    echo -e "${COLOR_WARNING}⚠ 无法连接到后端，请确保后端服务正在运行${COLOR_RESET}"
fi

# 更新配置文件
if [ -f "config/config.yaml" ]; then
    # 使用sed更新URL（macOS和Linux兼容）
    if [[ "$OSTYPE" == "darwin"* ]]; then
        sed -i '' "s|noma_backend_url:.*|noma_backend_url: \"$BACKEND_URL\"|" config/config.yaml
    else
        sed -i "s|noma_backend_url:.*|noma_backend_url: \"$BACKEND_URL\"|" config/config.yaml
    fi
    echo -e "${COLOR_SUCCESS}✓ 配置文件已更新${COLOR_RESET}"
fi

# 显示摘要
echo -e "\n${COLOR_INFO}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "   ✨ 初始化完成！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${COLOR_RESET}"

echo "后端地址: $BACKEND_URL"
echo ""
echo "下一步："
echo -e "  ${COLOR_SUCCESS}1.${COLOR_RESET} 运行第一个测试:   ${COLOR_INFO}make test-single TEST_ID=test_001${COLOR_RESET}"
echo -e "  ${COLOR_SUCCESS}2.${COLOR_RESET} 查看所有测试:     ${COLOR_INFO}make list-tests${COLOR_RESET}"
echo -e "  ${COLOR_SUCCESS}3.${COLOR_RESET} 运行完整评估:     ${COLOR_INFO}make evaluate${COLOR_RESET}"
echo -e "  ${COLOR_SUCCESS}4.${COLOR_RESET} 启动可视化看板:   ${COLOR_INFO}make start-all${COLOR_RESET}"
echo ""
echo -e "查看完整文档: ${COLOR_INFO}cat QUICKSTART.md${COLOR_RESET}"
echo ""
