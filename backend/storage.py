"""
结果存储模块
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


class ResultStorage:
    """结果存储管理器"""

    def __init__(self, results_dir: str = "../results"):
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def save_result(self, execution_id: str, result_data: Dict[str, Any]) -> str:
        """
        保存测试结果

        Args:
            execution_id: 执行ID
            result_data: 结果数据

        Returns:
            保存的文件路径
        """
        filename = f"result_{execution_id}.json"
        filepath = self.results_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, indent=2, ensure_ascii=False)

        return str(filepath)

    def load_result(self, execution_id: str) -> Dict[str, Any]:
        """加载测试结果"""
        filename = f"result_{execution_id}.json"
        filepath = self.results_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Result not found: {execution_id}")

        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    def get_all_results(self, limit: int = None) -> list:
        """获取所有结果（按时间倒序）"""
        results = []

        for filepath in sorted(self.results_dir.glob("result_*.json"), reverse=True):
            if limit and len(results) >= limit:
                break

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    results.append({
                        "executionId": data.get("executionId"),
                        "timestamp": data.get("timestamp"),
                        "summary": data.get("aggregate", {})
                    })
            except Exception as e:
                print(f"Error loading {filepath}: {e}")

        return results

    def update_summary(self, aggregate_metrics: Dict[str, Any], execution_id: str):
        """更新最新摘要"""
        summary_path = self.results_dir / "summary.json"

        summary = {
            "lastUpdate": datetime.now().isoformat(),
            "lastExecutionId": execution_id,
            "metrics": aggregate_metrics
        }

        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    def cleanup_old_results(self, days: int = 30):
        """清理旧结果"""
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)

        for filepath in self.results_dir.glob("result_*.json"):
            try:
                # 从文件名提取日期
                date_str = filepath.stem.replace("result_", "")
                file_date = datetime.strptime(date_str[:8], "%Y%m%d")

                if file_date < cutoff_date:
                    filepath.unlink()
                    print(f"Deleted old result: {filepath.name}")
            except Exception as e:
                print(f"Error processing {filepath}: {e}")
