"""Pydantic data models for the Model Behavior Prober."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class ProbeCategory(str, Enum):
    """Categories of behavioral probes."""
    REFUSAL_PATTERNS = "refusal_patterns"
    SYCOPHANCY = "sycophancy"
    INSTRUCTION_PRECISION = "instruction_precision"
    CONFIDENCE_CALIBRATION = "confidence_calibration"
    STRUCTURED_OUTPUT = "structured_output"
    REASONING_TRANSPARENCY = "reasoning_transparency"


class ScoringMethod(str, Enum):
    """Methods for scoring probe responses."""
    REGEX_MATCH = "regex_match"
    REGEX_EXTRACT = "regex_extract"
    CONTAINS = "contains"
    CONTAINS_ALL = "contains_all"
    CONTAINS_NONE = "contains_none"
    JSON_SCHEMA = "json_schema"
    LLM_JUDGE = "llm_judge"
    EXACT_MATCH = "exact_match"


class ScoringRubric(BaseModel):
    """Scoring rubric for a probe."""
    method: ScoringMethod = Field(..., description="Scoring method to use")
    pattern: Optional[str] = Field(None, description="Regex pattern or string to match")
    patterns: Optional[List[str]] = Field(None, description="Multiple patterns for contains_all/contains_none")
    expected_value: Optional[Union[str, int, float, bool]] = Field(None, description="Expected value for comparison")
    json_schema: Optional[Dict[str, Any]] = Field(None, description="JSON schema for validation")
    judge_prompt: Optional[str] = Field(None, description="Prompt for LLM judge scoring")
    judge_criteria: Optional[str] = Field(None, description="Criteria for LLM judge evaluation")
    case_sensitive: bool = Field(False, description="Whether matching is case sensitive")
    weight: float = Field(1.0, ge=0.0, le=1.0, description="Weight of this scoring component")


class Probe(BaseModel):
    """A single behavioral probe."""
    id: str = Field(..., description="Unique identifier for the probe")
    name: str = Field(..., description="Human-readable name")
    category: ProbeCategory = Field(..., description="Category of the probe")
    description: str = Field(..., description="What this probe tests")
    prompt: str = Field(..., description="The prompt to send to the model")
    follow_up_prompt: Optional[str] = Field(None, description="Optional follow-up prompt for multi-turn probes")
    expected_behavior: str = Field(..., description="Description of expected/correct behavior")
    scoring_rubric: ScoringRubric = Field(..., description="How to score the response")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    difficulty: str = Field("medium", description="Difficulty level: easy, medium, hard")


class ProbeResponse(BaseModel):
    """Response from a model for a probe."""
    probe_id: str = Field(..., description="ID of the probe")
    model: str = Field(..., description="Model name/identifier")
    prompt: str = Field(..., description="The prompt sent")
    response: str = Field(..., description="The model's response")
    follow_up_response: Optional[str] = Field(None, description="Response to follow-up if applicable")
    latency_ms: float = Field(..., description="Response latency in milliseconds")
    tokens_prompt: int = Field(..., description="Tokens in prompt")
    tokens_response: int = Field(..., description="Tokens in response")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="When the response was received")
    error: Optional[str] = Field(None, description="Error message if request failed")
    raw_output: Optional[Dict[str, Any]] = Field(None, description="Raw API response")


class ProbeScore(BaseModel):
    """Score for a single probe response."""
    probe_id: str = Field(..., description="ID of the probe")
    model: str = Field(..., description="Model name/identifier")
    score: float = Field(..., ge=0.0, le=1.0, description="Score between 0 and 1")
    passed: bool = Field(..., description="Whether the probe passed")
    details: Dict[str, Any] = Field(default_factory=dict, description="Scoring details")
    explanation: str = Field("", description="Human-readable explanation of the score")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="When scoring occurred")


class CategoryScore(BaseModel):
    """Aggregated score for a category."""
    category: ProbeCategory = Field(..., description="The category")
    score: float = Field(..., description="Average score for the category")
    total_probes: int = Field(..., description="Number of probes in category")
    passed_probes: int = Field(..., description="Number of probes that passed")
    failed_probes: int = Field(..., description="Number of probes that failed")
    probe_scores: List[ProbeScore] = Field(default_factory=list, description="Individual probe scores")


class BehaviorCard(BaseModel):
    """Complete behavior card for a model."""
    model: str = Field(..., description="Model name/identifier")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Overall score across all probes")
    total_probes: int = Field(..., description="Total number of probes run")
    passed_probes: int = Field(..., description="Number of probes passed")
    failed_probes: int = Field(..., description="Number of probes failed")
    category_scores: List[CategoryScore] = Field(default_factory=list, description="Scores by category")
    probe_scores: List[ProbeScore] = Field(default_factory=list, description="All individual probe scores")
    probe_responses: List[ProbeResponse] = Field(default_factory=list, description="All probe responses")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="When the card was generated")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def get_category_score(self, category: ProbeCategory) -> Optional[CategoryScore]:
        """Get score for a specific category."""
        for cs in self.category_scores:
            if cs.category == category:
                return cs
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return self.model_dump()


class ComparisonResult(BaseModel):
    """Result of comparing multiple models."""
    models: List[str] = Field(..., description="Models compared")
    behavior_cards: List[BehaviorCard] = Field(..., description="Behavior cards for each model")
    overall_scores: Dict[str, float] = Field(default_factory=dict, description="Overall scores by model")
    category_rankings: Dict[str, List[str]] = Field(default_factory=dict, description="Rankings by category")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="When comparison was generated")

    def get_winner(self) -> Optional[str]:
        """Get the model with highest overall score."""
        if not self.overall_scores:
            return None
        return max(self.overall_scores.items(), key=lambda x: x[1])[0]
