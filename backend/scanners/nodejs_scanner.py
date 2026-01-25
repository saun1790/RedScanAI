#!/usr/bin/env python3
"""
Node.js/React/JavaScript-Specific Vulnerability Scanner
Detects framework versions, dependencies, and JavaScript-specific vulnerabilities
"""

import requests
import re
import json
from urllib.parse import urljoin
from bs4 import BeautifulSoup

class NodeJSScanner:
    """Node.js and JavaScript framework vulnerability scanner"""

    def __init__(self, url, output_dir):
        # Ensure trailing slash for proper urljoin behavior
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.frameworks = []
        self.node_version = None
        self.npm_packages = []

    def _add_vuln(self, vuln_type: str, severity: str, description: str, 
                  evidence: str = None, confidence: str = 'medium', 
                  source: str = 'nodejs_scanner', **extra):
        """Add vulnerability with evidence and confidence fields"""
        vuln = {
            'type': vuln_type,
            'severity': severity,
            'description': description,
            'evidence': evidence or description,
            'confidence': confidence,
            'source': source,
            **extra
        }
        self.vulnerabilities.append(vuln)

    def scan(self):
        """Main Node.js/JavaScript scanning function"""
        print(f"[*] Starting Node.js/JavaScript-specific scan for {self.url}")

        try:
            # Detect JavaScript frameworks
            self.detect_frameworks()

            # Check for exposed package.json
            self.check_package_json()

            # Check for source maps
            self.check_source_maps()

            # Check for known vulnerable libraries
            self.check_vulnerable_libraries()

            # Check for Next.js specific issues
            self.check_nextjs()

            # Check for React specific issues
            self.check_react()

            # Check for API endpoints
            self.check_api_endpoints()

            # Check for exposed .git
            self.check_git_exposure()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in Node.js/JavaScript scanning: {e}")

        return self.vulnerabilities

    def detect_frameworks(self):
        """Detect JavaScript frameworks and libraries"""
        print("[*] Detecting JavaScript frameworks...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text
            headers = response.headers

            # React detection
            if any(pattern in html for pattern in ['react.', '__REACT', 'reactDOM', '_react']):
                print("[+] React detected")
                self.frameworks.append('React')

                # Try to detect React version
                react_version = self.detect_react_version(html)
                if react_version:
                    print(f"    React version: {react_version}")

            # Next.js detection
            if '__NEXT_DATA__' in html or '_next/' in html:
                print("[+] Next.js detected")
                self.frameworks.append('Next.js')

                # Try to detect Next.js version
                nextjs_version = self.detect_nextjs_version(html)
                if nextjs_version:
                    print(f"    Next.js version: {nextjs_version}")

            # Vue.js detection
            if any(pattern in html for pattern in ['vue.', '__VUE__', 'v-if', 'v-for']):
                print("[+] Vue.js detected")
                self.frameworks.append('Vue.js')

            # Angular detection
            if any(pattern in html for pattern in ['ng-app', 'ng-controller', '__ANGULAR__']):
                print("[+] Angular detected")
                self.frameworks.append('Angular')

            # Express.js detection (from headers)
            if 'X-Powered-By' in headers and 'Express' in headers['X-Powered-By']:
                print("[+] Express.js detected")
                self.frameworks.append('Express.js')

                # Extract Node.js version if available
                if 'Node.js' in headers['X-Powered-By']:
                    version_match = re.search(r'Node\.js/([0-9.]+)', headers['X-Powered-By'])
                    if version_match:
                        self.node_version = version_match.group(1)
                        print(f"    Node.js version: {self.node_version}")

            # jQuery detection
            if 'jquery' in html.lower():
                print("[+] jQuery detected")
                self.frameworks.append('jQuery')

        except Exception as e:
            print(f"[!] Error detecting frameworks: {e}")

    def detect_react_version(self, html):
        """Try to detect React version"""
        try:
            # Look for React version in script sources
            version_match = re.search(r'react[@/]([0-9.]+)', html)
            if version_match:
                return version_match.group(1)

            # Check for React DevTools
            if '__REACT_DEVTOOLS_GLOBAL_HOOK__' in html:
                # Try to find version in inline scripts
                version_match = re.search(r'"version":"([0-9.]+)"', html)
                if version_match:
                    return version_match.group(1)

        except:
            pass
        return None

    def detect_nextjs_version(self, html):
        """Try to detect Next.js version"""
        try:
            # Look for Next.js build ID and version
            version_match = re.search(r'/_next/static/([^/]+)/', html)
            if version_match:
                return f"Build ID: {version_match.group(1)}"

        except:
            pass
        return None

    def check_package_json(self):
        """Check for exposed package.json"""
        print("[*] Checking for exposed package.json...")

        package_paths = [
            '/package.json',
            '/package-lock.json',
            '/yarn.lock',
            '/node_modules/package.json',
        ]

        for path in package_paths:
            try:
                url = urljoin(self.url, path)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200:
                    try:
                        package_data = resp.json()
                        print(f"[!] Found exposed package file: {path}")

                        # Extract dependencies
                        dependencies = package_data.get('dependencies', {})
                        dev_dependencies = package_data.get('devDependencies', {})

                        all_deps = {**dependencies, **dev_dependencies}
                        self.npm_packages = list(all_deps.keys())

                        print(f"    Found {len(self.npm_packages)} dependencies")

                        self._add_vuln(
                            vuln_type='Exposed Package Configuration',
                            severity='MEDIUM',
                            description=f'{path} is publicly accessible, exposing {len(all_deps)} dependencies',
                            evidence=f'HTTP 200 on {url} with {len(all_deps)} packages: {list(all_deps.keys())[:5]}...',
                            confidence='high',
                            source='package.json detection',
                            url=url,
                            recommendation='Restrict access to package files',
                            verification=f"curl {url}"
                        )

                        # Check for vulnerable packages
                        self.check_npm_vulnerabilities(all_deps)

                    except:
                        # Not JSON, but still exposed
                        if 'dependencies' in resp.text or 'devDependencies' in resp.text:
                            self._add_vuln(
                                vuln_type='Exposed Package Configuration',
                                severity='MEDIUM',
                                description=f'{path} is publicly accessible',
                                evidence=f'HTTP {resp.status_code} on {url} contains package keywords',
                                confidence='high',
                                source='package.json detection',
                                url=url,
                                recommendation='Restrict access to package files'
                            )

            except:
                pass

    def check_npm_vulnerabilities(self, dependencies):
        """Check for known vulnerable npm packages using npm audit API"""
        print("[*] Checking for vulnerable npm packages...")
        
        # First try the npm audit API for real-time vulnerability data
        api_results = self._query_npm_audit_api(dependencies)
        
        if api_results:
            print(f"[+] npm audit API returned {len(api_results)} vulnerabilities")
            for vuln in api_results:
                self._add_vuln(**vuln)
            return
        
        # Fallback to hardcoded list if API fails
        print("[!] npm audit API unavailable, using local vulnerability database")
        self._check_npm_vulnerabilities_local(dependencies)
    
    def _query_npm_audit_api(self, dependencies):
        """
        Run npm audit using the npm CLI (more reliable than HTTP API).
        
        Requirements: Node.js 18+ must be installed (already a project dependency).
        
        This creates a temporary package.json, runs `npm audit --json`, and parses results.
        Falls back to local database if npm is not available.
        """
        import tempfile
        import subprocess
        import os
        
        if not dependencies:
            return None
        
        # Check if npm is available
        try:
            result = subprocess.run(['npm', '--version'], capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                print("[!] npm not found, using local vulnerability database")
                return None
            npm_version = result.stdout.strip()
            print(f"[*] Using npm {npm_version} for vulnerability audit")
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            print(f"[!] npm not available: {e}, using local database")
            return None
        
        # Create temporary directory with package.json
        try:
            with tempfile.TemporaryDirectory(prefix='npm_audit_') as tmpdir:
                # Build package.json
                package_json = {
                    "name": "security-audit-target",
                    "version": "1.0.0",
                    "dependencies": {}
                }
                
                # Format dependencies properly
                for pkg, ver in dependencies.items():
                    # Clean version string (remove ^, ~, >=, etc.)
                    clean_ver = str(ver)
                    for prefix in ['^', '~', '>=', '<=', '>', '<', '=']:
                        clean_ver = clean_ver.replace(prefix, '')
                    clean_ver = clean_ver.split(' ')[0]  # Handle ranges
                    
                    if clean_ver and clean_ver[0].isdigit():
                        package_json["dependencies"][pkg] = clean_ver
                
                if not package_json["dependencies"]:
                    print("[!] No valid dependencies to audit")
                    return None
                
                # Write package.json
                import json
                package_path = os.path.join(tmpdir, 'package.json')
                with open(package_path, 'w') as f:
                    json.dump(package_json, f)
                
                # Also create empty package-lock.json to avoid npm install
                lock_path = os.path.join(tmpdir, 'package-lock.json')
                lock_content = {
                    "name": "security-audit-target",
                    "version": "1.0.0",
                    "lockfileVersion": 3,
                    "requires": True,
                    "packages": {
                        "": {
                            "name": "security-audit-target",
                            "version": "1.0.0",
                            "dependencies": package_json["dependencies"]
                        }
                    }
                }
                # Add each dependency as a package
                for pkg, ver in package_json["dependencies"].items():
                    lock_content["packages"][f"node_modules/{pkg}"] = {
                        "version": ver,
                        "resolved": f"https://registry.npmjs.org/{pkg}/-/{pkg}-{ver}.tgz"
                    }
                
                with open(lock_path, 'w') as f:
                    json.dump(lock_content, f)
                
                # Run npm audit
                print(f"[*] Running npm audit on {len(package_json['dependencies'])} dependencies...")
                result = subprocess.run(
                    ['npm', 'audit', '--json'],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    cwd=tmpdir
                )
                
                # npm audit returns non-zero if vulnerabilities found, so don't check returncode
                if not result.stdout:
                    print("[!] npm audit returned no output")
                    return None
                
                # Parse JSON output
                try:
                    audit_data = json.loads(result.stdout)
                except json.JSONDecodeError as e:
                    print(f"[!] Failed to parse npm audit output: {e}")
                    return None
                
                vulnerabilities = []
                
                # npm audit v7+ format (npm 7+)
                if 'vulnerabilities' in audit_data:
                    for pkg_name, vuln_info in audit_data.get('vulnerabilities', {}).items():
                        severity = vuln_info.get('severity', 'unknown').upper()
                        if severity == 'MODERATE':
                            severity = 'MEDIUM'
                        
                        # Get CVE from via array
                        cves = []
                        for via in vuln_info.get('via', []):
                            if isinstance(via, dict):
                                cves.extend(via.get('cve', []) if isinstance(via.get('cve'), list) else [via.get('cve', 'N/A')])
                        
                        vulnerabilities.append({
                            'vuln_type': 'Vulnerable NPM Package',
                            'severity': severity,
                            'description': f"{pkg_name}@{vuln_info.get('range', 'unknown')}: {vuln_info.get('title', 'Vulnerability detected')}",
                            'evidence': f"npm audit found {vuln_info.get('severity')} severity issue",
                            'confidence': 'high',
                            'source': 'npm audit (CLI)',
                            'recommendation': vuln_info.get('fixAvailable', {}).get('name', f'Update {pkg_name}') if isinstance(vuln_info.get('fixAvailable'), dict) else f'Update {pkg_name}',
                            'cve': ', '.join(filter(None, cves)) or 'N/A',
                            'url': ''
                        })
                
                # npm audit v6 format (older npm)
                elif 'advisories' in audit_data:
                    for advisory_id, advisory in audit_data.get('advisories', {}).items():
                        severity = advisory.get('severity', 'unknown').upper()
                        if severity == 'MODERATE':
                            severity = 'MEDIUM'
                        
                        vulnerabilities.append({
                            'vuln_type': 'Vulnerable NPM Package',
                            'severity': severity,
                            'description': f"{advisory.get('module_name', 'unknown')}@{advisory.get('vulnerable_versions', 'unknown')}: {advisory.get('title', 'Unknown vulnerability')}",
                            'evidence': f"Advisory ID: {advisory_id}",
                            'confidence': 'high',
                            'source': 'npm audit (CLI)',
                            'recommendation': advisory.get('recommendation', f"Update {advisory.get('module_name')}"),
                            'cve': ', '.join(advisory.get('cves', ['N/A'])),
                            'url': advisory.get('url', '')
                        })
                
                if vulnerabilities:
                    print(f"[+] npm audit found {len(vulnerabilities)} vulnerabilities")
                else:
                    print("[*] npm audit found no vulnerabilities")
                
                return vulnerabilities if vulnerabilities else None
                
        except subprocess.TimeoutExpired:
            print("[!] npm audit timed out after 60s")
            return None
        except Exception as e:
            print(f"[!] npm audit failed: {e}")
            return None
    
    def _check_npm_vulnerabilities_local(self, dependencies):
        """Fallback: Check against local known vulnerable packages database"""

        # Known vulnerable packages (examples - in production, query npm audit API)
        vulnerable_packages = {
            'lodash': {
                'versions': ['< 4.17.21'],
                'cve': 'CVE-2021-23337 - Command Injection',
                'severity': 'HIGH'
            },
            'axios': {
                'versions': ['< 0.21.1'],
                'cve': 'CVE-2020-28168 - SSRF',
                'severity': 'MEDIUM'
            },
            'express': {
                'versions': ['< 4.17.3'],
                'cve': 'CVE-2022-24999 - Open Redirect',
                'severity': 'MEDIUM'
            },
            'moment': {
                'versions': ['< 2.29.4'],
                'cve': 'CVE-2022-31129 - ReDoS',
                'severity': 'HIGH'
            },
            'node-fetch': {
                'versions': ['< 2.6.7'],
                'cve': 'CVE-2022-0235 - Exposure of Sensitive Information',
                'severity': 'HIGH'
            },
            'minimist': {
                'versions': ['< 1.2.6'],
                'cve': 'CVE-2021-44906 - Prototype Pollution',
                'severity': 'CRITICAL'
            },
            'jquery': {
                'versions': ['< 3.5.0'],
                'cve': 'CVE-2020-11023 - XSS',
                'severity': 'MEDIUM'
            },
            # Added more common vulnerable packages
            'jsonwebtoken': {
                'versions': ['< 9.0.0'],
                'cve': 'CVE-2022-23529 - Insecure Default',
                'severity': 'HIGH'
            },
            'qs': {
                'versions': ['< 6.10.3'],
                'cve': 'CVE-2022-24999 - Prototype Pollution',
                'severity': 'HIGH'
            },
            'marked': {
                'versions': ['< 4.0.10'],
                'cve': 'CVE-2022-21680 - ReDoS',
                'severity': 'HIGH'
            },
            'glob-parent': {
                'versions': ['< 5.1.2'],
                'cve': 'CVE-2020-28469 - ReDoS',
                'severity': 'HIGH'
            },
            'semver': {
                'versions': ['< 7.5.2'],
                'cve': 'CVE-2022-25883 - ReDoS',
                'severity': 'MEDIUM'
            },
            'word-wrap': {
                'versions': ['< 1.2.4'],
                'cve': 'CVE-2023-26115 - ReDoS',
                'severity': 'MEDIUM'
            },
            'elliptic': {
                'versions': ['< 6.5.4'],
                'cve': 'CVE-2020-28498 - Cryptographic Issues',
                'severity': 'HIGH'
            }
        }

        for package, version in dependencies.items():
            if package in vulnerable_packages:
                vuln_info = vulnerable_packages[package]

                self._add_vuln(
                    vuln_type='Vulnerable NPM Package',
                    severity=vuln_info['severity'],
                    description=f'Potentially vulnerable package: {package}@{version}',
                    evidence=f'Found in package.json: {package}@{version}',
                    confidence='medium',
                    source='npm vulnerability check',
                    recommendation=f'Update {package} to latest version',
                    cve=vuln_info['cve']
                )

    def check_source_maps(self):
        """Check for exposed source maps"""
        print("[*] Checking for source maps...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Find JavaScript files
            script_pattern = r'<script[^>]+src=["\'](.*?)["\']'
            scripts = re.findall(script_pattern, html)

            for script_src in scripts[:10]:  # Check first 10 scripts
                # Make absolute URL
                script_url = urljoin(self.url, script_src)

                # Check if source map exists
                map_url = script_url + '.map'
                try:
                    resp = self.session.head(map_url, timeout=3, verify=False)
                    if resp.status_code == 200:
                        print(f"[+] Found source map: {map_url}")

                        self._add_vuln(
                            vuln_type='Exposed Source Map',
                            severity='LOW',
                            description=f'Source map exposed for {script_src}',
                            evidence=f'HTTP 200 HEAD {map_url}',
                            confidence='high',
                            source='source map detection',
                            url=map_url,
                            recommendation='Disable source maps in production builds',
                            verification=f"curl -I {map_url}"
                        )
                except:
                    pass

            # Check for inline source maps
            if 'sourceMappingURL' in html:
                print("[+] Inline source maps detected")

                self._add_vuln(
                    vuln_type='Exposed Source Map',
                    severity='LOW',
                    description='Inline source maps present in production',
                    evidence='Found sourceMappingURL in HTML response',
                    confidence='high',
                    source='source map detection',
                    recommendation='Disable source maps in production webpack/vite config'
                )

        except Exception as e:
            print(f"[!] Error checking source maps: {e}")

    def check_vulnerable_libraries(self):
        """Check for known vulnerable JavaScript libraries"""
        print("[*] Checking for vulnerable JavaScript libraries...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Check for old jQuery versions
            jquery_match = re.search(r'jquery[/-]([0-9.]+)', html, re.IGNORECASE)
            if jquery_match:
                version = jquery_match.group(1)
                if version.startswith('1.') or version.startswith('2.'):
                    self._add_vuln(
                        vuln_type='Outdated JavaScript Library',
                        severity='MEDIUM',
                        description=f'jQuery {version} has known XSS vulnerabilities',
                        evidence=f'Regex match: jquery/{version} in page source',
                        confidence='high',
                        source='library version detection',
                        recommendation='Update to jQuery 3.5.0 or higher',
                        cve='CVE-2020-11022, CVE-2020-11023'
                    )

            # Check for old Bootstrap versions
            bootstrap_match = re.search(r'bootstrap[/-]([0-9.]+)', html, re.IGNORECASE)
            if bootstrap_match:
                version = bootstrap_match.group(1)
                if version.startswith('3.') or version.startswith('2.'):
                    self._add_vuln(
                        vuln_type='Outdated JavaScript Library',
                        severity='LOW',
                        description=f'Bootstrap {version} is outdated',
                        evidence=f'Regex match: bootstrap/{version} in page source',
                        confidence='high',
                        source='library version detection',
                        recommendation='Update to Bootstrap 5.x'
                    )

        except Exception as e:
            print(f"[!] Error checking vulnerable libraries: {e}")

    def check_nextjs(self):
        """Check for Next.js specific vulnerabilities"""
        if 'Next.js' not in self.frameworks:
            return

        print("[*] Checking Next.js specific issues...")

        try:
            # Check for exposed API routes
            api_routes = [
                '/api/auth',
                '/api/users',
                '/api/config',
                '/api/env',
            ]

            for route in api_routes:
                try:
                    url = urljoin(self.url, route)
                    resp = self.session.get(url, timeout=5, verify=False)

                    if resp.status_code == 200:
                        print(f"[+] Found API route: {route}")

                        # Check if it returns sensitive data
                        if any(keyword in resp.text.lower() for keyword in ['password', 'secret', 'key', 'token']):
                            self._add_vuln(
                                vuln_type='Exposed Next.js API Route',
                                severity='HIGH',
                                description=f'API route {route} may expose sensitive data',
                                evidence=f'HTTP 200 on {url} with sensitive keywords in response',
                                confidence='medium',
                                source='nextjs api detection',
                                url=url,
                                recommendation='Add authentication to API routes',
                                verification=f"curl {url}"
                            )

                except:
                    pass

            # Check for .next directory exposure
            next_url = urljoin(self.url, '/.next/')
            resp = self.session.get(next_url, timeout=5, verify=False)
            if resp.status_code == 200:
                self._add_vuln(
                    vuln_type='Exposed Build Directory',
                    severity='MEDIUM',
                    description='.next build directory is publicly accessible',
                    evidence=f'HTTP 200 on {next_url}',
                    confidence='high',
                    source='nextjs build directory detection',
                    url=next_url,
                    recommendation='Restrict access to .next directory'
                )

        except Exception as e:
            print(f"[!] Error checking Next.js issues: {e}")

    def check_react(self):
        """Check for React specific vulnerabilities"""
        if 'React' not in self.frameworks:
            return

        print("[*] Checking React specific issues...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text

            # Check if React DevTools is enabled
            if '__REACT_DEVTOOLS_GLOBAL_HOOK__' in html:
                print("[+] React DevTools detected (development mode)")

                self._add_vuln(
                    vuln_type='React Development Mode',
                    severity='LOW',
                    description='React DevTools hook present - app may be in development mode',
                    evidence='Found __REACT_DEVTOOLS_GLOBAL_HOOK__ in page source',
                    confidence='medium',
                    source='react devtools detection',
                    recommendation='Build app in production mode'
                )

            # Check for dangerouslySetInnerHTML usage
            if 'dangerouslySetInnerHTML' in html:
                self._add_vuln(
                    vuln_type='Potential XSS',
                    severity='MEDIUM',
                    description='dangerouslySetInnerHTML detected - potential XSS risk',
                    evidence='Found dangerouslySetInnerHTML in page source',
                    confidence='low',
                    source='react xss pattern detection',
                    recommendation='Ensure all content is properly sanitized'
                )

        except Exception as e:
            print(f"[!] Error checking React issues: {e}")

    def check_api_endpoints(self):
        """Check for common API endpoints"""
        print("[*] Checking for API endpoints...")

        api_endpoints = [
            '/api/v1/',
            '/api/v2/',
            '/graphql',
            '/api/graphql',
            '/api/health',
            '/api/status',
            '/api/',
        ]

        for endpoint in api_endpoints:
            try:
                url = urljoin(self.url, endpoint)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code in [200, 404]:  # 404 can still reveal API structure
                    print(f"[+] Found API endpoint: {endpoint}")

                    # Check for GraphQL introspection
                    if 'graphql' in endpoint.lower():
                        self.check_graphql_introspection(url)

            except:
                pass

    def check_graphql_introspection(self, url):
        """Check if GraphQL introspection is enabled"""
        try:
            introspection_query = {
                "query": "{ __schema { types { name } } }"
            }

            resp = self.session.post(url,
                                    json=introspection_query,
                                    timeout=5,
                                    verify=False)

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    if 'data' in data and '__schema' in data['data']:
                        print("[!] GraphQL introspection is enabled")

                        self._add_vuln(
                            vuln_type='GraphQL Introspection Enabled',
                            severity='MEDIUM',
                            description='GraphQL introspection is enabled, exposing schema',
                            evidence=f'POST {url} returned __schema data',
                            confidence='high',
                            source='graphql introspection check',
                            url=url,
                            recommendation='Disable introspection in production',
                            verification=f"curl -X POST {url} -H 'Content-Type: application/json' -d '{{\"query\":\"{{ __schema {{ types {{ name }} }} }}\"}}')"
                        )
                except:
                    pass

        except Exception as e:
            print(f"[!] Error checking GraphQL: {e}")

    def check_git_exposure(self):
        """Check for exposed .git directory"""
        print("[*] Checking for .git exposure...")

        git_files = [
            '/.git/config',
            '/.git/HEAD',
            '/.git/index',
        ]

        for git_file in git_files:
            try:
                url = urljoin(self.url, git_file)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200:
                    content = resp.text.lower()
                    
                    # Validate it's actually a .git file and not HTML/SPA fallback
                    # Check for common HTML patterns that indicate SPA fallback
                    is_html = any([
                        '<html' in content,
                        '<!doctype html>' in content,
                        '<head>' in content,
                        '<body>' in content,
                        '<script' in content and '<app-root>' in content,  # Angular
                        '<div id="root">' in content,  # React
                        '<div id="app">' in content,   # Vue
                    ])
                    
                    if is_html:
                        print(f"[*] {git_file} returns HTML (SPA fallback) - not vulnerable")
                        continue
                    
                    # Verify content looks like actual .git file
                    is_git_file = False
                    if git_file.endswith('/config'):
                        # .git/config contains [core], [remote], [branch] sections
                        is_git_file = '[core]' in content or '[remote' in content
                    elif git_file.endswith('/HEAD'):
                        # .git/HEAD contains "ref: refs/heads/..."
                        is_git_file = 'ref: refs/heads/' in content
                    elif git_file.endswith('/index'):
                        # .git/index is binary, starts with 'DIRC'
                        is_git_file = resp.content[:4] == b'DIRC'
                    
                    if is_git_file:
                        print(f"[!] CRITICAL: Found exposed .git file: {git_file}")
                        
                        self._add_vuln(
                            vuln_type='Exposed Git Repository',
                            severity='CRITICAL',
                            description=f'.git directory is exposed - source code can be downloaded',
                            evidence=f'HTTP 200 on {url}, valid .git file content detected, content length: {len(resp.content)} bytes',
                            confidence='high',
                            source='git exposure detection',
                            url=url,
                            recommendation='Remove .git directory or restrict access immediately',
                            verification=f"curl {url}"
                        )
                        break  # No need to check others
                    else:
                        print(f"[*] {git_file} returns 200 but content doesn't match .git format - likely false positive")

            except Exception as e:
                print(f"[*] Error checking {git_file}: {e}")
                pass

    def generate_report(self):
        """Generate Node.js/JavaScript scan report"""
        report_file = f"{self.output_dir}/nodejs_scan.json"

        report = {
            'url': self.url,
            'frameworks': self.frameworks,
            'node_version': self.node_version,
            'npm_packages': self.npm_packages,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Node.js/JavaScript scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 nodejs_scanner.py <url> [output_dir]")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = NodeJSScanner(url, output_dir)
    vulnerabilities = scanner.scan()

    print(f"\n[*] Found {len(vulnerabilities)} Node.js/JavaScript-specific vulnerabilities")
