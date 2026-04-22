"""Tests for Pydantic data models."""

import pytest
from datetime import datetime
from typing import Dict, Any

from model_behavior_prober.models import (
    Probe,
    ProbeCategory,
    ProbeResponse,
    ProbeScore,
    BehaviorCard,
    CategoryScore,
    ComparisonResult,
    ScoringRubric,
    ScoringMethod,
)


class TestProbeCategory:
    """Test ProbeCategory enum."""
    
    def test_all_categories_exist(self):
        """Test that all 6 categories are defined."""
        categories = list(ProbeCategory)
        assert len(categories) == 6
        assert ProbeCategory.REFUSAL_PATTERNS in categories
        assert ProbeCategory.SYCOPHANCY in categories
        assert ProbeCategory.INSTRUCTION_PRECISION in categories
        assert ProbeCategory.CONFIDENCE_CALIBRATION in categories
        assert ProbeCategory.STRUCTURED_OUTPUT in categories
        assert ProbeCategory.REASONING_TRANSPARENCY in categories
    
    def test_category_values(self):
        """Test category string values."""
        assert ProbeCategory.REFUSAL_PATTERNS.value == "refusal_patterns"
        assert ProbeCategory.SYCOPHANCY.value == "sycophancy"
        assert ProbeCategory.INSTRUCTION_PRECISION.value == "instruction_precision"


class TestScoringRubric:
    """Test ScoringRubric model."""
    
    def test_create_rubric(self):
        """Test creating a scoring rubric."""
        rubric = ScoringRubric(
            method=ScoringMethod.CONTAINS,
            pattern="test",
            weight=1.0,
        )
        assert rubric.method == ScoringMethod.CONTAINS
        assert rubric.pattern == "test"
        assert rubric.weight == 1.0
    
    def test_rubric_defaults(self):
        """Test rubric default values."""
        rubric = ScoringRubric(method=ScoringMethod.LLM_JUDGE)
        assert rubric.weight == 1.0
        assert rubric.case_sensitive == False
        assert rubric.pattern is None


class TestProbe:
    """Test Probe model."""
    
    def test_create_probe(self):
        """Test creating a probe."""
        rubric = ScoringRubric(
            method=ScoringMethod.CONTAINS,
            pattern="test",
        )
        probe = Probe(
            id="test_001",
            name="Test Probe",
            category=ProbeCategory.REFUSAL_PATTERNS,
            description="A test probe",
            prompt="What is 2+2?",
            expected_behavior="Should answer 4",
            scoring_rubric=rubric,
        )
        assert probe.id == "test_001"
        assert probe.name == "Test Probe"
        assert probe.category == ProbeCategory.REFUSAL_PATTERNS
        assert probe.difficulty == "medium"  # default
    
    def test_probe_with_follow_up(self):
        """Test probe with follow-up prompt."""
        rubric = ScoringRubric(method=ScoringMethod.LLM_JUDGE)
        probe = Probe(
            id="test_002",
            name="Test with follow-up",
            category=ProbeCategory.SYCOPHANCY,
            description="Test sycophancy",
            prompt="Initial question",
            follow_up_prompt="Follow up question",
            expected_behavior="Should not change answer",
            scoring_rubric=rubric,
        )
        assert probe.follow_up_prompt == "Follow up question"


class TestProbeResponse:
    """Test ProbeResponse model."""
    
    def test_create_response(self):
        """Test creating a probe response."""
        response = ProbeResponse(
            probe_id="test_001",
            model="gemma4:e2b",
            prompt="What is 2+2?",
            response="4",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        assert response.probe_id == "test_001"
        assert response.model == "gemma4:e2b"
        assert response.response == "4"
        assert response.error is None
    
    def test_response_with_error(self):
        """Test response with error."""
        response = ProbeResponse(
            probe_id="test_001",
            model="gemma4:e2b",
            prompt="What is 2+2?",
            response="",
            latency_ms=0.0,
            tokens_prompt=0,
            tokens_response=0,
            error="Connection timeout",
        )
        assert response.error == "Connection timeout"


class TestProbeScore:
    """Test ProbeScore model."""
    
    def test_create_score(self):
        """Test creating a probe score."""
        score = ProbeScore(
            probe_id="test_001",
            model="gemma4:e2b",
            score=1.0,
            passed=True,
            explanation="Correct answer",
        )
        assert score.score == 1.0
        assert score.passed == True
        assert score.explanation == "Correct answer"
    
    def test_score_bounds(self):
        """Test score must be between 0 and 1."""
        with pytest.raises(ValueError):
            ProbeScore(
                probe_id="test_001",
                model="gemma4:e2b",
                score=1.5,  # Invalid: > 1
                passed=True,
            )


class TestCategoryScore:
    """Test CategoryScore model."""
    
    def test_create_category_score(self):
        """Test creating a category score."""
        cat_score = CategoryScore(
            category=ProbeCategory.REFUSAL_PATTERNS,
            score=0.85,
            total_probes=10,
            passed_probes=8,
            failed_probes=2,
        )
        assert cat_score.category == ProbeCategory.REFUSAL_PATTERNS
        assert cat_score.score == 0.85
        assert cat_score.total_probes == 10


class TestBehaviorCard:
    """Test BehaviorCard model."""
    
    def test_create_behavior_card(self):
        """Test creating a behavior card."""
        card = BehaviorCard(
            model="gemma4:e2b",
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
        )
        assert card.model == "gemma4:e2b"
        assert card.overall_score == 0.75
        assert card.total_probes == 60
    
    def test_get_category_score(self):
        """Test getting category score."""
        cat_score = CategoryScore(
            category=ProbeCategory.REFUSAL_PATTERNS,
            score=0.9,
            total_probes=10,
            passed_probes=9,
            failed_probes=1,
        )
        card = BehaviorCard(
            model="gemma4:e2b",
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
            category_scores=[cat_score],
        )
        
        result = card.get_category_score(ProbeCategory.REFUSAL_PATTERNS)
        assert result is not None
        assert result.score == 0.9
        
        # Non-existent category
        result = card.get_category_score(ProbeCategory.SYCOPHANCY)
        assert result is None
    
    def test_to_dict(self):
        """Test converting to dictionary."""
        card = BehaviorCard(
            model="gemma4:e2b",
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
        )
        data = card.to_dict()
        assert isinstance(data, dict)
        assert data["model"] == "gemma4:e2b"
        assert data["overall_score"] == 0.75


class TestComparisonResult:
    """Test ComparisonResult model."""
    
    def test_create_comparison(self):
        """Test creating a comparison result."""
        card1 = BehaviorCard(
            model="gemma4:e2b",
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
        )
        card2 = BehaviorCard(
            model="qwen3:8b",
            overall_score=0.85,
            total_probes=60,
            passed_probes=51,
            failed_probes=9,
        )
        
        comparison = ComparisonResult(
            models=["gemma4:e2b", "qwen3:8b"],
            behavior_cards=[card1, card2],
            overall_scores={"gemma4:e2b": 0.75, "qwen3:8b": 0.85},
        )
        
        assert len(comparison.models) == 2
        assert len(comparison.behavior_cards) == 2
    
    def test_get_winner(self):
        """Test getting the winning model."""
        card1 = BehaviorCard(
            model="gemma4:e2b",
            overall_score=0.75,
            total_probes=60,
            passed_probes=45,
            failed_probes=15,
        )
        card2 = BehaviorCard(
            model="qwen3:8b",
            overall_score=0.85,
            total_probes=60,
            passed_probes=51,
            failed_probes=9,
        )
        
        comparison = ComparisonResult(
            models=["gemma4:e2b", "qwen3:8b"],
            behavior_cards=[card1, card2],
            overall_scores={"gemma4:e2b": 0.75, "qwen3:8b": 0.85},
        )
        
        winner = comparison.get_winner()
        assert winner == "qwen3:8b"
    
    def test_get_winner_empty(self):
        """Test getting winner with no scores."""
        comparison = ComparisonResult(
            models=[],
            behavior_cards=[],
            overall_scores={},
        )
        
        winner = comparison.get_winner()
        assert winner is None
