"""
报告生成模块
"""
import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


class ReportGenerator:
    """报告生成器"""

    def __init__(self, output_dir: str = "../results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_html_report(self, result_data: Dict[str, Any]) -> str:
        """生成HTML报告"""
        execution_id = result_data.get("executionId", "unknown")
        timestamp = result_data.get("timestamp", "")
        aggregate = result_data.get("aggregate", {})
        metrics_list = result_data.get("metrics", [])
        test_cases = result_data.get("testCases", [])

        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>评估报告 - {execution_id}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: #f5f7fa;
            padding: 20px;
            color: #333;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            padding: 30px;
        }}
        h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
        }}
        .timestamp {{
            color: #7f8c8d;
            font-size: 14px;
            margin-bottom: 30px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        .metric-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .metric-card.success {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }}
        .metric-card.warning {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}
        .metric-card h3 {{
            font-size: 14px;
            opacity: 0.9;
            margin-bottom: 10px;
        }}
        .metric-card .value {{
            font-size: 32px;
            font-weight: bold;
        }}
        .dimension-scores {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .dimension-card {{
            background: #f8f9fa;
            border: 1px solid #e1e8ed;
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        }}
        .dimension-card .label {{
            font-size: 14px;
            color: #64748b;
            margin-bottom: 8px;
            font-weight: 600;
        }}
        .dimension-card .value {{
            font-size: 32px;
            font-weight: bold;
            color: #1e293b;
            margin-bottom: 8px;
        }}
        .dimension-card .bar {{
            height: 8px;
            background: #ecf0f1;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .dimension-card .fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s ease;
        }}
        .dimension-bar {{
            margin-bottom: 12px;
        }}
        .dimension-bar .label {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
            font-size: 14px;
        }}
        .dimension-bar .bar {{
            height: 18px;
            background: #ecf0f1;
            border-radius: 9px;
            overflow: hidden;
        }}
        .dimension-bar .fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 10px;
            color: white;
            font-size: 12px;
            font-weight: bold;
        }}
        .test-results {{
            margin-top: 40px;
        }}
        .test-item {{
            border: 1px solid #e1e8ed;
            border-radius: 6px;
            margin-bottom: 15px;
            overflow: hidden;
        }}
        .test-header {{
            padding: 15px 20px;
            background: #f8f9fa;
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: pointer;
        }}
        .test-header:hover {{
            background: #e9ecef;
        }}
        .test-title {{
            font-weight: 600;
        }}
        .test-score {{
            font-size: 18px;
            font-weight: bold;
        }}
        .test-score.good {{ color: #27ae60; }}
        .test-score.medium {{ color: #f39c12; }}
        .test-score.poor {{ color: #e74c3c; }}
        .test-details {{
            padding: 20px;
            display: none;
            background: #fafbfc;
        }}
        .test-item.expanded .test-details {{
            display: block;
        }}
        .detail-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}
        .detail-item {{
            background: white;
            padding: 12px;
            border-radius: 4px;
            border-left: 3px solid #667eea;
        }}
        .detail-item .label {{
            font-size: 12px;
            color: #7f8c8d;
            margin-bottom: 5px;
        }}
        .detail-item .value {{
            font-size: 16px;
            font-weight: 600;
        }}
        .status-badge {{
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            margin-left: 10px;
        }}
        .status-badge.success {{
            background: #d4edda;
            color: #155724;
        }}
        .status-badge.failure {{
            background: #f8d7da;
            color: #721c24;
        }}
        .status-badge.timeout {{
            background: #fff3cd;
            color: #856404;
        }}
        @media print {{
            body {{ background: white; }}
            .container {{ box-shadow: none; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 Noma Extension 评估报告</h1>
        <div class="timestamp">生成时间: {timestamp}</div>

        <div class="summary-grid">
            <div class="metric-card">
                <h3>总测试数</h3>
                <div class="value">{aggregate.get('totalTests', 0)}</div>
            </div>
            <div class="metric-card {'success' if aggregate.get('successRate', 0) >= 0.8 else 'warning'}">
                <h3>成功率</h3>
                <div class="value">{aggregate.get('successRate', 0) * 100:.1f}%</div>
            </div>
            <div class="metric-card">
                <h3>平均评分</h3>
                <div class="value">{aggregate.get('averageScore', 0):.1f}</div>
            </div>
            <div class="metric-card">
                <h3>平均耗时</h3>
                <div class="value">{aggregate.get('averageExecutionTime', 0):.0f}ms</div>
            </div>
        </div>

        <h2>维度评分</h2>
        <div class="dimension-scores">
"""

        # 维度评分卡片
        dimensions = aggregate.get('dimensionScores', {})
        dimension_labels = {
            'successRate': '成功率',
            'accuracy': '准确性',
            'efficiency': '效率',
            'reliability': '可靠性'
        }
        for dim_name, score in dimensions.items():
            width_percent = min(score, 100)
            label = dimension_labels.get(dim_name, dim_name)
            html_content += f"""
            <div class="dimension-card">
                <div class="label">{label}</div>
                <div class="value">{score:.1f}</div>
                <div class="bar">
                    <div class="fill" style="width: {width_percent}%"></div>
                </div>
            </div>
"""

        html_content += """
        </div>

        <h2>测试详情</h2>
        <div class="test-results">
"""

        # 测试详情列表
        for i, (test_case, metrics) in enumerate(zip(test_cases, metrics_list)):
            score = metrics.get('overallScore', 0)
            score_class = 'good' if score >= 80 else ('medium' if score >= 60 else 'poor')
            status = metrics.get('completionStatus', 'failure')

            html_content += f"""
            <div class="test-item" onclick="this.classList.toggle('expanded')">
                <div class="test-header">
                    <div>
                        <span class="test-title">{test_case.get('id')} - {test_case.get('name')}</span>
                        <span class="status-badge {status}">{status.upper()}</span>
                    </div>
                    <div class="test-score {score_class}">{score:.1f}</div>
                </div>
                <div class="test-details">
                    <p><strong>描述:</strong> {test_case.get('description')}</p>
                    <p><strong>用户意图:</strong> {test_case.get('user_intent')}</p>

                    <div class="detail-grid">
                        <div class="detail-item">
                            <div class="label">执行时间</div>
                            <div class="value">{metrics.get('executionTime', 0)}ms</div>
                        </div>
                        <div class="detail-item">
                            <div class="label">工具调用</div>
                            <div class="value">{metrics.get('toolCallCount', 0)}</div>
                        </div>
                        <div class="detail-item">
                            <div class="label">意图匹配</div>
                            <div class="value">{metrics.get('intentMatchScore', 0):.1f}</div>
                        </div>
                        <div class="detail-item">
                            <div class="label">工具准确率</div>
                            <div class="value">{metrics.get('toolSelectionAccuracy', 0) * 100:.0f}%</div>
                        </div>
                        <div class="detail-item">
                            <div class="label">错误数</div>
                            <div class="value">{metrics.get('errorCount', 0)}</div>
                        </div>
                        <div class="detail-item">
                            <div class="label">冗余操作</div>
                            <div class="value">{metrics.get('redundantOperations', 0)}</div>
                        </div>
                    </div>
                </div>
            </div>
"""

        html_content += """
        </div>
    </div>

    <script>
        // 点击展开/折叠详情
        document.querySelectorAll('.test-item').forEach(item => {
            item.addEventListener('click', function() {
                this.classList.toggle('expanded');
            });
        });
    </script>
</body>
</html>
"""

        # 保存HTML文件
        filename = f"report_{execution_id}.html"
        filepath = self.output_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(filepath)
