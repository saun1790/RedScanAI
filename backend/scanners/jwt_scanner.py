#!/usr/bin/env python3
"""
JWT Security Scanner - Tests for common JWT vulnerabilities
"""

import requests
import json
import base64
import re
import os

class JWTScanner:
    """Scanner for JWT security vulnerabilities"""

    def __init__(self, url, output_dir):
        self.url = url.rstrip('/')
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.session.verify = False
        self.vulnerabilities = []
        self.timeout = 10

    AUTH_ENDPOINTS = [
        '/api/auth/login', '/api/login', '/auth/login', '/login',
        '/api/v1/auth/login', '/api/v1/login', '/api/auth', '/api/token',
        '/oauth/token', '/api/v1/token', '/auth/token', '/api/authenticate'
    ]

    def scan(self):
        """Main JWT scanning function"""
        print(f"[*] Starting JWT security scan for {self.url}")
        
        try:
            jwt_found = self.find_jwt_endpoints()
            if jwt_found:
                self.test_algorithm_none()
            self.test_jwt_in_url()
            self.save_results()
            return self.vulnerabilities
        except Exception as e:
            print(f"[!] JWT scan error: {e}")
            return []

    def find_jwt_endpoints(self):
        """Find endpoints that return JWTs"""
        jwt_pattern = r'eyJ[A-Za-z0-9_-]*\.eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*'
        found_jwt = False
        
        for endpoint in self.AUTH_ENDPOINTS:
            try:
                url = f"{self.url}{endpoint}"
                resp = self.session.post(url, json={
                    'username': 'test', 'password': 'test',
                    'email': 'test@test.com'
                }, timeout=self.timeout)
                
                jwt_match = re.search(jwt_pattern, resp.text)
                if jwt_match:
                    found_jwt = True
                    print(f"  [+] JWT found at {endpoint}")
                    self.analyze_jwt(jwt_match.group(), endpoint)
                
                auth_header = resp.headers.get('Authorization', '')
                if 'Bearer ' in auth_header:
                    jwt_match = re.search(jwt_pattern, auth_header)
                    if jwt_match:
                        found_jwt = True
                        self.analyze_jwt(jwt_match.group(), endpoint)
            except requests.exceptions.RequestException:
                continue
        return found_jwt

    def analyze_jwt(self, token, endpoint):
        """Analyze JWT structure"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return
                
            header = json.loads(self.base64_decode(parts[0]))
            payload = json.loads(self.base64_decode(parts[1]))
            alg = header.get('alg', 'unknown')
            
            if alg.lower() == 'none':
                self.vulnerabilities.append({
                    'type': 'JWT Algorithm None',
                    'severity': 'CRITICAL',
                    'description': f'JWT uses "none" algorithm at {endpoint}',
                    'url': f"{self.url}{endpoint}",
                    'cwe': 'CWE-327'
                })
            elif alg.lower() in ['hs256', 'hs384', 'hs512']:
                self.vulnerabilities.append({
                    'type': 'JWT Symmetric Algorithm',
                    'severity': 'INFO',
                    'description': f'JWT uses symmetric algorithm {alg}',
                    'url': f"{self.url}{endpoint}",
                    'cwe': 'CWE-327'
                })
            
            if 'exp' not in payload:
                self.vulnerabilities.append({
                    'type': 'JWT Missing Expiration',
                    'severity': 'MEDIUM',
                    'description': 'JWT does not have expiration claim',
                    'url': f"{self.url}{endpoint}",
                    'cwe': 'CWE-613'
                })
        except Exception as e:
            print(f"  [!] JWT analysis error: {e}")

    def test_algorithm_none(self):
        """Test for algorithm none bypass"""
        header = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').decode().rstrip('=')
        payload = base64.urlsafe_b64encode(b'{"sub":"admin","admin":true}').decode().rstrip('=')
        forged_token = f"{header}.{payload}."
        
        test_endpoints = ['/api/admin', '/api/users', '/api/v1/admin', '/admin']
        for endpoint in test_endpoints:
            try:
                url = f"{self.url}{endpoint}"
                resp = self.session.get(url, headers={
                    'Authorization': f'Bearer {forged_token}'
                }, timeout=self.timeout)
                
                if resp.status_code == 200:
                    self.vulnerabilities.append({
                        'type': 'JWT Algorithm None Bypass',
                        'severity': 'CRITICAL',
                        'description': f'Server accepts JWT with alg=none at {endpoint}',
                        'url': url,
                        'cwe': 'CWE-287'
                    })
            except requests.exceptions.RequestException:
                continue

    def test_jwt_in_url(self):
        """Check if JWT tokens appear in URLs"""
        try:
            resp = self.session.get(self.url, timeout=self.timeout)
            jwt_pattern = r'[?&]token=eyJ[A-Za-z0-9_-]*\.eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*'
            if re.search(jwt_pattern, resp.text) or re.search(jwt_pattern, str(resp.url)):
                self.vulnerabilities.append({
                    'type': 'JWT in URL',
                    'severity': 'MEDIUM',
                    'description': 'JWT token exposed in URL parameters',
                    'url': self.url,
                    'cwe': 'CWE-598'
                })
        except Exception:
            pass

    def base64_decode(self, data):
        """Decode base64url"""
        padding = 4 - len(data) % 4
        if padding != 4:
            data += '=' * padding
        return base64.urlsafe_b64decode(data).decode('utf-8')

    def save_results(self):
        """Save scan results"""
        output_file = os.path.join(self.output_dir, 'jwt_scan.json')
        with open(output_file, 'w') as f:
            json.dump({
                'url': self.url,
                'vulnerabilities': self.vulnerabilities,
                'total_found': len(self.vulnerabilities)
            }, f, indent=2)
        print(f"[*] JWT scan complete: {len(self.vulnerabilities)} issues found")
