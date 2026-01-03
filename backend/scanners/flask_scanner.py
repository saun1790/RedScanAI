#!/usr/bin/env python3
"""
Flask Security Scanner (v6.0)
Tests for Flask-specific vulnerabilities
"""

import requests
import json
from urllib.parse import urljoin

class FlaskScanner:
    """Scanner for Flask vulnerabilities"""

    def __init__(self, url, output_dir):
        # Ensure trailing slash for proper urljoin behavior
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.flask_version = None

    def scan(self):
        """Main Flask scanning function"""
        print(f"[*] Starting Flask security scan for {self.url}")

        try:
            # Detect Flask
            if not self.detect_flask():
                print("[i] Not a Flask application")
                return []

            # Check for Werkzeug debugger
            self.check_werkzeug_debugger()

            # Check console endpoint
            self.check_console_endpoint()

            # Check for exposed routes
            self.check_exposed_routes()

            # Test for session vulnerabilities
            self.test_session_security()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in Flask scanning: {e}")

        return self.vulnerabilities

    def detect_flask(self):
        """Detect if application is Flask"""
        print("[*] Detecting Flask...")

        try:
            resp = self.session.get(self.url, timeout=10, verify=False)
            headers = resp.headers
            content = resp.text.lower()

            # Check headers
            server = headers.get('Server', '').lower()
            if 'werkzeug' in server or 'flask' in server:
                print("[+] Flask detected from Server header")
                return True

            # Check for Flask session cookie
            if 'session' in resp.cookies:
                cookie_value = resp.cookies.get('session', '')
                # Flask sessions are typically JWT-like
                if cookie_value.startswith('eyJ'):
                    print("[+] Flask detected from session cookie")
                    return True

            # Trigger 404 error
            error_url = urljoin(self.url, '/nonexistent_flask_12345')
            resp = self.session.get(error_url, timeout=5, verify=False)
            
            if 'werkzeug' in resp.text.lower() or '404 not found' in resp.text.lower():
                print("[+] Flask detected from error page")
                return True

        except Exception as e:
            pass

        return False

    def check_werkzeug_debugger(self):
        """Check for Werkzeug debugger"""
        print("[*] Checking for Werkzeug debugger...")

        try:
            # Trigger an error
            error_url = urljoin(self.url, '/trigger_error_12345')
            resp = self.session.get(error_url, timeout=5, verify=False)

            werkzeug_indicators = [
                'werkzeug debugger',
                'interactive console',
                'traceback',
                '__traceback_hide__',
                'console.png',
                '/console'
            ]

            if any(indicator in resp.text.lower() for indicator in werkzeug_indicators):
                print("[!!] CRITICAL: Werkzeug debugger is ACTIVE")
                
                # Higher confidence if we see actual debugger interface
                has_debugger = 'werkzeug debugger' in resp.text.lower() or 'console' in resp.text.lower()
                has_traceback = 'traceback' in resp.text.lower()
                confidence = 0.98 if (has_debugger and has_traceback) else 0.85

                self.vulnerabilities.append({
                    'type': 'Werkzeug Debugger Active',
                    'severity': 'CRITICAL',
                    'description': 'Werkzeug interactive debugger is active - allows arbitrary code execution',
                    'url': error_url,
                    'recommendation': 'Set DEBUG = False in production',
                    'verification': f'curl {error_url}',
                    'confidence': confidence
                })

                # Try to access console directly
                console_url = urljoin(self.url, '/console')
                resp = self.session.get(console_url, timeout=5, verify=False)
                if resp.status_code == 200:
                    # Validate it's actually the console
                    is_console = 'werkzeug' in resp.text.lower() and 'console' in resp.text.lower()
                    confidence = 0.99 if is_console else 0.75
                    
                    if is_console:
                        self.vulnerabilities.append({
                            'type': 'Werkzeug Console Accessible',
                            'severity': 'CRITICAL',
                            'description': 'Werkzeug /console endpoint is directly accessible - RCE possible',
                            'url': console_url,
                            'recommendation': 'Disable debug mode immediately',
                            'verification': f'curl {console_url}',
                            'confidence': confidence
                        })

        except Exception as e:
            pass

    def check_console_endpoint(self):
        """Check for /console endpoint"""
        print("[*] Checking /console endpoint...")

        console_paths = ['/console', '/__console', '/debug', '/debug/console']

        for path in console_paths:
            try:
                console_url = urljoin(self.url, path)
                resp = self.session.get(console_url, timeout=5, verify=False)

                if resp.status_code == 200 and 'werkzeug' in resp.text.lower():
                    print(f"[!!] Console endpoint found: {path}")

                    self.vulnerabilities.append({
                        'type': 'Flask Console Exposed',
                        'severity': 'CRITICAL',
                        'description': f'Werkzeug console exposed at {path} - allows code execution',
                        'url': console_url,
                        'recommendation': 'Disable debug mode and restrict access',
                        'verification': f'curl {console_url}'
                    })

            except Exception as e:
                pass

    def check_exposed_routes(self):
        """Check for exposed Flask routes"""
        print("[*] Checking for exposed routes...")

        # Try to access common Flask admin/debug routes
        routes = [
            '/_debug',
            '/_debug_toolbar',
            '/admin',
            '/admin/',
            '/api/docs',
            '/swagger',
            '/api/swagger',
        ]

        for route in routes:
            try:
                test_url = urljoin(self.url, route)
                resp = self.session.get(test_url, timeout=5, verify=False)

                if resp.status_code == 200:
                    content = resp.text.lower()
                    
                    # Validate content actually matches the expected route
                    is_generic_html = '<app-root>' in content or '<div id="root">' in content or '<div id="app">' in content
                    
                    if is_generic_html:
                        print(f"[*] {route} returns SPA index.html - not a real route")
                        continue
                    
                    # Validate content matches expected route type
                    content_valid = False
                    confidence = 0.80
                    
                    if 'debug' in route:
                        # Debug routes should have debug-related content
                        content_valid = any(x in content for x in ['werkzeug', 'debugger', 'traceback', 'flask'])
                        confidence = 0.95 if content_valid else 0.60
                    elif 'admin' in route:
                        # Admin routes should have login/admin interface
                        content_valid = any(x in content for x in ['login', 'password', 'admin', 'dashboard', 'flask-admin'])
                        confidence = 0.90 if content_valid else 0.65
                    elif 'swagger' in route or 'docs' in route:
                        # API docs should have swagger/openapi content
                        content_valid = any(x in content for x in ['swagger', 'openapi', 'api', 'redoc', 'rapidoc'])
                        confidence = 0.95 if content_valid else 0.70
                    else:
                        content_valid = True
                        confidence = 0.75
                    
                    if not content_valid:
                        print(f"[*] {route} content doesn't match expected route type - likely false positive")
                        continue
                    
                    severity = 'HIGH' if 'debug' in route else 'MEDIUM'

                    self.vulnerabilities.append({
                        'type': 'Exposed Flask Route',
                        'severity': severity,
                        'description': f'Flask route exposed: {route}',
                        'url': test_url,
                        'recommendation': 'Review exposed routes and restrict access if sensitive',
                        'verification': f'curl {test_url}',
                        'confidence': confidence
                    })
                    print(f"[+] Exposed route: {route} (confidence: {confidence})")

            except Exception as e:
                pass

    def test_session_security(self):
        """Test Flask session security"""
        print("[*] Testing session security...")

        try:
            resp = self.session.get(self.url, timeout=10, verify=False)

            if 'session' in resp.cookies:
                cookie = resp.cookies['session']
                
                issues = []

                # Check Secure flag
                if not cookie.secure:
                    issues.append('Missing Secure flag')

                # Check HttpOnly flag
                if not cookie.has_nonstandard_attr('HttpOnly'):
                    issues.append('Missing HttpOnly flag')

                # Check if session is signed
                session_value = cookie
                if not session_value.startswith('eyJ'):
                    issues.append('Session not properly signed')

                # Try to decode session (Flask sessions are base64 encoded JSON)
                try:
                    import base64
                    # Flask sessions are typically: base64(json) + '.' + signature
                    parts = session_value.split('.')
                    if len(parts) >= 1:
                        decoded = base64.b64decode(parts[0] + '==')
                        print(f"[i] Session contains: {decoded[:100]}")
                except:
                    pass

                if issues:
                    self.vulnerabilities.append({
                        'type': 'Insecure Flask Session',
                        'severity': 'MEDIUM',
                        'description': f'Flask session has security issues: {", ".join(issues)}',
                        'url': self.url,
                        'recommendation': 'Configure session security properly',
                        'verification': 'Check session cookie flags'
                    })

        except Exception as e:
            pass

    def generate_report(self):
        """Generate Flask scan report"""
        report_file = f"{self.output_dir}/flask_scan.json"

        report = {
            'url': self.url,
            'flask_version': self.flask_version,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Flask scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 flask_scanner.py <url> [output_dir]")
        sys.exit(1)
    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
    if not url.startswith('http'):
        url = f'https://{url}'
    scanner = FlaskScanner(url, output_dir)
    vulnerabilities = scanner.scan()
    print(f"\n[*] Found {len(vulnerabilities)} Flask vulnerabilities")
