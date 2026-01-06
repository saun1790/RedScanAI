"""Lightweight token/cost helpers for AI calls."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TokenBudgetManager:
    """Simple token budget estimation and truncation utilities."""

    max_tokens_per_finding: int = 2000  # Reducido de 4000

    @staticmethod
    def estimate_tokens(text: str) -> int:
        # Approximation: 1 token ~= 4 characters
        return len(text) // 4 if text else 0

    def truncate_to_budget(self, prompt: str) -> str:
        if not prompt:
            return ""
        estimated = self.estimate_tokens(prompt)
        if estimated <= self.max_tokens_per_finding:
            return prompt
        ratio = self.max_tokens_per_finding / max(estimated, 1)
        target_len = max(int(len(prompt) * ratio), 1)
        return prompt[:target_len] + "\n[...truncated for token budget...]"
