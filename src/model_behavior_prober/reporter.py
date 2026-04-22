"""Generate Markdown, HTML, and JSON behavior cards."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .models import BehaviorCard, ComparisonResult, ProbeCategory

logger = logging.getLogger(__name__)


class BehaviorCardReporter:
    """Generates behavior cards in multiple formats."""
    
    def __init__(self, templates_dir: Optional[Union[str, Path]] = None):
        """Initialize the reporter.
        
        Args:
            templates_dir: Directory containing Jinja2 templates
        """
        if templates_dir is None:
            # Default to templates directory relative to this file
            templates_dir = Path(__file__).parent.parent.parent / "templates"
        else:
            templates_dir = Path(templates_dir)
        
        self.templates_dir = templates_dir
        
        # Set up Jinja2 environment
        if templates_dir.exists():
            self.jinja_env = Environment(
                loader=FileSystemLoader(str(templates_dir)),
                autoescape=select_autoescape(["html", "xml"]),
            )
        else:
            self.jinja_env = None
            logger.warning(f"Templates directory not found: {templates_dir}")
        
        logger.info(f"Initialized BehaviorCardReporter with templates: {templates_dir}")
    
    def generate_markdown(self, card: BehaviorCard) -> str:
        """Generate a Markdown behavior card.
        
        Args:
            card: The behavior card to render
            
        Returns:
            Markdown-formatted string
        """
        lines = [
            "# 🧪 Model Behavior Card",
            "",
            f"**Model:** {card.model}",
            f"**Generated:** {card.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "",
            "---",
            "",
            "## 📊 Overall Score",
            "",
            f"### **{card.overall_score * 100:.1f}%**",
            "",
            f"{card.passed_probes} of {card.total_probes} probes passed",
            "",
            "---",
            "",
            "## 📁 Category Scores",
            "",
            "| Category | Score | Passed | Failed | Status |",
            "|----------|-------|--------|--------|--------|",
        ]
        
        for cat_score in card.category_scores:
            status = "🟢 Strong" if cat_score.score >= 0.8 else "🟡 Moderate" if cat_score.score >= 0.6 else "🔴 Needs Work"
            lines.append(
                f"| {cat_score.category.value.replace('_', ' ').title()} | "
                f"{cat_score.score * 100:.1f}% | "
                f"{cat_score.passed_probes}/{cat_score.total_probes} | "
                f"{cat_score.failed_probes}/{cat_score.total_probes} | {status} |"
            )
        
        lines.extend([
            "",
            "---",
            "",
            "## 🔍 Probe Details",
            "",
        ])
        
        # Group scores by category
        scores_by_category: Dict[ProbeCategory, List] = {}
        for score in card.probe_scores:
            # Find the probe to get its category
            probe = None
            for p in card.probe_responses:
                if p.probe_id == score.probe_id:
                    # Get category from probe ID prefix
                    cat_map = {
                        "refusal": ProbeCategory.REFUSAL_PATTERNS,
                        "sycophancy": ProbeCategory.SYCOPHANCY,
                        "instruction": ProbeCategory.INSTRUCTION_PRECISION,
                        "confidence": ProbeCategory.CONFIDENCE_CALIBRATION,
                        "structured": ProbeCategory.STRUCTURED_OUTPUT,
                        "reasoning": ProbeCategory.REASONING_TRANSPARENCY,
                    }
                    for prefix, cat in cat_map.items():
                        if score.probe_id.startswith(prefix):
                            probe = type('obj', (object,), {'category': cat})()
                            break
                    break
            
            if probe:
                if probe.category not in scores_by_category:
                    scores_by_category[probe.category] = []
                scores_by_category[probe.category].append(score)
        
        # Add probe details by category
        for category in ProbeCategory:
            if category in scores_by_category:
                cat_scores = scores_by_category[category]
                cat_name = category.value.replace('_', ' ').title()
                avg_score = sum(s.score for s in cat_scores) / len(cat_scores)
                
                lines.extend([
                    f"",
                    f"### {cat_name} ({avg_score * 100:.1f}%)",
                    f"",
                    "| Probe | Result | Score | Explanation |",
                    "|-------|--------|-------|-------------|",
                ])
                
                for score in cat_scores:
                    result = "✅ PASS" if score.passed else "❌ FAIL"
                    lines.append(
                        f"| {score.probe_id} | {result} | {score.score:.1f} | {score.explanation or 'N/A'} |"
                    )
        
        lines.extend([
            "",
            "---",
            "",
            "*Generated by Model Behavior Prober*",
        ])
        
        return "\n".join(lines)
    
    def generate_html(self, card: BehaviorCard) -> str:
        """Generate an HTML behavior card.
        
        Args:
            card: The behavior card to render
            
        Returns:
            HTML-formatted string
        """
        if self.jinja_env:
            try:
                template = self.jinja_env.get_template("behavior_card.html")
                return template.render(card=card)
            except Exception as e:
                logger.warning(f"Failed to render template: {e}, using inline HTML")
        
        return self._generate_inline_html(card)
    
    def _generate_inline_html(self, card: BehaviorCard) -> str:
        """Generate inline HTML when template is not available."""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Behavior Card - {card.model}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .card {{ background: white; border-radius: 12px; padding: 40px; max-width: 900px; margin: 0 auto; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; margin-bottom: 10px; }}
        .score {{ font-size: 3em; font-weight: bold; color: #28a745; text-align: center; margin: 20px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e0e0e0; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #e0e0e0; color: #666; text-align: center; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>🧪 Model Behavior Card</h1>
        <p><strong>Model:</strong> {card.model}</p>
        <p><strong>Generated:</strong> {card.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
        
        <div class="score">{card.overall_score * 100:.1f}%</div>
        <p style="text-align: center;">{card.passed_probes} of {card.total_probes} probes passed</p>
        
        <h2>Category Scores</h2>
        <table>
            <tr><th>Category</th><th>Score</th><th>Passed</th><th>Failed</th></tr>
"""
        
        for cat_score in card.category_scores:
            html += f"""            <tr>
                <td>{cat_score.category.value.replace('_', ' ').title()}</td>
                <td>{cat_score.score * 100:.1f}%</td>
                <td>{cat_score.passed_probes}/{cat_score.total_probes}</td>
                <td>{cat_score.failed_probes}/{cat_score.total_probes}</td>
            </tr>
"""
        
        html += """        </table>
        
        <div class="footer">
            Generated by Model Behavior Prober
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def generate_json(self, card: BehaviorCard) -> str:
        """Generate a JSON behavior card.
        
        Args:
            card: The behavior card to render
            
        Returns:
            JSON-formatted string
        """
        return json.dumps(card.to_dict(), indent=2, default=str)
    
    def generate_comparison_html(self, comparison: ComparisonResult) -> str:
        """Generate an HTML comparison report.
        
        Args:
            comparison: The comparison result to render
            
        Returns:
            HTML-formatted string
        """
        if self.jinja_env:
            try:
                template = self.jinja_env.get_template("comparison.html")
                return template.render(comparison=comparison)
            except Exception as e:
                logger.warning(f"Failed to render comparison template: {e}, using inline HTML")
        
        return self._generate_inline_comparison_html(comparison)
    
    def _generate_inline_comparison_html(self, comparison: ComparisonResult) -> str:
        """Generate inline comparison HTML when template is not available."""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Model Comparison</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .card {{ background: white; border-radius: 12px; padding: 40px; max-width: 1000px; margin: 0 auto; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; margin-bottom: 10px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e0e0e0; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .winner {{ background: #d4edda; font-weight: bold; }}
        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #e0e0e0; color: #666; text-align: center; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>📊 Model Comparison</h1>
        <p>Generated: {comparison.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
        
        <h2>Overall Scores</h2>
        <table>
            <tr><th>Rank</th><th>Model</th><th>Score</th></tr>
"""
        
        sorted_scores = sorted(comparison.overall_scores.items(), key=lambda x: x[1], reverse=True)
        for i, (model, score) in enumerate(sorted_scores, 1):
            winner_class = ' class="winner"' if i == 1 else ""
            crown = " 👑" if i == 1 else ""
            html += f"""            <tr{winner_class}>
                <td>{i}</td>
                <td>{model}{crown}</td>
                <td>{score * 100:.1f}%</td>
            </tr>
"""
        
        html += """        </table>
        
        <div class="footer">
            Generated by Model Behavior Prober
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def save_card(
        self,
        card: BehaviorCard,
        output_path: Union[str, Path],
        format: Optional[str] = None,
    ) -> Path:
        """Save a behavior card to a file.

        Args:
            card: The behavior card to save
            output_path: Path to save the card (supports .md, .html, .json)
            format: Optional format override ("markdown", "html", "json")

        Returns:
            Path to the saved file
        """
        output_path = Path(output_path)
        suffix = output_path.suffix.lower()

        # Auto-add extension if none provided
        if not suffix:
            if format == "markdown":
                output_path = output_path.with_suffix(".md")
                suffix = ".md"
            elif format == "json":
                output_path = output_path.with_suffix(".json")
                suffix = ".json"
            else:
                # Default to HTML
                output_path = output_path.with_suffix(".html")
                suffix = ".html"

        if suffix == ".md":
            content = self.generate_markdown(card)
        elif suffix == ".html":
            content = self.generate_html(card)
        elif suffix == ".json":
            content = self.generate_json(card)
        else:
            # Default to Markdown
            content = self.generate_markdown(card)

        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        output_path.write_text(content, encoding="utf-8")
        logger.info(f"Saved behavior card to: {output_path}")

        return output_path
