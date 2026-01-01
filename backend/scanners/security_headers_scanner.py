"""
Security Headers Scanner - Analyzes HTTP security headers
Checks for missing or misconfigured security headers
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class HeaderFinding:
    """Security header finding"""
    header: str
    status: str  # missing, present, misconfigured
    severity: str  # critical, high, medium, low, info
    current_value: Optional[str]
    recommendation: str
    description: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


# Expected security headers and their configurations
SECURITY_HEADERS = {
    'Strict-Transport-Security': {
        'description': 'Forces HTTPS connections',
        'severity_missing': 'medium',
        'recommended': 'max-age=31536000; includeSubDomains; preload',
        'check': lambda v: 'max-age=' in v.lower() and int(v.split('max-age=')[1].split(';')[0]) >= 31536000,
        'severity_misconfigured': 'info'  # Having HSTS with shorter max-age is a recommendation, not a vulnerability
    },
    'Content-Security-Policy': {
        'description': 'Prevents XSS and injection attacks',
        'severity_missing': 'high',
        'recommended': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'",
        'check': lambda v: "default-src" in v.lower() or "script-src" in v.lower(),
        'dangerous_patterns': ["unsafe-eval", "'unsafe-inline'.*script-src", "data:", "blob:"]
    },
    'X-Content-Type-Options': {
        'description': 'Prevents MIME type sniffing',
        'severity_missing': 'medium',
        'recommended': 'nosniff',
        'check': lambda v: v.lower() == 'nosniff'
    },
    'X-Frame-Options': {
        'description': 'Prevents clickjacking attacks',
        'severity_missing': 'medium',
        'recommended': 'DENY or SAMEORIGIN',
        'check': lambda v: v.upper() in ['DENY', 'SAMEORIGIN']
    },
    'X-XSS-Protection': {
        'description': 'Legacy XSS filter (deprecated but still useful)',
        'severity_missing': 'low',
        'recommended': '1; mode=block',
        'check': lambda v: '1' in v and 'mode=block' in v.lower()
    },
    'Referrer-Policy': {
        'description': 'Controls referrer information',
        'severity_missing': 'low',
        'recommended': 'strict-origin-when-cross-origin',
        'check': lambda v: v.lower() in [
            'no-referrer', 'strict-origin', 'strict-origin-when-cross-origin',
            'same-origin', 'origin-when-cross-origin'
        ]
    },
    'Permissions-Policy': {
        'description': 'Controls browser features (camera, mic, etc.)',
        'severity_missing': 'low',
        'recommended': 'geolocation=(), microphone=(), camera=()',
        'check': lambda v: any(x in v.lower() for x in ['geolocation', 'camera', 'microphone'])
    },
    'Cross-Origin-Opener-Policy': {
        'description': 'Isolates browsing context',
        'severity_missing': 'low',
        'recommended': 'same-origin',
        'check': lambda v: v.lower() in ['same-origin', 'same-origin-allow-popups']
    },
    'Cross-Origin-Resource-Policy': {
        'description': 'Prevents cross-origin resource loading',
        'severity_missing': 'low',
        'recommended': 'same-origin',
        'check': lambda v: v.lower() in ['same-origin', 'same-site', 'cross-origin']
    }
}

# Headers that should NOT be present (information disclosure)
DANGEROUS_HEADERS = {
    'Server': {
        'description': 'Reveals server software version',
        'severity': 'low',
        'dangerous_patterns': ['Apache/', 'nginx/', 'Microsoft-IIS/', 'PHP/']
    },
    'X-Powered-By': {
        'description': 'Reveals technology stack',
        'severity': 'medium',
        'dangerous_patterns': ['PHP', 'ASP.NET', 'Express', 'Servlet']
    },
    'X-AspNet-Version': {
        'description': 'Reveals ASP.NET version',
        'severity': 'medium'
    },
    'X-AspNetMvc-Version': {
        'description': 'Reveals ASP.NET MVC version',
        'severity': 'medium'
    }
}


class SecurityHeadersScanner:
    """Scans and analyzes security headers"""
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
        self.findings: List[HeaderFinding] = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )
        return self
        
    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()
    
    async def scan(self, url: str) -> Dict:
        """Scan a URL for security headers"""
        logger.info(f"Scanning security headers for {url}")
        self.findings = []
        
        try:
            async with self.session.get(url, allow_redirects=True, ssl=False) as response:
                headers = dict(response.headers)
                
                # Check for expected security headers
                self._check_security_headers(headers)
                
                # Check for dangerous headers
                self._check_dangerous_headers(headers)
                
                # Check CORS configuration
                await self._check_cors(url)
                
                # Check cookie security
                self._check_cookie_security(headers)
                
                return self.get_summary()
                
        except Exception as e:
            logger.error(f"Error scanning {url}: {e}")
            return {
                'error': str(e),
                'findings': []
            }
    
    def _check_security_headers(self, headers: Dict):
        """Check for expected security headers"""
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        for header, config in SECURITY_HEADERS.items():
            header_lower = header.lower()
            
            if header_lower not in headers_lower:
                # Header is missing
                self.findings.append(HeaderFinding(
                    header=header,
                    status='missing',
                    severity=config['severity_missing'],
                    current_value=None,
                    description=config['description'],
                    recommendation=f"Add header: {header}: {config['recommended']}"
                ))
            else:
                value = headers_lower[header_lower]
                
                # Check if properly configured
                try:
                    is_valid = config['check'](value)
                except:
                    is_valid = True  # If check fails, assume OK
                
                if not is_valid:
                    # Use custom severity for misconfigured if defined, otherwise default to medium
                    misconfig_severity = config.get('severity_misconfigured', 'medium')
                    self.findings.append(HeaderFinding(
                        header=header,
                        status='misconfigured',
                        severity=misconfig_severity,
                        current_value=value,
                        description=config['description'],
                        recommendation=f"Update to: {config['recommended']}"
                    ))
                else:
                    # Check for dangerous patterns in CSP
                    if header == 'Content-Security-Policy' and 'dangerous_patterns' in config:
                        import re
                        for pattern in config['dangerous_patterns']:
                            if re.search(pattern, value, re.IGNORECASE):
                                self.findings.append(HeaderFinding(
                                    header=header,
                                    status='misconfigured',
                                    severity='medium',
                                    current_value=value[:200],
                                    description=f"CSP contains dangerous pattern: {pattern}",
                                    recommendation="Remove unsafe-eval and unsafe-inline where possible"
                                ))
                                break
    
    def _check_dangerous_headers(self, headers: Dict):
        """Check for headers that reveal sensitive information"""
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        for header, config in DANGEROUS_HEADERS.items():
            header_lower = header.lower()
            
            if header_lower in headers_lower:
                value = headers_lower[header_lower]
                
                # Check if it reveals version information
                is_dangerous = True
                if 'dangerous_patterns' in config:
                    is_dangerous = any(p.lower() in value.lower() for p in config['dangerous_patterns'])
                
                if is_dangerous:
                    self.findings.append(HeaderFinding(
                        header=header,
                        status='present',
                        severity=config['severity'],
                        current_value=value,
                        description=config['description'],
                        recommendation=f"Remove or obfuscate the {header} header"
                    ))
    
    async def _check_cors(self, url: str):
        """Check CORS configuration"""
        logger.info("Checking CORS configuration")
        
        # Test with a malicious origin
        try:
            async with self.session.get(
                url,
                headers={'Origin': 'https://evil.com'},
                ssl=False
            ) as response:
                cors_header = response.headers.get('Access-Control-Allow-Origin', '')
                cors_credentials = response.headers.get('Access-Control-Allow-Credentials', '')
                
                if cors_header == '*':
                    self.findings.append(HeaderFinding(
                        header='Access-Control-Allow-Origin',
                        status='misconfigured',
                        severity='high',
                        current_value='*',
                        description='CORS allows all origins',
                        recommendation='Restrict to specific trusted domains'
                    ))
                elif cors_header == 'https://evil.com':
                    self.findings.append(HeaderFinding(
                        header='Access-Control-Allow-Origin',
                        status='misconfigured',
                        severity='critical',
                        current_value=cors_header,
                        description='CORS reflects arbitrary origin (vulnerable)',
                        recommendation='Implement origin whitelist validation'
                    ))
                    
                    # Extra critical if credentials allowed
                    if cors_credentials.lower() == 'true':
                        self.findings.append(HeaderFinding(
                            header='CORS + Credentials',
                            status='misconfigured',
                            severity='critical',
                            current_value=f"Origin: {cors_header}, Credentials: true",
                            description='CORS allows credentials with reflected origin - Full account takeover possible',
                            recommendation='Never use Access-Control-Allow-Credentials: true with reflected origins'
                        ))
        except Exception as e:
            logger.debug(f"CORS check failed: {e}")
    
    def _check_cookie_security(self, headers: Dict):
        """Check Set-Cookie headers for security flags"""
        set_cookies = []
        
        for key, value in headers.items():
            if key.lower() == 'set-cookie':
                set_cookies.append(value)
        
        # CSRF tokens that JavaScript MUST read - these should NOT have HttpOnly
        csrf_token_names = ['xsrf-token', 'csrf-token', 'csrf_token', '_token', 'x-csrf-token']
        
        for cookie in set_cookies:
            cookie_lower = cookie.lower()
            cookie_name = cookie.split('=')[0] if '=' in cookie else 'unknown'
            cookie_name_lower = cookie_name.lower().strip()
            
            # Skip HttpOnly check for CSRF tokens - they MUST be readable by JavaScript
            is_csrf_token = any(csrf in cookie_name_lower for csrf in csrf_token_names)
            
            issues = []
            
            if 'httponly' not in cookie_lower and not is_csrf_token:
                issues.append('Missing HttpOnly flag')
            
            if 'secure' not in cookie_lower:
                issues.append('Missing Secure flag')
            
            if 'samesite' not in cookie_lower:
                issues.append('Missing SameSite attribute')
            elif 'samesite=none' in cookie_lower:
                issues.append('SameSite=None (allows cross-site)')
            
            if issues:
                self.findings.append(HeaderFinding(
                    header=f'Set-Cookie ({cookie_name})',
                    status='misconfigured',
                    severity='medium' if 'HttpOnly' in str(issues) else 'low',
                    current_value=cookie[:100],
                    description=f"Cookie security issues: {', '.join(issues)}",
                    recommendation='Add HttpOnly, Secure, and SameSite=Strict/Lax to cookies'
                ))
    
    def get_summary(self) -> Dict:
        """Get summary of findings"""
        severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'info': 0}
        
        for finding in self.findings:
            sev = finding.severity.lower()
            if sev in severity_counts:
                severity_counts[sev] += 1
        
        return {
            'total_findings': len(self.findings),
            'by_severity': severity_counts,
            'missing_headers': len([f for f in self.findings if f.status == 'missing']),
            'misconfigured_headers': len([f for f in self.findings if f.status == 'misconfigured']),
            'info_disclosure': len([f for f in self.findings if f.status == 'present']),
            'findings': [f.to_dict() for f in self.findings]
        }


async def scan_security_headers(url: str) -> Dict:
    """Main entry point"""
    async with SecurityHeadersScanner() as scanner:
        return await scanner.scan(url)


def scan_security_headers_sync(url: str) -> Dict:
    """Synchronous wrapper for Celery"""
    return asyncio.run(scan_security_headers(url))


if __name__ == '__main__':
    import sys
    import json
    
    test_url = sys.argv[1] if len(sys.argv) > 1 else 'https://testproveedores.cajamag.com.co'
    
    result = asyncio.run(scan_security_headers(test_url))
    print(json.dumps(result, indent=2, ensure_ascii=False))
