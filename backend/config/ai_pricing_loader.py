"""
AI Pricing Configuration Loader

Loads pricing from database (AIModel table) with JSON file fallback.
Prices are managed via the AI Status dashboard at /dashboard/ai-status
"""

import json
import os
from typing import Optional, Dict
from functools import lru_cache

# Path to pricing config (fallback)
CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
PRICING_FILE = os.path.join(CONFIG_DIR, "ai_pricing.json")


def _get_db_pricing() -> Optional[Dict]:
    """Load pricing from database AIModel table"""
    try:
        # Import here to avoid circular imports
        from database import SessionLocal, AIModelConfig
        
        db = SessionLocal()
        try:
            models = db.query(AIModelConfig).filter(AIModelConfig.isActive == True).all()
            if not models:
                return None
            
            pricing = {"openai": {}, "anthropic": {}, "gemini": {}}
            
            for model in models:
                provider = model.providerId.lower()
                if provider not in pricing:
                    pricing[provider] = {}
                
                # Calculate blended average cost (input + output) / 2
                input_cost = float(model.costPer1kInput or 0)
                output_cost = float(model.costPer1kOutput or 0)
                avg_cost = (input_cost + output_cost) / 2 if input_cost or output_cost else 0
                
                pricing[provider][model.modelId.lower()] = avg_cost
                
                # Also add common aliases
                model_id = model.modelId.lower()
                if "claude" in model_id:
                    # Add variations like claude-4-sonnet, claude-sonnet-4, etc
                    pricing[provider][model_id.replace("-", ".")] = avg_cost
                    pricing[provider][model_id.replace(".", "-")] = avg_cost
            
            # Add defaults per provider
            for provider in pricing:
                if pricing[provider]:
                    # Use the first model's price as default or a sensible default
                    default_price = list(pricing[provider].values())[0] if pricing[provider] else 0.01
                    pricing[provider]["_default"] = default_price
            
            return pricing
        finally:
            db.close()
    except Exception as e:
        print(f"⚠️ Could not load pricing from database: {e}")
        return None


@lru_cache(maxsize=1)
def load_pricing() -> dict:
    """Load pricing - tries database first, then JSON file fallback"""
    # Try database first
    db_pricing = _get_db_pricing()
    if db_pricing:
        print("✅ AI pricing loaded from database")
        return db_pricing
    
    # Fallback to JSON file
    try:
        with open(PRICING_FILE, 'r') as f:
            print("📁 AI pricing loaded from JSON file (database unavailable)")
            return json.load(f)
    except FileNotFoundError:
        print(f"⚠️ Pricing file not found: {PRICING_FILE}")
        return {"openai": {"_default": 0.01}, "anthropic": {"_default": 0.012}, "gemini": {"_default": 0.005}}
    except json.JSONDecodeError as e:
        print(f"⚠️ Invalid JSON in pricing file: {e}")
        return {"openai": {"_default": 0.01}, "anthropic": {"_default": 0.012}, "gemini": {"_default": 0.005}}


def reload_pricing():
    """Clear cache and reload pricing (call after updating JSON)"""
    load_pricing.cache_clear()
    return load_pricing()


def get_model_price(model: str, provider: str = None) -> float:
    """
    Get price per 1K tokens for a model.
    
    Args:
        model: Model name (e.g., "gpt-4o", "claude-3.5-sonnet")
        provider: Optional provider hint ("openai", "anthropic", "gemini")
    
    Returns:
        Price per 1K tokens in USD
    """
    if not model:
        return 0.0
    
    pricing = load_pricing()
    model_lower = model.lower()
    
    # Determine provider from model name if not specified
    if not provider:
        if "gpt" in model_lower or model_lower.startswith("o1") or model_lower.startswith("o3"):
            provider = "openai"
        elif "claude" in model_lower:
            provider = "anthropic"
        elif "gemini" in model_lower:
            provider = "gemini"
        else:
            provider = "openai"  # Default
    
    provider_lower = provider.lower()
    provider_pricing = pricing.get(provider_lower, {})
    
    # Try exact match first
    if model_lower in provider_pricing:
        return provider_pricing[model_lower]
    
    # Try partial match
    for known_model, price in provider_pricing.items():
        if known_model.startswith("_"):
            continue
        if known_model in model_lower or model_lower in known_model:
            return price
    
    # Return provider default
    return provider_pricing.get("_default", 0.01)


def get_all_models(provider: str = None) -> dict:
    """Get all available models and their prices"""
    pricing = load_pricing()
    
    if provider:
        provider_pricing = pricing.get(provider.lower(), {})
        return {k: v for k, v in provider_pricing.items() if not k.startswith("_")}
    
    result = {}
    for prov, models in pricing.items():
        if prov.startswith("_"):
            continue
        result[prov] = {k: v for k, v in models.items() if not k.startswith("_")}
    
    return result


def estimate_cost(tokens: int, model: str, provider: str = None) -> float:
    """
    Estimate cost for a given number of tokens.
    
    Args:
        tokens: Number of tokens used
        model: Model name
        provider: Optional provider hint
    
    Returns:
        Estimated cost in USD
    """
    price_per_1k = get_model_price(model, provider)
    return round((tokens / 1000) * price_per_1k, 6)


# For backwards compatibility - create a flat dict
def get_flat_pricing_dict() -> dict:
    """Get a flat dictionary of all model prices (for backwards compatibility)"""
    pricing = load_pricing()
    flat = {}
    
    for provider, models in pricing.items():
        if provider.startswith("_"):
            continue
        for model, price in models.items():
            if model.startswith("_"):
                # Add default with provider prefix
                flat[f"_{provider}_default"] = price
            else:
                flat[model] = price
    
    return flat


# Export flat dict for backwards compatibility
AI_MODEL_PRICING_PER_1K = get_flat_pricing_dict()
