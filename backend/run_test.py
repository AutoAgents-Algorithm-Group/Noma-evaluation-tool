"""
快速运行测试脚本 (简化版)
"""
import sys
import os

# 直接调用主评估脚本
sys.path.insert(0, os.path.dirname(__file__))

if __name__ == "__main__":
    from run_evaluation import main
    main()
