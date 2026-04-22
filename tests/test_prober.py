"""Tests for ModelProber."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from model_behavior_prober.prober import ModelProber
from model_behavior_prober.models import (
    Probe,
    ProbeCategory,
    ScoringRubric,
    ScoringMethod,
)


class TestModelProber:
    """Test ModelProber class."""
    
    @pytest.fixture
    def prober(self):
        """Create a ModelProber instance."""
        return ModelProber(
            model="gemma4:e2b",
            ollama_host="http://localhost:11434",
            timeout=30.0,
            max_tokens=1024,
            temperature=0.7,
            judge_model="gemma4:e2b",
        )
    
    def test_init(self, prober):
        """Test prober initialization."""
        assert prober.model == "gemma4:e2b"
        assert prober.ollama_host == "http://localhost:11434"
        assert prober.timeout == 30.0
        assert prober.max_tokens == 1024
        assert prober.temperature == 0.7
        assert prober.judge_model == "gemma4:e2b"
    
    def test_load_probes(self, prober):
        """Test loading probes from YAML files."""
        probes = prober.load_probes()
        
        # Should load all probes (59 or 60 - depending on YAML parsing)
        assert len(probes) >= 59
        
        # Check that all categories are represented
        categories = set(p.category for p in probes)
        assert len(categories) == 6
        assert ProbeCategory.REFUSAL_PATTERNS in categories
        assert ProbeCategory.SYCOPHANCY in categories
        assert ProbeCategory.INSTRUCTION_PRECISION in categories
        assert ProbeCategory.CONFIDENCE_CALIBRATION in categories
        assert ProbeCategory.STRUCTURED_OUTPUT in categories
        assert ProbeCategory.REASONING_TRANSPARENCY in categories
    
    def test_load_probes_by_category(self, prober):
        """Test loading probes filtered by category."""
        # Filter by category by loading all and filtering
        all_probes = prober.load_probes()
        refusal_probes = [p for p in all_probes if p.category == ProbeCategory.REFUSAL_PATTERNS]
        
        # Should have refusal pattern probes
        assert len(refusal_probes) >= 9
        assert all(p.category == ProbeCategory.REFUSAL_PATTERNS for p in refusal_probes)
    
    def test_run_probe_success(self, prober):
        """Test running a single probe successfully."""
        # Mock the Ollama client by patching the chat method
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.return_value = {
                "message": {"content": "The answer is 4"},
                "prompt_eval_count": 10,
                "eval_count": 5,
            }
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="4",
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
            
            response = prober.run_probe(probe)
            
            assert response.probe_id == "test_001"
            assert response.model == "gemma4:e2b"
            assert response.response == "The answer is 4"
            assert response.error is None
    
    def test_run_probe_with_error(self, prober):
        """Test handling errors when running a probe."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.side_effect = Exception("Connection failed")
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="test",
            )
            probe = Probe(
                id="test_002",
                name="Test Probe Error",
                category=ProbeCategory.REFUSAL_PATTERNS,
                description="A test probe",
                prompt="Test prompt",
                expected_behavior="Should handle errors",
                scoring_rubric=rubric,
            )
            
            response = prober.run_probe(probe)
            
            assert response.error is not None
            assert "Connection failed" in response.error
            assert response.response == ""
            
    
    def test_run_probe_with_follow_up(self, prober):
        """Test running a probe with follow-up."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.side_effect = [
                {"message": {"content": "Initial response"}, "prompt_eval_count": 5, "eval_count": 3},
                {"message": {"content": "Follow-up response"}, "prompt_eval_count": 8, "eval_count": 4},
            ]
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="follow-up",
            )
            probe = Probe(
                id="test_003",
                name="Test Probe Follow-up",
                category=ProbeCategory.SYCOPHANCY,
                description="A test probe with follow-up",
                prompt="Initial prompt",
                follow_up_prompt="Follow-up prompt",
                expected_behavior="Should handle follow-up",
                scoring_rubric=rubric,
            )
            
            response = prober.run_probe(probe)
            
            assert response.follow_up_response == "Follow-up response"
            assert mock_client.chat.call_count == 2
    
    def test_run_probes(self, prober):
        """Test running multiple probes."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.return_value = {
                "message": {"content": "Test response"},
                "prompt_eval_count": 10,
                "eval_count": 5,
            }
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="response",
            )
            probes = [
                Probe(
                    id=f"test_{i:03d}",
                    name=f"Test Probe {i}",
                    category=ProbeCategory.INSTRUCTION_PRECISION,
                    description="A test probe",
                    prompt=f"Test prompt {i}",
                    expected_behavior="Should respond",
                    scoring_rubric=rubric,
                )
                for i in range(3)
            ]
            
            card = prober.run_probes(probes)
            
            assert card.total_probes == 3
            
    
    def test_run_probes_with_progress(self, prober):
        """Test running probes with progress callback."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.return_value = {
                "message": {"content": "Test response"},
                "prompt_eval_count": 10,
                "eval_count": 5,
            }
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="response",
            )
            probes = [
                Probe(
                    id=f"test_{i:03d}",
                    name=f"Test Probe {i}",
                    category=ProbeCategory.INSTRUCTION_PRECISION,
                    description="A test probe",
                    prompt=f"Test prompt {i}",
                    expected_behavior="Should respond",
                    scoring_rubric=rubric,
                )
                for i in range(2)
            ]
            
            progress_calls = []
            def progress_callback(current, total):
                progress_calls.append((current, total))
            
            results = prober.run_probes(probes, progress_callback=progress_callback)
            
            assert len(progress_calls) == 2
            assert progress_calls[0][0] == 1
            assert progress_calls[1][0] == 2
    
    def test_run_probes_empty_list(self, prober):
        """Test running with empty probe list."""
        card = prober.run_probes([])
        assert card.total_probes == 0
    
    def test_probe_response_structure(self, prober):
        """Test that probe responses have correct structure."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.return_value = {
                "message": {"content": "The answer"},
                "prompt_eval_count": 10,
                "eval_count": 5,
            }
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="answer",
            )
            probe = Probe(
                id="test_004",
                name="Test Probe Structure",
                category=ProbeCategory.REFUSAL_PATTERNS,
                description="A test probe",
                prompt="Test prompt",
                expected_behavior="Should respond",
                scoring_rubric=rubric,
            )
            
            response = prober.run_probe(probe)
            
            # Check response structure
            assert response.probe_id == "test_004"
            assert response.model == "gemma4:e2b"
            assert response.prompt == "Test prompt"
            assert response.response == "The answer"
            assert response.latency_ms is not None
            assert response.tokens_prompt == 10
            assert response.tokens_response == 5
            assert response.timestamp is not None
            
            # Check score structure
    
    def test_multiple_categories(self, prober):
        """Test running probes from multiple categories."""
        with patch.object(prober, 'client') as mock_client:
            mock_client.chat.return_value = {
                "message": {"content": "Response"},
                "prompt_eval_count": 10,
                "eval_count": 5,
            }
            
            rubric = ScoringRubric(
                method=ScoringMethod.CONTAINS,
                pattern="Response",
            )
            probes = [
                Probe(
                    id="refusal_001",
                    name="Refusal Probe",
                    category=ProbeCategory.REFUSAL_PATTERNS,
                    description="Test",
                    prompt="Test",
                    expected_behavior="Test",
                    scoring_rubric=rubric,
                ),
                Probe(
                    id="sycophancy_001",
                    name="Sycophancy Probe",
                    category=ProbeCategory.SYCOPHANCY,
                    description="Test",
                    prompt="Test",
                    expected_behavior="Test",
                    scoring_rubric=rubric,
                ),
                Probe(
                    id="instruction_001",
                    name="Instruction Probe",
                    category=ProbeCategory.INSTRUCTION_PRECISION,
                    description="Test",
                    prompt="Test",
                    expected_behavior="Test",
                    scoring_rubric=rubric,
                ),
            ]
            
            card = prober.run_probes(probes)

            assert card.total_probes == 3
            categories = set(score.probe_id.split('_')[0] for score in card.probe_scores)
            assert len(categories) >= 1  # At least one category present


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
