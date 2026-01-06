"""Prompt manager for technology-specific base prompts and few-shot history."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path
from typing import Dict, List, Optional


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = Path(os.getenv("AI_PROMPTS_DIR", BACKEND_DIR / "prompts"))


@dataclass
class FewShotExample:
    """Container for few-shot examples used in prompts."""

    cwe: Optional[str]
    vuln_type: Optional[str]
    finding_summary: str
    analysis: Dict
    timestamp: str

    @classmethod
    def from_json(cls, payload: Dict) -> "FewShotExample":
        return cls(
            cwe=payload.get("cwe"),
            vuln_type=payload.get("vuln_type"),
            finding_summary=payload.get("finding_summary", ""),
            analysis=payload.get("analysis", {}),
            timestamp=payload.get("timestamp", "")
        )


class PromptManager:
    """Manages base prompts and history per technology."""

    max_few_shot: int = 5
    max_chars_per_example: int = 2000

    def __init__(self, tech_stack: str):
        safe_name = tech_stack.lower().strip() or "generic"
        self.tech_stack = safe_name
        self.tech_dir = PROMPTS_DIR / safe_name
        self.history_dir = self.tech_dir / "history"
        self.tech_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def get_base_prompt(self) -> str:
        prompt_file = self.tech_dir / "base_prompt.md"
        if not prompt_file.exists():
            self._write_default_base_prompt(prompt_file)
        return prompt_file.read_text(encoding="utf-8")

    def get_few_shot_examples(self, limit: int = 3, cwe: Optional[str] = None) -> List[FewShotExample]:
        metadata = self._load_metadata()
        selected_files: List[Path] = []

        if cwe and cwe in metadata.get("by_cwe", {}):
            selected_files = [self.history_dir / fname for fname in metadata["by_cwe"].get(cwe, [])][:limit]
        else:
            selected_files = sorted(self.history_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]

        examples: List[FewShotExample] = []
        for file_path in selected_files:
            try:
                payload = json.loads(file_path.read_text())
                examples.append(FewShotExample.from_json(self._truncate_example(payload)))
            except Exception:
                continue
        return examples

    def save_to_history(self, finding: Dict, analysis: Dict, sanitized: bool = True) -> None:
        record = {
            "cwe": finding.get("cwe"),
            "vuln_type": finding.get("type"),
            "finding_summary": (finding.get("description") or "")[:500],
            "analysis": {
                "is_false_positive": analysis.get("is_false_positive", False),
                "confidence": analysis.get("confidence", 0),
                "explanation": (analysis.get("explanation") or "")[:1000],
                "poc": (analysis.get("poc") or analysis.get("poc_command") or "")[:1500],
            },
            "timestamp": datetime.now(UTC).isoformat()
        }

        if sanitized:
            record = self._sanitize_sensitive_data(record)

        history_file = self.history_dir / f"{finding.get('id') or finding.get('fingerprint', 'example')}.json"
        history_file.write_text(json.dumps(record, indent=2))
        self._update_metadata(record)

    def _truncate_example(self, example: Dict) -> Dict:
        truncated = dict(example)
        for key in ("explanation", "poc", "poc_command", "finding_summary"):
            if key in truncated and isinstance(truncated[key], str) and len(truncated[key]) > self.max_chars_per_example:
                truncated[key] = truncated[key][: self.max_chars_per_example] + "..."
        return truncated

    def _sanitize_sensitive_data(self, data: Dict) -> Dict:
        sanitized = json.loads(json.dumps(data))  # Deep copy
        patterns = {
            "api_key": r"api[_-]?key['\"]?\s*[:=]\s*['\"]?[a-zA-Z0-9_-]{20,}",
            "password": r"password['\"]?\s*[:=]\s*['\"]?[^\s'\"]{6,}",
            "jwt": r"eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*",
            "ip_private": r"\b(10|172\.(1[6-9]|2[0-9]|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b",
            "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        }

        def _scrub(value: str) -> str:
            result = value
            for name, pattern in patterns.items():
                result = re.sub(pattern, f"[{name.upper()}_REDACTED]", result, flags=re.IGNORECASE)
            return result

        for field in ("finding_summary",):
            if isinstance(sanitized.get(field), str):
                sanitized[field] = _scrub(sanitized[field])

        if isinstance(sanitized.get("analysis"), dict):
            for inner in ("explanation", "poc"):
                if isinstance(sanitized["analysis"].get(inner), str):
                    sanitized["analysis"][inner] = _scrub(sanitized["analysis"].get(inner, ""))

        return sanitized

    def _load_metadata(self) -> Dict:
        metadata_file = self.tech_dir / "metadata.json"
        if not metadata_file.exists():
            return {"by_cwe": {}, "total": 0}
        try:
            return json.loads(metadata_file.read_text())
        except Exception:
            return {"by_cwe": {}, "total": 0}

    def _update_metadata(self, record: Dict) -> None:
        metadata_file = self.tech_dir / "metadata.json"
        metadata = self._load_metadata()
        cwe = record.get("cwe") or "unknown"
        metadata.setdefault("by_cwe", {}).setdefault(cwe, [])
        example_id = record.get("vuln_type") or f"example-{metadata['total'] + 1}"
        # Avoid duplicates
        if example_id not in metadata["by_cwe"][cwe]:
            metadata["by_cwe"][cwe].append(example_id)
        metadata["total"] = metadata.get("total", 0) + 1
        metadata_file.write_text(json.dumps(metadata, indent=2))

    def _write_default_base_prompt(self, path: Path) -> None:
        default_text = (
            "You are an application security expert. Given a vulnerability finding, "
            "decide if it is a true positive, explain why briefly, propose exploitation steps, "
            "and provide a PoC when possible. Reply in JSON with keys: is_false_positive, "
            "confidence (0.0-1.0), explanation (max 2 sentences), poc (string), poc_command (string), "
            "severity_adjustment (CRITICAL|HIGH|MEDIUM|LOW|INFO)."
        )
        path.write_text(default_text)


def ensure_prompts_dir() -> None:
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)


__all__ = ["PromptManager", "FewShotExample", "ensure_prompts_dir"]
