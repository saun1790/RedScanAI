#!/usr/bin/env python3
"""
Laravel & PHP-Specific Vulnerability Scanner
Detects Laravel version, PHP misconfigurations, and framework-specific vulnerabilities
"""

import requests
import re
import json
from urllib.parse import urljoin

class LaravelScanner:
    """Laravel and PHP vulnerability scanner"""

    def __init__(self, url, output_dir, php_version=None):
        # Ensure trailing slash for proper urljoin behavior
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.php_version = php_version
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.laravel_version = None
        self.debug_mode = False

    def scan(self):
        """Main Laravel/PHP scanning function"""
        print(f"[*] Starting Laravel/PHP-specific scan for {self.url}")

        try:
            # Detect Laravel version
            self.detect_laravel_version()
            # Check Laravel directory exposure (improved)
            self.check_laravel_directory_exposure()
            # Check for debug mode
            self.check_debug_mode()

            # Check for .env exposure
            self.check_env_exposure()

            # Check Laravel-specific paths
            self.check_laravel_paths()

            # Check for known Laravel vulnerabilities
            self.check_laravel_vulnerabilities()

            # Check PHP-specific issues
            self.check_php_vulnerabilities()

            # Check for exposed logs
            self.check_logs()

            # Check session security
            self.check_session_security()

            # === NEW v6.0 DEEP SCANS ===
            
            # Check storage directory permissions (replaced by check_laravel_directory_exposure)
            # self.scan_storage_permissions() - DISABLED: was causing false positives

            # Check debug/admin endpoints
            self.scan_debug_endpoints()

            # Check exposed config files
            self.scan_exposed_configs()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in Laravel/PHP scanning: {e}")

        return self.vulnerabilities

    def detect_laravel_version(self):
        """Detect Laravel version from various sources"""
        print("[*] Detecting Laravel version...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text
            headers = response.headers

            # Check cookies for laravel_session
            if 'laravel_session' in response.cookies:
                print("[+] Laravel detected (laravel_session cookie present)")

            # Check for X-Powered-By header
            if 'X-Powered-By' in headers:
                powered_by = headers['X-Powered-By']
                if 'Laravel' in powered_by:
                    version_match = re.search(r'Laravel/([0-9.]+)', powered_by)
                    if version_match:
                        self.laravel_version = version_match.group(1)
                        print(f"[+] Laravel version: {self.laravel_version}")

            # Try to access /vendor/laravel/framework/composer.json
            composer_url = urljoin(self.url, '/vendor/laravel/framework/composer.json')
            resp = self.session.get(composer_url, timeout=5, verify=False)
            if resp.status_code == 200:
                content = resp.text.lower()
                
                # Validate it's not HTML/SPA fallback
                is_html = any([
                    '<html' in content,
                    '<!doctype html>' in content,
                    '<app-root>' in content,
                    '<div id="root">' in content,
                    '<div id="app">' in content,
                ])
                
                if not is_html:
                    try:
                        composer_data = resp.json()
                        version = composer_data.get('version', 'unknown')
                        self.laravel_version = version
                        print(f"[+] Laravel version from composer.json: {version}")

                        self.vulnerabilities.append({
                            'type': 'Information Disclosure',
                            'severity': 'MEDIUM',
                            'description': 'composer.json is publicly accessible',
                            'url': composer_url,
                            'recommendation': 'Restrict access to /vendor directory',
                            'confidence': 0.95
                        })
                    except:
                        pass

        except Exception as e:
            print(f"[!] Error detecting Laravel version: {e}")

    def check_debug_mode(self):
        """Check if Laravel debug mode is enabled"""
        print("[*] Checking for debug mode...")

        try:
            # Trigger an error by accessing invalid route
            test_url = urljoin(self.url, '/this-route-should-not-exist-12345')
            resp = self.session.get(test_url, timeout=5, verify=False)

            if resp.status_code == 404:
                html = resp.text

                # Check for Laravel debug page indicators
                debug_indicators = [
                    'Whoops, looks like something went wrong',
                    'Ignition',
                    'Laravel\\',
                    'vendor/laravel',
                    'APP_DEBUG',
                    'DebugBar'
                ]

                if any(indicator in html for indicator in debug_indicators):
                    self.debug_mode = True
                    print("[!] CRITICAL: Laravel debug mode is ENABLED")

                    # Extract sensitive info from debug page
                    sensitive_info = []

                    # Check for database credentials
                    if 'DB_DATABASE' in html or 'DB_PASSWORD' in html:
                        sensitive_info.append('Database credentials visible')

                    # Check for APP_KEY
                    if 'APP_KEY' in html:
                        sensitive_info.append('APP_KEY visible')

                    # Check for file paths
                    if '/var/www' in html or '/home/' in html:
                        sensitive_info.append('Server file paths exposed')

                    self.vulnerabilities.append({
                        'type': 'Debug Mode Enabled',
                        'severity': 'CRITICAL',
                        'description': f'Laravel debug mode is enabled, exposing: {", ".join(sensitive_info)}',
                        'url': test_url,
                        'recommendation': 'Set APP_DEBUG=false in .env file',
                        'verification': f"curl {test_url}"
                    })

        except Exception as e:
            print(f"[!] Error checking debug mode: {e}")

    def check_laravel_directory_exposure(self):
        """Check for exposed Laravel directories with better validation"""
        print("[*] Checking Laravel directory exposure...")

        laravel_dirs = {
            '/storage/': 'Storage directory',
            '/storage/app/': 'Storage app directory',
            '/storage/logs/': 'Storage logs directory', 
            '/storage/framework/sessions/': 'Session files',
            '/storage/framework/cache/': 'Cache directory',
            '/bootstrap/cache/': 'Bootstrap cache'
        }

        for directory, description in laravel_dirs.items():
            try:
                url = urljoin(self.url, directory)
                resp = self.session.get(url, timeout=5, verify=False, allow_redirects=False)

                # Solo considerar 200 OK como exposición real
                if resp.status_code != 200:
                    continue

                # Verificar si realmente es un directory listing o contenido Laravel
                content = resp.text.lower()
                
                # Indicadores de directory listing verdadero
                directory_indicators = [
                    'index of /', 'parent directory', '[dir]', 'directory listing',
                    '<pre>', 'last modified', 'apache/', 'nginx/'
                ]
                
                # Indicadores de archivos Laravel/PHP reales
                laravel_indicators = [
                    '.log', '.php', '.blade.php', 'laravel', 'artisan',
                    'session_', 'cache_', 'config_'
                ]
                
                is_directory_listing = any(indicator in content for indicator in directory_indicators)
                has_laravel_files = any(indicator in content for indicator in laravel_indicators)
                
                # Solo reportar si hay evidencia real de exposición
                if is_directory_listing or (has_laravel_files and len(content) > 100):
                    print(f"[+] Exposed Laravel directory: {directory}")
                    
                    severity = 'CRITICAL' if 'session' in directory.lower() else 'HIGH'
                    
                    self.vulnerabilities.append({
                        'type': 'Exposed Storage Directory',
                        'severity': severity,
                        'description': f'{description} is publicly accessible with directory listing or files: {directory}',
                        'url': url,
                        'recommendation': 'Configure web server to block access to storage/ directories',
                        'verification': f"curl -I {url}",
                        'evidence': content[:200] + '...' if len(content) > 200 else content
                    })
                
            except Exception as e:
                pass  # Skip network errors
        """Check for exposed .env file"""
        print("[*] Checking for .env exposure...")

        env_paths = [
            '.env',
            '.env.backup',
            '.env.old',
            '.env.save',
            '.env.example',
            '.env.dev',
            '.env.production',
            '.env.local',
            'env',
        ]

        for env_file in env_paths:
            try:
                url = urljoin(self.url, env_file)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200:
                    content = resp.text
                    content_lower = content.lower()
                    
                    # Validate it's not HTML/SPA fallback
                    is_html = any([
                        '<html' in content_lower,
                        '<!doctype html>' in content_lower,
                        '<head>' in content_lower,
                        '<app-root>' in content_lower,
                        '<div id="root">' in content_lower,
                    ])
                    
                    if is_html:
                        print(f"[*] {env_file} returns HTML (SPA fallback) - not a real .env file")
                        continue

                    # Check if it looks like a real .env file
                    if any(key in content for key in ['APP_KEY', 'DB_PASSWORD', 'DB_DATABASE', 'APP_ENV']):
                        print(f"[!] CRITICAL: Exposed .env file found: {env_file}")

                        # Extract sensitive keys
                        sensitive_keys = []
                        for line in content.split('\n'):
                            if any(key in line for key in ['PASSWORD', 'SECRET', 'KEY', 'TOKEN', 'API']):
                                sensitive_keys.append(line.split('=')[0].strip())

                        severity = 'CRITICAL' if env_file == '.env' else 'HIGH'
                        confidence = 0.99 if (env_file == '.env' and len(sensitive_keys) > 0) else 0.90

                        self.vulnerabilities.append({
                            'type': 'Exposed Environment File',
                            'severity': severity,
                            'description': f'{env_file} is publicly accessible, exposing: {", ".join(sensitive_keys[:5])}',
                            'url': url,
                            'recommendation': 'Remove or restrict access to .env files immediately',
                            'verification': f"curl {url}",
                            'confidence': confidence
                        })

            except:
                pass

    def check_laravel_paths(self):
        """Check for exposed Laravel paths and directories"""
        print("[*] Checking Laravel-specific paths...")

        sensitive_paths = {
            '/storage/logs/laravel.log': 'Log file exposure',
            '/.git/config': 'Git repository exposure',
            '/.gitignore': 'Git ignore file',
            '/composer.json': 'Composer configuration',
            '/composer.lock': 'Composer lock file',
            '/package.json': 'NPM package file',
            '/artisan': 'Laravel artisan file',
            '/phpunit.xml': 'PHPUnit configuration',
            '/.phpunit.result.cache': 'PHPUnit cache',
            '/webpack.mix.js': 'Webpack configuration',
            '/server.php': 'Laravel server file',
        }

        for path, description in sensitive_paths.items():
            try:
                url = urljoin(self.url, path)
                resp = self.session.get(url, timeout=5, verify=False, allow_redirects=False)  # Don't follow redirects

                # Skip if not 200 OK
                if resp.status_code != 200:
                    continue

                # Skip redirects (301, 302, 303, etc.)
                if 300 <= resp.status_code < 400:
                    continue

                # Validar que el contenido es realmente del tipo esperado
                ctype = resp.headers.get('Content-Type', '').lower()
                body = resp.text[:500].lower()  # Aumentar muestra para mejor validación
                
                # Descartar HTML/redirects disfrazados
                if ('text/html' in ctype or 
                    body.startswith('<!doctype html') or 
                    body.startswith('<html') or
                    '<meta http-equiv="refresh"' in body or
                    'window.location' in body):
                    continue

                # Validar contenido específico más estricto
                content_ok = False
                text = resp.text

                if 'git' in path:
                    content_ok = ('[core]' in text or 'ref:' in text) and len(text) > 20
                elif 'laravel.log' in path:
                    content_ok = any(w in text.lower() for w in ['exception', 'stack trace', '[error]', 'php', 'laravel']) and len(text) > 100
                elif 'composer.json' in path:
                    try:
                        json_data = json.loads(text)
                        content_ok = 'name' in json_data or 'require' in json_data
                    except Exception:
                        content_ok = False
                elif 'composer.lock' in path:
                    try:
                        json_data = json.loads(text)
                        content_ok = 'packages' in json_data and len(json_data.get('packages', [])) > 0
                    except Exception:
                        content_ok = False
                elif 'package.json' in path:
                    try:
                        json_data = json.loads(text)
                        content_ok = ('name' in json_data or 'dependencies' in json_data) and len(text) > 50
                    except Exception:
                        content_ok = False
                else:
                    # Para otros archivos, validar que no sea una página web genérica
                    content_ok = (len(text) > 50 and 
                                not any(html_indicator in text.lower() for html_indicator in 
                                       ['<title>', '<body>', '<head>', '<!doctype', '<script>']))

                # Solo reportar si el contenido es válido
                if not content_ok:
                    continue

                print(f"[+] Found exposed path: {path}")

                severity = 'HIGH' if any(x in path for x in ['.git', '.env', 'log']) else 'MEDIUM'

                self.vulnerabilities.append({
                    'type': 'Exposed Sensitive Path',
                    'severity': severity,
                    'description': f'{description}: {path}',
                    'url': url,
                    'recommendation': 'Restrict access to sensitive files',
                    'verification': f"curl -i {url}"
                })

            except:
                pass

    def check_laravel_vulnerabilities(self):
        """Check for known Laravel vulnerabilities"""
        if not self.laravel_version:
            return

        print(f"[*] Checking vulnerabilities for Laravel {self.laravel_version}...")

        try:
            # Parse version
            version_match = re.search(r'(\d+)\.(\d+)\.(\d+)', self.laravel_version)
            if not version_match:
                return

            major = int(version_match.group(1))
            minor = int(version_match.group(2))
            patch = int(version_match.group(3))

            # Laravel < 8.x vulnerabilities
            if major < 8:
                self.vulnerabilities.append({
                    'type': 'Outdated Laravel',
                    'severity': 'CRITICAL',
                    'description': f'Laravel {self.laravel_version} is outdated (current LTS is 11.x)',
                    'recommendation': 'Upgrade to Laravel 11 LTS or at least Laravel 10',
                    'cve': 'Multiple CVEs exist for Laravel < 8'
                })

            # Laravel 8.x vulnerabilities
            elif major == 8 and minor < 83:
                self.vulnerabilities.append({
                    'type': 'Outdated Laravel',
                    'severity': 'HIGH',
                    'description': f'Laravel {self.laravel_version} has known vulnerabilities',
                    'recommendation': 'Update to Laravel 8.83+ or upgrade to Laravel 11',
                    'cve': 'CVE-2021-43808 - SQL Injection via validated data'
                })

            # Check specific CVEs
            self.check_laravel_cves(major, minor, patch)

        except Exception as e:
            print(f"[!] Error checking Laravel vulnerabilities: {e}")

    def check_laravel_cves(self, major, minor, patch):
        """Check for specific Laravel CVEs"""

        # Known Laravel CVEs
        cves = {
            (5, 8, 38): 'CVE-2021-21263 - Remote code execution via Facade',
            (6, 20, 42): 'CVE-2021-43808 - SQL Injection',
            (8, 75, 0): 'CVE-2022-30778 - Authentication bypass',
        }

        for (v_major, v_minor, v_patch), cve in cves.items():
            if major == v_major and minor == v_minor and patch <= v_patch:
                self.vulnerabilities.append({
                    'type': 'Known CVE',
                    'severity': 'CRITICAL',
                    'description': cve,
                    'recommendation': f'Update Laravel to latest {major}.x version',
                    'cve': cve.split(' - ')[0]
                })

    def check_php_vulnerabilities(self):
        """Check for PHP-specific vulnerabilities"""
        if not self.php_version:
            return

        print(f"[*] Checking PHP vulnerabilities for version {self.php_version}...")

        try:
            # Parse PHP version
            version_match = re.search(r'(\d+)\.(\d+)\.(\d+)', self.php_version)
            if not version_match:
                return

            major = int(version_match.group(1))
            minor = int(version_match.group(2))

            # PHP < 7.4 is EOL
            if major < 7 or (major == 7 and minor < 4):
                self.vulnerabilities.append({
                    'type': 'Outdated Software',
                    'software': 'php',
                    'version': self.php_version,
                    'severity': 'CRITICAL',
                    'description': f'PHP {self.php_version} is End-of-Life and has critical vulnerabilities',
                    'recommendation': 'Upgrade to PHP 8.2 or 8.3',
                    'cve': 'Multiple CVEs including RCE vulnerabilities'
                })

            # PHP 7.4.x - 8.0.x
            elif major == 7 or (major == 8 and minor == 0):
                self.vulnerabilities.append({
                    'type': 'Outdated Software',
                    'software': 'php',
                    'version': self.php_version,
                    'severity': 'HIGH',
                    'description': f'PHP {self.php_version} is no longer actively supported',
                    'recommendation': 'Upgrade to PHP 8.2 or 8.3',
                    'cve': 'Security updates no longer provided'
                })

        except Exception as e:
            print(f"[!] Error checking PHP vulnerabilities: {e}")

    def check_logs(self):
        """Check for exposed log files"""
        print("[*] Checking for exposed log files...")

        log_paths = [
            '/storage/logs/laravel.log',
            '/storage/logs/laravel-' + '2025-01-01.log',
            '/var/log/apache2/error.log',
            '/var/log/nginx/error.log',
            '/error_log',
            '/error.log',
            '/debug.log',
        ]

        for log_path in log_paths:
            try:
                url = urljoin(self.url, log_path)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200 and len(resp.text) > 100:
                    # Check if it looks like a log file
                    if any(indicator in resp.text for indicator in ['[error]', '[warning]', 'Stack trace', 'Exception']):
                        print(f"[!] Found exposed log file: {log_path}")

                        self.vulnerabilities.append({
                            'type': 'Exposed Log File',
                            'severity': 'HIGH',
                            'description': f'Log file is publicly accessible: {log_path}',
                            'url': url,
                            'recommendation': 'Restrict access to log files',
                            'verification': f"curl {url} | head -20"
                        })

            except:
                pass

    def check_session_security(self):
        """Check Laravel session security"""
        print("[*] Checking session security...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)

            # Check laravel_session cookie
            if 'laravel_session' in response.cookies:
                cookie = response.cookies['laravel_session']

                issues = []

                # Check Secure flag
                if not cookie.secure:
                    issues.append('Missing Secure flag')

                # Check HttpOnly flag
                if not cookie.has_nonstandard_attr('HttpOnly'):
                    issues.append('Missing HttpOnly flag')

                # Check SameSite
                if not cookie.has_nonstandard_attr('SameSite'):
                    issues.append('Missing SameSite attribute')

                if issues:
                    self.vulnerabilities.append({
                        'type': 'Insecure Session Cookie',
                        'severity': 'MEDIUM',
                        'description': f'laravel_session cookie has security issues: {", ".join(issues)}',
                        'recommendation': 'Configure session security in config/session.php',
                    })

        except Exception as e:
            print(f"[!] Error checking session security: {e}")

    def scan_storage_permissions(self):
        """Scan for storage directory with weak permissions (v6.0) - DEPRECATED"""
        print("[*] Storage permission scan disabled - replaced by check_laravel_directory_exposure")
        # This function was causing false positives by detecting redirects as exposures
        # Use check_laravel_directory_exposure() instead which has better validation
        return
            '/storage/framework/',
            '/storage/framework/sessions/',
            '/storage/framework/cache/',
            '/storage/framework/views/',
        ]

        for path in storage_paths:
            try:
                url = urljoin(self.url, path)
                resp = self.session.get(url, timeout=5, verify=False)

                # Check for directory listing
                if resp.status_code == 200:
                    content = resp.text.lower()
                    
                    # Validate it's not SPA fallback
                    is_spa = '<app-root>' in content or '<div id="root">' in content or '<div id="app">' in content
                    
                    if is_spa:
                        print(f"[*] {path} returns SPA index.html - not a real directory listing")
                        continue

                    # Directory listing indicators
                    if any(indicator in content for indicator in ['index of', 'parent directory', '[dir]', '<table>']):
                        print(f"[!] CRITICAL: Directory listing enabled on {path}")
                        
                        confidence = 0.95 if 'index of' in content else 0.85

                        self.vulnerabilities.append({
                            'type': 'Directory Listing',
                            'severity': 'CRITICAL' if 'sessions' in path or 'logs' in path else 'HIGH',
                            'description': f'Directory listing enabled on {path} - Files and folders are publicly visible',
                            'url': url,
                            'recommendation': 'Disable directory listing and restrict access to storage/ directory',
                            'verification': f"curl {url}",
                            'confidence': confidence
                        })

                    # Check for direct file access in storage
                    elif len(content) > 0 and resp.status_code == 200:
                        # Try to detect if we can access the path
                        print(f"[+] Storage path accessible: {path}")

                        severity = 'HIGH'
                        if 'sessions' in path:
                            severity = 'CRITICAL'
                            desc = 'Session files may be accessible - possible session hijacking'
                        elif 'logs' in path:
                            severity = 'HIGH'
                            desc = 'Log files may be accessible - information disclosure'
                        else:
                            desc = 'Storage directory is publicly accessible'

                        self.vulnerabilities.append({
                            'type': 'Exposed Storage Directory',
                            'severity': severity,
                            'description': f'{desc}: {path}',
                            'url': url,
                            'recommendation': 'Configure web server to block access to storage/ directory',
                            'verification': f"curl {url}"
                        })

                # Try path traversal
                traversal_url = urljoin(self.url, path + '../.env')
                resp_traversal = self.session.get(traversal_url, timeout=5, verify=False)
                if resp_traversal.status_code == 200 and 'APP_KEY' in resp_traversal.text:
                    print(f"[!] CRITICAL: Path traversal possible from {path}")

                    self.vulnerabilities.append({
                        'type': 'Path Traversal',
                        'severity': 'CRITICAL',
                        'description': f'Path traversal vulnerability in {path} allows reading sensitive files like .env',
                        'url': traversal_url,
                        'recommendation': 'Sanitize file paths and restrict directory access',
                        'verification': f"curl {traversal_url}"
                    })

            except Exception as e:
                pass  # Path not accessible, which is good

    def scan_debug_endpoints(self):
        """Scan for Laravel debug/admin endpoints (v6.0)"""
        print("[*] Checking for debug and admin endpoints...")

        debug_endpoints = {
            '/telescope': 'Laravel Telescope (monitoring)',
            '/horizon': 'Laravel Horizon (queue monitoring)',
            '/log-viewer': 'Log Viewer package',
            '/_ignition': 'Ignition error page',
            '/_ignition/health-check': 'Ignition health check',
            '/_ignition/execute-solution': 'Ignition command execution (RCE)',
            '/debug': 'Debug endpoint',
            '/debugbar': 'Laravel Debugbar',
            '/.well-known/': 'Well-known directory',
        }

        for endpoint, description in debug_endpoints.items():
            try:
                url = urljoin(self.url, endpoint)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code in [200, 401, 403]:
                    # Check if it's the actual tool or just a 200
                    content = resp.text.lower()

                    # Verify it's actually the debug tool
                    verified = False
                    if 'telescope' in endpoint and 'telescope' in content:
                        verified = True
                    elif 'horizon' in endpoint and 'horizon' in content:
                        verified = True
                    elif 'log-viewer' in endpoint and ('log' in content or 'laravel' in content):
                        verified = True
                    elif '_ignition' in endpoint and ('ignition' in content or 'laravel' in content):
                        verified = True
                    elif resp.status_code in [401, 403]:
                        verified = True  # Exists but protected

                    if verified:
                        print(f"[!] Found debug endpoint: {endpoint}")

                        # Check if authentication is required
                        auth_required = resp.status_code in [401, 403]
                        
                        severity = 'MEDIUM' if auth_required else 'CRITICAL'
                        if 'execute-solution' in endpoint and not auth_required:
                            severity = 'CRITICAL'
                            description += ' - POSSIBLE RCE'

                        auth_status = 'Protected (requires auth)' if auth_required else 'Publicly accessible'

                        self.vulnerabilities.append({
                            'type': 'Debug Endpoint Exposed',
                            'severity': severity,
                            'description': f'{description} found at {endpoint} - {auth_status}',
                            'url': url,
                            'recommendation': 'Disable debug tools in production or add authentication',
                            'verification': f"curl {url}"
                        })

            except:
                pass

    def scan_exposed_configs(self):
        """Scan for exposed configuration and build files (v6.0)"""
        print("[*] Checking for exposed configuration files...")

        config_files = {
            '/composer.json': ('Composer dependencies', 'MEDIUM'),
            '/composer.lock': ('Composer lock file with versions', 'MEDIUM'),
            '/package.json': ('NPM dependencies', 'LOW'),
            '/package-lock.json': ('NPM lock file', 'LOW'),
            '/yarn.lock': ('Yarn lock file', 'LOW'),
            '/.git/config': ('Git configuration', 'CRITICAL'),
            '/.git/HEAD': ('Git HEAD reference', 'HIGH'),
            '/.gitignore': ('Git ignore rules', 'LOW'),
            '/.gitlab-ci.yml': ('GitLab CI configuration', 'MEDIUM'),
            '/.github/workflows/': ('GitHub Actions', 'MEDIUM'),
            '/Dockerfile': ('Docker configuration', 'MEDIUM'),
            '/docker-compose.yml': ('Docker Compose config', 'MEDIUM'),
            '/.dockerignore': ('Docker ignore file', 'LOW'),
            '/phpunit.xml': ('PHPUnit test configuration', 'LOW'),
            '/webpack.mix.js': ('Laravel Mix configuration', 'LOW'),
            '/.env.example': ('Example environment file', 'LOW'),
            '/README.md': ('Project README', 'LOW'),
        }

        for file_path, (description, severity) in config_files.items():
            try:
                url = urljoin(self.url, file_path)
                resp = self.session.get(url, timeout=5, verify=False)

                if resp.status_code == 200 and len(resp.text) > 10:
                    print(f"[+] Found exposed file: {file_path}")

                    # Extract useful info
                    extra_info = ""
                    if 'composer.json' in file_path:
                        try:
                            data = resp.json()
                            if 'require' in data:
                                packages = list(data['require'].keys())[:5]
                                extra_info = f" - Packages: {', '.join(packages)}"
                        except:
                            pass
                    elif '.git' in file_path:
                        extra_info = " - Full source code may be downloadable via .git directory"

                    self.vulnerabilities.append({
                        'type': 'Information Disclosure',
                        'severity': severity,
                        'description': f'{description} exposed at {file_path}{extra_info}',
                        'url': url,
                        'recommendation': 'Remove or restrict access to configuration and build files',
                        'verification': f"curl {url}"
                    })

            except:
                pass

    def generate_report(self):
        """Generate Laravel/PHP scan report"""
        report_file = f"{self.output_dir}/laravel_scan.json"

        report = {
            'url': self.url,
            'laravel_version': self.laravel_version,
            'php_version': self.php_version,
            'debug_mode': self.debug_mode,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Laravel/PHP scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 laravel_scanner.py <url> [output_dir] [php_version]")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
    php_version = sys.argv[3] if len(sys.argv) > 3 else None

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = LaravelScanner(url, output_dir, php_version)
    vulnerabilities = scanner.scan()

    print(f"\n[*] Found {len(vulnerabilities)} Laravel/PHP-specific vulnerabilities")
