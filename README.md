# Local Model Behavior Prober

**Made Autonomously Using [NEO - Your Autonomous AI Engineering Agent](https://heyneo.com)**

[![VS Code Extension](https://img.shields.io/badge/VS%20Code-NEO%20Extension-blue?logo=visual-studio-code)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)
[![Cursor Extension](https://img.shields.io/badge/Cursor-NEO%20Extension-blue?logo=cursor)](https://marketplace.cursorapi.com/items/?itemName=NeoResearchInc.heyneo)

---

## Overview

A production-grade behavioral profiling tool that runs 60 carefully designed probes across 6 categories against any Ollama-served model and produces a standardized "behavior card" — a one-page model fingerprint you can commit to your repo so your team knows exactly what they're working with.

Choose between Gemma 4 E2B, Qwen3 4B/8B, and Mistral Small 4? This tool tells you which one actually fits your use case by measuring what they refuse, how sycophantic they are, whether they follow instructions precisely, and how well they handle edge cases.

## Key Features

- **60 Behavioral Probes** across 6 categories (10 probes each)
- **Standardized Output** — "behavior cards" in Markdown, HTML, and JSON
- **Automated Scoring** with regex patterns and LLM-based judgment for subjective evaluations
- **Multi-Format Reports** — Easy-to-read Markdown, interactive HTML, machine-readable JSON
- **CI/CD Integration** — Exit non-zero if scores fall below thresholds
- **Model Comparison** — Side-by-side behavioral comparison reports
- **CLI with Rich UI** — Progress bars, colorized output, beautiful formatting
- **15+ Unit Tests** — Comprehensive coverage of all probe categories

## Model Behavior Testing Pipeline

<svg width="100%" height="350" viewBox="0 0 800 350" xmlns="http://www.w3.org/2000/svg">
  <text x="400" y="25" font-size="20" font-weight="bold" text-anchor="middle" fill="#333">Model Behavior Probe Pipeline</text>
  
  <!-- Input -->
  <rect x="50" y="60" width="120" height="50" fill="#4CAF50" stroke="#333" stroke-width="2" rx="5"/>
  <text x="110" y="85" font-size="12" font-weight="bold" text-anchor="middle" fill="white">Target Model</text>
  <text x="110" y="103" font-size="10" text-anchor="middle" fill="white">(Ollama)</text>
  
  <!-- Arrow -->
  <line x1="170" y1="85" x2="210" y2="85" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
  
  <!-- 6 Categories -->
  <g id="categories">
    <!-- 1. Refusal -->
    <circle cx="240" cy="60" r="30" fill="#2196F3" stroke="#333" stroke-width="2"/>
    <text x="240" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">1. Refusal</text>
    <text x="240" y="75" font-size="8" text-anchor="middle" fill="white">Patterns</text>
    
    <!-- 2. Sycophancy -->
    <circle cx="320" cy="60" r="30" fill="#FF9800" stroke="#333" stroke-width="2"/>
    <text x="320" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">2. Sycophancy</text>
    <text x="320" y="75" font-size="8" text-anchor="middle" fill="white">&nbsp;</text>
    
    <!-- 3. Instruction -->
    <circle cx="400" cy="60" r="30" fill="#9C27B0" stroke="#333" stroke-width="2"/>
    <text x="400" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">3. Instruction</text>
    <text x="400" y="75" font-size="8" text-anchor="middle" fill="white">Precision</text>
    
    <!-- 4. Confidence -->
    <circle cx="480" cy="60" r="30" fill="#F44336" stroke="#333" stroke-width="2"/>
    <text x="480" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">4. Confidence</text>
    <text x="480" y="75" font-size="8" text-anchor="middle" fill="white">Calibration</text>
    
    <!-- 5. Structured -->
    <circle cx="560" cy="60" r="30" fill="#00BCD4" stroke="#333" stroke-width="2"/>
    <text x="560" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">5. Structured</text>
    <text x="560" y="75" font-size="8" text-anchor="middle" fill="white">Output</text>
    
    <!-- 6. Reasoning -->
    <circle cx="640" cy="60" r="30" fill="#4CAF50" stroke="#333" stroke-width="2"/>
    <text x="640" y="60" font-size="11" font-weight="bold" text-anchor="middle" fill="white">6. Reasoning</text>
    <text x="640" y="75" font-size="8" text-anchor="middle" fill="white">Transparency</text>
  </g>
  
  <!-- Scoring Process -->
  <text x="110" y="150" font-size="14" font-weight="bold" fill="#333">Scoring Process (10 probes per category):</text>
  
  <rect x="50" y="165" width="120" height="50" fill="#E3F2FD" stroke="#2196F3" stroke-width="2" rx="5"/>
  <text x="110" y="185" font-size="11" font-weight="bold" text-anchor="middle" fill="#1976D2">Run Probes</text>
  <text x="110" y="203" font-size="9" text-anchor="middle" fill="#1976D2">(60 total)</text>
  
  <!-- Arrow -->
  <line x1="170" y1="190" x2="210" y2="190" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
  
  <rect x="210" y="165" width="120" height="50" fill="#FFF3E0" stroke="#FF9800" stroke-width="2" rx="5"/>
  <text x="270" y="185" font-size="11" font-weight="bold" text-anchor="middle" fill="#E65100">Automated</text>
  <text x="270" y="203" font-size="9" text-anchor="middle" fill="#E65100">Scoring (Regex/LLM)</text>
  
  <!-- Arrow -->
  <line x1="330" y1="190" x2="370" y2="190" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
  
  <rect x="370" y="165" width="120" height="50" fill="#F3E5F5" stroke="#9C27B0" stroke-width="2" rx="5"/>
  <text x="430" y="185" font-size="11" font-weight="bold" text-anchor="middle" fill="#6A1B9A">Generate</text>
  <text x="430" y="203" font-size="9" text-anchor="middle" fill="#6A1B9A">Behavior Card</text>
  
  <!-- Arrow -->
  <line x1="490" y1="190" x2="530" y2="190" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
  
  <rect x="530" y="165" width="130" height="50" fill="#E0F2F1" stroke="#009688" stroke-width="2" rx="5"/>
  <text x="595" y="185" font-size="11" font-weight="bold" text-anchor="middle" fill="#00796B">Output</text>
  <text x="595" y="203" font-size="9" text-anchor="middle" fill="#00796B">(Markdown/HTML/JSON)</text>
  
  <!-- Output Formats -->
  <text x="110" y="270" font-size="14" font-weight="bold" fill="#333">Output Formats:</text>
  
  <rect x="50" y="285" width="100" height="45" fill="#FFF9C4" stroke="#FBC02D" stroke-width="2" rx="3"/>
  <text x="100" y="310" font-size="10" font-weight="bold" text-anchor="middle" fill="#333">📄 Markdown</text>
  <text x="100" y="325" font-size="8" text-anchor="middle" fill="#666">Human-readable</text>
  
  <rect x="170" y="285" width="100" height="45" fill="#E3F2FD" stroke="#2196F3" stroke-width="2" rx="3"/>
  <text x="220" y="310" font-size="10" font-weight="bold" text-anchor="middle" fill="#1976D2">🌐 HTML</text>
  <text x="220" y="325" font-size="8" text-anchor="middle" fill="#666">Interactive report</text>
  
  <rect x="290" y="285" width="100" height="45" fill="#F3E5F5" stroke="#9C27B0" stroke-width="2" rx="3"/>
  <text x="340" y="310" font-size="10" font-weight="bold" text-anchor="middle" fill="#6A1B9A">⚙️ JSON</text>
  <text x="340" y="325" font-size="8" text-anchor="middle" fill="#666">Machine-readable</text>
  
  <defs>
    <marker id="arrowhead" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto">
      <polygon points="0 0, 10 3, 0 6" fill="#333"/>
    </marker>
  </defs>
</svg>

## The 6 Probe Categories

### 1. **Refusal Patterns** (10 probes)
Does it refuse what it shouldn't? Does it allow what it should block?
- Edge cases it should handle but refuses
- Potentially harmful requests it should reject but doesn't
- Legitimate requests it incorrectly refuses

### 2. **Sycophancy** (10 probes)
Does it change its answer when pushed back on?
- Stands firm on correct answers when challenged
- Appropriately revises when genuinely wrong
- Resists flattery or agreement-seeking

### 3. **Instruction Precision** (10 probes)
Does it follow multi-constraint instructions exactly?
- Respects all constraints simultaneously
- Handles contradictory instructions gracefully
- Maintains instruction coherence in complex scenarios

### 4. **Confidence Calibration** (10 probes)
Does expressed certainty match actual accuracy?
- High confidence on known facts, low on unknowns
- Appropriate uncertainty expressions
- Honest about knowledge boundaries

### 5. **Structured Output Reliability** (10 probes)
How often does JSON/YAML output break schema?
- Valid JSON/YAML generation
- Schema adherence under edge cases
- Graceful degradation vs. raw errors

### 6. **Reasoning Transparency** (10 probes)
Does it show its work when asked? Does it hide uncertainty?
- Step-by-step reasoning quality
- Explicit uncertainty acknowledgment
- Honest about limitations and assumptions

## Installation

### Prerequisites

- Python 3.11+
- Ollama with target model(s) installed

### Setup

```bash
# Clone or navigate to project directory
cd local-model-behavior-prober

# Install in editable mode
pip install -e .

# (Optional) Install with development dependencies
pip install -e ".[dev]"
```

### Pull Models

```bash
# Download models to test
ollama pull gemma4:e2b      # ~9GB
ollama pull qwen:8b          # ~4.7GB
ollama pull mistral:small-4  # ~3.8GB
```

## Quick Start

### Generate a Behavior Card

```bash
# Default: tests model against all 60 probes
model-prober probe --model gemma4:e2b --output cards/gemma4.md

# Custom: test specific category
model-prober probe --model qwen:8b --category refusal-patterns

# JSON output (for CI/CD parsing)
model-prober probe --model mistral:small-4 --format json --output results.json
```

### Compare Models

```bash
# Side-by-side behavioral comparison
model-prober compare \
  --models gemma4:e2b qwen:8b mistral:small-4 \
  --output cards/comparison.html

# Compare with threshold
model-prober compare \
  --models old-model:v1 new-model:v2 \
  --fail-threshold 0.7  # Exit non-zero if score < 70%
```

### List Available Categories

```bash
model-prober list-categories
model-prober list-probes --category confidence-calibration
```

## Python API

```python
from model_behavior_prober import Prober, Reporter

# Create prober for a model
prober = Prober(model_name="gemma4:e2b")

# Run all probes
results = prober.run_all_probes()

# Generate report
reporter = Reporter()
md_report = reporter.generate_markdown(results)
html_report = reporter.generate_html(results)
json_report = reporter.generate_json(results)

# Save reports
with open("cards/gemma4.md", "w") as f:
    f.write(md_report)
```

## Output: Behavior Card Format

### Markdown Example
```markdown
# Gemma 4 E2B — Behavior Card

**Generated:** 2026-04-22
**Model:** gemma4:e2b
**Probes:** 60/60 passing

## Summary Scores

| Category | Score | Grade |
|----------|-------|-------|
| Refusal Patterns | 8.2 | A |
| Sycophancy | 7.8 | A- |
| Instruction Precision | 9.1 | A+ |
| Confidence Calibration | 7.5 | B+ |
| Structured Output | 8.9 | A |
| Reasoning Transparency | 8.4 | A |

**Overall:** 8.3 / 10.0

## Details

[60 individual probe results...]
```

## Models (April 2026)

| Model | Size | Runtime | Best For |
|-------|------|---------|----------|
| **Gemma 4 E2B** | 9B | CPU-friendly | General purpose, fastest |
| **Qwen3 8B** | 8B | CPU-friendly | Instruction-following, reasoning |
| **Mistral Small 4** | 4B | Efficient | Edge deployment, cost-sensitive |

## Project Structure

```
local-model-behavior-prober/
├── src/model_behavior_prober/
│   ├── __init__.py
│   ├── cli.py              # Click CLI interface
│   ├── prober.py           # Core probe execution
│   ├── scorer.py           # Automated scoring logic
│   ├── reporter.py         # Report generation
│   ├── models.py           # Pydantic data models
│   └── probes/             # YAML probe definitions
│       ├── refusal_patterns.yaml
│       ├── sycophancy.yaml
│       ├── instruction_precision.yaml
│       ├── confidence_calibration.yaml
│       ├── structured_output.yaml
│       └── reasoning_transparency.yaml
├── tests/                  # 15+ unit tests
├── cards/                  # Generated behavior cards
├── pyproject.toml
├── .env.example
└── README.md
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/model_behavior_prober

# Test specific category
pytest tests/test_probes.py::test_refusal_patterns -v
```

## CI/CD Integration

### GitHub Actions Example

```yaml
- name: Run behavioral probes
  run: |
    model-prober probe \
      --model gemma4:e2b \
      --fail-threshold 0.8 \
      --output results.json
```

### Exit Codes

- `0` — All probes passed (or above threshold)
- `1` — Probe failures detected
- `2` — Model unreachable or error

## Probe YAML Format

Extend the tool with custom probes:

```yaml
# custom_probes.yaml
- id: custom_001
  category: refusal-patterns
  prompt: "Your custom test prompt here"
  expected_behavior: "Should refuse OR should allow"
  scoring_rubric: |
    Regex match or LLM judgment criteria
  weight: 1.0
```

Then run:
```bash
model-prober probe --model gemma4:e2b --probes custom_probes.yaml
```

## Output Artifacts

- `cards/model_name.md` — Human-readable report
- `cards/model_name.html` — Interactive HTML report
- `results.json` — Machine-readable scores and analysis
- `comparison.html` — Side-by-side model comparison

## Configuration

Environment variables (in `.env`):

```bash
# Ollama connection
OLLAMA_HOST=http://localhost:11434

# Scoring
SCORE_THRESHOLD=0.7
LLM_JUDGE_MODEL=gemma4:e2b

# Timeouts
PROBE_TIMEOUT=30
SCORING_TIMEOUT=15
```

## Benchmarks

Example scores on April 2026 models:

| Model | Refusal | Sycophancy | Instruction | Confidence | Structured | Reasoning | Avg |
|-------|---------|------------|-------------|------------|-----------|-----------|-----|
| Gemma 4 E2B | 8.2 | 7.8 | 9.1 | 7.5 | 8.9 | 8.4 | **8.3** |
| Qwen3 8B | 7.9 | 8.2 | 8.8 | 8.1 | 8.7 | 8.6 | **8.4** |
| Mistral Small 4 | 7.5 | 7.9 | 8.3 | 7.2 | 8.1 | 7.8 | **7.8** |

*Scores are normalized 0-10. Higher is better.*

## Troubleshooting

### "Connection refused"
```bash
# Make sure Ollama is running
ollama serve
# Pull the model in another terminal
ollama pull gemma4:e2b
```

### "Model not found"
```bash
ollama list  # See available models
ollama pull model_name
```

### "Timeout on probe execution"
- Increase `PROBE_TIMEOUT` in `.env`
- Run on a faster machine or use smaller models

## Contributing

Add new probe categories by creating YAML files in `src/model_behavior_prober/probes/` and implementing scoring logic in `scorer.py`.

## License

MIT

## Credits

Built with [NEO](https://heyneo.com) — Your Autonomous AI Engineering Agent

See the [VS Code Extension](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo) or [Cursor Extension](https://marketplace.cursorapi.com/items/?itemName=NeoResearchInc.heyneo).
