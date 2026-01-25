#!/usr/bin/env python3
"""
Exposed Config Analyzer - Analyze content of exposed configuration files
When configuration files like nginx.conf, .env, docker-compose.yml are publicly
accessible, we can analyze their content for security misconfigurations.

This is valid black box testing - if the file is exposed, we can analyze it.
"""

import re
import asyncio
import aiohttp
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from urllib.parse import urljoin
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ConfigFinding:
    """Finding from configuration analysis"""
    finding_type: str
    severity: str
    description: str
    evidence: str
    file_url: str
    recommendation: str
    cwe: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


class ExposedConfigAnalyzer:
    """
    Analyzes exposed configuration files for security issues.
    
    Checks for:
    - Hardcoded credentials
    - Security misconfigurations
    - Dangerous settings
    - Information disclosure
    """
    
    # Configuration files to check
    CONFIG_FILES = [
        '/.env',
        '/.env.local',
        '/.env.production',
        '/.env.development',
        '/nginx.conf',
        '/nginx/nginx.conf',
        '/etc/nginx/nginx.conf',
        '/docker-compose.yml',
        '/docker-compose.yaml',
        '/Dockerfile',
        '/.docker/config.json',
        '/config.json',
        '/config.yaml',
        '/config.yml',
        '/settings.json',
        '/settings.py',
        '/config.py',
        '/application.properties',
        '/application.yml',
        '/appsettings.json',
        '/web.config',
        '/.htaccess',
        '/php.ini',
        '/wp-config.php',
        '/.git/config',
        '/.svn/entries',
        '/package.json',
        '/package-lock.json',
        '/composer.json',
        '/Gemfile',
        '/requirements.txt',
        '/Pipfile',
        '/.npmrc',
        '/.yarnrc',
    ]
    
    # Patterns for .env files
    ENV_PATTERNS = [
        # Credentials
        (r'PASSWORD\s*=\s*["\']?([^"\'\s]{4,})["\']?', 'CRITICAL', 'Password in Environment File', 'CWE-798'),
        (r'DB_PASSWORD\s*=\s*["\']?([^"\'\s]+)["\']?', 'CRITICAL', 'Database Password Exposed', 'CWE-798'),
        (r'SECRET\s*=\s*["\']?([^"\'\s]{8,})["\']?', 'CRITICAL', 'Secret Key Exposed', 'CWE-798'),
        (r'SECRET_KEY\s*=\s*["\']?([^"\'\s]+)["\']?', 'CRITICAL', 'Secret Key Exposed', 'CWE-798'),
        (r'PRIVATE_KEY\s*=', 'CRITICAL', 'Private Key Reference', 'CWE-798'),
        
        # API Keys
        (r'API_KEY\s*=\s*["\']?([^"\'\s]{16,})["\']?', 'HIGH', 'API Key Exposed', 'CWE-798'),
        (r'APIKEY\s*=\s*["\']?([^"\'\s]{16,})["\']?', 'HIGH', 'API Key Exposed', 'CWE-798'),
        (r'AUTH_TOKEN\s*=\s*["\']?([^"\'\s]+)["\']?', 'HIGH', 'Auth Token Exposed', 'CWE-798'),
        
        # Cloud credentials
        (r'AWS_ACCESS_KEY_ID\s*=\s*["\']?(AKIA[^"\'\s]+)["\']?', 'CRITICAL', 'AWS Access Key Exposed', 'CWE-798'),
        (r'AWS_SECRET_ACCESS_KEY\s*=\s*["\']?([^"\'\s]{40})["\']?', 'CRITICAL', 'AWS Secret Key Exposed', 'CWE-798'),
        (r'GOOGLE_APPLICATION_CREDENTIALS\s*=', 'HIGH', 'Google Cloud Credentials Path', 'CWE-798'),
        (r'AZURE_[A-Z_]*KEY\s*=', 'HIGH', 'Azure Credentials Exposed', 'CWE-798'),
        
        # Database URLs
        (r'DATABASE_URL\s*=\s*["\']?(postgres|mysql|mongodb)://[^:]+:[^@]+@', 'CRITICAL', 
         'Database URL with Credentials', 'CWE-798'),
        (r'REDIS_URL\s*=\s*["\']?redis://[^:]*:[^@]+@', 'HIGH', 'Redis URL with Password', 'CWE-798'),
        
        # Third-party services
        (r'STRIPE_SECRET_KEY\s*=\s*["\']?(sk_[^"\'\s]+)["\']?', 'CRITICAL', 'Stripe Secret Key', 'CWE-798'),
        (r'TWILIO_AUTH_TOKEN\s*=', 'HIGH', 'Twilio Auth Token', 'CWE-798'),
        (r'SENDGRID_API_KEY\s*=', 'HIGH', 'SendGrid API Key', 'CWE-798'),
        (r'MAILGUN_API_KEY\s*=', 'HIGH', 'Mailgun API Key', 'CWE-798'),
        (r'SENTRY_DSN\s*=\s*["\']?https://[^@]+@', 'MEDIUM', 'Sentry DSN Exposed', 'CWE-200'),
        
        # Debug/Development settings in production
        (r'DEBUG\s*=\s*["\']?(true|1|yes)["\']?', 'MEDIUM', 'Debug Mode Enabled', 'CWE-489'),
        (r'NODE_ENV\s*=\s*["\']?development["\']?', 'LOW', 'Development Mode', 'CWE-489'),
    ]
    
    # Patterns for nginx.conf
    NGINX_PATTERNS = [
        # Security misconfigurations
        (r'proxy_ssl_verify\s+off', 'HIGH', 'SSL Verification Disabled', 
         'MITM attacks possible on backend connections', 'CWE-295'),
        (r"'unsafe-inline'", 'HIGH', 'CSP unsafe-inline', 
         'Allows inline scripts, enabling XSS', 'CWE-79'),
        (r"'unsafe-eval'", 'HIGH', 'CSP unsafe-eval', 
         'Allows eval(), enabling code injection', 'CWE-95'),
        (r'server_name\s+_\s*;', 'MEDIUM', 'Wildcard Server Name', 
         'Accepts any Host header, potential for Host header injection', 'CWE-644'),
        (r'autoindex\s+on', 'MEDIUM', 'Directory Listing Enabled', 
         'Exposes directory contents', 'CWE-548'),
        
        # Missing security headers (check what's NOT there)
        (r'add_header\s+X-Frame-Options', 'POSITIVE', 'X-Frame-Options Present', None, None),
        (r'add_header\s+X-Content-Type-Options', 'POSITIVE', 'X-Content-Type-Options Present', None, None),
        (r'add_header\s+Content-Security-Policy', 'POSITIVE', 'CSP Present', None, None),
        
        # Information disclosure
        (r'server_tokens\s+on', 'LOW', 'Server Tokens Enabled', 
         'Server version disclosed in headers', 'CWE-200'),
        
        # Dangerous configurations
        (r'location\s+~\s+\\.php\$.*fastcgi_pass', 'INFO', 'PHP FastCGI Configuration', 
         'Verify PHP execution is restricted to intended paths', 'CWE-94'),
    ]
    
    # Patterns for docker-compose.yml
    DOCKER_COMPOSE_PATTERNS = [
        # Exposed secrets
        (r'password:\s*["\']?([^"\'\s]{4,})["\']?', 'CRITICAL', 'Password in Docker Compose', 'CWE-798'),
        (r'MYSQL_ROOT_PASSWORD:\s*["\']?([^"\'\s]+)["\']?', 'CRITICAL', 'MySQL Root Password', 'CWE-798'),
        (r'POSTGRES_PASSWORD:\s*["\']?([^"\'\s]+)["\']?', 'CRITICAL', 'PostgreSQL Password', 'CWE-798'),
        
        # Dangerous configurations
        (r'privileged:\s*true', 'HIGH', 'Privileged Container', 'CWE-250'),
        (r'network_mode:\s*["\']?host["\']?', 'MEDIUM', 'Host Network Mode', 'CWE-668'),
        (r'ports:\s*\n\s*-\s*["\']?(\d+):(\d+)', 'INFO', 'Exposed Ports', None),
        
        # Volume mounts
        (r'volumes:.*(/var/run/docker\.sock)', 'HIGH', 'Docker Socket Mounted', 'CWE-250'),
        (r'volumes:.*(/etc/passwd)', 'HIGH', 'System File Mounted', 'CWE-538'),
    ]
    
    # Patterns for Dockerfile
    DOCKERFILE_PATTERNS = [
        (r'ENV\s+.*PASSWORD\s*=\s*[^\s]+', 'HIGH', 'Password in Dockerfile ENV', 'CWE-798'),
        (r'ENV\s+.*SECRET\s*=\s*[^\s]+', 'HIGH', 'Secret in Dockerfile ENV', 'CWE-798'),
        (r'USER\s+root', 'MEDIUM', 'Container Runs as Root', 'CWE-250'),
        (r'--allow-root', 'MEDIUM', 'Allows Root Execution', 'CWE-250'),
    ]
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
        self.findings: List[ConfigFinding] = []
        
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
    
    async def scan(self, base_url: str) -> Dict:
        """
        Scan for exposed configuration files and analyze their content
        
        Args:
            base_url: Target URL to scan
            
        Returns:
            Dict with findings
        """
        logger.info(f"Scanning for exposed configs: {base_url}")
        self.findings = []
        
        exposed_files = []
        
        # Check each potential config file
        tasks = []
        for config_path in self.CONFIG_FILES:
            url = urljoin(base_url, config_path)
            tasks.append(self._check_and_analyze(url, config_path))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, dict) and result.get('exposed'):
                exposed_files.append(result)
        
        return {
            'target': base_url,
            'files_checked': len(self.CONFIG_FILES),
            'files_exposed': len(exposed_files),
            'exposed_files': exposed_files,
            'findings': [f.to_dict() for f in self.findings],
            'findings_by_severity': self._count_by_severity()
        }
    
    async def _check_and_analyze(self, url: str, config_path: str) -> Dict:
        """Check if a config file exists and analyze it"""
        try:
            async with self.session.get(url, ssl=False) as response:
                if response.status != 200:
                    return {'exposed': False}
                
                content_type = response.headers.get('Content-Type', '')
                content = await response.text()
                
                # Skip HTML error pages
                if 'text/html' in content_type and '<html' in content.lower()[:100]:
                    # Could be a custom 404 page
                    if '404' in content.lower() or 'not found' in content.lower():
                        return {'exposed': False}
                
                # Validate it looks like a config file
                if not self._is_valid_config(config_path, content):
                    return {'exposed': False}
                
                logger.info(f"[!] Found exposed config: {url}")
                
                # Report the exposure itself
                self.findings.append(ConfigFinding(
                    finding_type='Exposed Configuration File',
                    severity='HIGH',
                    description=f'Configuration file {config_path} is publicly accessible',
                    evidence=f'HTTP 200 on {url}, Content length: {len(content)} bytes',
                    file_url=url,
                    recommendation='Restrict access to configuration files via server configuration'
                ))
                
                # Analyze content based on file type
                self._analyze_content(url, config_path, content)
                
                return {
                    'exposed': True,
                    'url': url,
                    'path': config_path,
                    'size': len(content)
                }
                
        except Exception as e:
            logger.debug(f"Error checking {url}: {e}")
            return {'exposed': False}
    
    def _is_valid_config(self, path: str, content: str) -> bool:
        """Validate content looks like expected config type"""
        path_lower = path.lower()
        
        if '.env' in path_lower:
            # Should have KEY=value pattern
            return bool(re.search(r'^[A-Z_]+=', content, re.MULTILINE))
        
        if 'nginx' in path_lower:
            return 'server' in content or 'location' in content or 'http' in content
        
        if 'docker-compose' in path_lower:
            return 'version:' in content or 'services:' in content
        
        if 'dockerfile' in path_lower:
            return 'FROM' in content or 'RUN' in content
        
        if path_lower.endswith('.json'):
            return content.strip().startswith('{') or content.strip().startswith('[')
        
        if path_lower.endswith(('.yml', '.yaml')):
            return ':' in content
        
        return True  # Accept unknown types
    
    def _analyze_content(self, url: str, path: str, content: str):
        """Analyze config content for security issues"""
        path_lower = path.lower()
        
        if '.env' in path_lower:
            self._analyze_env(url, content)
        elif 'nginx' in path_lower:
            self._analyze_nginx(url, content)
        elif 'docker-compose' in path_lower:
            self._analyze_docker_compose(url, content)
        elif 'dockerfile' in path_lower:
            self._analyze_dockerfile(url, content)
        elif 'package.json' in path_lower:
            self._analyze_package_json(url, content)
    
    def _analyze_env(self, url: str, content: str):
        """Analyze .env file content"""
        for pattern, severity, description, cwe in self.ENV_PATTERNS:
            matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                # Mask the actual value in evidence
                evidence = match.group(0)
                if '=' in evidence:
                    key, value = evidence.split('=', 1)
                    masked_value = value[:3] + '*' * (len(value) - 3) if len(value) > 3 else '***'
                    evidence = f'{key}={masked_value}'
                
                self.findings.append(ConfigFinding(
                    finding_type=description,
                    severity=severity,
                    description=f'{description} found in environment file',
                    evidence=evidence,
                    file_url=url,
                    recommendation='Remove sensitive data from exposed files. Use secret management.',
                    cwe=cwe
                ))
    
    def _analyze_nginx(self, url: str, content: str):
        """Analyze nginx.conf content"""
        positive_findings = set()
        
        for item in self.NGINX_PATTERNS:
            pattern, severity, name, description, cwe = item
            
            if re.search(pattern, content, re.IGNORECASE):
                if severity == 'POSITIVE':
                    positive_findings.add(name)
                else:
                    self.findings.append(ConfigFinding(
                        finding_type=name,
                        severity=severity,
                        description=description or name,
                        evidence=f'Pattern "{pattern}" found in nginx config',
                        file_url=url,
                        recommendation=f'Review and fix: {description}' if description else f'Review {name}',
                        cwe=cwe
                    ))
        
        # Check for MISSING security headers
        expected_headers = ['X-Frame-Options', 'X-Content-Type-Options', 'Content-Security-Policy']
        for header in expected_headers:
            if f'{header} Present' not in positive_findings:
                self.findings.append(ConfigFinding(
                    finding_type=f'Missing {header}',
                    severity='MEDIUM',
                    description=f'{header} header not configured in nginx',
                    evidence=f'No add_header directive for {header}',
                    file_url=url,
                    recommendation=f'Add: add_header {header} <appropriate-value>;'
                ))
    
    def _analyze_docker_compose(self, url: str, content: str):
        """Analyze docker-compose.yml content"""
        for pattern, severity, description, cwe in self.DOCKER_COMPOSE_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE | re.MULTILINE):
                self.findings.append(ConfigFinding(
                    finding_type=description,
                    severity=severity,
                    description=f'{description} in Docker Compose',
                    evidence=f'Pattern found in docker-compose.yml',
                    file_url=url,
                    recommendation='Review Docker Compose security configuration',
                    cwe=cwe
                ))
    
    def _analyze_dockerfile(self, url: str, content: str):
        """Analyze Dockerfile content"""
        for pattern, severity, description, cwe in self.DOCKERFILE_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE | re.MULTILINE):
                self.findings.append(ConfigFinding(
                    finding_type=description,
                    severity=severity,
                    description=f'{description} in Dockerfile',
                    evidence=f'Pattern found in Dockerfile',
                    file_url=url,
                    recommendation='Review Dockerfile security best practices',
                    cwe=cwe
                ))
    
    def _analyze_package_json(self, url: str, content: str):
        """Analyze package.json - just report exposure, npm vuln check is separate"""
        try:
            import json
            data = json.loads(content)
            
            deps = data.get('dependencies', {})
            dev_deps = data.get('devDependencies', {})
            
            self.findings.append(ConfigFinding(
                finding_type='Package.json Exposed',
                severity='MEDIUM',
                description=f'package.json exposed with {len(deps)} dependencies and {len(dev_deps)} devDependencies',
                evidence=f'Dependencies visible: {", ".join(list(deps.keys())[:5])}...' if deps else 'No deps',
                file_url=url,
                recommendation='Restrict access to package.json. Run npm audit on exposed dependencies.'
            ))
        except:
            pass
    
    def _count_by_severity(self) -> Dict[str, int]:
        """Count findings by severity"""
        counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'INFO': 0}
        for finding in self.findings:
            if finding.severity in counts:
                counts[finding.severity] += 1
        return counts


# Synchronous wrapper
def analyze_exposed_configs_sync(url: str, timeout: int = 10) -> Dict:
    """Synchronous wrapper for config analysis"""
    
    async def run():
        async with ExposedConfigAnalyzer(timeout=timeout) as analyzer:
            return await analyzer.scan(url)
    
    return asyncio.run(run())


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python exposed_config_analyzer.py <url>")
        sys.exit(1)
    
    url = sys.argv[1]
    print(f"\n[*] Scanning for exposed configs: {url}\n")
    
    results = analyze_exposed_configs_sync(url)
    
    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"Files Checked: {results['files_checked']}")
    print(f"Files Exposed: {results['files_exposed']}")
    print(f"Total Findings: {len(results['findings'])}")
    print(f"By Severity: {results['findings_by_severity']}")
    
    if results['exposed_files']:
        print(f"\nExposed Files:")
        for f in results['exposed_files']:
            print(f"  - {f['path']} ({f['size']} bytes)")
    
    if results['findings']:
        print(f"\n{'='*60}")
        print("FINDINGS:")
        print(f"{'='*60}")
        for finding in results['findings']:
            print(f"\n[{finding['severity']}] {finding['finding_type']}")
            print(f"  URL: {finding['file_url']}")
            print(f"  {finding['description']}")
            if finding.get('cwe'):
                print(f"  CWE: {finding['cwe']}")
