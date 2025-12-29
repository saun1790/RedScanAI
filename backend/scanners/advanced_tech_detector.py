#!/usr/bin/env python3
"""
Advanced Technology Detection & Fingerprinting
Detects: WordPress, Laravel, React, Node.js, PHP, frameworks, libraries, versions
"""

import requests
import re
import json
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import hashlib

class TechDetector:
    """Advanced technology detection similar to Wappalyzer"""

    def __init__(self, url):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.technologies = {
            'cms': [],
            'frameworks': [],
            'languages': [],
            'servers': [],
            'libraries': [],
            'databases': []
        }
        self.vulnerabilities = []

    def detect_all(self):
        """Main detection function"""
        print(f"[*] Detecting technologies for {self.url}")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text
            headers = dict(response.headers)

            # Detect from headers
            self.detect_from_headers(headers)

            # Detect from HTML content
            self.detect_from_html(html)

            # Detect CMS
            self.detect_cms(html, headers)

            # Detect JavaScript frameworks
            self.detect_js_frameworks(html)

            # Detect server-side frameworks
            self.detect_server_frameworks(html, headers)

            # Detect databases
            self.detect_databases(html, headers)

            # Detect versions
            self.detect_versions(html, headers)

            # Check for known vulnerabilities
            self.check_vulnerabilities()

        except Exception as e:
            print(f"[!] Error detecting technologies: {e}")

        return self.technologies, self.vulnerabilities

    def detect_from_headers(self, headers):
        """Detect from HTTP headers"""
        # Server detection
        if 'Server' in headers:
            server = headers['Server']
            self.technologies['servers'].append({
                'name': server,
                'confidence': 'high',
                'source': 'Server header'
            })

            # Parse server version
            if 'nginx' in server.lower():
                version = re.search(r'nginx/([\d.]+)', server)
                if version:
                    self.technologies['servers'].append({
                        'name': 'Nginx',
                        'version': version.group(1),
                        'confidence': 'high'
                    })
            elif 'apache' in server.lower():
                version = re.search(r'Apache/([\d.]+)', server)
                if version:
                    self.technologies['servers'].append({
                        'name': 'Apache',
                        'version': version.group(1),
                        'confidence': 'high'
                    })

        # X-Powered-By detection
        if 'X-Powered-By' in headers:
            powered_by = headers['X-Powered-By']

            if 'PHP' in powered_by:
                version = re.search(r'PHP/([\d.]+)', powered_by)
                self.technologies['languages'].append({
                    'name': 'PHP',
                    'version': version.group(1) if version else 'unknown',
                    'confidence': 'high',
                    'source': 'X-Powered-By header'
                })

            if 'Express' in powered_by:
                self.technologies['frameworks'].append({
                    'name': 'Express.js',
                    'confidence': 'high',
                    'source': 'X-Powered-By header'
                })
                self.technologies['languages'].append({
                    'name': 'Node.js',
                    'confidence': 'high'
                })

        # Framework-specific headers
        framework_headers = {
            'X-Drupal-Cache': 'Drupal',
            'X-Drupal-Dynamic-Cache': 'Drupal',
            'X-Generator': lambda v: v,
            'X-Powered-CMS': lambda v: v,
            'X-Shopify-Stage': 'Shopify',
            'X-Magento-Cache-Control': 'Magento',
        }

        for header, framework in framework_headers.items():
            if header in headers:
                fw_name = framework(headers[header]) if callable(framework) else framework
                self.technologies['cms'].append({
                    'name': fw_name,
                    'confidence': 'high',
                    'source': f'{header} header'
                })

    def detect_from_html(self, html):
        """Detect from HTML meta tags and content"""
        soup = BeautifulSoup(html, 'html.parser')

        # Meta generator tag
        generator = soup.find('meta', {'name': 'generator'})
        if generator and generator.get('content'):
            content = generator['content']

            # WordPress
            if 'WordPress' in content:
                version = re.search(r'WordPress ([\d.]+)', content)
                self.technologies['cms'].append({
                    'name': 'WordPress',
                    'version': version.group(1) if version else 'unknown',
                    'confidence': 'high',
                    'source': 'meta generator'
                })

            # Joomla
            elif 'Joomla' in content:
                version = re.search(r'Joomla! ([\d.]+)', content)
                self.technologies['cms'].append({
                    'name': 'Joomla',
                    'version': version.group(1) if version else 'unknown',
                    'confidence': 'high'
                })

            # Drupal
            elif 'Drupal' in content:
                version = re.search(r'Drupal ([\d.]+)', content)
                self.technologies['cms'].append({
                    'name': 'Drupal',
                    'version': version.group(1) if version else 'unknown',
                    'confidence': 'high'
                })

    def detect_cms(self, html, headers):
        """Detect CMS by fingerprinting"""

        # WordPress detection
        wordpress_signs = [
            '/wp-content/',
            '/wp-includes/',
            '/wp-json/',
            'wp-embed.min.js',
            'wordpress',
        ]

        if any(sign in html.lower() for sign in wordpress_signs):
            if not any(tech.get('name') == 'WordPress' for tech in self.technologies['cms']):
                self.technologies['cms'].append({
                    'name': 'WordPress',
                    'confidence': 'high',
                    'source': 'content fingerprinting'
                })

        # Laravel detection
        laravel_signs = [
            'laravel_session',
            'XSRF-TOKEN',
            '/vendor/laravel',
        ]

        if any(sign in html.lower() for sign in laravel_signs):
            self.technologies['frameworks'].append({
                'name': 'Laravel',
                'confidence': 'high',
                'source': 'content fingerprinting'
            })
            self.technologies['languages'].append({
                'name': 'PHP',
                'confidence': 'high'
            })

        # Django detection
        if 'csrfmiddlewaretoken' in html.lower() or 'django' in html.lower():
            self.technologies['frameworks'].append({
                'name': 'Django',
                'confidence': 'high'
            })
            self.technologies['languages'].append({
                'name': 'Python',
                'confidence': 'high'
            })

        # Check for common CMS paths
        cms_paths = {
            '/wp-admin/': 'WordPress',
            '/administrator/': 'Joomla',
            '/admin/': 'Generic Admin',
            '/ghost/': 'Ghost',
        }

        for path, cms in cms_paths.items():
            try:
                resp = self.session.head(urljoin(self.url, path), timeout=5)
                if resp.status_code in [200, 301, 302, 403]:
                    if not any(tech.get('name') == cms for tech in self.technologies['cms']):
                        self.technologies['cms'].append({
                            'name': cms,
                            'confidence': 'medium',
                            'source': f'admin path {path}'
                        })
            except:
                pass

    def detect_js_frameworks(self, html):
        """Detect JavaScript frameworks"""

        frameworks = {
            'React': [r'react\.', r'_react', r'reactdom', r'__REACT'],
            'Vue.js': [r'vue\.js', r'vue\.min\.js', r'__VUE__'],
            'Angular': [r'angular\.', r'ng-', r'__ANGULAR__'],
            'jQuery': [r'jquery', r'\$\.'],
            'Next.js': [r'_next/', r'__NEXT_DATA__'],
            'Nuxt.js': [r'__NUXT__'],
            'Svelte': [r'svelte'],
        }

        for framework, patterns in frameworks.items():
            for pattern in patterns:
                if re.search(pattern, html, re.IGNORECASE):
                    if not any(tech.get('name') == framework for tech in self.technologies['frameworks']):
                        self.technologies['frameworks'].append({
                            'name': framework,
                            'confidence': 'high',
                            'source': 'JavaScript detection'
                        })
                    break

        # Detect bundlers
        if 'webpack' in html.lower():
            self.technologies['libraries'].append({
                'name': 'Webpack',
                'confidence': 'high'
            })

        # Check for source maps (potential info leak)
        if '.map' in html and 'sourceMappingURL' in html:
            self.vulnerabilities.append({
                'type': 'Information Disclosure',
                'severity': 'LOW',
                'description': 'Source maps exposed (may leak source code)',
                'recommendation': 'Disable source maps in production'
            })

    def detect_server_frameworks(self, html, headers):
        """Detect server-side frameworks"""

        # ASP.NET detection
        if 'X-AspNet-Version' in headers or '__VIEWSTATE' in html:
            version = headers.get('X-AspNet-Version', 'unknown')
            self.technologies['frameworks'].append({
                'name': 'ASP.NET',
                'version': version,
                'confidence': 'high'
            })

        # Ruby on Rails detection
        if 'X-Runtime' in headers or 'rails' in html.lower():
            self.technologies['frameworks'].append({
                'name': 'Ruby on Rails',
                'confidence': 'high'
            })
            self.technologies['languages'].append({
                'name': 'Ruby',
                'confidence': 'high'
            })

        # Spring Boot detection
        if 'X-Application-Context' in headers or 'spring' in html.lower():
            self.technologies['frameworks'].append({
                'name': 'Spring Boot',
                'confidence': 'medium'
            })
            self.technologies['languages'].append({
                'name': 'Java',
                'confidence': 'medium'
            })

    def detect_databases(self, html, headers):
        """Detect database technologies"""

        # From error messages (security issue!)
        db_errors = {
            'mysql': ['mysql_', 'SQL syntax.*MySQL', 'MySQLSyntaxErrorException'],
            'postgresql': ['postgresql', 'pg_query', 'PSQLException'],
            'mongodb': ['mongodb', 'MongoError'],
            'mssql': ['Microsoft SQL Server', 'MSSQL', 'SqlException'],
            'oracle': ['ORA-', 'Oracle Database'],
        }

        for db, patterns in db_errors.items():
            for pattern in patterns:
                if re.search(pattern, html, re.IGNORECASE):
                    self.technologies['databases'].append({
                        'name': db.upper(),
                        'confidence': 'high',
                        'source': 'error message (SECURITY ISSUE!)'
                    })

                    self.vulnerabilities.append({
                        'type': 'Information Disclosure',
                        'severity': 'MEDIUM',
                        'description': f'Database error messages exposed ({db})',
                        'recommendation': 'Disable detailed error messages in production'
                    })
                    break

    def detect_versions(self, html, headers):
        """Detect specific versions of technologies"""

        # WordPress version from various sources
        wp_version_patterns = [
            r'wp-includes/js/.*ver=([\d.]+)',
            r'WordPress ([\d.]+)',
            r'/wp-content/.*ver=([\d.]+)',
        ]

        for pattern in wp_version_patterns:
            match = re.search(pattern, html)
            if match:
                version = match.group(1)
                for tech in self.technologies['cms']:
                    if tech.get('name') == 'WordPress' and 'version' not in tech:
                        tech['version'] = version
                break

    def check_vulnerabilities(self):
        """Check for known vulnerabilities based on detected versions"""

        # Check PHP versions
        for tech in self.technologies['languages']:
            if tech.get('name') == 'PHP' and 'version' in tech:
                version = tech['version']

                # PHP < 7.4 is EOL
                if version.startswith('5.') or version.startswith('7.0') or version.startswith('7.1') or version.startswith('7.2') or version.startswith('7.3'):
                    self.vulnerabilities.append({
                        'type': 'Outdated Software',
                        'severity': 'HIGH',
                        'description': f'PHP {version} is End-of-Life and unsupported',
                        'recommendation': 'Upgrade to PHP 8.1 or higher',
                        'cve': 'Multiple CVEs exist for old PHP versions'
                    })

        # Check WordPress versions
        for tech in self.technologies['cms']:
            if tech.get('name') == 'WordPress' and 'version' in tech:
                version = tech['version']
                # Latest WP version (as of 2025) is 6.x
                if version.startswith('4.') or version.startswith('5.'):
                    self.vulnerabilities.append({
                        'type': 'Outdated CMS',
                        'severity': 'CRITICAL',
                        'description': f'WordPress {version} is outdated and vulnerable',
                        'recommendation': 'Update to WordPress 6.x immediately',
                        'cve': 'Multiple CVEs - check https://wpvulndb.com'
                    })

    def generate_report(self):
        """Generate detection report"""
        report = {
            'url': self.url,
            'technologies': self.technologies,
            'vulnerabilities': self.vulnerabilities,
            'summary': {
                'cms_count': len(self.technologies['cms']),
                'frameworks_count': len(self.technologies['frameworks']),
                'languages_count': len(self.technologies['languages']),
                'vulnerability_count': len(self.vulnerabilities)
            }
        }

        return report

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 advanced_tech_detector.py <url>")
        sys.exit(1)

    url = sys.argv[1]
    if not url.startswith('http'):
        url = f'https://{url}'

    detector = TechDetector(url)
    technologies, vulnerabilities = detector.detect_all()

    print("\n" + "="*70)
    print("DETECTED TECHNOLOGIES")
    print("="*70)

    for category, techs in technologies.items():
        if techs:
            print(f"\n{category.upper()}:")
            for tech in techs:
                version = f" v{tech['version']}" if 'version' in tech else ""
                confidence = tech.get('confidence', 'unknown')
                print(f"  - {tech['name']}{version} (confidence: {confidence})")

    if vulnerabilities:
        print("\n" + "="*70)
        print("VULNERABILITIES FROM DETECTION")
        print("="*70)
        for vuln in vulnerabilities:
            print(f"\n[{vuln['severity']}] {vuln['type']}")
            print(f"  Description: {vuln['description']}")
            print(f"  Recommendation: {vuln['recommendation']}")
