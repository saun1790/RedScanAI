#!/usr/bin/env python3
"""
Generic Web Vulnerability Scanner
Works for ANY website regardless of technology stack
"""

import requests
import re
import json
from urllib.parse import urljoin, urlparse

class GenericWebScanner:
    """Universal web scanner that works for any website"""

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []

    def scan(self):
        """Main generic scanning function"""
        print(f"[*] Starting generic web security scan for {self.url}")

        try:
            # Always run these checks regardless of technology
            self.check_security_headers()
            self.check_ssl_tls()
            self.check_common_files()
            self.check_information_disclosure()
            self.check_cors()
            self.check_clickjacking()
            self.check_cookies()
            self.check_backup_files()
            self.check_admin_panels()
            self.check_robots_txt()
            self.check_sitemap()
            self.check_common_ports()
            self.check_subdomains_hints()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in generic scanning: {e}")

        return self.vulnerabilities

    def check_security_headers(self):
        """Check for missing security headers"""
        print("[*] Checking security headers...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            headers = response.headers

            # Critical security headers
            security_headers = {
                'X-Frame-Options': 'Protects against clickjacking',
                'X-Content-Type-Options': 'Prevents MIME-sniffing',
                'Strict-Transport-Security': 'Enforces HTTPS',
                'Content-Security-Policy': 'Prevents XSS and injection',
                'X-XSS-Protection': 'Browser XSS protection',
                'Referrer-Policy': 'Controls referrer information',
                'Permissions-Policy': 'Controls browser features'
            }

            missing_headers = []
            for header, description in security_headers.items():
                if header not in headers:
                    missing_headers.append(f"{header} ({description})")

            if missing_headers:
                severity = 'HIGH' if len(missing_headers) >= 4 else 'MEDIUM'
                self.vulnerabilities.append({
                    'type': 'Missing Security Headers',
                    'severity': severity,
                    'description': f"Missing {len(missing_headers)} security headers: {', '.join(missing_headers[:3])}",
                    'recommendation': 'Add security headers to web server configuration',
                    'verification': f"curl -I {self.url} | grep -E '(X-Frame|CSP|HSTS)'"
                })

            # Check for insecure headers
            if 'Server' in headers:
                self.vulnerabilities.append({
                    'type': 'Server Version Disclosure',
                    'severity': 'LOW',
                    'description': f"Server header exposes: {headers['Server']}",
                    'recommendation': 'Remove or obfuscate Server header',
                    'verification': f"curl -I {self.url} | grep Server"
                })

            if 'X-Powered-By' in headers:
                self.vulnerabilities.append({
                    'type': 'Technology Disclosure',
                    'severity': 'LOW',
                    'description': f"X-Powered-By exposes: {headers['X-Powered-By']}",
                    'recommendation': 'Remove X-Powered-By header'
                })

        except Exception as e:
            print(f"[!] Error checking headers: {e}")

    def check_ssl_tls(self):
        """Check SSL/TLS configuration"""
        print("[*] Checking SSL/TLS...")

        try:
            # Check if HTTPS is used
            if not self.url.startswith('https://'):
                self.vulnerabilities.append({
                    'type': 'Insecure Connection',
                    'severity': 'HIGH',
                    'description': 'Site does not enforce HTTPS',
                    'recommendation': 'Implement HTTPS with valid certificate',
                    'verification': f"curl -I {self.url}"
                })

            # Try HTTP version and check for redirect
            http_url = self.url.replace('https://', 'http://')
            try:
                resp = self.session.get(http_url, timeout=5, verify=False, allow_redirects=False)
                if resp.status_code not in [301, 302, 307, 308]:
                    self.vulnerabilities.append({
                        'type': 'HTTP Not Redirected to HTTPS',
                        'severity': 'MEDIUM',
                        'description': 'HTTP version does not redirect to HTTPS',
                        'recommendation': 'Configure HTTP to HTTPS redirect',
                        'verification': f"curl -I {http_url}"
                    })
            except:
                pass

        except Exception as e:
            print(f"[!] Error checking SSL/TLS: {e}")

    def check_common_files(self):
        """Check for common sensitive files"""
        print("[*] Checking for sensitive files...")

        sensitive_files = {
            '.git/config': 'CRITICAL',
            '.git/HEAD': 'CRITICAL',
            '.env': 'CRITICAL',
            '.env.backup': 'CRITICAL',
            '.DS_Store': 'MEDIUM',
            'phpinfo.php': 'CRITICAL',
            'info.php': 'CRITICAL',
            'test.php': 'MEDIUM',
            'backup.sql': 'CRITICAL',
            'database.sql': 'CRITICAL',
            'db.sql': 'CRITICAL',
            'dump.sql': 'CRITICAL',
            'config.php': 'HIGH',
            'configuration.php': 'HIGH',
            'web.config': 'HIGH',
            '.htaccess': 'MEDIUM',
            'composer.json': 'LOW',
            'package.json': 'LOW',
            'yarn.lock': 'LOW',
        }

        for file, severity in sensitive_files.items():
            try:
                url = urljoin(self.url, f'/{file}')
                resp = self.session.get(url, timeout=3, verify=False)

                if resp.status_code == 200 and len(resp.text) > 0:
                    print(f"[!] Found: {file}")

                    self.vulnerabilities.append({
                        'type': 'Exposed Sensitive File',
                        'severity': severity,
                        'description': f'{file} is publicly accessible',
                        'url': url,
                        'recommendation': f'Remove or restrict access to {file}',
                        'verification': f"curl {url}"
                    })

            except:
                pass

    def check_information_disclosure(self):
        """Check for information disclosure"""
        print("[*] Checking for information disclosure...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text.lower()

            # Check for error messages
            error_patterns = [
                ('mysql', 'MySQL database'),
                ('postgresql', 'PostgreSQL database'),
                ('mongodb', 'MongoDB database'),
                ('oracle', 'Oracle database'),
                ('sql server', 'MSSQL database'),
                ('warning:', 'PHP warning'),
                ('fatal error', 'Fatal error'),
                ('stack trace', 'Stack trace'),
                ('exception', 'Exception details'),
                ('/var/www/', 'File paths'),
                ('/home/', 'File paths'),
                ('c:\\', 'Windows paths'),
            ]

            for pattern, db_type in error_patterns:
                if pattern in html:
                    self.vulnerabilities.append({
                        'type': 'Information Disclosure',
                        'severity': 'MEDIUM',
                        'description': f'Page contains {db_type} information',
                        'recommendation': 'Disable detailed error messages in production'
                    })
                    break

            # Check for comments with sensitive info
            comments = re.findall(r'<!--(.*?)-->', html, re.DOTALL)
            for comment in comments:
                if any(word in comment.lower() for word in ['password', 'todo', 'fixme', 'hack', 'api_key', 'secret']):
                    self.vulnerabilities.append({
                        'type': 'Sensitive Information in Comments',
                        'severity': 'LOW',
                        'description': 'HTML comments contain potentially sensitive information',
                        'recommendation': 'Remove sensitive comments from production code'
                    ,
                    'tool': 'Generic Web Scanner'
                })
                    break

        except Exception as e:
            print(f"[!] Error checking information disclosure: {e}")

    def check_cors(self):
        """Check CORS configuration"""
        print("[*] Checking CORS configuration...")

        try:
            headers = {
                'Origin': 'https://evil.com',
                'User-Agent': self.session.headers['User-Agent']
            }
            response = self.session.get(self.url, headers=headers, timeout=10, verify=False)

            if 'Access-Control-Allow-Origin' in response.headers:
                acao = response.headers['Access-Control-Allow-Origin']

                if acao == '*':
                    self.vulnerabilities.append({
                        'type': 'Insecure CORS Configuration',
                        'severity': 'MEDIUM',
                        'description': 'CORS allows any origin (*)',
                        'recommendation': 'Restrict CORS to specific trusted origins',
                        'verification': f"curl -H 'Origin: https://evil.com' -I {self.url} | grep Access-Control"
                    })
                elif acao == 'https://evil.com':
                    self.vulnerabilities.append({
                        'type': 'Insecure CORS Configuration',
                        'severity': 'HIGH',
                        'description': 'CORS reflects arbitrary origins',
                        'recommendation': 'Use a whitelist of allowed origins',
                        'verification': f"curl -H 'Origin: https://evil.com' -I {self.url}"
                    })

        except Exception as e:
            print(f"[!] Error checking CORS: {e}")

    def check_clickjacking(self):
        """Check for clickjacking protection"""
        print("[*] Checking clickjacking protection...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            headers = response.headers

            if 'X-Frame-Options' not in headers and 'Content-Security-Policy' not in headers:
                self.vulnerabilities.append({
                    'type': 'Clickjacking Vulnerability',
                    'severity': 'MEDIUM',
                    'description': 'No clickjacking protection (missing X-Frame-Options and CSP frame-ancestors)',
                    'recommendation': 'Add X-Frame-Options: DENY or SAMEORIGIN',
                    'verification': f"curl -I {self.url} | grep -i frame"
                })

        except Exception as e:
            print(f"[!] Error checking clickjacking: {e}")

    def check_cookies(self):
        """Check cookie security"""
        print("[*] Checking cookie security...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)

            if response.cookies:
                for cookie in response.cookies:
                    issues = []

                    if not cookie.secure:
                        issues.append('Missing Secure flag')

                    if not cookie.has_nonstandard_attr('HttpOnly'):
                        issues.append('Missing HttpOnly flag')

                    if not cookie.has_nonstandard_attr('SameSite'):
                        issues.append('Missing SameSite attribute')

                    if issues:
                        self.vulnerabilities.append({
                            'type': 'Insecure Cookie Configuration',
                            'severity': 'MEDIUM',
                            'description': f"Cookie '{cookie.name}' has issues: {', '.join(issues)}",
                            'recommendation': 'Set Secure, HttpOnly, and SameSite=Strict on cookies'
                        })

        except Exception as e:
            print(f"[!] Error checking cookies: {e}")

    def check_backup_files(self):
        """Check for backup files"""
        print("[*] Checking for backup files...")

        backup_extensions = ['.bak', '.old', '.backup', '.swp', '~', '.save', '.orig', '.tmp']
        common_files = ['index', 'config', 'database', 'db', 'admin', 'login', 'upload']

        for filename in common_files:
            for ext in backup_extensions:
                try:
                    test_file = f"{filename}{ext}"
                    url = urljoin(self.url, f'/{test_file}')
                    resp = self.session.head(url, timeout=3, verify=False)

                    if resp.status_code == 200:
                        self.vulnerabilities.append({
                            'type': 'Exposed Backup File',
                            'severity': 'HIGH',
                            'description': f'Backup file accessible: {test_file}',
                            'url': url,
                            'recommendation': 'Remove backup files from web root',
                            'verification': f"curl -I {url}"
                        })
                except:
                    pass

    def check_admin_panels(self):
        """Check for accessible admin panels"""
        print("[*] Checking for admin panels...")

        # Only check paths that are specifically admin-related
        # Removed generic /login, /signin, /auth as these are normal user login pages
        admin_checks = {
            '/admin': ['admin panel', 'administration', 'admin login', 'dashboard'],
            '/administrator': ['administrator', 'admin panel', 'joomla'],
            '/admin.php': ['admin', 'login', 'username', 'password'],
            '/admin/': ['admin panel', 'administration', 'admin login'],
            '/admin/login': ['admin', 'administrator', 'admin login'],
            '/admin-login': ['admin', 'administrator', 'admin login'],
            '/wp-admin/': ['wordpress', 'wp-login', 'log in', 'dashboard'],
            '/cpanel': ['cpanel', 'control panel', 'whm'],
            '/panel': ['panel', 'control', 'admin'],
            '/manage': ['management', 'admin', 'manager'],
            '/manager': ['manager', 'tomcat', 'admin'],
            '/dashboard': ['dashboard', 'admin', 'control'],
            '/phpmyadmin': ['phpmyadmin', 'mysql', 'database'],
            '/pma': ['phpmyadmin', 'mysql'],
            '/adminpanel': ['admin', 'panel', 'administration'],
            '/backend': ['backend', 'admin', 'administration']
        }

        for path, indicators in admin_checks.items():
            try:
                url = urljoin(self.url, path)
                resp = self.session.get(url, timeout=3, verify=False, allow_redirects=True)

                # Only flag if:
                # 1. Returns 200 OK (not 404, 403, etc.)
                # 2. Content contains admin/login indicators
                if resp.status_code == 200:
                    content_lower = resp.text.lower()

                    # Check if content matches expected admin panel indicators
                    matches = sum(1 for indicator in indicators if indicator in content_lower)

                    # Require at least 2 indicators to reduce false positives
                    if matches >= 2:
                        # Extract title if available
                        title_match = re.search(r'<title>([^<]+)</title>', resp.text, re.IGNORECASE)
                        title = title_match.group(1).strip() if title_match else 'Unknown'

                        self.vulnerabilities.append({
                            'type': 'Exposed Admin Panel',
                            'severity': 'MEDIUM',
                            'description': f'Admin panel found: {path} (Title: {title})',
                            'url': url,
                            'recommendation': 'Restrict admin panel access by IP whitelist or VPN. Implement strong authentication.',
                            'verification': f"curl -s {url} | grep -i 'login\\|admin\\|username'",
                            'tool': 'Admin Panel Scanner',
                            'evidence': f'Found {matches} admin indicators in page content'
                        })
            except Exception as e:
                pass

    def check_robots_txt(self):
        """Check robots.txt for sensitive paths"""
        print("[*] Checking robots.txt...")

        try:
            robots_url = urljoin(self.url, '/robots.txt')
            resp = self.session.get(robots_url, timeout=5, verify=False)

            if resp.status_code == 200:
                content = resp.text
                # Look for Disallow directives
                disallowed = re.findall(r'Disallow:\s*(.+)', content)

                if disallowed:
                    sensitive_patterns = ['admin', 'backup', 'private', 'config', 'upload', 'tmp', 'test']
                    sensitive_paths = [path for path in disallowed if any(pattern in path.lower() for pattern in sensitive_patterns)]

                    if sensitive_paths:
                        self.vulnerabilities.append({
                            'type': 'Sensitive Paths in robots.txt',
                            'severity': 'LOW',
                            'description': f'robots.txt reveals sensitive paths: {", ".join(sensitive_paths[:3])}',
                            'url': robots_url,
                            'recommendation': 'Avoid listing sensitive paths in robots.txt',
                            'verification': f"curl {robots_url}"
                        })

        except:
            pass

    def check_sitemap(self):
        """Check sitemap.xml"""
        print("[*] Checking sitemap.xml...")

        try:
            sitemap_url = urljoin(self.url, '/sitemap.xml')
            resp = self.session.get(sitemap_url, timeout=5, verify=False)

            if resp.status_code == 200:
                print(f"[+] Found sitemap: {sitemap_url}")
        except:
            pass

    def check_common_ports(self):
        """Check if common dangerous ports are exposed"""
        # This would need socket connection - simplified for now
        pass

    def check_subdomains_hints(self):
        """Look for subdomain hints in response"""
        print("[*] Looking for subdomain hints...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Look for subdomain patterns
            domain = urlparse(self.url).netloc
            base_domain = '.'.join(domain.split('.')[-2:])

            subdomains = re.findall(r'https?://([a-z0-9-]+\.' + re.escape(base_domain) + ')', html, re.IGNORECASE)
            unique_subdomains = set(subdomains)

            if unique_subdomains and len(unique_subdomains) > 1:
                print(f"[+] Found {len(unique_subdomains)} subdomain references")

        except:
            pass

    def generate_report(self):
        """Generate generic scan report"""
        report_file = f"{self.output_dir}/generic_web_scan.json"

        report = {
            'url': self.url,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Generic scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 generic_web_scanner.py <url> [output_dir]")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = GenericWebScanner(url, output_dir)
    vulnerabilities = scanner.scan()

    print(f"\n[*] Found {len(vulnerabilities)} vulnerabilities in generic scan")
