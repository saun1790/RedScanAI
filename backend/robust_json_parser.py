#!/usr/bin/env python3
"""
Robust JSON Parser for AI Responses
Handles malformed JSON from LLMs with multiple fallback strategies
"""

import json
import re
from typing import Optional, Dict, Any


def robust_json_parse(text: str, default_schema: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Robustly parse JSON from AI response with multiple fallback strategies.
    
    Strategies:
    1. Direct JSON parse
    2. Extract from markdown code blocks
    3. Find JSON object in text
    4. Fix common JSON errors (trailing commas, unquoted keys, etc.)
    5. Regex extraction of key fields
    6. Return default schema with error
    """
    if not text or not text.strip():
        return default_schema or {"error": "Empty response"}
    
    original_text = text
    
    # Strategy 1: Direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    # Strategy 2: Extract from markdown code blocks
    if "```json" in text:
        try:
            candidate = text.split("```json")[1].split("```")[0]
            return json.loads(candidate.strip())
        except (IndexError, json.JSONDecodeError):
            pass
    
    if "```" in text:
        try:
            candidate = text.split("```")[1].split("```")[0]
            return json.loads(candidate.strip())
        except (IndexError, json.JSONDecodeError):
            pass
    
    # Strategy 3: Find JSON object in text
    json_match = re.search(r"\{[\s\S]*\}", text)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            text = json_match.group(0)
    
    # Strategy 4: Fix common JSON errors
    fixed_text = text
    
    # Remove trailing commas before } or ]
    fixed_text = re.sub(r",\s*([}\]])", r"\1", fixed_text)
    
    # Fix unquoted keys
    fixed_text = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', fixed_text)
    
    # Fix Python booleans/None
    fixed_text = fixed_text.replace("True", "true")
    fixed_text = fixed_text.replace("False", "false")
    fixed_text = fixed_text.replace("None", "null")
    
    # Fix single quotes
    fixed_text = re.sub(r"'([^']*)'", r'"\1"', fixed_text)
    
    try:
        return json.loads(fixed_text.strip())
    except json.JSONDecodeError:
        pass
    
    # Strategy 5: Regex extraction of validation fields
    result = default_schema.copy() if default_schema else {}
    extracted_something = False
    
    # Extract validated status
    validated_match = re.search(r'["\']?validated["\']?\s*[:=]\s*(true|false)', original_text, re.I)
    if validated_match:
        result["validated"] = validated_match.group(1).lower() == "true"
        extracted_something = True
    
    # Extract is_false_positive
    fp_match = re.search(r'["\']?is_false_positive["\']?\s*[:=]\s*(true|false)', original_text, re.I)
    if fp_match:
        result["is_false_positive"] = fp_match.group(1).lower() == "true"
        extracted_something = True
    
    # Extract confidence
    conf_match = re.search(r'["\']?confidence["\']?\s*[:=]\s*([0-9.]+)', original_text, re.I)
    if conf_match:
        try:
            result["confidence"] = float(conf_match.group(1))
            extracted_something = True
        except ValueError:
            pass
    
    # Extract reasoning (look for common patterns)
    reason_patterns = [
        r'["\']?ai_reasoning["\']?\s*[:=]\s*["\']([^"\']+)["\']',
        r'["\']?reasoning["\']?\s*[:=]\s*["\']([^"\']+)["\']',
        r'Reasoning:\s*(.+?)(?:\n|$)',
    ]
    for pattern in reason_patterns:
        reason_match = re.search(pattern, original_text, re.I)
        if reason_match:
            result["ai_reasoning"] = reason_match.group(1)
            extracted_something = True
            break
    
    if extracted_something:
        result["_parsing_method"] = "regex_extraction"
        return result
    
    # Strategy 6: Return default with error info
    error_result = default_schema.copy() if default_schema else {}
    error_result["error"] = "JSON parse failed after all strategies"
    error_result["_raw_response"] = original_text[:300] if len(original_text) > 300 else original_text
    return error_result


def parse_ai_validation_response(text: str) -> Dict[str, Any]:
    """
    Specialized parser for AI validation responses.
    Returns a standardized validation result dict.
    """
    default_schema = {
        "validated": False,
        "is_false_positive": False,
        "confidence": 0.0,
        "ai_reasoning": "",
        "evidence": "",
        "exploit_code": "",
        "poc_command": "",
    }
    
    result = robust_json_parse(text, default_schema)
    
    # Ensure all required fields exist
    for key, default_value in default_schema.items():
        if key not in result:
            result[key] = default_value
    
    # Normalize confidence to 0-1 range
    if result.get("confidence", 0) > 1:
        result["confidence"] = result["confidence"] / 100.0
    
    return result


# Test when run directly
if __name__ == "__main__":
    test_cases = [
        '{"validated": true, "confidence": 0.9}',
        '```json\n{"validated": false, "is_false_positive": true}\n```',
        '{validated: true, confidence: 0.8,}',
        'The analysis shows validated: true with confidence: 0.85',
        'Incomplete JSON {"validated": true',
    ]
    
    print("Testing robust_json_parse:\n")
    for i, test in enumerate(test_cases, 1):
        print(f"Test {i}: {test[:50]}...")
        result = parse_ai_validation_response(test)
        print(f"Result: {json.dumps(result, indent=2)}\n")
