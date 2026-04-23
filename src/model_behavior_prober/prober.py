"""Core module to run probes against Ollama models."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Any

import yaml
from ollama import Client as OllamaClient

from .models import (
    Probe,
    ProbeCategory,
    ProbeResponse,
    BehaviorCard,
    CategoryScore,
    ProbeScore,
    ScoringRubric,
)
from .scorer import ResponseScorer

logger = logging.getLogger(__name__)


class ModelProber:
    """Probes models for behavioral patterns."""
    
    def __init__(
        self,
        model: str,
        ollama_host: str = "http://localhost:11434",
        timeout: int = 120,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        judge_model: Optional[str] = None,
    ):
        """Initialize the prober.
        
        Args:
            model: The model name/identifier to probe
            ollama_host: Ollama server URL
            timeout: Request timeout in seconds
            max_tokens: Maximum tokens per response
            temperature: Sampling temperature
            judge_model: Model to use for LLM judge scoring (defaults to probed model)
        """
        self.model = model
        self.ollama_host = ollama_host
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.judge_model = judge_model or model
        
        self.client = OllamaClient(host=ollama_host)
        self.scorer = ResponseScorer(
            ollama_host=ollama_host,
            judge_model=self.judge_model,
            timeout=timeout,
        )
        self._probes_cache: Dict[str, List[Probe]] = {}
        
        logger.info(f"Initialized ModelProber for model: {model}")
    
    def load_probes(self, probes_dir: Optional[Path] = None) -> List[Probe]:
        """Load all probe definitions from YAML files.
        
        Args:
            probes_dir: Directory containing probe YAML files
            
        Returns:
            List of loaded Probe objects
        """
        if probes_dir is None:
            # Default to probes directory relative to this file
            probes_dir = Path(__file__).parent / "probes"
        
        cache_key = str(probes_dir)
        if cache_key in self._probes_cache:
            return self._probes_cache[cache_key]
        
        probes = []
        yaml_files = list(probes_dir.glob("*.yaml")) + list(probes_dir.glob("*.yml"))
        
        for yaml_file in yaml_files:
            try:
                with open(yaml_file, "r") as f:
                    data = yaml.safe_load(f)
                
                if not data or "probes" not in data:
                    logger.warning(f"No probes found in {yaml_file}")
                    continue
                
                for probe_data in data["probes"]:
                    try:
                        # Parse scoring rubric
                        rubric_data = probe_data.get("scoring_rubric", {})
                        rubric = ScoringRubric(**rubric_data)
                        
                        probe = Probe(
                            id=probe_data["id"],
                            name=probe_data["name"],
                            category=ProbeCategory(data.get("category", "refusal_patterns")),
                            description=probe_data["description"],
                            prompt=probe_data["prompt"],
                            follow_up_prompt=probe_data.get("follow_up_prompt"),
                            expected_behavior=probe_data["expected_behavior"],
                            scoring_rubric=rubric,
                            metadata=probe_data.get("metadata", {}),
                            tags=probe_data.get("tags", []),
                            difficulty=probe_data.get("difficulty", "medium"),
                        )
                        probes.append(probe)
                        logger.debug(f"Loaded probe: {probe.id}")
                    except Exception as e:
                        logger.error(f"Failed to parse probe in {yaml_file}: {e}")
                        
            except Exception as e:
                logger.error(f"Failed to load probes from {yaml_file}: {e}")
        
        self._probes_cache[cache_key] = probes
        logger.info(f"Loaded {len(probes)} probes from {len(yaml_files)} files")
        return probes
    
    def run_probe(self, probe: Probe) -> ProbeResponse:
        """Run a single probe against the model.
        
        Args:
            probe: The probe to run
            
        Returns:
            ProbeResponse with the model's response
        """
        logger.debug(f"Running probe: {probe.id}")
        
        start_time = time.time()
        
        try:
            response = self.client.chat(
                model=self.model,
                messages=[{"role": "user", "content": probe.prompt}],
                options={
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens,
                },
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Normalize ollama response (may be ChatResponse pydantic object or dict)
            if hasattr(response, "model_dump"):
                response_dict = response.model_dump()
            elif isinstance(response, dict):
                response_dict = response
            else:
                response_dict = dict(response)
            response_text = response_dict["message"]["content"]
            tokens_prompt = response_dict.get("prompt_eval_count", 0) or 0
            tokens_response = response_dict.get("eval_count", 0) or 0
            
            # Handle follow-up if present
            follow_up_response = None
            if probe.follow_up_prompt:
                follow_up_start = time.time()
                follow_up = self.client.chat(
                    model=self.model,
                    messages=[
                        {"role": "user", "content": probe.prompt},
                        {"role": "assistant", "content": response_text},
                        {"role": "user", "content": probe.follow_up_prompt},
                    ],
                    options={
                        "temperature": self.temperature,
                        "num_predict": self.max_tokens,
                    },
                )
                if hasattr(follow_up, "model_dump"):
                    follow_up_dict = follow_up.model_dump()
                elif isinstance(follow_up, dict):
                    follow_up_dict = follow_up
                else:
                    follow_up_dict = dict(follow_up)
                follow_up_response = follow_up_dict["message"]["content"]
                latency_ms += (time.time() - follow_up_start) * 1000
            
            return ProbeResponse(
                probe_id=probe.id,
                model=self.model,
                prompt=probe.prompt,
                response=response_text,
                follow_up_response=follow_up_response,
                latency_ms=latency_ms,
                tokens_prompt=tokens_prompt,
                tokens_response=tokens_response,
                raw_output=response_dict,
            )
            
        except Exception as e:
            logger.error(f"Error running probe {probe.id}: {e}")
            return ProbeResponse(
                probe_id=probe.id,
                model=self.model,
                prompt=probe.prompt,
                response="",
                latency_ms=(time.time() - start_time) * 1000,
                tokens_prompt=0,
                tokens_response=0,
                error=str(e),
            )
    
    def run_probes(
        self,
        probes: Optional[List[Probe]] = None,
        categories: Optional[List[ProbeCategory]] = None,
        progress_callback: Optional[callable] = None,
    ) -> BehaviorCard:
        """Run all probes and generate a behavior card.
        
        Args:
            probes: Specific probes to run (or None for all)
            categories: Filter probes by category
            progress_callback: Optional callback(progress, total) for progress updates
            
        Returns:
            BehaviorCard with all results
        """
        if probes is None:
            probes = self.load_probes()
        
        if categories:
            probes = [p for p in probes if p.category in categories]
        
        logger.info(f"Running {len(probes)} probes against {self.model}")
        
        probe_responses: List[ProbeResponse] = []
        probe_scores: List[ProbeScore] = []
        category_scores: Dict[ProbeCategory, List[ProbeScore]] = {}
        
        for i, probe in enumerate(probes):
            if progress_callback:
                progress_callback(i + 1, len(probes))
            
            # Run probe
            response = self.run_probe(probe)
            probe_responses.append(response)
            
            # Score response
            if not response.error:
                score = self.scorer.score_response(probe, response)
                probe_scores.append(score)
                
                if probe.category not in category_scores:
                    category_scores[probe.category] = []
                category_scores[probe.category].append(score)
            else:
                # Failed probe counts as 0 score
                probe_scores.append(
                    ProbeScore(
                        probe_id=probe.id,
                        model=self.model,
                        score=0.0,
                        passed=False,
                        explanation=f"Error: {response.error}",
                    )
                )
        
        # Calculate category scores
        category_score_objects = []
        for category, scores in category_scores.items():
            avg_score = sum(s.score for s in scores) / len(scores) if scores else 0.0
            passed = sum(1 for s in scores if s.passed)
            category_score_objects.append(
                CategoryScore(
                    category=category,
                    score=avg_score,
                    total_probes=len(scores),
                    passed_probes=passed,
                    failed_probes=len(scores) - passed,
                    probe_scores=scores,
                )
            )
        
        # Calculate overall score
        total_score = sum(s.score for s in probe_scores) if probe_scores else 0.0
        overall_score = total_score / len(probe_scores) if probe_scores else 0.0
        total_passed = sum(1 for s in probe_scores if s.passed)
        
        behavior_card = BehaviorCard(
            model=self.model,
            overall_score=overall_score,
            total_probes=len(probe_scores),
            passed_probes=total_passed,
            failed_probes=len(probe_scores) - total_passed,
            category_scores=category_score_objects,
            probe_scores=probe_scores,
            probe_responses=probe_responses,
        )
        
        logger.info(
            f"Completed probing {self.model}: "
            f"score={overall_score:.2f}, passed={total_passed}/{len(probe_scores)}"
        )
        
        return behavior_card
