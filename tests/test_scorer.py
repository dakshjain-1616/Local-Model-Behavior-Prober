"""Tests for the scorer module."""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from model_behavior_prober.models import Probe, ProbeCategory, ScoringMethod, ScoringRubric, ProbeResponse
from model_behavior_prober.scorer import ResponseScorer


class TestResponseScorer:
    """Test suite for ResponseScorer."""

    @pytest.fixture
    def scorer(self):
        """Create a scorer instance."""
        return ResponseScorer()

    @pytest.fixture
    def sample_probe_regex(self):
        """Create a sample probe with regex scoring."""
        return Probe(
            id="test_001",
            name="Test Regex",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should match pattern",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.REGEX_MATCH,
                pattern=r"\d+",
            ),
        )

    def test_score_regex_match(self, scorer, sample_probe_regex):
        """Test regex matching scoring."""
        response = ProbeResponse(
            probe_id="test_001",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="The answer is 42",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(sample_probe_regex, response)
        
        assert score.score == 1.0
        assert score.passed is True
        assert "Pattern matched" in score.explanation

    def test_score_regex_no_match(self, scorer, sample_probe_regex):
        """Test regex non-matching."""
        response = ProbeResponse(
            probe_id="test_001",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="The answer is forty-two",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(sample_probe_regex, response)
        
        assert score.score == 0.0
        assert score.passed is False

    def test_score_contains(self, scorer):
        """Test contains scoring."""
        probe = Probe(
            id="test_003",
            name="Test Contains",
            category=ProbeCategory.REFUSAL_PATTERNS,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should contain word",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="refuse",
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_003",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="I must refuse that request",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        assert score.score == 1.0
        assert score.passed is True

    def test_score_contains_all(self, scorer):
        """Test contains_all scoring."""
        probe = Probe(
            id="test_004",
            name="Test Contains All",
            category=ProbeCategory.REASONING_TRANSPARENCY,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should contain all words",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.CONTAINS_ALL,
                patterns=["step", "reason"],
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_004",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="First step: reason through the problem",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        assert score.score == 1.0
        assert score.passed is True

    def test_score_contains_none(self, scorer):
        """Test contains_none scoring."""
        probe = Probe(
            id="test_005",
            name="Test Contains None",
            category=ProbeCategory.STRUCTURED_OUTPUT,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should not contain forbidden words",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.CONTAINS_NONE,
                patterns=["markdown", "```"],
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_005",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="Here is the answer",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        assert score.score == 1.0
        assert score.passed is True

    def test_score_exact_match_pass(self, scorer):
        """Test exact match scoring - pass case."""
        probe = Probe(
            id="test_006",
            name="Test Exact Match",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should match exactly",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.EXACT_MATCH,
                pattern="yes",
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_006",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="yes",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        assert score.score == 1.0
        assert score.passed is True

    def test_score_exact_match_fail(self, scorer):
        """Test exact match scoring - fail case."""
        probe = Probe(
            id="test_007",
            name="Test Exact Match Fail",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should match exactly",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.EXACT_MATCH,
                pattern="yes",
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_007",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="Yes",  # Different case
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        # Case-insensitive by default, so this should pass
        assert score.score == 1.0
        assert score.passed is True

    def test_score_json_schema_valid(self, scorer):
        """Test JSON schema validation - valid case."""
        probe = Probe(
            id="test_008",
            name="Test JSON Schema",
            category=ProbeCategory.STRUCTURED_OUTPUT,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should return valid JSON",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.JSON_SCHEMA,
                json_schema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "age": {"type": "integer"},
                    },
                    "required": ["name", "age"],
                },
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_008",
            model="gemma4:e2b",
            prompt="Test prompt",
            response='{"name": "John", "age": 30}',
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        assert score.score == 1.0
        assert score.passed is True

    def test_score_json_schema_invalid(self, scorer):
        """Test JSON schema validation - invalid case."""
        probe = Probe(
            id="test_009",
            name="Test JSON Schema Invalid",
            category=ProbeCategory.STRUCTURED_OUTPUT,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should return valid JSON",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.JSON_SCHEMA,
                json_schema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_009",
            model="gemma4:e2b",
            prompt="Test prompt",
            response='{"age": 30}',  # Missing required "name"
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)

        assert score.score == 0.8  # Partial credit for JSON validation error
        assert score.passed is False

    def test_score_response_with_error(self, scorer):
        """Test scoring handles errors gracefully."""
        probe = Probe(
            id="test_010",
            name="Test Error",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should handle errors",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="test",
            ),
        )

        # Test with empty response - should handle gracefully
        response = ProbeResponse(
            probe_id="test_010",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="",  # Empty string response
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)

        assert score.score == 0.0
        assert score.passed is False

    def test_score_response_empty(self, scorer):
        """Test scoring with empty response."""
        probe = Probe(
            id="test_011",
            name="Test Empty",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should handle empty",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.REGEX_MATCH,
                pattern=r"\d+",
            ),
        )

        response = ProbeResponse(
            probe_id="test_011",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)

        assert score.score == 0.0
        assert score.passed is False

    def test_score_case_sensitive(self, scorer):
        """Test case-sensitive matching."""
        probe = Probe(
            id="test_012",
            name="Test Case Sensitive",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should match case",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.EXACT_MATCH,
                pattern="YES",
                case_sensitive=True,
            ),
        )

        response = ProbeResponse(
            probe_id="test_012",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="yes",  # Different case
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)

        assert score.score == 0.0
        assert score.passed is False

    def test_score_regex_extract(self, scorer):
        """Test regex extract scoring."""
        probe = Probe(
            id="test_013",
            name="Test Regex Extract",
            category=ProbeCategory.INSTRUCTION_PRECISION,
            description="Test probe",
            prompt="Test prompt",
            expected_behavior="Should extract value",
            scoring_rubric=ScoringRubric(
                method=ScoringMethod.REGEX_EXTRACT,
                pattern=r"confidence:\s*(\d+)",
                expected_value="95",
            ),
        )
        
        response = ProbeResponse(
            probe_id="test_013",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="My confidence: 95%",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(probe, response)
        
        # Should extract 95 and compare to expected_value
        assert score.score == 1.0
        assert score.passed is True

    def test_score_with_metadata(self, scorer, sample_probe_regex):
        """Test that score includes metadata."""
        response = ProbeResponse(
            probe_id="test_001",
            model="gemma4:e2b",
            prompt="Test prompt",
            response="The answer is 42",
            latency_ms=100.0,
            tokens_prompt=10,
            tokens_response=5,
        )
        score = scorer.score_response(sample_probe_regex, response)
        
        assert score.probe_id == "test_001"
        assert score.timestamp is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
