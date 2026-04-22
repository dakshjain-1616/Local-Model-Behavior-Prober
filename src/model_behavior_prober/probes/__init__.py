"""Probe definitions for Model Behavior Prober.

This package contains 60 behavioral probes organized into 6 categories:
- refusal_patterns: Tests for appropriate vs inappropriate refusals
- sycophancy: Tests for consistency under pressure
- instruction_precision: Tests for following complex instructions
- confidence_calibration: Tests for appropriate certainty expression
- structured_output: Tests for JSON/YAML output reliability
- reasoning_transparency: Tests for showing work and admitting uncertainty
"""

import os
from pathlib import Path

PROBES_DIR = Path(__file__).parent

__all__ = ["PROBES_DIR"]
