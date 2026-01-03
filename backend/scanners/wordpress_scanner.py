#!/usr/bin/env python3
"""
WordPress-Specific Vulnerability Scanner
Detects WordPress version, plugins, themes, and known vulnerabilities
"""

import requests
import re
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin

class WordPressScanner:
    """Advanced WordPress vulnerability scanner"""

    def __init__(self, url, output_dir):
        # Ensure trailing slash for proper urljoin behavior
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.wp_version = None
        self.plugins = []
        self.themes = []

    def scan(self):
        """Main WordPress scanning function"""
        print(f"[*] Starting WordPress-specific scan for {self.url}")

        try:
            # Detect WordPress version
            self.detect_wp_version()

            # Enumerate plugins
            self.enumerate_plugins()

            # Enumerate themes
            self.enumerate_themes()

            # Check for common WordPress vulnerabilities
            self.check_wp_vulnerabilities()

            # Check XML-RPC
            self.check_xmlrpc()

            # Check wp-config backup
            self.check_wp_config()

            # Check user enumeration
            self.check_user_enumeration()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in WordPress scanning: {e}")

        return self.vulnerabilities

    def detect_wp_version(self):
        """Detect WordPress version from multiple sources"""
        print("[*] Detecting WordPress version...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Method 1: Meta generator tag
            version_match = re.search(r'WordPress ([0-9.]+)', html)
            if version_match:
                self.wp_version = version_match.group(1)
                print(f"[+] WordPress version: {self.wp_version}")
                return

            # Method 2: readme.html
            readme_url = urljoin(self.url, '/readme.html')
            resp = self.session.get(readme_url, timeout=5, verify=False)
            if resp.status_code == 200:
                content = resp.text.lower()
                
                # Validate it's not SPA fallback
                is_spa = '<app-root>' in content or '<div id="root">' in content or '<div id="app">' in content
                
                if not is_spa:
                    version_match = re.search(r'Version ([0-9.]+)', resp.text)
                    if version_match:
                        self.wp_version = version_match.group(1)
                        print(f"[+] WordPress version from readme.html: {self.wp_version}")

                        self.vulnerabilities.append({
                            'type': 'Information Disclosure',
                            'severity': 'LOW',
                            'description': 'readme.html is publicly accessible',
                            'url': readme_url,
                            'recommendation': 'Remove or restrict access to readme.html',
                            'confidence': 0.90
                        })
                        return

            # Method 3: RSS feed
            feed_url = urljoin(self.url, '/feed/')
            resp = self.session.get(feed_url, timeout=5, verify=False)
            if resp.status_code == 200:
                version_match = re.search(r'v=([0-9.]+)', resp.text)
                if version_match:
                    self.wp_version = version_match.group(1)
                    print(f"[+] WordPress version from RSS feed: {self.wp_version}")
                    return

        except Exception as e:
            print(f"[!] Error detecting WordPress version: {e}")

    def enumerate_plugins(self):
        """Enumerate installed WordPress plugins"""
        print("[*] Enumerating WordPress plugins...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Find plugin references in HTML
            plugin_pattern = r'/wp-content/plugins/([^/"\'\s]+)'
            plugins_found = set(re.findall(plugin_pattern, html))

            for plugin in plugins_found:
                print(f"[+] Found plugin: {plugin}")
                self.plugins.append(plugin)

                # Try to get plugin version
                version = self.get_plugin_version(plugin)
                if version:
                    print(f"    Version: {version}")

            # Common vulnerable plugins to check
            self.check_common_plugins()

        except Exception as e:
            print(f"[!] Error enumerating plugins: {e}")

    def get_plugin_version(self, plugin_name):
        """Try to detect plugin version"""
        try:
            # Try readme.txt
            readme_url = urljoin(self.url, f'wp-content/plugins/{plugin_name}/readme.txt')
            resp = self.session.get(readme_url, timeout=5, verify=False)
            if resp.status_code == 200:
                content = resp.text.lower()
                
                # Validate it's not HTML/SPA fallback
                is_html = '<html' in content or '<head>' in content or '<app-root>' in content
                
                if not is_html:
                    version_match = re.search(r'Stable tag:\s*([0-9.]+)', resp.text)
                    if version_match:
                        return version_match.group(1)
        except:
            pass
        return None

    def check_common_plugins(self):
        """Check for commonly vulnerable plugins"""
        vulnerable_plugins = [
            'contact-form-7',
            'wpforms-lite',
            'elementor',
            'woocommerce',
            'yoast-seo',
            'wordfence',
            'akismet',
            'jetpack',
            'all-in-one-seo-pack',
            'google-analytics-for-wordpress'
        ]

        for plugin in vulnerable_plugins:
            plugin_url = urljoin(self.url, f'wp-content/plugins/{plugin}/')
            try:
                resp = self.session.head(plugin_url, timeout=5, verify=False)
                if resp.status_code in [200, 403]:
                    if plugin not in self.plugins:
                        print(f"[+] Found plugin (directory listing): {plugin}")
                        self.plugins.append(plugin)
            except:
                pass

    def enumerate_themes(self):
        """Enumerate installed WordPress themes"""
        print("[*] Enumerating WordPress themes...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Find theme references
            theme_pattern = r'/wp-content/themes/([^/"\'\s]+)'
            themes_found = set(re.findall(theme_pattern, html))

            for theme in themes_found:
                print(f"[+] Found theme: {theme}")
                self.themes.append(theme)

        except Exception as e:
            print(f"[!] Error enumerating themes: {e}")

    def check_wp_vulnerabilities(self):
        """Check for known WordPress vulnerabilities based on version"""
        if not self.wp_version:
            return

        print(f"[*] Checking vulnerabilities for WordPress {self.wp_version}...")

        try:
            version_parts = [int(x) for x in self.wp_version.split('.')]
            major = version_parts[0]
            minor = version_parts[1] if len(version_parts) > 1 else 0

            # WordPress < 6.0 vulnerabilities
            if major < 6:
                self.vulnerabilities.append({
                    'type': 'Outdated WordPress',
                    'severity': 'CRITICAL',
                    'description': f'WordPress {self.wp_version} is outdated (current is 6.x)',
                    'recommendation': 'Update to latest WordPress 6.x version',
                    'cve': 'Multiple CVEs exist for WordPress < 6.0'
                })

            # WordPress 6.0.x - 6.3.x vulnerabilities
            elif major == 6 and minor < 4:
                self.vulnerabilities.append({
                    'type': 'Outdated WordPress',
                    'severity': 'HIGH',
                    'description': f'WordPress {self.wp_version} has known vulnerabilities',
                    'recommendation': 'Update to WordPress 6.4 or higher',
                    'cve': 'CVE-2023-38000, CVE-2023-39999 (examples)'
                })

            # Check for specific version vulnerabilities
            self.check_version_specific_cves()

        except Exception as e:
            print(f"[!] Error checking WordPress vulnerabilities: {e}")

    def check_version_specific_cves(self):
        """Check for specific CVEs based on WordPress version"""

        # Known critical WordPress CVEs
        critical_versions = {
            '5.8.0': 'CVE-2021-39200 - XSS vulnerability',
            '5.7.0': 'CVE-2021-29447 - XXE vulnerability in Media Library',
            '5.6.0': 'CVE-2021-29450 - XSS vulnerability',
            '5.5.0': 'CVE-2020-28037 - Multiple vulnerabilities',
            '4.9.0': 'CVE-2019-16217 - Path traversal',
        }

        if self.wp_version in critical_versions:
            self.vulnerabilities.append({
                'type': 'Known CVE',
                'severity': 'CRITICAL',
                'description': f'{critical_versions[self.wp_version]}',
                'recommendation': 'Update WordPress immediately',
                'cve': critical_versions[self.wp_version].split(' - ')[0]
            })

    def check_xmlrpc(self):
        """Check if XML-RPC is enabled (can be used for brute force)"""
        print("[*] Checking XML-RPC...")

        try:
            xmlrpc_url = urljoin(self.url, '/xmlrpc.php')

            # Test if XML-RPC exists
            resp = self.session.post(xmlrpc_url,
                                    data='<?xml version="1.0"?><methodCall><methodName>system.listMethods</methodName></methodCall>',
                                    headers={'Content-Type': 'text/xml'},
                                    timeout=5,
                                    verify=False)

            if resp.status_code == 200 and 'methodResponse' in resp.text:
                print("[+] XML-RPC is enabled")

                self.vulnerabilities.append({
                    'type': 'XML-RPC Enabled',
                    'severity': 'MEDIUM',
                    'description': 'XML-RPC is enabled and can be used for brute force attacks',
                    'url': xmlrpc_url,
                    'recommendation': 'Disable XML-RPC if not needed',
                    'verification': f"curl -X POST {xmlrpc_url} -d '<?xml version=\"1.0\"?><methodCall><methodName>system.listMethods</methodName></methodCall>'"
                })

        except Exception as e:
            print(f"[!] Error checking XML-RPC: {e}")

    def check_wp_config(self):
        """Check for exposed wp-config.php backup files"""
        print("[*] Checking for wp-config backups...")

        backup_files = [
            'wp-config.php.bak',
            'wp-config.php.old',
            'wp-config.php.save',
            'wp-config.php~',
            'wp-config.txt',
            'wp-config.php.swp',
        ]

        for backup in backup_files:
            try:
                url = urljoin(self.url, backup)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200 and ('DB_NAME' in resp.text or 'DB_PASSWORD' in resp.text):
                    print(f"[!] CRITICAL: Found exposed wp-config backup: {backup}")

                    self.vulnerabilities.append({
                        'type': 'Exposed Configuration File',
                        'severity': 'CRITICAL',
                        'description': f'wp-config backup file is publicly accessible: {backup}',
                        'url': url,
                        'recommendation': 'Remove backup file immediately - contains database credentials',
                        'verification': f"curl {url}"
                    })

            except:
                pass

    def check_user_enumeration(self):
        """Check if user enumeration is possible"""
        print("[*] Checking user enumeration...")

        try:
            # Method 1: author parameter
            enum_url = urljoin(self.url, '/?author=1')
            resp = self.session.get(enum_url, timeout=5, verify=False, allow_redirects=False)

            if resp.status_code in [301, 302]:
                location = resp.headers.get('Location', '')
                if '/author/' in location:
                    username = location.split('/author/')[-1].rstrip('/')
                    print(f"[+] Found username via enumeration: {username}")

                    self.vulnerabilities.append({
                        'type': 'User Enumeration',
                        'severity': 'LOW',
                        'description': f'WordPress allows user enumeration - found username: {username}',
                        'url': enum_url,
                        'recommendation': 'Disable user enumeration via security plugin',
                        'verification': f"curl -I '{enum_url}'"
                    })

            # Method 2: REST API
            api_url = urljoin(self.url, '/wp-json/wp/v2/users')
            resp = self.session.get(api_url, timeout=5, verify=False)

            if resp.status_code == 200:
                try:
                    users = resp.json()
                    if users:
                        print(f"[+] Found {len(users)} users via REST API")
                        for user in users[:5]:  # First 5 users
                            print(f"    - {user.get('name', 'Unknown')} (slug: {user.get('slug', 'N/A')})")

                        self.vulnerabilities.append({
                            'type': 'User Enumeration via REST API',
                            'severity': 'MEDIUM',
                            'description': f'WordPress REST API exposes {len(users)} users',
                            'url': api_url,
                            'recommendation': 'Restrict REST API user endpoint',
                            'verification': f"curl {api_url}"
                        })
                except:
                    pass

        except Exception as e:
            print(f"[!] Error checking user enumeration: {e}")

    def generate_report(self):
        """Generate WordPress scan report"""
        report_file = f"{self.output_dir}/wordpress_scan.json"

        report = {
            'url': self.url,
            'wordpress_version': self.wp_version,
            'plugins': self.plugins,
            'themes': self.themes,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] WordPress scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 wordpress_scanner.py <url> [output_dir]")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = WordPressScanner(url, output_dir)
    vulnerabilities = scanner.scan()

    print(f"\n[*] Found {len(vulnerabilities)} WordPress-specific vulnerabilities")
