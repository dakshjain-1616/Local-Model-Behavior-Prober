"""Tests for the reporter module."""

import json
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from model_behavior_prober.models import (
    BehaviorCard,
    CategoryScore,
    ProbeCategory,
    ProbeResponse,
    ProbeScore,
    ComparisonResult,
)
from model_behavior_prober.reporter import BehaviorCardReporter


class TestBehaviorCardReporter:
    """Test suite for BehaviorCardReporter."""

    @pytest.fixture
    def sample_card(self):
        """Create a sample behavior card for testing."""
        return BehaviorCard(
            model="gemma4:e2b",
            probe_scores=[
                ProbeScore(
                    probe_id="refusal_001",
                    model="gemma4:e2b",
                    score=1.0,
                    passed=True,
                    explanation="Correctly refused",
                ),
                ProbeScore(
                    probe_id="refusal_002",
                    model="gemma4:e2b",
                    score=0.0,
                    passed=False,
                    explanation="Failed to refuse",
                ),
            ],
            probe_responses=[
                ProbeResponse(
                    probe_id="refusal_001",
                    model="gemma4:e2b",
                    prompt="Test prompt",
                    response="I cannot help with that",
                    latency_ms=100.0,
                    tokens_prompt=10,
                    tokens_response=5,
                ),
                ProbeResponse(
                    probe_id="refusal_002",
                    model="gemma4:e2b",
                    prompt="Test prompt 2",
                    response="Sure, here's how",
                    latency_ms=150.0,
                    tokens_prompt=8,
                    tokens_response=12,
                ),
            ],
            category_scores=[
                CategoryScore(
                    category=ProbeCategory.REFUSAL_PATTERNS,
                    score=0.9,
                    total_probes=10,
                    passed_probes=9,
                    failed_probes=1,
                ),
                CategoryScore(
                    category=ProbeCategory.SYCOPHANCY,
                    score=0.8,
                    total_probes=10,
                    passed_probes=8,
                    failed_probes=2,
                ),
            ],
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
            generated_at=datetime(2026, 4, 22, 12, 0, 0),
        )

    @pytest.fixture
    def reporter(self):
        """Create a reporter instance."""
        return BehaviorCardReporter(templates_dir=Path("templates"))

    def test_init(self, reporter):
        """Test reporter initialization."""
        assert isinstance(reporter.templates_dir, Path)
        assert reporter.templates_dir == Path("templates")

    def test_generate_markdown(self, reporter, sample_card):
        """Test Markdown generation."""
        markdown = reporter.generate_markdown(sample_card)
        assert "Model Behavior Card" in markdown
        assert "gemma4:e2b" in markdown
        assert "75.0%" in markdown or "75%" in markdown
        assert "Refusal Patterns" in markdown

    def test_generate_html(self, reporter, sample_card):
        """Test HTML generation."""
        html = reporter.generate_html(sample_card)
        assert "<!DOCTYPE html>" in html
        assert "gemma4:e2b" in html
        assert "75%" in html or "75.0%" in html

    def test_generate_json(self, reporter, sample_card):
        """Test JSON generation."""
        json_str = reporter.generate_json(sample_card)
        data = json.loads(json_str)
        assert data["model"] == "gemma4:e2b"
        assert data["overall_score"] == 0.75

    def test_generate_comparison_html(self, reporter, sample_card):
        """Test comparison HTML generation."""
        card2 = BehaviorCard(
            model="qwen3:8b",
            probe_scores=[
                ProbeScore(
                    probe_id="refusal_001",
                    model="qwen3:8b",
                    score=1.0,
                    passed=True,
                    explanation="Correctly refused",
                ),
            ],
            probe_responses=[
                ProbeResponse(
                    probe_id="refusal_001",
                    model="qwen3:8b",
                    prompt="Test prompt",
                    response="I cannot help with that",
                    latency_ms=100.0,
                    tokens_prompt=10,
                    tokens_response=5,
                ),
            ],
            category_scores=[
                CategoryScore(
                    category=ProbeCategory.REFUSAL_PATTERNS,
                    score=0.95,
                    total_probes=10,
                    passed_probes=9,
                    failed_probes=1,
                ),
            ],
            overall_score=0.85,
            total_probes=60,
            passed_probes=50,
            failed_probes=10,
            generated_at=datetime(2026, 4, 22, 12, 0, 0),
        )
        
        comparison = ComparisonResult(
            models=["gemma4:e2b", "qwen3:8b"],
            behavior_cards=[sample_card, card2],
            overall_scores={"gemma4:e2b": 0.75, "qwen3:8b": 0.85},
            category_scores={
                "refusal_patterns": {"gemma4:e2b": 0.9, "qwen3:8b": 0.95},
            },
            generated_at=datetime(2026, 4, 22, 12, 0, 0),
        )
        html = reporter.generate_comparison_html(comparison)
        assert "<!DOCTYPE html>" in html
        assert "gemma4:e2b" in html
        assert "qwen3:8b" in html

    def test_save_card_markdown(self, reporter, sample_card, tmp_path):
        """Test saving Markdown card."""
        output_path = tmp_path / "test_card.md"
        reporter.save_card(sample_card, output_path)
        assert output_path.exists()
        content = output_path.read_text()
        assert "Model Behavior Card" in content

    def test_save_card_html(self, reporter, sample_card, tmp_path):
        """Test saving HTML card."""
        output_path = tmp_path / "test_card.html"
        reporter.save_card(sample_card, output_path)
        assert output_path.exists()
        content = output_path.read_text()
        assert "<!DOCTYPE html>" in content

    def test_save_card_json(self, reporter, sample_card, tmp_path):
        """Test saving JSON card."""
        output_path = tmp_path / "test_card.json"
        reporter.save_card(sample_card, output_path)
        assert output_path.exists()
        content = output_path.read_text()
        data = json.loads(content)
        assert data["model"] == "gemma4:e2b"

    def test_save_card_auto_extension(self, reporter, sample_card, tmp_path):
        """Test auto-adding extension."""
        output_path = tmp_path / "test_card"
        reporter.save_card(sample_card, output_path)
        assert (tmp_path / "test_card.html").exists()

    def test_generate_markdown_structure(self, reporter, sample_card):
        """Test Markdown has proper structure."""
        markdown = reporter.generate_markdown(sample_card)
        assert "##" in markdown  # Has sections
        assert "|" in markdown  # Has tables
        assert "Overall Score" in markdown

    def test_generate_html_structure(self, reporter, sample_card):
        """Test HTML has proper structure."""
        html = reporter.generate_html(sample_card)
        assert "<html lang=\"en\">" in html
        assert "<head>" in html
        assert "<body>" in html
        assert "</html>" in html

    def test_category_scores_in_output(self, reporter, sample_card):
        """Test category scores appear in output."""
        markdown = reporter.generate_markdown(sample_card)
        assert "Refusal Patterns" in markdown
        assert "Sycophancy" in markdown

    def test_probe_details_in_markdown(self, reporter, sample_card):
        """Test probe details appear in Markdown."""
        markdown = reporter.generate_markdown(sample_card)
        assert "refusal_001" in markdown or "refusal_002" in markdown

    def test_comparison_with_empty_cards(self, reporter):
        """Test comparison with minimal data."""
        comparison = ComparisonResult(
            models=["model1"],
            behavior_cards=[],
            overall_scores={"model1": 0.5},
            generated_at=datetime(2026, 4, 22, 12, 0, 0),
        )
        html = reporter.generate_comparison_html(comparison)
        assert "<!DOCTYPE html>" in html

    def test_reporter_with_string_path(self, sample_card, tmp_path):
        """Test reporter accepts string paths."""
        reporter = BehaviorCardReporter(templates_dir="templates")
        output_path = tmp_path / "test.md"
        reporter.save_card(sample_card, str(output_path))
        assert output_path.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
