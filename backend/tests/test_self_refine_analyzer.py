from __future__ import annotations

from typing import Any, Dict, List, Optional

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from ai.self_refine_analyzer import SelfRefineAnalyzer
from ai.cost_control import TokenBudgetManager


class StubLLM:
    """LLM stub that returns pre-seeded responses in order."""

    def __init__(self, responses: List[str]):
        self.responses = list(responses)
        self.call_history: List[Dict[str, Any]] = []

    def generate_with_retry(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        self.call_history.append({"prompt": prompt, "system_prompt": system_prompt})
        if not self.responses:
            return (
                '{"is_false_positive": false, "confidence": 0.5, "explanation": "default", '
                '"poc": "", "poc_command": "", "severity_adjustment": "MEDIUM", "exploit_code": ""}'
            )
        return self.responses.pop(0)


@pytest.fixture()
def prompts_dir(tmp_path, monkeypatch):
    # Isolate prompt storage per test to avoid touching real files
    monkeypatch.setenv("AI_PROMPTS_DIR", str(tmp_path / "prompts"))
    monkeypatch.setenv("AI_AUTO_SEED_PROMPTS", "false")
    monkeypatch.setenv("AI_VALIDATE_AUTO_SEED", "false")
    return tmp_path / "prompts"


def test_budget_skip_marks_flag_and_prioritizes_critical(monkeypatch, prompts_dir):
    monkeypatch.setenv("AI_MAX_TOKENS_PER_SCAN", "1000")

    # Force token estimation to exceed the remaining budget so findings are skipped
    monkeypatch.setattr(TokenBudgetManager, "estimate_tokens", staticmethod(lambda _text: 2000))

    analyzer = SelfRefineAnalyzer(
        provider="openai",
        api_key="test-key",
        tech_stack="laravel",
        max_iterations=1,
    )
    analyzer.llm = StubLLM([])

    findings = [
        {"id": "low1", "severity": "LOW", "type": "test", "description": "low"},
        {"id": "crit1", "severity": "CRITICAL", "type": "test", "description": "critical"},
    ]

    result = analyzer.analyze_bulk(findings, target="example.com", scan_id="scan-1")

    assert result["token_budget"] == 1000
    assert result["tokens_used"] == 0
    # Sorted by severidad: CRITICAL primero
    assert result["validations"][0]["vulnerability_id"] == "crit1"
    assert result["validations"][0]["budget_skipped"] is True
    assert result["validations"][1]["vulnerability_id"] == "low1"
    assert result["validations"][1]["budget_skipped"] is True


def test_best_confidence_preserved_on_regression(monkeypatch, prompts_dir):
    monkeypatch.setenv("AI_MAX_TOKENS_PER_SCAN", "0")  # no scan-level cap
    monkeypatch.setattr(TokenBudgetManager, "estimate_tokens", staticmethod(lambda _text: 10))

    responses = [
        # Initial generation
        '{"is_false_positive": false, "confidence": 0.7, "explanation": "init", "poc": "p1", "poc_command": "c1", "severity_adjustment": "MEDIUM", "exploit_code": ""}',
        # Critique 1 -> pide refinamiento
        '{"needs_refinement": true, "confidence": 0.6, "notes": "add detail"}',
        # Refine 1 -> mejora confianza
        '{"is_false_positive": false, "confidence": 0.85, "explanation": "improved", "poc": "p2", "poc_command": "c2", "severity_adjustment": "MEDIUM", "exploit_code": ""}',
        # Critique 2 -> sigue pidiendo refinamiento
        '{"needs_refinement": true, "confidence": 0.9, "notes": "maybe too long"}',
        # Refine 2 -> peor confianza
        '{"is_false_positive": false, "confidence": 0.6, "explanation": "worse", "poc": "p3", "poc_command": "c3", "severity_adjustment": "MEDIUM", "exploit_code": ""}',
    ]

    analyzer = SelfRefineAnalyzer(
        provider="openai",
        api_key="test-key",
        tech_stack="flask",
        max_iterations=2,
    )
    analyzer.llm = StubLLM(responses)

    finding = {"id": "f1", "severity": "HIGH", "type": "sql", "description": "example"}

    result = analyzer.analyze_single(finding, scan_context={"target": "example.com"})

    assert result.validation["confidence"] == 0.85
    assert result.validation["is_false_positive"] is False
    # Dos critiques ejecutadas (máximo permitido)
    assert result.iterations == 2
    # Tokens usados suman generación + dos rondas de critique/refine
    assert result.tokens_used == 10 * 5


def test_stops_early_when_no_refinement_needed(monkeypatch, prompts_dir):
    monkeypatch.setenv("AI_MAX_TOKENS_PER_SCAN", "0")
    monkeypatch.setattr(TokenBudgetManager, "estimate_tokens", staticmethod(lambda _text: 10))

    responses = [
        # Generación inicial
        '{"is_false_positive": false, "confidence": 0.75, "explanation": "init", "poc": "p1", "poc_command": "c1", "severity_adjustment": "MEDIUM", "exploit_code": ""}',
        # Critique dice que es suficiente
        '{"needs_refinement": false, "confidence": 0.85, "notes": "good"}',
    ]

    analyzer = SelfRefineAnalyzer(
        provider="openai",
        api_key="test-key",
        tech_stack="django",
        max_iterations=3,
    )
    analyzer.llm = StubLLM(responses)

    finding = {"id": "f2", "severity": "MEDIUM", "type": "xss", "description": "example"}

    result = analyzer.analyze_single(finding, scan_context={"target": "example.com"})

    # Solo una crítica y ninguna refinación posterior
    assert result.iterations == 1
    assert result.tokens_used == 10 * 2  # generación + critique
    assert result.validation["confidence"] == 0.75 or result.validation["confidence"] == 0.85
    # Se conserva el mejor (0.85) o inicial si igual; no se ejecuta refine
    assert analyzer.llm.call_history and len(analyzer.llm.call_history) == 2