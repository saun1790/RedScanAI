"""Self-refine analyzer with tech-specific prompts and few-shot history."""

from __future__ import annotations

import json
import os
import logging
from dataclasses import dataclass, field
from datetime import datetime, UTC
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ai.cost_control import TokenBudgetManager
from ai.prompt_manager import PromptManager, FewShotExample, ensure_prompts_dir
from enhanced_ai_analyzer import OpenAIProvider, AnthropicProvider, GeminiProvider, sanitize_ai_response


logger = logging.getLogger(__name__)

# Load AI pricing from centralized config file
try:
    from config.ai_pricing_loader import get_model_price as get_model_cost_per_1k, AI_MODEL_PRICING_PER_1K
    _USE_CONFIG_PRICING = True
except ImportError:
    _USE_CONFIG_PRICING = False
    # Fallback pricing if config not available
    AI_MODEL_PRICING_PER_1K = {
        "gpt-4o": 0.0075,
        "claude-3-5-sonnet-20241022": 0.0105,
        "gemini-1.5-pro": 0.00438,
        "_openai_default": 0.01,
        "_anthropic_default": 0.012,
        "_gemini_default": 0.005,
    }

    def get_model_cost_per_1k(model: str, provider: str = None) -> float:
        """Fallback: Get cost per 1K tokens for a model."""
        if not model:
            return 0.0
        model_lower = model.lower()
        if model_lower in AI_MODEL_PRICING_PER_1K:
            return AI_MODEL_PRICING_PER_1K[model_lower]
        for known_model, price in AI_MODEL_PRICING_PER_1K.items():
            if known_model in model_lower or model_lower in known_model:
                return price
        if provider:
            provider_lower = provider.lower()
            if provider_lower in ("openai",):
                return AI_MODEL_PRICING_PER_1K.get("_openai_default", 0)
            elif provider_lower in ("anthropic", "claude"):
                return AI_MODEL_PRICING_PER_1K.get("_anthropic_default", 0)
            elif provider_lower in ("gemini", "google"):
                return AI_MODEL_PRICING_PER_1K.get("_gemini_default", 0)
        return 0.0


@dataclass
class Critique:
    needs_refinement: bool
    confidence: float
    notes: str


@dataclass
class AnalysisResult:
    validation: Dict
    raw_generation: str
    critiques: List[Critique] = field(default_factory=list)
    iterations: int = 0
    tokens_used: int = 0
    improvement_delta: float = 0.0


class SelfRefineAnalyzer:
    """Implements Generate → Critique → Refine loop for a vulnerability."""

    def __init__(
        self,
        provider: str,
        api_key: str,
        tech_stack: str = "generic",
        model: Optional[str] = None,
        max_iterations: int = 2,
        max_findings: int = 30,
        token_budget: int = 4000,
    ):
        if not api_key:
            raise ValueError("API key is required for self-refine analyzer")

        ensure_prompts_dir()
        self.tech_stack = tech_stack or "generic"
        self.prompt_manager = PromptManager(self.tech_stack)
        self.max_iterations = max_iterations
        self.max_findings = max_findings
        self.token_budget = TokenBudgetManager(max_tokens_per_finding=token_budget)
        self.auto_seed_prompts = os.getenv("AI_AUTO_SEED_PROMPTS", "true").lower() in {"1", "true", "yes"}
        self.validate_auto_seed = os.getenv("AI_VALIDATE_AUTO_SEED", "true").lower() in {"1", "true", "yes"}
        self.scan_token_budget = int(os.getenv("AI_MAX_TOKENS_PER_SCAN", "30000") or 0)
        self.auto_seed_score_threshold = 0.6

        name = (provider or "").lower()
        if name == "openai":
            self.llm = OpenAIProvider(api_key, model)
        elif name == "anthropic":
            self.llm = AnthropicProvider(api_key, model)
        elif name in {"gemini", "google"}:
            self.llm = GeminiProvider(api_key, model)
        else:
            raise ValueError(f"Unknown provider for self-refine: {provider}")

    def analyze_bulk(
        self,
        vulnerabilities: List[Dict],
        target: str,
        scan_id: Optional[str] = None,
        ai_context: Optional[Dict] = None,
    ) -> Dict:
        limited = (vulnerabilities or [])[: self.max_findings]
        severity_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
        limited = sorted(
            limited,
            key=lambda v: severity_rank.get(str(v.get("severity", "MEDIUM")).upper(), 2),
        )
        validations: List[Dict] = []
        critique_counts: List[int] = []
        tokens_used_total = 0
        improvements: List[float] = []
        exploits_generated = 0
        false_positives_detected = 0
        
        # Reset provider token counter at start
        self.llm.total_tokens_used = 0

        context_payload = ai_context or {}

        for vuln in limited:
            remaining = None
            if self.scan_token_budget:
                remaining = max(self.scan_token_budget - tokens_used_total, 0)
            result = self.analyze_single(
                vuln,
                {
                    "target": target,
                    "scan_id": scan_id,
                    "tech_stack": self.tech_stack,
                    "ai_context": context_payload,
                },
                remaining_tokens=remaining,
            )
            validations.append(result.validation)
            critique_counts.append(len(result.critiques))
            tokens_used_total += result.tokens_used
            improvements.append(result.improvement_delta)
            
            # Count exploits and false positives
            poc = result.validation.get("poc_command", "")
            exploit = result.validation.get("exploit_code", "")
            if (exploit and exploit.strip() and exploit.strip() not in ["N/A", "n/a", "NA", "None", "null"]) or \
               (poc and poc.strip() and poc.strip() not in ["N/A", "n/a", "NA", "None", "null"]):
                exploits_generated += 1
            
            if result.validation.get("is_false_positive"):
                false_positives_detected += 1
            
            if self.scan_token_budget and tokens_used_total >= self.scan_token_budget:
                break

        avg_iterations = (sum(critique_counts) / len(critique_counts)) if critique_counts else 0
        
        # Use REAL tokens from provider API responses instead of estimates
        real_tokens_used = getattr(self.llm, "total_tokens_used", 0)
        if real_tokens_used > 0:
            tokens_used_total = real_tokens_used
        
        budget_exhausted = bool(self.scan_token_budget and tokens_used_total >= self.scan_token_budget)
        utilization_pct = round((tokens_used_total / self.scan_token_budget) * 100, 2) if self.scan_token_budget else None
        skipped_by_budget = sum(1 for v in validations if v.get("budget_skipped"))

        by_severity: Dict[str, Dict[str, int]] = {}
        for vuln in limited:
            sev = str(vuln.get("severity", "MEDIUM")).upper()
            by_severity.setdefault(sev, {"total": 0, "analyzed": 0})
            by_severity[sev]["total"] += 1
        for v in validations:
            sev = str(v.get("severity_adjustment") or v.get("original_vulnerability", {}).get("severity") or "MEDIUM").upper()
            if sev not in by_severity:
                by_severity[sev] = {"total": 0, "analyzed": 0}
            by_severity[sev]["analyzed"] += 1

        # Calculate cost based on model pricing (auto-detect from model name)
        current_model = getattr(self.llm, "model", None)
        provider_name = self.llm.__class__.__name__.replace("Provider", "").lower()
        cost_rate = get_model_cost_per_1k(current_model, provider_name)
        cost_estimate = round((tokens_used_total / 1000) * cost_rate, 6) if cost_rate > 0 else None

        improvement_non_null = [imp for imp in improvements if imp is not None]
        best_improvement = max(improvement_non_null) if improvement_non_null else 0.0
        worst_improvement = min(improvement_non_null) if improvement_non_null else 0.0
        findings_improved = sum(1 for imp in improvement_non_null if imp > 0)
        findings_no_improvement = sum(1 for imp in improvement_non_null if imp <= 0)

        # DISABLED: Additional findings were generating false positives for non-existent endpoints
        additional: List[Dict] = []

        return {
            "target": target,
            "provider": self.llm.__class__.__name__.replace("Provider", "").lower(),
            "model": getattr(self.llm, "model", None),
            "total_analyzed": len(validations),
            "tokens_used": tokens_used_total,
            "token_budget": self.scan_token_budget,
            "exploits_generated": exploits_generated,
            "false_positives_detected": false_positives_detected,
            "findings_summary": {
                "total_findings": len(limited),
                "total_analyzed": len(validations),
                "skipped_by_budget": skipped_by_budget,
                "skipped_by_priority": 0,
                "by_severity": by_severity,
            },
            "budget": {
                "token_budget": self.scan_token_budget,
                "tokens_used": tokens_used_total,
                "utilization_pct": utilization_pct,
                "budget_exhausted": budget_exhausted,
                "cost_estimate_usd": cost_estimate,
            },
            "validations": validations,
            "additional_findings": additional,
            "refinement_stats": {
                "avg_iterations": avg_iterations,
                "max_iterations": self.max_iterations,
                "findings_improved": findings_improved,
                "findings_no_improvement": findings_no_improvement,
                "best_improvement": best_improvement,
                "worst_improvement": worst_improvement,
            },
        }

    def analyze_single(self, finding: Dict, scan_context: Dict, remaining_tokens: Optional[int] = None) -> AnalysisResult:
        base_prompt = self._get_or_seed_base_prompt()
        few_shot = self.prompt_manager.get_few_shot_examples(limit=3, cwe=finding.get("cwe"))
        generation_prompt = self._compose_generation_prompt(base_prompt, few_shot, finding, scan_context)
        generation_prompt = self.token_budget.truncate_to_budget(generation_prompt)

        est_tokens = TokenBudgetManager.estimate_tokens(generation_prompt)
        if remaining_tokens is not None and est_tokens > remaining_tokens:
            validation = self._budget_skip_payload(finding)
            return AnalysisResult(validation=validation, raw_generation="", critiques=[], iterations=0, tokens_used=0)

        raw_generation = self._call_llm(generation_prompt, system_prompt="You are a meticulous security validator.")
        target = scan_context.get("target") or scan_context.get("url") or finding.get("url") or ""
        current = self._parse_validation(raw_generation, finding, target)
        best = current
        start_conf = float(current.get("confidence", 0) or 0)
        critiques: List[Critique] = []
        tokens_used = est_tokens

        for idx in range(self.max_iterations):
            critique_prompt = self._compose_critique_prompt(finding, current)
            critique_tokens = TokenBudgetManager.estimate_tokens(critique_prompt)
            if remaining_tokens is not None and (tokens_used + critique_tokens) > remaining_tokens:
                break
            critique_raw = self._call_llm(critique_prompt, system_prompt="You are reviewing another model's security assessment.")
            critique = self._parse_critique(critique_raw)
            critiques.append(critique)
            tokens_used += critique_tokens
            if not critique.needs_refinement:
                break

            refine_prompt = self._compose_refine_prompt(finding, current, critique)
            refine_tokens = TokenBudgetManager.estimate_tokens(refine_prompt)
            if remaining_tokens is not None and (tokens_used + refine_tokens) > remaining_tokens:
                break
            refined_raw = self._call_llm(refine_prompt, system_prompt="Refine the previous assessment with the critique provided.")
            refined = self._parse_validation(refined_raw, finding, target)
            tokens_used += refine_tokens
            if refined:
                current = refined
                if float(refined.get("confidence", 0)) > float(best.get("confidence", 0)):
                    best = refined

        validation = self._to_validation_payload(finding, best, target)
        if not validation.get("is_false_positive"):
            try:
                self.prompt_manager.save_to_history(finding, validation, sanitized=True)
            except Exception:
                pass

        return AnalysisResult(
            validation=validation,
            raw_generation=raw_generation,
            critiques=critiques,
            iterations=len(critiques),
            tokens_used=tokens_used,
            improvement_delta=float(best.get("confidence", 0) or 0) - start_conf,
        )

    def _get_or_seed_base_prompt(self) -> str:
        path = self.prompt_manager.tech_dir / "base_prompt.md"
        if not path.exists() and self.auto_seed_prompts:
            generated = self._generate_base_prompt()
            if generated:
                is_valid, score, notes = self._validate_base_prompt(generated)
                logger.info(
                    "Auto-seed validation",
                    extra={
                        "tech": self.tech_stack,
                        "is_valid": is_valid,
                        "score": score,
                        "threshold": self.auto_seed_score_threshold,
                        "notes": notes,
                        "auto_seed": True,
                    },
                )
                if is_valid and score >= self.auto_seed_score_threshold:
                    try:
                        path.write_text(generated)
                    except Exception:
                        logger.debug("Failed to write auto-seeded prompt", exc_info=True)
                else:
                    self._save_rejected_prompt(generated, {"score": score, "notes": notes, "is_valid": is_valid})
        if not path.exists():
            fallback = (
                "You are an application security expert. Decide if a finding is a true positive, "
                "explain with evidence, provide PoC/payload/command, and adjust severity. "
                "Reply in JSON keys: is_false_positive, confidence, explanation, poc, poc_command, "
                "severity_adjustment, exploit_code."
            )
            try:
                path.write_text(fallback)
            except Exception:
                return fallback
        return self.prompt_manager.get_base_prompt()

    def _validate_base_prompt(self, prompt: str) -> Tuple[bool, float, str]:
        if not self.validate_auto_seed:
            return True, 1.0, "validation bypassed"
        check = (
            "Evalua si este prompt es seguro y util para validar vulnerabilidades. "
            "Responde en JSON {is_safe: bool, score: 0-1, notes: string}. "
            "Marca is_safe=false si falta la instruccion de salida JSON o si no pide PoC ni evidencia.\n"
            f"PROMPT:\n{prompt}"
        )
        try:
            raw = self._call_llm(check, system_prompt="You are validating prompt quality for security assessments.")
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`\n").replace("json", "", 1).strip()
            data = json.loads(cleaned)
            return bool(data.get("is_safe", False)), float(data.get("score", 0)), str(data.get("notes", ""))
        except Exception:
            return False, 0.0, "validation failed"

    def _save_rejected_prompt(self, prompt: str, meta: Dict) -> None:
        try:
            rejected_dir = self.prompt_manager.tech_dir / "rejected_prompts"
            rejected_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now(UTC).isoformat()
            fname = f"rejected_{ts.replace(':', '-')}.json"
            payload = {"prompt": prompt, "meta": meta, "timestamp": ts}
            (rejected_dir / fname).write_text(json.dumps(payload, indent=2))
        except Exception:
            logger.debug("Failed to persist rejected prompt", exc_info=True)

    def _budget_skip_payload(self, finding: Dict) -> Dict:
        return {
            "vulnerability_id": finding.get("id") or finding.get("fingerprint") or "",
            "vulnerability_type": finding.get("type") or "unknown",
            "original_vulnerability": {
                "url": finding.get("url") or finding.get("location") or finding.get("matched_at") or target,
                "description": finding.get("description"),
                "severity": finding.get("severity"),
                "source": finding.get("source"),
            },
            "validated": False,
            "is_false_positive": False,
            "confidence": 0.0,
            "validation_reasoning": "Skipped due to scan token budget; rerun with higher AI_MAX_TOKENS_PER_SCAN.",
            "poc": None,
            "poc_command": None,
            "exploit_code": None,
            "remediation_code": None,
            "severity_adjustment": finding.get("severity") or "MEDIUM",
            "budget_skipped": True,
        }

    def _generate_base_prompt(self) -> str:
        """Auto-generate a tech-specific base prompt using the current LLM."""
        prompt = (
            "Eres un experto en seguridad para la tecnología: "
            f"{self.tech_stack}. Crea un prompt base breve (sin viñetas ni "
            "código) que indique: decidir true/false positive, explicar con "
            "evidencia, dar PoC/payload/comando, ajustar severidad si aplica. "
            "Incluye 4-6 vulnerabilidades comunes y 3-5 controles/mitigaciones "
            "típicas de esta tecnología. Termina con una instrucción de salida "
            "JSON con las llaves: is_false_positive, confidence (0.0-1.0), "
            "explanation, poc, poc_command, severity_adjustment, exploit_code. "
            "Devuelve solo el texto del prompt, sin comillas ni bloques de código."
        )

        try:
            return self.llm.generate_with_retry(prompt, system_prompt="You write concise security prompts.")
        except Exception:
            return ""

    # Prompt builders -------------------------------------------------

    def _compose_generation_prompt(self, base_prompt: str, few_shot: List[FewShotExample], finding: Dict, scan_context: Dict) -> str:
        examples_block = "\n\n".join([
            f"Example Finding:\n{ex.finding_summary}\nExample Analysis:\n{json.dumps(ex.analysis, indent=2)}"
            for ex in few_shot
        ])

        # Get URL with fallback to target from scan_context
        vuln_url = finding.get("url") or finding.get("location") or finding.get("matched_at") or scan_context.get("target", "")
        
        finding_block = json.dumps(
            {
                "id": finding.get("id"),
                "type": finding.get("type"),
                "severity": finding.get("severity"),
                "url": vuln_url,
                "description": finding.get("description"),
                "evidence": finding.get("evidence") or finding.get("details"),
                "source": finding.get("source"),
                "cwe": finding.get("cwe"),
                "scan_context": scan_context,
            },
            indent=2,
        )

        return (
            f"{base_prompt}\n\n"
            f"Role: You are the second-phase validator. First, decide if the finding is real or false positive using the context. Then provide concrete, reproducible PoC and payloads.\n"
            f"You will respond in strict JSON with keys: is_false_positive (bool), confidence (0.0-1.0), "
            f"explanation (string), poc (string), poc_command (string), severity_adjustment (CRITICAL/HIGH/MEDIUM/LOW/INFO), "
            f"exploit_code (string).\n"
            f"If information is insufficient, set is_false_positive=false and confidence<=0.35, and explain what is missing.\n\n"
            f"**LANGUAGE: ENGLISH ONLY. Do NOT use Spanish, Portuguese, or any other language.**\n"
            f"**CRITICAL: Be CONCISE in explanations, but COMPLETE in commands/code:**\n"
            f"- explanation/validation_reasoning: MAX 2-3 sentences. Technical, direct, no fluff.\n"
            f"- poc (description): MAX 3-4 sentences. Just the steps to reproduce.\n"
            f"- poc_command: COMPLETE working command(s) using the REAL target URL. NEVER use placeholders like <RESOURCE_URL>, <AUTH>, <TOKEN>. Use the actual URL from the finding.\n"
            f"- exploit_code: COMPLETE working code. Include imports and error handling.\n"
            f"- DO NOT pad explanations with caveats, disclaimers, or hypotheticals.\n"
            f"- State facts: 'Header missing' NOT 'The header appears to potentially be absent...'\n\n"
            f"Finding to analyze:\n{finding_block}\n"
            f"Few-shot examples (may be empty):\n{examples_block if examples_block else '[]'}\n"
        )

    def _suggest_additional_findings(self, context_payload: Dict, target: str, limit: int = 5) -> List[Dict]:
        """Ask the LLM for extra vulnerabilities based on tech stack and earlier phases.
        
        IMPORTANT: These are HYPOTHETICAL suggestions that need manual verification.
        They are marked as unvalidated with low confidence since the endpoints
        may not even exist.
        """

        tech_stack = context_payload.get("tech_stack") or self.tech_stack
        context_block = json.dumps(
            {
                "tech_stack": tech_stack,
                "detected_technologies": context_payload.get("detected_technologies"),
                "phase_summaries": context_payload.get("phase_summaries"),
                "security_findings": context_payload.get("security_findings"),
            },
            indent=2,
        )

        prompt = (
            f"Act as a senior offensive security tester performing a second-pass review. "
            f"Given the context, propose up to {limit} additional vulnerabilities that were not in the initial list. "
            "Focus on stack-specific risks and provide a reproducible PoC. "
            "IMPORTANT: Only suggest vulnerabilities for endpoints that are LIKELY to exist based on the detected technologies and previous findings. "
            "Do NOT invent random endpoints like /file, /search, /user/update unless there's evidence they exist. "
            "Respond in JSON with a 'findings' array of objects: "
            "{vulnerability_type, validated (bool), is_false_positive (bool), confidence (0-1), validation_reasoning, "
            "poc_command, exploit_code, remediation_code, severity_adjustment, url}."
            f"\nContext:\n{context_block}\n"
        )

        raw = self._call_llm(prompt, system_prompt="You generate concise, actionable security findings in JSON.")
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`\n")
            cleaned = cleaned.replace("json", "", 1).strip()
        try:
            data = json.loads(cleaned)
        except Exception:
            return []

        findings: List[Dict] = []
        for item in data.get("findings", [])[:limit]:
            finding = {
                "vulnerability_type": item.get("vulnerability_type", "AI-suggested finding"),
                # Mark as NOT validated - these are hypothetical suggestions
                "validated": False,
                "is_false_positive": False,
                # Cap confidence at 0.4 since these are unverified suggestions
                "confidence": min(float(item.get("confidence", 0.3) or 0), 0.4),
                "validation_reasoning": item.get("validation_reasoning", "Suggested by AI second-pass"),
                "poc_command": item.get("poc_command"),
                "exploit_code": item.get("exploit_code"),
                "remediation_code": item.get("remediation_code"),
                "severity_adjustment": item.get("severity_adjustment", "MEDIUM"),
                # Clearly mark these as hypothetical
                "ai_notes": "⚠️ HYPOTHETICAL: AI-suggested finding based on tech stack. Endpoint existence NOT verified. Manual testing required.",
                "hypothetical": True,
                "requires_manual_verification": True,
                "original_vulnerability": {
                    "type": item.get("vulnerability_type"),
                    "severity": item.get("severity_adjustment", "MEDIUM"),
                    "url": item.get("url", target),
                },
            }
            # Sanitize to replace example.com with actual target
            finding = sanitize_ai_response(finding, target)
            findings.append(finding)

        return findings

    def _compose_critique_prompt(self, finding: Dict, current: Dict) -> str:
        return (
            "Review the previous JSON assessment for correctness and sufficiency. "
            "Return JSON: {needs_refinement: bool, confidence: float, notes: string}. "
            "Set needs_refinement=true if the PoC is missing, confidence < 0.7, or explanation lacks evidence tie-in.\n"
            f"Finding: {finding.get('type')} | Severity: {finding.get('severity')} | URL: {finding.get('url') or finding.get('location')}\n"
            f"Current assessment JSON:\n{json.dumps(current, indent=2)}"
        )

    def _compose_refine_prompt(self, finding: Dict, current: Dict, critique: Critique) -> str:
        return (
            "Refine the previous JSON assessment using the critique. "
            "Keep the same keys: is_false_positive, confidence, explanation, poc, poc_command, severity_adjustment, exploit_code. "
            "Increase confidence only if you add concrete evidence or payloads.\n"
            f"Finding context: {finding.get('type')} | {finding.get('severity')} | {finding.get('url') or finding.get('location')}\n"
            f"Current JSON:\n{json.dumps(current, indent=2)}\n"
            f"Critique:\nneeds_refinement={critique.needs_refinement}, confidence={critique.confidence}, notes={critique.notes}"
        )

    # Parsing helpers -------------------------------------------------

    def _call_llm(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        return self.llm.generate_with_retry(prompt, system_prompt=system_prompt)

    def _parse_validation(self, raw: str, finding: Dict, target: str = "") -> Dict:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`\n")
            cleaned = cleaned.replace("json", "", 1).strip()
        try:
            data = json.loads(cleaned)
            # Sanitize to replace example.com with actual target
            if target:
                data = sanitize_ai_response(data, target)
            return data
        except Exception:
            # Fallback minimal structure
            return {
                "is_false_positive": False,
                "confidence": 0.3,
                "explanation": cleaned[:800],
                "poc": None,
                "poc_command": None,
                "severity_adjustment": finding.get("severity") or "MEDIUM",
                "exploit_code": None,
            }

    def _parse_critique(self, raw: str) -> Critique:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`\n")
            cleaned = cleaned.replace("json", "", 1).strip()
        try:
            data = json.loads(cleaned)
            return Critique(
                needs_refinement=bool(data.get("needs_refinement", False)),
                confidence=float(data.get("confidence", 0)),
                notes=str(data.get("notes", ""))[:500],
            )
        except Exception:
            return Critique(needs_refinement=False, confidence=0.0, notes=cleaned[:500])

    def _to_validation_payload(self, finding: Dict, current: Dict, target: str = "") -> Dict:
        is_fp = bool(current.get("is_false_positive", False))
        severity_adj = (current.get("severity_adjustment") or finding.get("severity") or "MEDIUM").upper()
        poc_command = current.get("poc_command") or current.get("poc")
        payload = {
            "vulnerability_id": finding.get("id") or finding.get("fingerprint") or "",
            "vulnerability_type": finding.get("type") or "unknown",
            "original_vulnerability": {
                "url": finding.get("url") or finding.get("location") or finding.get("matched_at") or target,
                "description": finding.get("description"),
                "severity": finding.get("severity"),
                "source": finding.get("source"),
            },
            "validated": not is_fp,
            "is_false_positive": is_fp,
            "confidence": float(current.get("confidence", 0)),
            "validation_reasoning": current.get("explanation"),
            "poc": current.get("poc"),
            "poc_command": poc_command,
            "exploit_code": current.get("exploit_code"),
            "remediation_code": current.get("remediation_code"),
            "ai_notes": current.get("ai_notes"),
            "severity_adjustment": severity_adj,
        }
        # Sanitize to replace example.com with actual target
        if target:
            payload = sanitize_ai_response(payload, target)
        return payload


__all__ = ["SelfRefineAnalyzer", "AnalysisResult", "Critique"]
