"""
Risk Score Calculator
Calculates two separate risk scores:
1. Scanner Raw Score - based on all findings from scanners (ungrouped)
2. AI-Validated Risk Score - based on AI-confirmed vulnerabilities (if useAI=true)
"""

from typing import List, Dict, Any, Tuple


def calculate_scanner_raw_score(
    critical_count: int,
    high_count: int,
    medium_count: int,
    low_count: int,
    info_count: int = 0
) -> int:
    """
    Calculate Scanner Raw Score based on all raw findings (ungrouped).
    This shows the complete attack surface discovered by scanners.

    Formula: CRITICAL*10 + HIGH*7 + MEDIUM*4 + LOW*1
    Capped at 100

    Args:
        critical_count: Number of critical vulnerabilities found
        high_count: Number of high vulnerabilities found
        medium_count: Number of medium vulnerabilities found
        low_count: Number of low vulnerabilities found
        info_count: Number of info findings (not used in score)

    Returns:
        Risk score from 0-100
    """
    score = (
        (critical_count or 0) * 10 +
        (high_count or 0) * 7 +
        (medium_count or 0) * 4 +
        (low_count or 0) * 1
    )

    return min(100, score)


def calculate_ai_validated_score(vulnerabilities: List[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
    """
    Calculate AI-Validated Risk Score based on AI confidence levels.
    Only includes vulnerabilities that were validated by AI.

    Confidence tiers:
    - 0.70-1.00: Confirmed (weight 1.0)
    - 0.40-0.69: Likely (weight 0.6)
    - 0.35-0.39: Possible (weight 0.3)
    - < 0.35: Not counted

    Args:
        vulnerabilities: List of vulnerability dicts with ai_validation data

    Returns:
        Tuple of (ai_score, stats_dict)
    """
    severity_weights = {
        'CRITICAL': 10,
        'HIGH': 7,
        'MEDIUM': 4,
        'LOW': 1,
        'INFO': 0
    }

    stats = {
        'confirmed_critical': 0,
        'confirmed_high': 0,
        'confirmed_medium': 0,
        'confirmed_low': 0,
        'validated_count': 0,
        'unvalidated_count': 0,
        'total_count': len(vulnerabilities)
    }

    weighted_score = 0.0

    for vuln in vulnerabilities:
        ai_val = vuln.get('ai_validation', {})

        # Check if AI validated this vulnerability
        validated = ai_val.get('validated', False)
        is_false_positive = ai_val.get('is_false_positive', False)
        confidence = ai_val.get('confidence', 0.0)

        if not validated:
            stats['unvalidated_count'] += 1
            continue

        stats['validated_count'] += 1

        # Skip false positives
        if is_false_positive:
            continue

        # Get severity
        severity = vuln.get('severity', 'INFO').upper()
        severity_weight = severity_weights.get(severity, 0)

        # Apply confidence-based weight
        if confidence >= 0.70:
            # Confirmed - full weight
            confidence_weight = 1.0
            # Count as confirmed
            if severity == 'CRITICAL':
                stats['confirmed_critical'] += 1
            elif severity == 'HIGH':
                stats['confirmed_high'] += 1
            elif severity == 'MEDIUM':
                stats['confirmed_medium'] += 1
            elif severity == 'LOW':
                stats['confirmed_low'] += 1
        elif confidence >= 0.40:
            # Likely - 60% weight
            confidence_weight = 0.6
        elif confidence >= 0.35:
            # Possible - 30% weight
            confidence_weight = 0.3
        else:
            # Too low confidence - don't count
            continue

        # Add to weighted score
        weighted_score += severity_weight * confidence_weight

    # Cap at 100
    ai_score = min(100, int(round(weighted_score)))

    return ai_score, stats


def get_severity_counts_from_vulnerabilities(vulnerabilities: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Count vulnerabilities by severity level.

    Args:
        vulnerabilities: List of vulnerability dictionaries

    Returns:
        Dict with counts for each severity level
    """
    counts = {
        'critical': 0,
        'high': 0,
        'medium': 0,
        'low': 0,
        'info': 0
    }

    for vuln in vulnerabilities:
        severity = vuln.get('severity', 'INFO').upper()
        if severity == 'CRITICAL':
            counts['critical'] += 1
        elif severity == 'HIGH':
            counts['high'] += 1
        elif severity == 'MEDIUM':
            counts['medium'] += 1
        elif severity == 'LOW':
            counts['low'] += 1
        elif severity == 'INFO':
            counts['info'] += 1

    return counts


def calculate_risk_scores(
    vulnerabilities: List[Dict[str, Any]],
    use_ai: bool = False
) -> Dict[str, Any]:
    """
    Calculate both Scanner Raw Score and AI-Validated Score (if applicable).

    Args:
        vulnerabilities: List of all vulnerabilities from final_vulnerabilities.json
        use_ai: Whether AI validation was used

    Returns:
        Dictionary with all scoring data
    """
    # Get raw severity counts (ungrouped)
    raw_counts = get_severity_counts_from_vulnerabilities(vulnerabilities)

    # Calculate Scanner Raw Score (always)
    scanner_raw_score = calculate_scanner_raw_score(
        raw_counts['critical'],
        raw_counts['high'],
        raw_counts['medium'],
        raw_counts['low'],
        raw_counts['info']
    )

    result = {
        'scanner_raw_score': scanner_raw_score,
        'raw_counts': raw_counts,
        'total_vulnerabilities': len(vulnerabilities)
    }

    # Calculate AI-Validated Score (only if AI was used)
    if use_ai:
        ai_score, ai_stats = calculate_ai_validated_score(vulnerabilities)
        result['ai_validated_score'] = ai_score
        result['ai_stats'] = ai_stats
    else:
        result['ai_validated_score'] = None
        result['ai_stats'] = None

    return result


if __name__ == "__main__":
    # Test with sample data
    print("="*80)
    print("TESTING SCORE CALCULATOR")
    print("="*80)

    # Test Scanner Raw Score
    print("\n1. Scanner Raw Score (11 HIGH, 10 MEDIUM, 3 LOW):")
    raw_score = calculate_scanner_raw_score(0, 11, 10, 3, 1)
    print(f"   Score: {raw_score}/100")
    print(f"   Formula: 0*10 + 11*7 + 10*4 + 3*1 = {0*10 + 11*7 + 10*4 + 3*1} → capped at 100")

    # Test AI-Validated Score
    print("\n2. AI-Validated Score (with confidence levels):")
    sample_vulns = [
        {'severity': 'HIGH', 'ai_validation': {'validated': True, 'is_false_positive': False, 'confidence': 0.90}},
        {'severity': 'HIGH', 'ai_validation': {'validated': True, 'is_false_positive': False, 'confidence': 0.70}},
        {'severity': 'HIGH', 'ai_validation': {'validated': True, 'is_false_positive': False, 'confidence': 0.35}},
        {'severity': 'HIGH', 'ai_validation': {'validated': False}},  # Not validated
        {'severity': 'MEDIUM', 'ai_validation': {'validated': True, 'is_false_positive': False, 'confidence': 0.50}},
    ]

    ai_score, ai_stats = calculate_ai_validated_score(sample_vulns)
    print(f"   AI Score: {ai_score}/100")
    print(f"   Confirmed HIGH: {ai_stats['confirmed_high']}")
    print(f"   Validated: {ai_stats['validated_count']}/{ai_stats['total_count']}")
    print(f"   Unvalidated: {ai_stats['unvalidated_count']}")

    print("\n" + "="*80)
