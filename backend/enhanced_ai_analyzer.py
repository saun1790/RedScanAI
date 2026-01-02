#!/usr/bin/env python3
"""
Enhanced AI-Powered Vulnerability Analyzer
Validates vulnerabilities, generates exploits/PoCs, and provides AI-driven insights
Supports: OpenAI (GPT-4), Anthropic (Claude), Google (Gemini)
"""

import json
import os
import re
import time
import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class AIProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"


@dataclass
class VulnerabilityValidation:
    """Result of AI vulnerability validation"""
    vulnerability_id: str
    original_severity: str
    validated: bool
    is_false_positive: bool
    confidence: float  # 0-1
    validation_details: str
    exploit_code: Optional[str] = None
    poc_command: Optional[str] = None
    remediation_code: Optional[str] = None
    ai_notes: Optional[str] = None


# AI Model Pricing per 1K tokens (USD) - Combined input+output average
AI_MODEL_PRICING_PER_1K = {
    # OpenAI Models
    "gpt-4o": 0.0075,
    "gpt-4o-mini": 0.0003,
    "gpt-4-turbo": 0.02,
    "gpt-4": 0.045,
    "gpt-3.5-turbo": 0.001,
    "o1": 0.0225,
    "o1-mini": 0.0045,
    # Anthropic Claude Models
    "claude-3-opus-20240229": 0.0525,
    "claude-3-sonnet-20240229": 0.0105,
    "claude-3-haiku-20240307": 0.00088,
    "claude-3-5-sonnet-20240620": 0.0105,
    "claude-3-5-sonnet-20241022": 0.0105,
    "claude-sonnet-4-20250514": 0.0105,
    "claude-3-5-haiku-20241022": 0.00275,
    # Google Gemini Models
    "gemini-1.5-pro": 0.00438,
    "gemini-1.5-flash": 0.000188,
    "gemini-1.0-pro": 0.00025,
    "gemini-2.0-flash": 0.0004,
    # Defaults
    "_openai_default": 0.0075,
    "_anthropic_default": 0.0105,
    "_gemini_default": 0.00438,
}


def get_model_cost_per_1k(model: str, provider: str = None) -> float:
    """Get cost per 1K tokens for a model."""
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


def sanitize_ai_response(data: Any, target_url: str) -> Any:
    """
    Recursively sanitize AI responses to replace example.com with actual target URL.
    The AI often generates example.com despite explicit instructions not to.
    """
    from urllib.parse import urlparse
    
    # Parse target to get base URL
    parsed = urlparse(target_url)
    target_base = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else target_url.rstrip('/')
    
    # Placeholder patterns to replace
    placeholders = [
        'http://example.com',
        'https://example.com',
        'http://www.example.com',
        'https://www.example.com',
        'example.com',
        'http://target.com',
        'https://target.com',
        'target.com',
        '<target_url>',
        '<TARGET_URL>',
        '{target}',
        '{TARGET}',
        '<target>',
        '<TARGET>',
    ]
    
    if isinstance(data, str):
        result = data
        for placeholder in placeholders:
            if placeholder in result:
                # Replace with actual target
                if placeholder.startswith('http'):
                    result = result.replace(placeholder, target_base)
                else:
                    result = result.replace(placeholder, parsed.netloc or target_url)
        return result
    elif isinstance(data, dict):
        return {k: sanitize_ai_response(v, target_url) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_ai_response(item, target_url) for item in data]
    else:
        return data


class BaseAIProvider(ABC):
    """Base class for AI providers"""
    
    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or self.default_model
        self.max_retries = 3
        self.retry_delay = 2
        self.total_tokens_used = 0  # Track tokens across all calls
    
    @property
    @abstractmethod
    def default_model(self) -> str:
        pass
    
    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        pass
    
    def generate_with_retry(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate with retry logic for rate limits"""
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return self.generate(prompt, system_prompt)
            except Exception as e:
                last_error = e
                if "rate" in str(e).lower() or "limit" in str(e).lower():
                    wait_time = self.retry_delay * (attempt + 1)
                    print(f"  [!] Rate limit hit, waiting {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    raise
        raise last_error


class OpenAIProvider(BaseAIProvider):
    """OpenAI GPT provider"""
    
    @property
    def default_model(self) -> str:
        return "gpt-4o"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json={
                "model": self.model,
                "messages": messages,
                "temperature": 0.3,
                "max_tokens": 4096
            },
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
        
        data = response.json()
        # Track tokens from API response
        usage = data.get("usage", {})
        self.total_tokens_used += usage.get("total_tokens", 0)
        return data["choices"][0]["message"]["content"]


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude provider"""
    
    @property
    def default_model(self) -> str:
        return "claude-sonnet-4-20250514"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        body = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        if system_prompt:
            body["system"] = system_prompt
        
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json=body,
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"Anthropic API error: {response.status_code} - {response.text}")
        
        data = response.json()
        # Track tokens from API response
        usage = data.get("usage", {})
        self.total_tokens_used += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
        return data["content"][0]["text"]


class GeminiProvider(BaseAIProvider):
    """Google Gemini provider"""
    
    @property
    def default_model(self) -> str:
        return "gemini-1.5-pro"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            params={"key": self.api_key},
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {
                    "temperature": 0.3,
                    "maxOutputTokens": 4096
                }
            },
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
        data = response.json()
        # Track tokens from API response (Gemini uses usageMetadata)
        usage = data.get("usageMetadata", {})
        self.total_tokens_used += usage.get("totalTokenCount", usage.get("promptTokenCount", 0) + usage.get("candidatesTokenCount", 0))
        return data["candidates"][0]["content"]["parts"][0]["text"]


class EnhancedAIAnalyzer:
    """
    Enhanced AI analyzer that validates vulnerabilities and generates exploits
    Only runs when use_ai=True
    """
    
    # Vulnerability types that don't need exploit generation (informative only)
    SKIP_EXPLOIT_TYPES = {
        'Missing Security Headers',
        'Server Version Disclosure',
        'Technology Disclosure',
        'X-Powered-By',
        'Insecure Connection',
        'HTTP Not Redirected to HTTPS',
        'Clickjacking Vulnerability',
        'Cookie Without',
        'Information Disclosure',
    }
    
    SYSTEM_PROMPT = """You are an elite offensive security researcher and red team specialist with 15+ years of experience.
Your role is to analyze vulnerabilities and CREATE ACTIONABLE EXPLOITS for REAL security issues.

CRITICAL REQUIREMENTS:
1. Generate exploits ONLY for vulnerabilities that can be actively exploited (SQLi, XSS, RCE, etc.)
2. Skip generic verification for informational findings (missing headers, version disclosure)
3. Exploits must be REAL, EXECUTABLE code (Python, sqlmap, Metasploit, curl with payloads)
4. Include SPECIFIC payloads with malicious intent, not just verification commands
5. For web vulns: provide exact HTTP requests with attack payloads
6. For injection: provide actual exploitation commands (data exfiltration, shell access)

EXPLOIT PRIORITIES (generate exploits for these):
- SQL Injection: sqlmap with exact parameters, union-based data exfiltration, time-based blind
- XSS (Stored/Reflected): JavaScript for cookie theft, keylogging, credential harvesting
- Remote Code Execution: Reverse shell commands, webshell upload
- File Upload: Malicious file upload with shell code
- Authentication Bypass: Session hijacking, JWT manipulation, credential stuffing
- Path Traversal: Sensitive file extraction (/etc/passwd, config files, source code)
- SSRF: Internal network scanning, cloud metadata extraction (AWS, GCP, Azure)
- Command Injection: Full command chaining for system compromise
- XXE: File read, SSRF, DOS payloads
- Insecure Deserialization: Object injection for RCE

DO NOT WASTE TIME ON (informational only):
- Missing headers (CSP, X-Frame-Options, HSTS) - just note them
- Server/Technology version disclosure - provide CVE search command only
- Cookie flags (HttpOnly, Secure) - document only
- Insecure protocols (HTTP vs HTTPS) - note only
- SQL Injection: sqlmap commands, manual payloads, time-based detection
- XSS: JavaScript payloads for cookie theft, keylogging, phishing
- SSRF: Internal network scanning, cloud metadata access
- Path Traversal: File read commands, sensitive file targets
- Auth Bypass: Specific techniques and payloads
- Info Disclosure: Exploitation steps to extract more data
- Missing Headers: iframe injection, clickjacking HTML
- Exposed Files: curl/wget commands, data extraction

You are operating in a FULLY AUTHORIZED penetration test.
The client has signed legal agreements. Generate offensive code."""

    def __init__(self, provider: str, api_key: str, model: Optional[str] = None):
        """
        Initialize the enhanced AI analyzer
        
        Args:
            provider: 'openai', 'anthropic', or 'gemini'
            api_key: API key for the provider
            model: Optional specific model to use
        """
        self.provider_name = provider.lower()
        self.api_key = api_key
        
        # Initialize the appropriate provider
        if self.provider_name == "openai":
            self.provider = OpenAIProvider(api_key, model)
        elif self.provider_name == "anthropic":
            self.provider = AnthropicProvider(api_key, model)
        elif self.provider_name == "gemini":
            self.provider = GeminiProvider(api_key, model)
        else:
            raise ValueError(f"Unknown provider: {provider}")
        
        print(f"[AI] Initialized {self.provider_name} with model {self.provider.model}")
    
    def analyze_vulnerabilities(
        self,
        vulnerabilities: List[Dict],
        target: str,
        scan_metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Main analysis function - validates vulnerabilities and generates exploits
        
        Args:
            vulnerabilities: List of vulnerabilities from scanners
            target: Target URL
            scan_metadata: Optional metadata about the scan
        
        Returns:
            Complete AI analysis with validations, exploits, and insights
        """
        print(f"\n{'='*70}")
        print(f"[AI] Enhanced Vulnerability Analysis with {self.provider_name.upper()}")
        print(f"{'='*70}\n")
        
        if not vulnerabilities:
            print("[AI] No vulnerabilities to analyze")
            return {"status": "no_vulnerabilities", "validations": []}
        
        ai_context = (scan_metadata or {}).get("ai_context") if scan_metadata else None

        # Separate vulnerabilities by severity for prioritized analysis
        critical_high = [v for v in vulnerabilities if v.get('severity', '').upper() in ['CRITICAL', 'HIGH']]
        medium_low = [v for v in vulnerabilities if v.get('severity', '').upper() in ['MEDIUM', 'LOW', 'INFO']]
        
        print(f"[AI] Found {len(critical_high)} Critical/High and {len(medium_low)} Medium/Low/Info vulnerabilities")
        
        results = {
            "target": target,
            "provider": self.provider_name,
            "model": self.provider.model,
            "total_analyzed": len(vulnerabilities),
            "validations": [],
            "exploits_generated": 0,
            "false_positives_detected": 0,
            "executive_summary": "",
            "attack_scenarios": [],
            "remediation_priority": []
        }
        
        # Phase 1: Validate and generate exploits for Critical/High (detailed analysis)
        if critical_high:
            print(f"\n[AI] Phase 1: Analyzing {len(critical_high)} Critical/High vulnerabilities...")
            for i, vuln in enumerate(critical_high[:10], 1):  # Limit to top 10 to control API costs
                vuln_type = vuln.get('type', 'Unknown')
                print(f"  [{i}/{min(len(critical_high), 10)}] Analyzing: {vuln_type[:50]}...")
                
                # Skip exploit generation for informational findings
                if any(skip_type in vuln_type for skip_type in self.SKIP_EXPLOIT_TYPES):
                    print(f"    [~] Skipping exploit generation (informational only)")
                    continue
                    
                try:
                    validation = self._validate_and_exploit(vuln, target, ai_context)
                    
                    # Filter generic PoCs BEFORE counting
                    poc = validation.get("poc_command", "")
                    exploit = validation.get("exploit_code", "")
                    
                    if poc and self._is_generic_poc(poc):
                        print(f"    [!] Filtered generic PoC: {poc[:70]}")
                        validation["poc_command"] = ""  # Clear generic PoC
                        poc = ""
                    
                    # Count only meaningful exploits
                    if (exploit and exploit.strip()) or (poc and poc.strip()):
                        results["exploits_generated"] += 1
                    
                    results["validations"].append(validation)
                        
                    if validation.get("is_false_positive"):
                        results["false_positives_detected"] += 1
                except Exception as e:
                    print(f"    [!] Error: {e}")
        
        # Phase 2: Batch analyze Medium/Low (grouped for efficiency)
        if medium_low:
            print(f"\n[AI] Phase 2: Batch analyzing {len(medium_low)} Medium/Low/Info vulnerabilities...")
            try:
                batch_results = self._batch_analyze(medium_low[:20], target, ai_context)  # Limit to 20
                results["validations"].extend(batch_results)
            except Exception as e:
                print(f"  [!] Batch analysis error: {e}")
        
        # Phase 3: Generate executive summary and attack scenarios
        print(f"\n[AI] Phase 3: Generating executive summary and attack scenarios...")
        try:
            summary_data = self._generate_summary(results["validations"], target)
            results["executive_summary"] = summary_data.get("executive_summary", "")
            results["attack_scenarios"] = summary_data.get("attack_scenarios", [])
            results["remediation_priority"] = summary_data.get("remediation_priority", [])
        except Exception as e:
            print(f"  [!] Summary generation error: {e}")
        
        # Statistics
        confirmed = len([v for v in results["validations"] if v.get("validated") and not v.get("is_false_positive")])
        
        # Calculate tokens and cost
        tokens_used = self.provider.total_tokens_used
        cost_rate = get_model_cost_per_1k(self.provider.model, self.provider_name)
        cost_estimate = round((tokens_used / 1000) * cost_rate, 6) if cost_rate > 0 else None
        
        # Add budget/cost info to results
        results["tokens_used"] = tokens_used
        results["budget"] = {
            "tokens_used": tokens_used,
            "cost_estimate_usd": cost_estimate,
            "model": self.provider.model,
            "provider": self.provider_name,
        }
        
        print(f"\n[AI] Analysis Complete:")
        print(f"  • Vulnerabilities analyzed: {results['total_analyzed']}")
        print(f"  • Confirmed vulnerabilities: {confirmed}")
        print(f"  • False positives detected: {results['false_positives_detected']}")
        print(f"  • Exploits/PoCs generated: {results['exploits_generated']}")
        print(f"  • Tokens used: {tokens_used:,}")
        if cost_estimate:
            print(f"  • Estimated cost: ${cost_estimate:.4f} USD")
        
        return results
    
    def _is_generic_poc(self, poc_command: str) -> bool:
        """Check if a PoC command is generic and provides no real value"""
        if not poc_command or len(poc_command.strip()) < 10:
            return True
            
        import re
        poc_clean = poc_command.strip()
        
        # Check for placeholder URLs
        if re.search(r'(target-url\.com|example\.com|VICTIM|TARGET|\[URL\])', poc_clean, re.IGNORECASE):
            return True  # Placeholder, not real PoC
        
        # Patterns that indicate USEFUL PoCs (allow these)
        useful_indicators = [
            r'\|\s*(grep|awk|sed|cut|jq|tee)',  # Has processing after pipe
            r'-d\s+[\'"]',  # Has POST data
            r'--data',  # Has POST data
            r'-X\s+(POST|PUT|DELETE|PATCH)',  # Non-GET methods with explicit flag
            r'(sqlmap|hydra|nikto|nmap|searchsploit|git-dumper|gobuster|wfuzz|ffuf)',  # Security tools
            r'-H\s+[\'"].*Authorization',  # Has auth headers
            r'\$\(',  # Shell command substitution
            r'<<EOF',  # Heredoc (complex script)
        ]
        
        for pattern in useful_indicators:
            if re.search(pattern, poc_clean, re.IGNORECASE):
                # But check if it's just a loop doing curl -I repeatedly
                if re.search(r'for\s+.+;\s*do\s+curl\s+-I\s+https?://\S+;\s*done', poc_clean):
                    return True  # Loop that only does curl -I is useless
                return False  # NOT generic, this is useful
        
        # Generic patterns that don't demonstrate exploitation
        generic_patterns = [
            r'^curl\s+-[IiX]*I[IiX]*\s+https?://\S+$',  # Just curl -I URL (no pipe)
            r'^curl\s+https?://\S+$',                    # Just curl URL
            r'^wget\s+https?://\S+$',                    # Just wget URL
            r'^curl\s+-[IivsS]+\s+https?://\S+$',       # curl with only info flags
            r'for\s+.+;\s*do\s+curl\s+-I\s+',          # Loop doing only curl -I
        ]
        
        for pattern in generic_patterns:
            if re.search(pattern, poc_clean):
                return True  # Generic
        
        return False  # Default to keeping it if unsure
        vuln_url = vuln.get('url', vuln.get('location', target))
        context_block = ""
        if ai_context:
            try:
                context_block = json.dumps(ai_context, indent=2)[:2000]
            except Exception:
                context_block = ""
        
        prompt = f"""VULNERABILITY TO EXPLOIT:

TARGET: {target}
SPECIFIC URL: {vuln_url}
VULNERABILITY TYPE: {vuln_type}
SEVERITY: {vuln.get('severity', 'Unknown')}
DESCRIPTION: {vuln.get('description', 'No description')}
EVIDENCE FROM SCANNER: {vuln.get('evidence', vuln.get('details', 'No evidence'))}
DETECTION TOOL: {vuln.get('source', vuln.get('tool', 'Unknown'))}

CONTEXT FROM PRIOR PHASES:
{context_block or 'Minimal context available'}

YOUR MISSION:
1. Validate if this is a REAL vulnerability (not false positive)
2. Generate a WORKING EXPLOIT - this is MANDATORY
3. The exploit must be copy-paste ready to execute

CRITICAL FALSE POSITIVE CHECKS:
A) .git Directory Exposure:
   - If evidence says "HTTP 200" but doesn't show actual .git file content, it's likely a SPA fallback
   - VALIDATE: The response must contain .git-specific content:
     * .git/config should have [core], [remote], or [branch] sections
     * .git/HEAD should have "ref: refs/heads/"
     * .git/index should be binary starting with "DIRC"
   - If response is HTML/JavaScript (contains <html>, <script>, <app-root>, <div id="root">), mark as FALSE POSITIVE
   - Example SPA behavior: Angular/React/Vue apps return index.html for ANY path including /.git/config
   
B) Other Common False Positives:
   - Admin panels that are actually 404 pages with "admin" in URL
   - "SQL errors" that are just generic error messages
   - XSS where the payload is HTML-encoded or blocked by WAF
   - If scanner says 200 OK but content doesn't match expected vulnerability type, validate carefully

EXPLOIT REQUIREMENTS BY VULNERABILITY TYPE:
- Missing Headers/Clickjacking: Create HTML file that embeds target in iframe and demonstrates clickjacking
- Exposed Files (.DS_Store, .git, etc): curl command to download and parse sensitive data
- Admin Panel Exposed: Credential stuffing script or brute force approach
- Cookie Issues: JavaScript to steal cookies, curl to test without flags
- Server/Tech Disclosure: Commands to fingerprint and find CVEs for that version
- SQL Injection: sqlmap command with exact parameters, manual payload
- XSS: JavaScript payload for cookie theft or DOM manipulation
- SSRF: Curl command to access internal resources
- Directory Traversal: Exact path traversal payloads
- Insecure Connection/No HTTPS: curl showing redirect behavior or lack thereof
- Technology Disclosure: curl command that extracts the specific header revealing the technology

IMPORTANT POC RULES:
1. Each vulnerability MUST have a UNIQUE poc_command that specifically EXPLOITS this vulnerability
2. NEVER use generic "curl -I {target}" - this is verification, not exploitation
3. PoC must DEMONSTRATE the security impact, not just verify the condition exists

EXAMPLES OF GOOD vs BAD PoCs:

BAD PoC (generic verification):
  curl -I {url}
  
GOOD PoCs (specific exploitation):
  - SQL Injection: sqlmap -u "{url}?id=1" --batch --dbs --technique=B --level=2
  - XSS: curl "{url}?search=<script>alert(document.cookie)</script>" -v
  - Path Traversal: curl "{url}/../../../etc/passwd" -v
  - Admin Panel Exposed: hydra -L users.txt -P passwords.txt {url} http-post-form "/login:user=^USER^&pass=^PASS^:F=incorrect"
  - .git Exposed (VALIDATED): curl -s {url}/.git/config | grep -E '^\[core\]|^\[remote' && wget -r {url}/.git/ && git-dumper {url}/.git/ output/
  - .git False Positive (SPA): curl -s {url}/.git/config | head -5 | grep '<html>' && echo "FALSE POSITIVE - SPA fallback, not real .git"
  - SSRF: curl "{url}/proxy?url=http://169.254.169.254/latest/meta-data/"
  - Command Injection: curl "{url}/ping?host=127.0.0.1;whoami" -v
  - Directory Traversal: gobuster dir -u {url} -w /usr/share/wordlists/dirb/common.txt -x php,html,txt
  - Outdated Software (PHP 5.6): searchsploit "PHP 5.6" && curl https://www.cvedetails.com/version-list/74/128/1/PHP-PHP.html

4. For informational findings (missing headers, version disclosure), provide reconnaissance commands:
   - Missing CSP: curl -I {url} | grep -i "Content-Security-Policy" || echo "CSP missing - XSS possible"
   - Server disclosure: curl -I {url} | grep "Server:" && searchsploit "Apache 2.2.15"
   
5. If you cannot create a meaningful exploit, mark is_false_positive: true or set confidence < 0.7

RESPOND WITH VALID JSON ONLY (no markdown, no code blocks):
{{
    "vulnerability_type": "{vuln_type}",
    "validated": true,
    "is_false_positive": false,
    "confidence": 0.85,
    "validation_reasoning": "Technical explanation of why this is exploitable",
    "exploit_code": "FULL Python/Bash script that exploits this vulnerability - 10+ lines minimum with actual malicious payload",
    "poc_command": "Single command (curl/wget/sqlmap/etc) that proves the vulnerability exists",
    "remediation_code": "Code fix with actual configuration or code changes",
    "severity_adjustment": "CRITICAL/HIGH/MEDIUM/LOW/INFO or unchanged",
    "ai_notes": "Attack chain possibilities, data that could be exfiltrated, privilege escalation paths"
}}

CRITICAL RULES:
1. You MUST provide exploit_code and poc_command. These fields cannot be null or empty.
2. NEVER use example.com URLs - always use the ACTUAL target URL: {target}
3. NEVER invent new vulnerabilities - only validate what was found by the scanner.
4. If you cannot validate the vulnerability, mark it as is_false_positive: true"""

        response = self.provider.generate_with_retry(prompt, self.SYSTEM_PROMPT)
        
        # Parse JSON response
        try:
            # Clean response - remove markdown code blocks if present
            cleaned = response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r'^```(?:json)?\n?', '', cleaned)
                cleaned = re.sub(r'\n?```$', '', cleaned)
            
            data = json.loads(cleaned)
            
            # Validate and fix response
            vuln_type = data.get("vulnerability_type", "")
            original_type = vuln.get('type')
            original_desc = vuln.get('description', '')
            
            # Fix "unknown" types - use original vulnerability type or infer from description
            # Handle None, empty string, "unknown", or whitespace
            if (not vuln_type or 
                vuln_type.lower() in ["unknown", "none"] or 
                vuln_type.strip() == "" or
                vuln_type == "null"):
                
                # Try original type first
                if original_type and original_type.lower() not in ["unknown", "none", ""]:
                    vuln_type = original_type
                else:
                    # Infer type from description for common patterns
                    desc_lower = original_desc.lower()
                    if "content-security-policy" in desc_lower or "csp" in desc_lower or "xss and injection" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing CSP Header"
                    elif "clickjacking" in desc_lower or "x-frame" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing X-Frame-Options"
                    elif "xss" in desc_lower and ("protection" in desc_lower or "browser" in desc_lower):
                        vuln_type = "Security Misconfiguration: Missing XSS Protection Header"
                    elif "hsts" in desc_lower or "forces https" in desc_lower or "strict-transport" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing HSTS Header"
                    elif "mime" in desc_lower and "sniff" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing X-Content-Type-Options"
                    elif "referrer" in desc_lower and "policy" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing Referrer-Policy"
                    elif "permissions-policy" in desc_lower or "feature-policy" in desc_lower:
                        vuln_type = "Security Misconfiguration: Missing Permissions-Policy"
                    elif "x-powered-by" in desc_lower or ("reveals" in desc_lower and "technology" in desc_lower):
                        vuln_type = "Information Disclosure: X-Powered-By Header"
                    else:
                        vuln_type = original_type or "Security Misconfiguration"
                
                data["vulnerability_type"] = vuln_type
            
            data["original_vulnerability"] = {
                "type": vuln.get('type'),
                "severity": vuln.get('severity'),
                "url": vuln.get('url', vuln.get('location')),
                "source": vuln.get('source'),
                "description": vuln.get('description')
            }
            
            # Filter empty or generic exploits
            poc = data.get("poc_command", "")
            exploit = data.get("exploit_code", "")
            
            # Clear generic PoCs that provide no value
            if poc and self._is_generic_poc(poc):
                data["poc_command"] = ""
                
            # Clear empty exploits
            if exploit and not exploit.strip():
                data["exploit_code"] = ""
            
            # Normalize "N/A" responses to empty strings
            if data.get("exploit_code") in ["N/A", "n/a", "NA", "None", "null"]:
                data["exploit_code"] = ""
            if data.get("poc_command") in ["N/A", "n/a", "NA", "None", "null"]:
                data["poc_command"] = ""
            if data.get("remediation_code") in ["N/A", "n/a", "NA", "None", "null"]:
                data["remediation_code"] = ""
            
            # Sanitize AI response to replace example.com with actual target
            data = sanitize_ai_response(data, target)
            return data
        except json.JSONDecodeError as e:
            return {
                "vulnerability_type": vuln.get('type'),
                "validated": False,
                "is_false_positive": False,
                "confidence": 0.5,
                "validation_reasoning": f"Could not parse AI response: {str(e)[:100]}",
                "ai_raw_response": response[:500],
                "original_vulnerability": {
                    "type": vuln.get('type'),
                    "severity": vuln.get('severity'),
                    "url": vuln.get('url', vuln.get('location'))
                }
            }
    
    def _batch_analyze(self, vulns: List[Dict], target: str, ai_context: Optional[Dict] = None) -> List[Dict]:
        """Batch analyze multiple vulnerabilities for efficiency"""
        
        vuln_summary = "\n".join([
            f"{i+1}. [{v.get('severity', 'Unknown')}] {v.get('type', 'Unknown')}: {v.get('description', 'No desc')[:100]}"
            for i, v in enumerate(vulns)
        ])

        context_block = ""
        if ai_context:
            try:
                context_block = json.dumps(ai_context, indent=2)[:2000]
            except Exception:
                context_block = ""
        
        prompt = f"""Analyze these {len(vulns)} lower-severity vulnerabilities found on {target}.
For each one, provide quick validation AND a simple PoC command.

Context from previous phases:
{context_block or 'Minimal context'}

VULNERABILITIES:
{vuln_summary}

RESPOND WITH VALID JSON ONLY (no markdown, just raw JSON):
{{
    "analyses": [
        {{
            "index": 1,
            "vulnerability_type": "string",
            "likely_real": true,
            "confidence": 0.8,
            "brief_notes": "Why this is exploitable",
            "quick_poc": "Single curl/wget/nmap command to verify"
        }}
    ]
}}

CRITICAL RULES:
1. Every vulnerability MUST have a quick_poc command using the REAL target URL: {target}
2. NEVER use example.com - always use the actual target
3. Only analyze the vulnerabilities listed above - do NOT invent new ones
4. If a vulnerability seems like a false positive, set likely_real: false"""

        response = self.provider.generate_with_retry(prompt, self.SYSTEM_PROMPT)
        
        try:
            cleaned = response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r'^```(?:json)?\n?', '', cleaned)
                cleaned = re.sub(r'\n?```$', '', cleaned)
            
            data = json.loads(cleaned)
            
            results = []
            for analysis in data.get("analyses", []):
                idx = analysis.get("index", 1) - 1
                if 0 <= idx < len(vulns):
                    result = {
                        "vulnerability_type": vulns[idx].get('type'),
                        "validated": analysis.get("likely_real", True),
                        "is_false_positive": not analysis.get("likely_real", True),
                        "confidence": analysis.get("confidence", 0.5),
                        "validation_reasoning": analysis.get("brief_notes", ""),
                        "poc_command": analysis.get("quick_poc", ""),
                        "original_vulnerability": {
                            "type": vulns[idx].get('type'),
                            "severity": vulns[idx].get('severity'),
                            "url": vulns[idx].get('url', vulns[idx].get('location'))
                        }
                    }
                    # Sanitize to replace example.com with actual target
                    result = sanitize_ai_response(result, target)
                    results.append(result)
            return results
        except Exception as e:
            print(f"    [!] Batch parse error: {e}")
            return []
    
    def _generate_summary(self, validations: List[Dict], target: str) -> Dict[str, Any]:
        """Generate executive summary with cross-validation and intelligence"""
        
        confirmed = [v for v in validations if v.get("validated") and not v.get("is_false_positive")]
        
        if not confirmed:
            return {
                "executive_summary": "No confirmed vulnerabilities after AI analysis.",
                "attack_scenarios": [],
                "remediation_priority": [],
                "risk_score": 0,
                "contradictions_detected": []
            }
        
        # Analyze vulnerability landscape
        severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        vuln_types = {}
        has_exploits = 0
        
        for v in confirmed:
            sev = v.get("severity_adjustment") or v.get("original_vulnerability", {}).get("severity", "MEDIUM")
            sev = sev.upper()
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
            
            vtype = v.get("vulnerability_type", "Unknown")
            vuln_types[vtype] = vuln_types.get(vtype, 0) + 1
            
            if v.get("exploit_code") or v.get("poc_command"):
                has_exploits += 1
        
        # Calculate risk score (0-100)
        risk_score = min(100, (
            severity_counts["CRITICAL"] * 25 +
            severity_counts["HIGH"] * 15 +
            severity_counts["MEDIUM"] * 8 +
            severity_counts["LOW"] * 3
        ))
        
        # Cross-validation checks
        contradictions = []
        
        # Check 1: Outdated software + no known CVEs?
        has_outdated = any("outdated" in v.get("vulnerability_type", "").lower() for v in confirmed)
        has_cve = any("cve" in str(v).lower() for v in confirmed)
        if has_outdated and not has_cve:
            contradictions.append("Outdated software detected but no CVEs found - may need deeper CVE analysis")
        
        # Check 2: Missing auth + no sensitive data exposure?
        has_auth_issues = any("auth" in v.get("vulnerability_type", "").lower() or "login" in v.get("vulnerability_type", "").lower() for v in confirmed)
        has_exposure = any("exposure" in v.get("vulnerability_type", "").lower() or "disclosure" in v.get("vulnerability_type", "").lower() for v in confirmed)
        if has_auth_issues and not has_exposure:
            contradictions.append("Authentication issues detected - verify if sensitive endpoints are exposed")
        
        # Check 3: SQL injection + outdated database?
        has_sqli = any("sql" in v.get("vulnerability_type", "").lower() for v in confirmed)
        has_old_db = any("mysql" in str(v).lower() or "postgresql" in str(v).lower() for v in confirmed)
        if has_sqli and not has_old_db:
            contradictions.append("SQL injection found - recommend checking database version for additional CVEs")
        
        vuln_list = "\n".join([
            f"- [{v.get('severity_adjustment', 'MEDIUM')}] {v.get('vulnerability_type', 'Unknown')}: {v.get('validation_reasoning', 'N/A')[:120]}"
            for v in confirmed[:15]
        ])
        
        # Collect exploits for the summary
        exploits_summary = "\n".join([
            f"- {v.get('vulnerability_type')}: {v.get('poc_command', 'N/A')[:100]}"
            for v in confirmed if v.get('poc_command')
        ][:10])
        
        # Technology stack analysis
        tech_mentions = []
        for v in confirmed:
            reasoning = v.get('validation_reasoning', '').lower()
            if 'php' in reasoning:
                tech_mentions.append('PHP')
            if 'apache' in reasoning or 'nginx' in reasoning:
                tech_mentions.append('Web Server')
            if 'mysql' in reasoning or 'postgresql' in reasoning:
                tech_mentions.append('Database')
        tech_stack = ', '.join(set(tech_mentions)) if tech_mentions else 'Web Application'
        
        prompt = f"""You are writing an EXECUTIVE PENETRATION TEST REPORT for {target}.

TARGET ANALYSIS:
- Technology Stack: {tech_stack}
- Risk Score: {risk_score}/100 (Calculated: {severity_counts['CRITICAL']} Critical, {severity_counts['HIGH']} High, {severity_counts['MEDIUM']} Medium, {severity_counts['LOW']} Low)
- Exploitable Vulnerabilities: {has_exploits} of {len(confirmed)} confirmed vulnerabilities have working exploits

CONFIRMED VULNERABILITIES:
{vuln_list}

WORKING EXPLOITS/POCs AVAILABLE:
{exploits_summary if exploits_summary else 'Individual validation details contain PoC commands'}

CROSS-VALIDATION ALERTS:
{chr(10).join(contradictions) if contradictions else 'No logical inconsistencies detected'}

INTELLIGENCE REQUIREMENTS:
You MUST analyze vulnerabilities in context and identify:
1. Attack chains (combining multiple vulns)
2. Business impact (beyond technical details)
3. Realistic exploit scenarios (not theoretical)
4. Quick wins vs long-term fixes

Generate a comprehensive C-LEVEL REPORT with:

1. EXECUTIVE SUMMARY (3 paragraphs for non-technical executives):
   - Overall risk rating based on score: {risk_score}/100
   - Business impact in terms of: revenue loss, reputation damage, legal liability, competitive disadvantage
   - Key statistics: {len(confirmed)} vulnerabilities, {has_exploits} immediately exploitable
   - Compliance risks: GDPR (€20M fine), PCI-DSS (card data), HIPAA (health data), SOC2
   - Recommended timeline: Immediate (24h), Short-term (1 week), Long-term (1 month)

2. ATTACK SCENARIOS (Realistic exploit chains combining multiple vulnerabilities):
   - Describe HOW an attacker would discover these (Google dorking, port scans, etc.)
   - Step-by-step progression from reconnaissance to data theft
   - What SPECIFIC data could be stolen (customer PII, credit cards, source code, database backups)
   - Real-world examples: "Similar to [Notable Breach], where attackers..."
   - Likelihood: HIGH (public exploits exist) / MEDIUM (requires skills) / LOW (complex chain)

3. REMEDIATION PRIORITY (Order by RISK = Severity × Likelihood × Ease of Exploit):
   - Quick Wins: High impact, low effort, fix in 24-48 hours (config changes, patches)
   - Critical Fixes: May require code changes, 1 week timeline
   - Long-term: Architectural changes, 1 month
   - Include EXACT commands or config file changes when possible

4. CVSS v3.1 SCORING JUSTIFICATION:
   - Calculate aggregate CVSS score based on: Attack Vector (Network/Adjacent/Local), Attack Complexity, Privileges Required, User Interaction
   - Justify the score based on confirmed exploits

RESPOND WITH VALID JSON ONLY (no markdown, no code blocks):
{{
    "executive_summary": {{
        "risk_overview": "2-3 sentences: Overall security posture, risk score interpretation, immediate threats",
        "business_impact": "2-3 sentences: Revenue/reputation/legal risks, real-world breach examples, compliance violations",
        "recommended_action": "2-3 sentences: Timeline-based roadmap (24h/1week/1month), resource requirements, success criteria"
    }},
    "attack_scenarios": [
        {{
            "name": "Descriptive attack chain name",
            "steps": "Step 1: Discovery (Google dork/port scan). Step 2: Initial access (exploit X). Step 3: Lateral movement (use Y). Step 4: Data exfiltration (steal Z)",
            "impact": "Specific business consequence: 100K customer records stolen, $2M ransomware demand, source code leaked to competitors",
            "likelihood": "HIGH|MEDIUM|LOW",
            "real_world_example": "Reference to actual breach (Equifax, SolarWinds, etc.) with similar attack pattern"
        }}
    ],
    "remediation_priority": [
        {{
            "priority": 1,
            "category": "Quick Win|Critical Fix|Long-term",
            "vulnerability": "Specific vulnerability name",
            "action": "Exact command, config file change, or code patch with line numbers",
            "effort": "2 hours|1 day|3 days|1 week|1 month",
            "cost_estimate": "Developer hours × hourly rate",
            "business_justification": "Prevents [specific breach scenario], reduces risk by X%"
        }}
    ],
    "cvss_score": {{
        "overall_score": "8.5",
        "severity_rating": "HIGH|CRITICAL",
        "vector_string": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:L",
        "justification": "Why this score based on confirmed exploits and access level"
    }}
}}"""

        response = self.provider.generate_with_retry(prompt, self.SYSTEM_PROMPT)
        
        try:
            cleaned = response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r'^```(?:json)?\n?', '', cleaned)
                cleaned = re.sub(r'\n?```$', '', cleaned)
            
            result = json.loads(cleaned)
            result["risk_score"] = risk_score
            result["severity_breakdown"] = severity_counts
            result["exploitable_count"] = has_exploits
            result["total_confirmed"] = len(confirmed)
            result["contradictions_detected"] = contradictions
            return result
        except Exception as e:
            print(f"    [!] Summary parse error: {e}")
            return {
                "executive_summary": {
                    "risk_overview": f"Risk Score: {risk_score}/100 - {len(confirmed)} confirmed vulnerabilities",
                    "business_impact": "AI analysis completed. Review individual findings.",
                    "recommended_action": "Prioritize by severity and exploitability."
                },
                "attack_scenarios": [],
                "remediation_priority": [],
                "risk_score": risk_score,
                "contradictions_detected": contradictions
            }


# For backward compatibility - this is what celery_app.py imports
AIVulnerabilityAnalyzer = EnhancedAIAnalyzer


if __name__ == "__main__":
    import sys
    
    print("Enhanced AI Vulnerability Analyzer")
    print("="*50)
    print("\nUsage: This module is imported by the scan system")
    print("It runs automatically when use_ai=True in scan config")
    print("\nSupported providers:")
    print("  - openai (GPT-4 Turbo)")
    print("  - anthropic (Claude 3.5 Sonnet)")
    print("  - gemini (Gemini 1.5 Pro)")
    print("\nFeatures:")
    print("  ✓ Vulnerability validation")
    print("  ✓ False positive detection")
    print("  ✓ Exploit/PoC generation")
    print("  ✓ Executive summaries")
    print("  ✓ Attack scenario analysis")
    print("  ✓ Prioritized remediation")
