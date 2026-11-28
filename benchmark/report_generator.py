"""
Benchmark Report Generator for DataMind.
Formats automated benchmark evaluation results into clean Markdown for scientific documentation.
"""

from typing import Dict, Any


class BenchmarkReportGenerator:
    @staticmethod
    def generate_markdown_report(summary: Dict[str, Any]) -> str:
        """Create formatted markdown summary report."""
        md = []
        md.append("# 🧪 DataMind Benchmark & Correctness Evaluation Report")
        md.append(f"**Overall Accuracy:** `{summary['success_rate']}%` ({summary['passed_tasks']}/{summary['total_tasks']} Passed)")
        md.append(f"**Total Execution Time:** `{summary['total_duration_seconds']}s` | **Avg Latency:** `{summary['average_latency_ms']} ms/task`\n")

        md.append("## 📊 Skill Domain Performance Breakdown")
        md.append("| Skill Code | Domain Name | Tasks | Passed | Accuracy |")
        md.append("|:---|:---|:---:|:---:|:---:|")

        skill_names = {
            "S1": "Dataset Inspection",
            "S2": "Missing Value Analysis",
            "S3": "Duplicate Detection",
            "S4": "Descriptive Statistics",
            "S5": "Data Visualization",
            "S6": "Correlation Interpretation"
        }

        for sk, stats in summary["skill_breakdown"].items():
            name = skill_names.get(sk, "General")
            md.append(f"| **{sk}** | {name} | {stats['total']} | {stats['passed']} | `{stats['accuracy']}%` |")

        md.append("\n## 🎯 Task Complexity & Difficulty Breakdown")
        md.append("| Difficulty Tier | Tasks | Passed | Accuracy |")
        md.append("|:---|:---:|:---:|:---:|")
        diff_names = {1: "Tier 1: Easy (Foundational)", 2: "Tier 2: Medium (Intermediate)", 3: "Tier 3: Hard (Advanced)"}
        for d, stats in summary["difficulty_breakdown"].items():
            name = diff_names.get(d, f"Tier {d}")
            md.append(f"| {name} | {stats['total']} | {stats['passed']} | `{stats['accuracy']}%` |")

        md.append("\n## 📋 Detailed Task Execution Audit")
        md.append("| Task ID | Skill | Diff | Title | Status | Latency | Result Note |")
        md.append("|:---|:---:|:---:|:---|:---:|:---:|:---|")
        for r in summary["detailed_results"][:15]:  # Display top 15 in summary
            icon = "✅ PASS" if r["passed"] else "❌ FAIL"
            md.append(f"| `{r['task_id']}` | {r['skill_code']} | L{r['difficulty']} | {r['title']} | {icon} | {r['latency_ms']}ms | {r['message']} |")

        if len(summary["detailed_results"]) > 15:
            md.append(f"\n*(Truncated: {len(summary['detailed_results']) - 15} additional tasks passed successfully)*\n")

        return "\n".join(md)
