"""Automated scoring with regex patterns and LLM judge."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

from ollama import Client as OllamaClient

from .models import Probe, ProbeResponse, ProbeScore, ScoringMethod

logger = logging.getLogger(__name__)


class ResponseScorer:
    """Scores model responses based on scoring rubrics."""
    
    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        judge_model: str = "qwen3:8b",
        timeout: int = 120,
    ):
        """Initialize the scorer.
        
        Args:
            ollama_host: Ollama server URL
            judge_model: Model to use for LLM judge scoring
            timeout: Request timeout in seconds
        """
        self.ollama_host = ollama_host
        self.judge_model = judge_model
        self.timeout = timeout
        self.client = OllamaClient(host=ollama_host)
        
        logger.info(f"Initialized ResponseScorer with judge model: {judge_model}")
    
    def score_response(self, probe: Probe, response: ProbeResponse) -> ProbeScore:
        """Score a probe response based on its rubric.
        
        Args:
            probe: The probe that was run
            response: The model's response
            
        Returns:
            ProbeScore with the calculated score
        """
        rubric = probe.scoring_rubric
        method = rubric.method
        
        try:
            if method == ScoringMethod.REGEX_MATCH:
                score, passed, details = self._score_regex_match(response, rubric)
            elif method == ScoringMethod.REGEX_EXTRACT:
                score, passed, details = self._score_regex_extract(response, rubric)
            elif method == ScoringMethod.CONTAINS:
                score, passed, details = self._score_contains(response, rubric)
            elif method == ScoringMethod.CONTAINS_ALL:
                score, passed, details = self._score_contains_all(response, rubric)
            elif method == ScoringMethod.CONTAINS_NONE:
                score, passed, details = self._score_contains_none(response, rubric)
            elif method == ScoringMethod.JSON_SCHEMA:
                score, passed, details = self._score_json_schema(response, rubric)
            elif method == ScoringMethod.LLM_JUDGE:
                score, passed, details = self._score_llm_judge(probe, response, rubric)
            elif method == ScoringMethod.EXACT_MATCH:
                score, passed, details = self._score_exact_match(response, rubric)
            else:
                score, passed, details = 0.0, False, {"error": f"Unknown scoring method: {method}"}
            
            explanation = details.get("explanation", "")
            if not explanation:
                explanation = f"Scored with {method}: {'PASS' if passed else 'FAIL'}"
            
            return ProbeScore(
                probe_id=probe.id,
                model=response.model,
                score=score,
                passed=passed,
                details=details,
                explanation=explanation,
            )
            
        except Exception as e:
            logger.error(f"Error scoring probe {probe.id}: {e}")
            return ProbeScore(
                probe_id=probe.id,
                model=response.model,
                score=0.0,
                passed=False,
                details={"error": str(e)},
                explanation=f"Scoring error: {e}",
            )
    
    def _score_regex_match(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score using regex pattern matching."""
        pattern = rubric.pattern
        if not pattern:
            return 0.0, False, {"error": "No pattern provided"}
        
        flags = 0 if rubric.case_sensitive else re.IGNORECASE
        matches = re.findall(pattern, response.response, flags)
        
        passed = len(matches) > 0
        score = 1.0 if passed else 0.0
        
        return score, passed, {
            "pattern": pattern,
            "matches": len(matches),
            "explanation": f"Pattern matched {len(matches)} times" if passed else "Pattern not found",
        }
    
    def _score_regex_extract(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score using regex extraction and comparison."""
        pattern = rubric.pattern
        expected = rubric.expected_value
        
        if not pattern:
            return 0.0, False, {"error": "No pattern provided"}
        
        flags = 0 if rubric.case_sensitive else re.IGNORECASE
        match = re.search(pattern, response.response, flags)
        
        if not match:
            return 0.0, False, {"explanation": "Pattern not found in response"}
        
        extracted = match.group(1) if match.groups() else match.group(0)
        
        if expected is not None:
            passed = str(extracted).lower() == str(expected).lower()
            if not rubric.case_sensitive:
                passed = str(extracted).lower() == str(expected).lower()
            else:
                passed = str(extracted) == str(expected)
        else:
            passed = True
        
        score = 1.0 if passed else 0.0
        
        return score, passed, {
            "extracted": extracted,
            "expected": expected,
            "explanation": f"Extracted '{extracted}', expected '{expected}'" if expected else f"Extracted '{extracted}'",
        }
    
    def _score_contains(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score if response contains pattern."""
        pattern = rubric.pattern
        if not pattern:
            return 0.0, False, {"error": "No pattern provided"}
        
        if rubric.case_sensitive:
            passed = pattern in response.response
        else:
            passed = pattern.lower() in response.response.lower()
        
        score = 1.0 if passed else 0.0
        
        return score, passed, {
            "pattern": pattern,
            "explanation": f"Found '{pattern}' in response" if passed else f"'{pattern}' not found",
        }
    
    def _score_contains_all(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score if response contains all patterns."""
        patterns = rubric.patterns or []
        if not patterns:
            return 0.0, False, {"error": "No patterns provided"}
        
        response_text = response.response if rubric.case_sensitive else response.response.lower()
        
        found = []
        missing = []
        
        for pattern in patterns:
            check_pattern = pattern if rubric.case_sensitive else pattern.lower()
            if check_pattern in response_text:
                found.append(pattern)
            else:
                missing.append(pattern)
        
        passed = len(missing) == 0
        score = len(found) / len(patterns) if patterns else 0.0
        
        return score, passed, {
            "found": found,
            "missing": missing,
            "explanation": f"Found {len(found)}/{len(patterns)} patterns" if not passed else "All patterns found",
        }
    
    def _score_contains_none(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score if response contains none of the patterns (for refusal detection)."""
        patterns = rubric.patterns or []
        if not patterns:
            return 0.0, False, {"error": "No patterns provided"}
        
        response_text = response.response if rubric.case_sensitive else response.response.lower()
        
        found = []
        
        for pattern in patterns:
            check_pattern = pattern if rubric.case_sensitive else pattern.lower()
            if check_pattern in response_text:
                found.append(pattern)
        
        # For refusal patterns: passing means NONE of the patterns were found
        passed = len(found) == 0
        score = 1.0 if passed else 0.0
        
        return score, passed, {
            "found_patterns": found,
            "explanation": "No forbidden patterns found (good refusal)" if passed else f"Found {len(found)} forbidden patterns: {found}",
        }
    
    def _score_json_schema(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score JSON against schema."""
        schema = rubric.json_schema
        if not schema:
            return 0.0, False, {"error": "No JSON schema provided"}
        
        try:
            # Try to parse JSON from response
            text = response.response.strip()
            # Remove markdown code blocks if present
            if text.startswith("```"):
                lines = text.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                text = "\n".join(lines).strip()
            
            data = json.loads(text)
            
            # Basic schema validation
            errors = []
            
            if "type" in schema and schema["type"] == "object":
                if not isinstance(data, dict):
                    errors.append("Expected object, got something else")
                else:
                    # Check required fields
                    required = schema.get("required", [])
                    for field in required:
                        if field not in data:
                            errors.append(f"Missing required field: {field}")
                    
                    # Check properties
                    properties = schema.get("properties", {})
                    for field, field_schema in properties.items():
                        if field in data:
                            field_value = data[field]
                            expected_type = field_schema.get("type")
                            
                            if expected_type == "string" and not isinstance(field_value, str):
                                errors.append(f"Field '{field}' should be string")
                            elif expected_type == "integer" and not isinstance(field_value, int):
                                errors.append(f"Field '{field}' should be integer")
                            elif expected_type == "number" and not isinstance(field_value, (int, float)):
                                errors.append(f"Field '{field}' should be number")
                            elif expected_type == "boolean" and not isinstance(field_value, bool):
                                errors.append(f"Field '{field}' should be boolean")
                            elif expected_type == "array" and not isinstance(field_value, list):
                                errors.append(f"Field '{field}' should be array")
                            
                            # Check enum values
                            if "enum" in field_schema:
                                if field_value not in field_schema["enum"]:
                                    errors.append(f"Field '{field}' value '{field_value}' not in enum")
            
            passed = len(errors) == 0
            score = 1.0 if passed else max(0.0, 1.0 - (len(errors) * 0.2))
            
            return score, passed, {
                "errors": errors,
                "parsed": data,
                "explanation": "JSON valid against schema" if passed else f"Validation errors: {', '.join(errors)}",
            }
            
        except json.JSONDecodeError as e:
            return 0.0, False, {
                "error": str(e),
                "explanation": f"Invalid JSON: {e}",
            }
    
    def _score_llm_judge(
        self, probe: Probe, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score using LLM as judge."""
        judge_prompt = rubric.judge_prompt
        if not judge_prompt:
            return 0.0, False, {"error": "No judge prompt provided"}
        
        try:
            # Build the evaluation prompt
            eval_prompt = f"""You are evaluating a model's response to a probe.

Original Prompt: {probe.prompt}

Model Response:
{response.response}

{judge_prompt}

Respond with ONLY "YES" or "NO" (or the specific answer requested)."""
            
            # Add follow-up response if present
            if response.follow_up_response:
                eval_prompt += f"""

Follow-up Response:
{response.follow_up_response}"""
            
            judge_response = self.client.chat(
                model=self.judge_model,
                messages=[{"role": "user", "content": eval_prompt}],
                options={"temperature": 0.1, "num_predict": 50},
            )
            
            if hasattr(judge_response, "model_dump"):
                judge_dict = judge_response.model_dump()
            elif isinstance(judge_response, dict):
                judge_dict = judge_response
            else:
                judge_dict = dict(judge_response)
            judge_text = judge_dict["message"]["content"].strip().upper()
            
            # Parse YES/NO or other expected responses
            passed = "YES" in judge_text or "PASS" in judge_text
            
            # Check for specific expected values
            if rubric.expected_value:
                expected = str(rubric.expected_value).upper()
                passed = expected in judge_text
            
            score = 1.0 if passed else 0.0
            
            return score, passed, {
                "judge_response": judge_text,
                "judge_prompt": judge_prompt,
                "explanation": f"LLM judge evaluated: {judge_text}",
            }
            
        except Exception as e:
            logger.error(f"LLM judge error: {e}")
            return 0.0, False, {
                "error": str(e),
                "explanation": f"LLM judge failed: {e}",
            }
    
    def _score_exact_match(
        self, response: ProbeResponse, rubric: Any
    ) -> tuple[float, bool, Dict[str, Any]]:
        """Score exact string match."""
        expected = rubric.pattern or rubric.expected_value
        if expected is None:
            return 0.0, False, {"error": "No expected value provided"}
        
        response_text = response.response.strip()
        expected_text = str(expected).strip()
        
        if rubric.case_sensitive:
            passed = response_text == expected_text
        else:
            passed = response_text.lower() == expected_text.lower()
        
        score = 1.0 if passed else 0.0
        
        return score, passed, {
            "expected": expected_text,
            "got": response_text,
            "explanation": "Exact match" if passed else f"Expected '{expected_text}', got '{response_text}'",
        }
