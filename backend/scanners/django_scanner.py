#!/usr/bin/env python3
"""
Django Security Scanner (v6.0)
Tests for Django-specific vulnerabilities
"""

import requests
import json
from urllib.parse import urljoin

class DjangoScanner:
    """Scanner for Django vulnerabilities"""

    def __init__(self, url, output_dir):
        # Ensure trailing slash for proper urljoin behavior
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.django_version = None
        self.debug_mode = False

    def scan(self):
        """Main Django scanning function"""
        print(f"[*] Starting Django security scan for {self.url}")

        try:
            # Detect Django
            if not self.detect_django():
                print("[i] Not a Django application")
                return []

            # Check debug mode
            self.check_debug_mode()

            # Check admin panel
            self.check_admin_panel()

            # Check static files
            self.check_static_files()

            # Test for known CVEs
            self.test_django_cves()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in Django scanning: {e}")

        return self.vulnerabilities

    def detect_django(self):
        """Detect if application is Django"""
        print("[*] Detecting Django...")

        try:
            resp = self.session.get(self.url, timeout=10, verify=False)
            headers = resp.headers
            content = resp.text.lower()

            # Check for Django-specific headers
            if 'csrftoken' in resp.cookies or 'sessionid' in resp.cookies:
                print("[+] Django detected from cookies")
                return True

            # Check for Django error page
            error_url = urljoin(self.url, '/nonexistent_django_12345')
            resp = self.session.get(error_url, timeout=5, verify=False)
            
            if 'django' in resp.text.lower() or 'page not found (404)' in resp.text.lower():
                print("[+] Django detected from error page")
                return True

            # Check admin URL
            admin_url = urljoin(self.url, '/admin/')
            resp = self.session.get(admin_url, timeout=5, verify=False)
            
            if 'django administration' in resp.text.lower():
                print("[+] Django detected from admin panel")
                return True

        except Exception as e:
            pass

        return False

    def check_debug_mode(self):
        """Check if Django DEBUG mode is enabled"""
        print("[*] Checking for DEBUG mode...")

        try:
            # Trigger an error
            test_url = urljoin(self.url, '/nonexistent_test_route_12345')
            resp = self.session.get(test_url, timeout=5, verify=False)

            # Check for Django debug page
            if resp.status_code == 404:
                content = resp.text.lower()

                debug_indicators = [
                    'traceback (most recent call last)',
                    'request information',
                    'settings.py',
                    'installed_apps',
                    'middleware',
                    'debug = true'
                ]

                if any(indicator in content for indicator in debug_indicators):
                    self.debug_mode = True
                    print("[!] CRITICAL: Django DEBUG mode is ENABLED")

                    # Extract sensitive info
                    sensitive_info = []
                    if 'secret_key' in content:
                        sensitive_info.append('SECRET_KEY visible')
                    if 'database' in content:
                        sensitive_info.append('Database config visible')
                    if 'installed_apps' in content:
                        sensitive_info.append('Installed apps visible')

                    self.vulnerabilities.append({
                        'type': 'Django DEBUG Mode Enabled',
                        'severity': 'CRITICAL',
                        'description': f'Django DEBUG mode is enabled, exposing: {", ".join(sensitive_info)}',
                        'url': test_url,
                        'recommendation': 'Set DEBUG = False in settings.py',
                        'verification': f'curl {test_url}'
                    })

        except Exception as e:
            pass

    def check_admin_panel(self):
        """Check Django admin panel"""
        print("[*] Checking admin panel...")

        admin_paths = ['/admin/', '/admin', '/administrator/', '/backend/']

        for path in admin_paths:
            try:
                admin_url = urljoin(self.url, path)
                resp = self.session.get(admin_url, timeout=5, verify=False)

                if resp.status_code == 200 and 'django' in resp.text.lower():
                    print(f"[+] Django admin found: {path}")

                    # Try common credentials
                    csrf_token = self._extract_csrf_token(resp.text)
                    
                    common_creds = [
                        ('admin', 'admin'),
                        ('admin', 'password'),
                        ('admin', '123456'),
                    ]

                    for username, password in common_creds:
                        if self._try_admin_login(admin_url, username, password, csrf_token):
                            self.vulnerabilities.append({
                                'type': 'Django Admin Weak Credentials',
                                'severity': 'CRITICAL',
                                'description': f'Django admin accessible with weak credentials: {username}/{password}',
                                'url': admin_url,
                                'recommendation': 'Change admin password immediately',
                                'verification': f'# Login with {username}/{password}',
                                'confidence': 0.99  # Very high - successfully logged in
                            })
                            print(f"[!!] Weak admin credentials: {username}/{password}")
                            break

                    # Even if credentials didn't work, report exposed admin
                    if not any(v['type'] == 'Django Admin Weak Credentials' for v in self.vulnerabilities):
                        # Higher confidence if we can verify it's really Django admin
                        has_csrf = csrf_token is not None
                        has_django_ui = any(x in resp.text.lower() for x in ['django administration', 'django site admin', 'username:', 'password:'])
                        confidence = 0.95 if (has_csrf and has_django_ui) else 0.80
                        
                        self.vulnerabilities.append({
                            'type': 'Django Admin Panel Exposed',
                            'severity': 'MEDIUM',
                            'description': 'Django admin panel is accessible',
                            'url': admin_url,
                            'recommendation': 'Consider restricting admin panel access by IP or moving to non-standard URL',
                            'verification': f'curl {admin_url}',
                            'confidence': confidence
                        })

            except Exception as e:
                pass

    def _extract_csrf_token(self, html):
        """Extract CSRF token from HTML"""
        import re
        match = re.search(r'csrfmiddlewaretoken["\']?\s*value=["\'](.*?)["\']', html)
        if match:
            return match.group(1)
        return None

    def _try_admin_login(self, admin_url, username, password, csrf_token):
        """Try to login to Django admin"""
        try:
            login_url = urljoin(admin_url, 'login/')
            
            data = {
                'username': username,
                'password': password,
                'csrfmiddlewaretoken': csrf_token,
                'next': '/admin/'
            }

            resp = self.session.post(login_url, data=data, timeout=5, verify=False, allow_redirects=False)
            
            # Check if login was successful
            if resp.status_code in [301, 302]:
                location = resp.headers.get('Location', '')
                if '/admin/' in location and '/login' not in location:
                    return True

        except Exception as e:
            pass

        return False

    def check_static_files(self):
        """Check for exposed static files"""
        print("[*] Checking static files...")

        static_files = [
            '/static/',
            '/media/',
            '/uploads/',
            '/.git/',
            '/db.sqlite3',
            '/settings.py',
            '/manage.py',
        ]

        for file_path in static_files:
            try:
                test_url = urljoin(self.url, file_path)
                resp = self.session.get(test_url, timeout=5, verify=False)

                if resp.status_code == 200:
                    content = resp.text.lower()
                    
                    # Validate it's not HTML/SPA fallback
                    is_html = any([
                        '<html' in content,
                        '<!doctype html>' in content,
                        '<head>' in content,
                        '<body>' in content,
                        '<app-root>' in content,  # Angular
                        '<div id="root">' in content,  # React
                        '<div id="app">' in content,  # Vue
                    ])
                    
                    if is_html:
                        print(f"[*] {file_path} returns HTML (SPA fallback) - not a real file")
                        continue
                    
                    # Additional validation for specific files
                    content_valid = True
                    confidence = 0.85
                    
                    if 'db.sqlite3' in file_path:
                        # SQLite files start with "SQLite format 3"
                        content_valid = content.startswith('sqlite format 3') or len(resp.content) > 1000
                        confidence = 0.95 if content_valid else 0.70
                    elif 'settings.py' in file_path:
                        # Python files should have Python code
                        content_valid = any(x in content for x in ['import ', 'def ', 'class ', 'secret_key', 'database'])
                        confidence = 0.95 if content_valid else 0.70
                    elif '.git' in file_path:
                        # .git should be a directory listing or git file
                        content_valid = 'index' in content or '[core]' in content or 'ref:' in content
                        confidence = 0.90 if content_valid else 0.65
                    
                    if not content_valid:
                        print(f"[*] {file_path} content doesn't match expected format - likely false positive")
                        continue
                    
                    severity = 'CRITICAL' if any(x in file_path for x in ['.git', 'db.sqlite3', 'settings.py']) else 'MEDIUM'
                    
                    self.vulnerabilities.append({
                        'type': 'Exposed Sensitive File',
                        'severity': severity,
                        'description': f'Sensitive file/directory exposed: {file_path}',
                        'url': test_url,
                        'recommendation': 'Restrict access to sensitive files and directories',
                        'verification': f'curl {test_url}',
                        'confidence': confidence
                    })
                    print(f"[!] Exposed: {file_path} (confidence: {confidence})")

            except Exception as e:
                pass

    def test_django_cves(self):
        """Test for known Django CVEs"""
        print("[*] Testing for known Django CVEs...")
        # Placeholder for CVE testing
        pass

    def generate_report(self):
        """Generate Django scan report"""
        report_file = f"{self.output_dir}/django_scan.json"

        report = {
            'url': self.url,
            'django_version': self.django_version,
            'debug_mode': self.debug_mode,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Django scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 django_scanner.py <url> [output_dir]")
        sys.exit(1)
    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
    if not url.startswith('http'):
        url = f'https://{url}'
    scanner = DjangoScanner(url, output_dir)
    vulnerabilities = scanner.scan()
    print(f"\n[*] Found {len(vulnerabilities)} Django vulnerabilities")
