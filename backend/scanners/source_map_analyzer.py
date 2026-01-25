#!/usr/bin/env python3
"""
Source Map Analyzer - Download and analyze exposed source maps
When source maps (.map files) are publicly accessible, we can extract and analyze
the original source code for security vulnerabilities.

This is 100% valid black box testing - if the file is exposed, we can analyze it.
"""

import re
import json
import asyncio
import aiohttp
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from urllib.parse import urljoin, urlparse
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SourceMapFinding:
    """Finding from source map analysis"""
    finding_type: str
    severity: str
    description: str
    evidence: str
    file_path: str
    line_number: Optional[int]
    recommendation: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


class SourceMapAnalyzer:
    """
    Analyzes exposed source maps for security vulnerabilities.
    
    When source maps are publicly accessible, they contain the original
    source code in the 'sourcesContent' field. This allows us to perform
    SAST-like analysis in a black box context.
    """
    
    # Patterns for detecting hardcoded secrets
    SECRET_PATTERNS = [
        # API Keys
        (r'api[_-]?key\s*[:=]\s*["\'][A-Za-z0-9_\-]{16,}["\']', 'HIGH', 'Hardcoded API Key'),
        (r'apiKey\s*[:=]\s*["\'][A-Za-z0-9_\-]{16,}["\']', 'HIGH', 'Hardcoded API Key'),
        
        # AWS
        (r'AKIA[0-9A-Z]{16}', 'CRITICAL', 'AWS Access Key ID'),
        (r'aws[_-]?secret[_-]?access[_-]?key\s*[:=]\s*["\'][^"\']{40}["\']', 'CRITICAL', 'AWS Secret Key'),
        
        # Generic secrets
        (r'password\s*[:=]\s*["\'][^"\']{6,}["\']', 'HIGH', 'Hardcoded Password'),
        (r'secret\s*[:=]\s*["\'][^"\']{8,}["\']', 'HIGH', 'Hardcoded Secret'),
        (r'private[_-]?key\s*[:=]\s*["\'][^"\']+["\']', 'CRITICAL', 'Hardcoded Private Key'),
        
        # Tokens
        (r'Bearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+', 'HIGH', 'Hardcoded JWT Token'),
        (r'token\s*[:=]\s*["\'][A-Za-z0-9_\-]{20,}["\']', 'MEDIUM', 'Hardcoded Token'),
        
        # Database
        (r'mongodb(\+srv)?://[^:]+:[^@]+@', 'CRITICAL', 'MongoDB Connection String with Credentials'),
        (r'postgres://[^:]+:[^@]+@', 'CRITICAL', 'PostgreSQL Connection String with Credentials'),
        (r'mysql://[^:]+:[^@]+@', 'CRITICAL', 'MySQL Connection String with Credentials'),
        
        # Sentry/Error tracking
        (r'SENTRY_DSN\s*[:=]\s*["\'][^"\']+["\']', 'MEDIUM', 'Sentry DSN Exposed'),
        (r'sentry\.io/[0-9]+', 'MEDIUM', 'Sentry Project ID'),
        
        # Other services
        (r'STRIPE_[A-Z_]*KEY\s*[:=]', 'HIGH', 'Stripe API Key'),
        (r'sk_live_[A-Za-z0-9]+', 'CRITICAL', 'Stripe Live Secret Key'),
        (r'sk_test_[A-Za-z0-9]+', 'MEDIUM', 'Stripe Test Secret Key'),
        (r'FIREBASE_[A-Z_]*\s*[:=]', 'HIGH', 'Firebase Configuration'),
    ]
    
    # Patterns for dangerous code
    DANGEROUS_PATTERNS = [
        # XSS risks
        (r'\.innerHTML\s*=', 'MEDIUM', 'innerHTML Assignment', 'Potential XSS vulnerability if user input is assigned'),
        (r'document\.write\s*\(', 'MEDIUM', 'document.write Usage', 'Can lead to XSS if user input is included'),
        (r'eval\s*\([^)]*\)', 'HIGH', 'eval() Usage', 'Code injection risk - avoid eval with dynamic content'),
        (r'new\s+Function\s*\(', 'HIGH', 'new Function() Usage', 'Similar to eval - code injection risk'),
        
        # Prototype pollution
        (r'__proto__', 'MEDIUM', 'Prototype Access', 'Potential prototype pollution vulnerability'),
        (r'\[.*\]\s*=.*\[.*\]', 'LOW', 'Dynamic Property Assignment', 'Check for prototype pollution'),
        
        # postMessage without origin check
        (r'addEventListener\s*\(\s*["\']message["\']', 'MEDIUM', 'postMessage Listener', 
         'Verify origin is validated in the handler'),
        (r'window\.postMessage\s*\(', 'LOW', 'postMessage Usage', 'Ensure proper origin validation on receiver'),
        
        # Insecure randomness
        (r'Math\.random\s*\(\s*\)', 'LOW', 'Math.random() for Security', 
         'Do not use for cryptographic purposes - use crypto.getRandomValues()'),
        
        # Hardcoded credentials patterns in code
        (r'fetch\s*\([^)]*password', 'MEDIUM', 'Password in Fetch Request', 'Credentials may be logged or cached'),
        
        # Dangerous redirects
        (r'window\.location\s*=\s*[^"\']+\+', 'MEDIUM', 'Dynamic Redirect', 
         'Potential open redirect if user input is concatenated'),
        (r'location\.href\s*=\s*[^"\']+\+', 'MEDIUM', 'Dynamic Redirect', 
         'Potential open redirect vulnerability'),
    ]
    
    def __init__(self, timeout: int = 30, max_file_size: int = 10_000_000):
        self.timeout = timeout
        self.max_file_size = max_file_size  # 10MB max
        self.session: Optional[aiohttp.ClientSession] = None
        self.findings: List[SourceMapFinding] = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Security Scanner'
            }
        )
        return self
        
    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()
    
    async def analyze_url(self, base_url: str) -> Dict:
        """
        Scan a URL for source maps and analyze them
        
        Args:
            base_url: The target URL to scan
            
        Returns:
            Dict with findings and metadata
        """
        logger.info(f"Scanning for source maps: {base_url}")
        self.findings = []
        
        # Step 1: Find JavaScript files
        js_files = await self._find_js_files(base_url)
        logger.info(f"Found {len(js_files)} JavaScript files")
        
        # Step 2: Check for source maps
        source_maps = []
        for js_url in js_files[:20]:  # Limit to first 20
            map_url = await self._check_source_map(js_url)
            if map_url:
                source_maps.append(map_url)
        
        logger.info(f"Found {len(source_maps)} exposed source maps")
        
        # Step 3: Download and analyze each source map
        for map_url in source_maps:
            await self._analyze_source_map(map_url)
        
        return {
            'target': base_url,
            'js_files_found': len(js_files),
            'source_maps_found': len(source_maps),
            'source_map_urls': source_maps,
            'findings': [f.to_dict() for f in self.findings],
            'findings_by_severity': self._count_by_severity()
        }
    
    async def _find_js_files(self, url: str) -> List[str]:
        """Find JavaScript files referenced in the page"""
        js_files = []
        
        try:
            async with self.session.get(url, ssl=False) as response:
                if response.status != 200:
                    return js_files
                    
                html = await response.text()
                
                # Find script tags with src
                pattern = r'<script[^>]+src=["\']([^"\']+\.js[^"\']*)["\']'
                matches = re.findall(pattern, html, re.IGNORECASE)
                
                for match in matches:
                    full_url = urljoin(url, match)
                    if full_url not in js_files:
                        js_files.append(full_url)
                
                # Also check for chunk files pattern (webpack)
                chunk_pattern = r'["\']([^"\']*chunk[^"\']*\.js)["\']'
                chunk_matches = re.findall(chunk_pattern, html)
                for match in chunk_matches:
                    full_url = urljoin(url, match)
                    if full_url not in js_files:
                        js_files.append(full_url)
                        
        except Exception as e:
            logger.debug(f"Error finding JS files: {e}")
        
        return js_files
    
    async def _check_source_map(self, js_url: str) -> Optional[str]:
        """Check if a source map exists for a JS file"""
        
        # Method 1: Check for .map file
        map_url = js_url + '.map'
        try:
            async with self.session.head(map_url, ssl=False) as response:
                if response.status == 200:
                    content_type = response.headers.get('Content-Type', '')
                    if 'json' in content_type or 'octet-stream' in content_type:
                        return map_url
        except:
            pass
        
        # Method 2: Check sourceMappingURL in JS file
        try:
            async with self.session.get(js_url, ssl=False) as response:
                if response.status == 200:
                    # Read last 500 bytes where sourceMappingURL usually is
                    content = await response.text()
                    last_part = content[-1000:] if len(content) > 1000 else content
                    
                    match = re.search(r'//[#@]\s*sourceMappingURL=([^\s]+)', last_part)
                    if match:
                        map_path = match.group(1)
                        if map_path.startswith('data:'):
                            return None  # Inline source map, skip
                        return urljoin(js_url, map_path)
        except:
            pass
        
        return None
    
    async def _analyze_source_map(self, map_url: str):
        """Download and analyze a source map"""
        logger.info(f"Analyzing source map: {map_url}")
        
        try:
            async with self.session.get(map_url, ssl=False) as response:
                if response.status != 200:
                    return
                
                # Check size
                content_length = response.headers.get('Content-Length', 0)
                if int(content_length or 0) > self.max_file_size:
                    logger.warning(f"Source map too large: {content_length} bytes")
                    return
                
                content = await response.text()
                
                try:
                    map_data = json.loads(content)
                except json.JSONDecodeError:
                    logger.debug(f"Invalid JSON in source map: {map_url}")
                    return
                
                # First, report the source map itself as a finding
                self.findings.append(SourceMapFinding(
                    finding_type='Exposed Source Map',
                    severity='MEDIUM',
                    description=f'Source map file is publicly accessible, exposing original source code',
                    evidence=f'HTTP 200 on {map_url}',
                    file_path=map_url,
                    line_number=None,
                    recommendation='Remove source maps from production or restrict access via server configuration'
                ))
                
                # Analyze sources
                sources = map_data.get('sources', [])
                sources_content = map_data.get('sourcesContent', [])
                
                logger.info(f"Source map contains {len(sources)} files")
                
                for i, source_content in enumerate(sources_content):
                    if not source_content:
                        continue
                    
                    source_name = sources[i] if i < len(sources) else f'source_{i}'
                    
                    # Analyze this source file
                    self._analyze_source_code(source_content, source_name, map_url)
                    
        except Exception as e:
            logger.debug(f"Error analyzing source map {map_url}: {e}")
    
    def _analyze_source_code(self, code: str, file_path: str, map_url: str):
        """Analyze source code for security issues"""
        
        lines = code.split('\n')
        
        # Check for secrets
        for pattern, severity, description in self.SECRET_PATTERNS:
            for i, line in enumerate(lines):
                if re.search(pattern, line, re.IGNORECASE):
                    # Don't report if it looks like a placeholder
                    if any(placeholder in line.lower() for placeholder in 
                           ['your_', 'xxx', 'placeholder', 'example', 'test_', 'dummy']):
                        continue
                    
                    self.findings.append(SourceMapFinding(
                        finding_type='Hardcoded Secret',
                        severity=severity,
                        description=description,
                        evidence=f'Pattern matched in line {i+1}: {line[:100]}...' if len(line) > 100 else f'Pattern matched: {line}',
                        file_path=f'{file_path} (via {map_url})',
                        line_number=i + 1,
                        recommendation='Remove hardcoded secrets and use environment variables or secret management'
                    ))
        
        # Check for dangerous patterns
        for pattern, severity, name, description in self.DANGEROUS_PATTERNS:
            matches = list(re.finditer(pattern, code, re.IGNORECASE))
            
            if matches:
                # Find line numbers
                for match in matches[:3]:  # Limit to 3 per pattern
                    line_num = code[:match.start()].count('\n') + 1
                    line_content = lines[line_num - 1] if line_num <= len(lines) else ''
                    
                    self.findings.append(SourceMapFinding(
                        finding_type=name,
                        severity=severity,
                        description=description,
                        evidence=f'Line {line_num}: {line_content[:100]}...' if len(line_content) > 100 else f'Line {line_num}: {line_content}',
                        file_path=f'{file_path} (via {map_url})',
                        line_number=line_num,
                        recommendation=description
                    ))
    
    def _count_by_severity(self) -> Dict[str, int]:
        """Count findings by severity"""
        counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
        for finding in self.findings:
            if finding.severity in counts:
                counts[finding.severity] += 1
        return counts


# Synchronous wrapper for use in existing scanner framework
def analyze_source_maps_sync(url: str, timeout: int = 30) -> Dict:
    """Synchronous wrapper for source map analysis"""
    
    async def run():
        async with SourceMapAnalyzer(timeout=timeout) as analyzer:
            return await analyzer.analyze_url(url)
    
    return asyncio.run(run())


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python source_map_analyzer.py <url>")
        sys.exit(1)
    
    url = sys.argv[1]
    print(f"\n[*] Analyzing source maps for: {url}\n")
    
    results = analyze_source_maps_sync(url)
    
    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"JS Files Found: {results['js_files_found']}")
    print(f"Source Maps Found: {results['source_maps_found']}")
    print(f"Total Findings: {len(results['findings'])}")
    print(f"By Severity: {results['findings_by_severity']}")
    
    if results['findings']:
        print(f"\n{'='*60}")
        print("FINDINGS:")
        print(f"{'='*60}")
        for finding in results['findings']:
            print(f"\n[{finding['severity']}] {finding['finding_type']}")
            print(f"  File: {finding['file_path']}")
            if finding['line_number']:
                print(f"  Line: {finding['line_number']}")
            print(f"  {finding['description']}")
            print(f"  Evidence: {finding['evidence'][:100]}...")
