#!/usr/bin/env python3
"""
Generic Web Vulnerability Scanner
Works for ANY website regardless of technology stack
"""

import requests
import re
import json
import struct
from urllib.parse import urljoin, urlparse

class GenericWebScanner:
    """Universal web scanner that works for any website"""

    def __init__(self, url, output_dir):
        # Ensure trailing slash for proper urljoin behavior
        # urljoin('http://x.com/path', 'file') -> 'http://x.com/file' (WRONG)
        # urljoin('http://x.com/path/', 'file') -> 'http://x.com/path/file' (CORRECT)
        self.url = url if url.endswith('/') else url + '/'
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.vulnerabilities = []
        self.git_files_discovered = []  # Files extracted from .git/index

    def _add_vuln(self, *, vtype, severity, description, recommendation, verification=None, evidence=None, url=None, tool=None, confidence=None):
        """Centraliza agregado de hallazgos con evidencia y confianza."""
        entry = {
            'type': vtype,
            'severity': severity,
            'description': description,
            'recommendation': recommendation,
        }
        if verification:
            entry['verification'] = verification
        if evidence:
            entry['evidence'] = evidence
        if url:
            entry['url'] = url
        if tool:
            entry['tool'] = tool
        if confidence is not None:
            entry['confidence'] = confidence
        self.vulnerabilities.append(entry)

    # ----------------------- helpers para reducir falsos positivos -----------------------
    def _is_html(self, resp):
        ctype = resp.headers.get('Content-Type', '').lower()
        body = resp.text[:200].lower()
        return 'text/html' in ctype or body.startswith('<!doctype html') or body.startswith('<html')

    def _contains_any(self, text, patterns):
        t = text.lower()
        return any(p.lower() in t for p in patterns)

    def _parse_git_index(self, raw_data):
        """
        Parse .git/index file to extract list of tracked files.
        This reveals the ENTIRE file structure of the repository!
        Format: https://git-scm.com/docs/index-format
        """
        try:
            if not raw_data.startswith(b'DIRC'):
                return []
            
            # Read header
            version = struct.unpack('>I', raw_data[4:8])[0]
            num_entries = struct.unpack('>I', raw_data[8:12])[0]
            
            files = []
            offset = 12
            
            for _ in range(min(num_entries, 500)):  # Limit to 500 files
                if offset + 62 > len(raw_data):
                    break
                
                # Skip to file path (after fixed-size entry data)
                # Entry: 40 bytes stat info + 20 bytes SHA + 2 bytes flags
                flags = struct.unpack('>H', raw_data[offset + 60:offset + 62])[0]
                name_length = flags & 0x0FFF
                
                name_start = offset + 62
                
                if version >= 4:
                    # Version 4 uses path compression - more complex parsing
                    # For simplicity, try to find null-terminated string
                    name_end = raw_data.find(b'\x00', name_start)
                else:
                    if name_length < 0xFFF:
                        name_end = name_start + name_length
                    else:
                        name_end = raw_data.find(b'\x00', name_start)
                
                if name_end > name_start and name_end < len(raw_data):
                    try:
                        filename = raw_data[name_start:name_end].decode('utf-8', errors='ignore')
                        if filename and not filename.startswith('.git/') and len(filename) < 500:
                            files.append(filename)
                    except:
                        pass
                
                # Move to next entry (8-byte aligned)
                entry_size = 62 + (name_end - name_start) + 1
                offset += entry_size + (8 - (entry_size % 8)) % 8
                
                if offset >= len(raw_data) - 20:
                    break
            
            return files
            
        except Exception as e:
            print(f"[!] Error parsing git index: {e}")
            return []

    def _check_git_exposed_files(self):
        """
        If .git is exposed, try to extract the file list from index
        and check for accessible sensitive files.
        """
        print("[*] Checking for files exposed via .git/index...")
        
        try:
            index_url = urljoin(self.url, '.git/index')
            resp = self.session.get(index_url, timeout=10, verify=False)
            
            if resp.status_code != 200 or not resp.content.startswith(b'DIRC'):
                return
            
            files = self._parse_git_index(resp.content)
            
            if not files:
                return
            
            print(f"[+] Extracted {len(files)} files from .git/index!")
            
            # Check for sensitive files
            sensitive_patterns = [
                '.env', 'config', 'secret', 'password', 'credential',
                '.sql', 'backup', 'dump', '.key', '.pem', '.log',
                'database', 'admin', 'api_key', 'token'
            ]
            
            sensitive_files = []
            accessible_files = []
            
            for filepath in files[:100]:  # Check first 100 files
                is_sensitive = any(p in filepath.lower() for p in sensitive_patterns)
                
                if is_sensitive or filepath.endswith(('.sql', '.env', '.log', '.key', '.pem', '.bak')):
                    sensitive_files.append(filepath)
                    
                    # Try to access the file
                    try:
                        file_url = urljoin(self.url, filepath)
                        file_resp = self.session.get(file_url, timeout=3, verify=False)
                        
                        if file_resp.status_code == 200 and not self._is_html(file_resp):
                            accessible_files.append({
                                'path': filepath,
                                'url': file_url,
                                'size': len(file_resp.text)
                            })
                            print(f"[!] Accessible file found: {filepath}")
                    except:
                        pass
            
            self.git_files_discovered = files
            
            # Report all files discovered
            self._add_vuln(
                vtype='Git Repository Fully Exposed',
                severity='CRITICAL',
                description=f'Git index exposed revealing {len(files)} tracked files. Repository structure completely leaked.',
                recommendation='Remove .git directory from web root or block access via server config.',
                verification=f"curl -s '{index_url}' | strings | head -50",
                evidence={
                    'total_files': len(files),
                    'sample_files': files[:20],
                    'sensitive_files': sensitive_files[:10],
                    'accessible_files': accessible_files[:5]
                },
                tool='Git Index Parser',
                confidence=0.99
            )
            
            # Report each accessible sensitive file
            for af in accessible_files:
                self._add_vuln(
                    vtype='Sensitive File Exposed via Git',
                    severity='HIGH' if '.env' in af['path'] or '.sql' in af['path'] else 'MEDIUM',
                    description=f"File '{af['path']}' discovered via .git/index and publicly accessible",
                    recommendation=f"Remove {af['path']} from web root or block access.",
                    verification=f"curl -s '{af['url']}' | head -20",
                    url=af['url'],
                    evidence={'path': af['path'], 'size_bytes': af['size']},
                    tool='Git Index Parser',
                    confidence=0.95
                )
                
        except Exception as e:
            print(f"[!] Error checking git exposed files: {e}")

    def scan(self):
        """Main generic scanning function"""
        print(f"[*] Starting generic web security scan for {self.url}")

        try:
            # Always run these checks regardless of technology
            self.check_security_headers()
            self.check_ssl_tls()
            self.check_common_files()
            self._check_git_exposed_files()  # Extract files from .git/index if exposed
            self.check_information_disclosure()
            self.check_cors()
            self.check_clickjacking()
            self.check_cookies()
            self.check_backup_files()
            self.check_admin_panels()
            self.check_robots_txt()
            self.check_sitemap()
            self.check_exposed_logs()  # Check for exposed log files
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
                # Headers faltantes son MEDIUM máximo (no representan exploit directo)
                severity = 'MEDIUM' if len(missing_headers) >= 5 else 'LOW'
                self._add_vuln(
                    vtype='Missing Security Headers',
                    severity=severity,
                    description=f"Missing {len(missing_headers)} security headers",
                    recommendation='Add security headers to web server configuration',
                    verification=f"curl -I {self.url} | grep -E '(X-Frame|CSP|HSTS|Permissions-Policy)'",
                    evidence={'missing': missing_headers},
                    confidence=0.65
                )

            # Check for insecure headers
            if 'Server' in headers:
                server_val = headers['Server']
                proxy_markers = ['cloudflare', 'akamai', 'haproxy', 'varnish', 'cdn']
                if server_val and not any(marker in server_val.lower() for marker in proxy_markers):
                    self._add_vuln(
                        vtype='Server Version Disclosure',
                        severity='LOW',
                        description=f"Server header exposes: {server_val}",
                        recommendation='Remove or obfuscate Server header',
                        verification=f"curl -I {self.url} | grep Server",
                        evidence={'header': server_val},
                        confidence=0.4
                    )

            if 'X-Powered-By' in headers:
                self._add_vuln(
                    vtype='Technology Disclosure',
                    severity='LOW',
                    description=f"X-Powered-By exposes: {headers['X-Powered-By']}",
                    recommendation='Remove X-Powered-By header',
                    evidence={'header': headers['X-Powered-By']},
                    confidence=0.4
                )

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
                    self._add_vuln(
                        vtype='HTTP Not Redirected to HTTPS',
                        severity='MEDIUM',
                        description='HTTP version does not redirect to HTTPS',
                        recommendation='Configure HTTP to HTTPS redirect',
                        verification=f"curl -I {http_url}",
                        evidence={'status_code': resp.status_code},
                        confidence=0.7
                    )
            except:
                pass

        except Exception as e:
            print(f"[!] Error checking SSL/TLS: {e}")

    def check_common_files(self):
        """Check for common sensitive files"""
        print("[*] Checking for sensitive files...")

        sensitive_files = {
            # Git exposure
            '.git/config': 'CRITICAL',
            '.git/HEAD': 'CRITICAL',
            '.git/index': 'CRITICAL',
            '.git/logs/HEAD': 'CRITICAL',
            '.gitignore': 'LOW',
            
            # Environment files
            '.env': 'CRITICAL',
            '.env.backup': 'CRITICAL',
            '.env.local': 'CRITICAL',
            '.env.production': 'CRITICAL',
            '.env.development': 'CRITICAL',
            'env.js': 'HIGH',
            'config.js': 'HIGH',
            
            # Credentials and secrets
            'credentials.json': 'CRITICAL',
            'service-account-credentials.json': 'CRITICAL',
            'secrets.json': 'CRITICAL',
            'config.json': 'HIGH',
            'settings.json': 'HIGH',
            'firebase-adminsdk.json': 'CRITICAL',
            'google-credentials.json': 'CRITICAL',
            'aws-credentials.json': 'CRITICAL',
            'serviceAccountKey.json': 'CRITICAL',
            
            # Admin/reports paths
            'admin_reports/service-account-credentials.json': 'CRITICAL',
            'admin/credentials.json': 'CRITICAL',
            'admin/config.json': 'CRITICAL',
            'private/credentials.json': 'CRITICAL',
            
            # Logs
            'debug.log': 'HIGH',
            'error.log': 'HIGH',
            'access.log': 'MEDIUM',
            'app.log': 'HIGH',
            'log/debug.log': 'HIGH',
            'logs/debug.log': 'HIGH',
            'logs/error.log': 'HIGH',
            
            # PHP files
            'phpinfo.php': 'CRITICAL',
            'info.php': 'CRITICAL',
            'test.php': 'MEDIUM',
            'config.php': 'HIGH',
            'configuration.php': 'HIGH',
            'wp-config.php': 'CRITICAL',
            'wp-config.php.bak': 'CRITICAL',
            'wp-config.php.old': 'CRITICAL',
            
            # Database dumps
            'backup.sql': 'CRITICAL',
            'database.sql': 'CRITICAL',
            'db.sql': 'CRITICAL',
            'dump.sql': 'CRITICAL',
            'backup.zip': 'CRITICAL',
            'backup.tar.gz': 'CRITICAL',
            'db_backup.sql': 'CRITICAL',
            
            # Config files
            'web.config': 'HIGH',
            '.htaccess': 'MEDIUM',
            '.htpasswd': 'CRITICAL',
            'nginx.conf': 'HIGH',
            'apache.conf': 'HIGH',
            
            # Package managers
            'composer.json': 'LOW',
            'package.json': 'LOW',
            'yarn.lock': 'LOW',
            'package-lock.json': 'LOW',
            
            # IDE/editor files
            '.DS_Store': 'MEDIUM',
            'Thumbs.db': 'LOW',
            '.idea/workspace.xml': 'MEDIUM',
            '.vscode/settings.json': 'LOW',
            
            # Docker
            'docker-compose.yml': 'HIGH',
            'Dockerfile': 'MEDIUM',
            '.dockerenv': 'LOW',
            
            # Other sensitive
            'server-status': 'MEDIUM',
            'server-info': 'MEDIUM',
            'crossdomain.xml': 'LOW',
            'clientaccesspolicy.xml': 'LOW',
            'swagger.json': 'MEDIUM',
            'api-docs': 'LOW',
            'openapi.json': 'MEDIUM',
        }

        for file, severity in sensitive_files.items():
            try:
                # FIX: Don't use leading slash - preserve base path
                url = urljoin(self.url, file)
                resp = self.session.get(url, timeout=5, verify=False, allow_redirects=True)

                if resp.status_code != 200:
                    continue

                # Saltar páginas HTML genéricas
                if self._is_html(resp):
                    continue

                body = resp.text
                content_ok = False
                extra_info = None

                # Git files
                if file == '.git/config':
                    content_ok = '[core]' in body or '[remote' in body
                    extra_info = 'Git repository configuration exposed'
                elif file == '.git/HEAD':
                    content_ok = 'ref:' in body or body.strip().startswith('ref:')
                    extra_info = 'Git repository HEAD exposed'
                elif file == '.git/index':
                    content_ok = body.startswith('DIRC') or len(body) > 100
                    extra_info = 'Git index file exposed - can extract file list'
                elif file == '.git/logs/HEAD':
                    content_ok = len(body) > 20 and (' ' in body)
                    extra_info = 'Git commit history exposed'
                elif file == '.gitignore':
                    content_ok = len(body) > 5
                    
                # Environment files
                elif file.startswith('.env'):
                    content_ok = self._contains_any(body.lower(), [
                        'app_key=', 'db_password', 'db_host', 'api_key', 'secret',
                        'database_url', 'redis_url', 'aws_', 'google_', 'firebase'
                    ])
                    if content_ok:
                        extra_info = 'Environment variables with potential secrets exposed'
                        
                # JSON files - check for sensitive content
                elif file.endswith('.json'):
                    try:
                        data = json.loads(body)
                        content_ok = True
                        # Check if it contains sensitive keys
                        body_lower = body.lower()
                        if self._contains_any(body_lower, [
                            'password', 'secret', 'private_key', 'api_key', 'token',
                            'credential', 'auth', 'client_secret', 'access_key'
                        ]):
                            extra_info = 'JSON file contains sensitive credentials/keys'
                    except Exception:
                        content_ok = False
                        
                # Log files
                elif file.endswith('.log') or file.endswith('.txt'):
                    content_ok = len(body) > 50 and self._contains_any(body.lower(), [
                        'exception', 'stack trace', '[error]', 'warning', 'debug',
                        'failed', 'password', 'token', 'sql', 'query'
                    ])
                    if content_ok:
                        extra_info = 'Log file may contain sensitive information'
                        
                # SQL files
                elif file.endswith('.sql'):
                    content_ok = self._contains_any(body.lower(), [
                        'create table', 'insert into', 'drop table', 'select ',
                        'database', 'grant ', 'alter table'
                    ])
                    if content_ok:
                        extra_info = 'Database dump exposed'
                        
                # Backup files
                elif file.endswith('.zip') or file.endswith('.tar.gz') or file.endswith('.bak'):
                    # Check if it's actually a binary file (not HTML error page)
                    ctype = resp.headers.get('Content-Type', '').lower()
                    content_ok = 'zip' in ctype or 'octet-stream' in ctype or 'gzip' in ctype
                    if content_ok:
                        extra_info = f'Backup file exposed ({len(body)} bytes)'
                        
                # Config files
                elif file.endswith('.yml') or file.endswith('.yaml'):
                    content_ok = ':' in body and len(body) > 30
                    
                # Source maps
                elif file.endswith('.map'):
                    ctype = resp.headers.get('Content-Type', '').lower()
                    body_lower = body.lower()
                    
                    # Validate it's actually a source map and not HTML/SPA fallback
                    is_html = any([
                        '<html' in body_lower,
                        '<!doctype html>' in body_lower,
                        '<head>' in body_lower,
                        '<body>' in body_lower,
                        '<app-root>' in body_lower,
                        '<div id="root">' in body_lower,
                        '<div id="app">' in body_lower,
                    ])
                    
                    if is_html:
                        print(f"[*] {file} returns HTML (SPA fallback) - not a real source map")
                        continue
                    
                    # Source maps should have these properties
                    is_sourcemap = (
                        ('json' in ctype or 'javascript' in ctype) or 
                        (body.strip().startswith('{') and ('"version":' in body or '"sources":' in body or '"mappings":' in body))
                    )
                    
                    content_ok = is_sourcemap
                    
                # PHP files
                elif file.endswith('.php'):
                    # If we get PHP source code, it's a problem
                    content_ok = '<?php' in body or '<?=' in body
                    if content_ok:
                        extra_info = 'PHP source code exposed'
                        
                # Default check
                else:
                    content_ok = len(body) > 50  # algo más que vacío

                if not content_ok:
                    continue

                print(f"[!] Found: {file}")

                # Build description with extra info
                desc = f'{file} is publicly accessible'
                if extra_info:
                    desc = f'{desc}. {extra_info}'

                self._add_vuln(
                    vtype='Exposed Sensitive File',
                    severity=severity,
                    description=desc,
                    recommendation=f'Remove or restrict access to {file}. Consider using .htaccess or server config to deny access.',
                    verification=f"curl -i '{url}'",
                    url=url,
                    evidence={'sample': body[:300], 'file': file, 'size': len(body)},
                    confidence=0.95 if extra_info else 0.85
                )

            except:
                pass

    def check_information_disclosure(self):
        """Check for information disclosure"""
        print("[*] Checking for information disclosure...")

        try:
            response = self.session.get(self.url, timeout=10, verify=False)
            html = response.text.lower()

            # Check for error messages - use specific error patterns, not just DB names
            error_patterns = [
                # MySQL specific errors
                ('you have an error in your sql syntax', 'MySQL SQL error'),
                ('mysql_fetch', 'MySQL function leak'),
                ('mysqli_', 'MySQLi function leak'),
                ('supplied argument is not a valid mysql', 'MySQL error'),
                # PostgreSQL specific errors
                ('pg_query', 'PostgreSQL function leak'),
                ('unterminated quoted string', 'PostgreSQL error'),
                ('invalid input syntax for type', 'PostgreSQL error'),
                # MongoDB specific errors
                ('mongodb.driver', 'MongoDB driver error'),
                ('mongoerror', 'MongoDB error'),
                # Oracle specific errors
                ('ora-', 'Oracle error'),
                ('oracle.jdbc', 'Oracle JDBC leak'),
                # SQL Server specific errors
                ('unclosed quotation mark', 'MSSQL error'),
                ('sqlsrv_', 'MSSQL function leak'),
                ('[microsoft][odbc', 'MSSQL ODBC error'),
                # PHP errors
                ('warning: ', 'PHP warning'),
                ('fatal error:', 'PHP fatal error'),
                ('parse error:', 'PHP parse error'),
                # Stack traces
                ('stack trace:', 'Stack trace'),
                ('traceback (most recent call last)', 'Python traceback'),
                ('at java.', 'Java stack trace'),
                ('at org.', 'Java stack trace'),
                # File paths
                ('/var/www/', 'Server file paths'),
                ('/home/', 'Server file paths'),
                ('c:\\inetpub', 'Windows IIS paths'),
                ('c:\\xampp', 'XAMPP paths'),
            ]

            for pattern, error_type in error_patterns:
                if pattern in html:
                    idx = html.find(pattern)
                    snippet = response.text[max(idx-80, 0):idx+120]
                    self._add_vuln(
                        vtype='Information Disclosure',
                        severity='MEDIUM',
                        description=f'Page contains {error_type}',
                        recommendation='Disable detailed error messages in production',
                        evidence={'match': pattern, 'snippet': snippet},
                        confidence=0.75
                    )
                    break

            # Check for comments with sensitive info
            comments = re.findall(r'<!--(.*?)-->', html, re.DOTALL)
            for comment in comments:
                if any(word in comment.lower() for word in ['password', 'todo', 'fixme', 'hack', 'api_key', 'secret']):
                    self._add_vuln(
                        vtype='Sensitive Information in Comments',
                        severity='LOW',
                        description='HTML comments contain potentially sensitive information',
                        recommendation='Remove sensitive comments from production code',
                        evidence={'comment': comment[:200]},
                        tool='Generic Web Scanner',
                        confidence=0.6
                    )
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
                    url = urljoin(self.url, test_file)
                    resp = self.session.get(url, timeout=3, verify=False)  # Changed from HEAD to GET

                    if resp.status_code == 200:
                        content = resp.text.lower()
                        
                        # Validate it's actually a backup file and not HTML/SPA fallback
                        is_html = any([
                            '<html' in content,
                            '<!doctype html>' in content,
                            '<head>' in content,
                            '<body>' in content,
                            '<script' in content and ('<app-root>' in content or '<div id="root">' in content or '<div id="app">' in content),
                        ])
                        
                        if is_html:
                            print(f"[*] {test_file} returns HTML (SPA fallback) - not a real backup file")
                            continue
                        
                        # Additional validation: backup files shouldn't be too large (likely HTML)
                        content_length = len(resp.content)
                        if content_length > 100000:  # 100KB - backup files are usually smaller
                            print(f"[*] {test_file} is too large ({content_length} bytes) - likely HTML page")
                            continue
                        
                        self._add_vuln(
                            vtype='Exposed Backup File',
                            severity='HIGH',
                            description=f'Backup file accessible: {test_file}',
                            recommendation='Remove backup files from web root',
                            verification=f"curl -I {url}",
                            url=url,
                            confidence=0.85,
                            evidence=f'HTTP 200, {content_length} bytes, non-HTML content'
                        )
                except Exception as e:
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

                        self._add_vuln(
                            vtype='Exposed Admin Panel',
                            severity='MEDIUM',
                            description=f'Admin panel found: {path} (Title: {title})',
                            recommendation='Restrict admin panel access by IP whitelist or VPN. Implement strong authentication.',
                            verification=f"curl -s {url} | grep -i 'login\\|admin\\|username'",
                            url=url,
                            tool='Admin Panel Scanner',
                            evidence={'indicators': matches, 'title': title},
                            confidence=0.7
                        )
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

    def check_exposed_logs(self):
        """Check for exposed log files with common patterns"""
        print("[*] Checking for exposed log files...")
        
        from datetime import datetime
        current_year = datetime.now().year
        current_month = datetime.now().month
        
        # Common log file patterns
        log_patterns = [
            # Direct log files
            'log.txt', 'logs.txt', 'error.log', 'access.log', 'debug.log',
            'app.log', 'application.log', 'system.log', 'server.log',
            'error.txt', 'errors.txt', 'debug.txt', 'output.log',
            'trace.log', 'audit.log', 'security.log', 'auth.log',
            
            # Common log directories
            'log/error.log', 'log/access.log', 'log/debug.log', 'log/app.log',
            'logs/error.log', 'logs/access.log', 'logs/app.log',
            'var/log/error.log', 'var/log/access.log',
            
            # Laravel/PHP logs
            'storage/logs/laravel.log',
            f'storage/logs/laravel-{current_year}-{current_month:02d}.log',
            
            # Common patterns with dates
            f'log/{current_year}.log',
            f'log/{current_month}_{current_year}/error.log',
            f'log/{current_month:02d}_{current_year}/error.log',
            f'logs/{current_year}/{current_month:02d}.log',
        ]
        
        # Add date-based patterns for recent months
        for month_offset in range(0, 6):  # Last 6 months
            m = current_month - month_offset
            y = current_year
            if m <= 0:
                m += 12
                y -= 1
            
            log_patterns.extend([
                f'log/{m}_{y}/log.txt',
                f'log/{m:02d}_{y}/log.txt', 
                f'logs/{y}-{m:02d}.log',
                f'logs/{y}/{m:02d}/error.log',
            ])
        
        found_logs = []
        
        for pattern in log_patterns:
            try:
                url = urljoin(self.url, pattern)
                resp = self.session.get(url, timeout=3, verify=False, allow_redirects=True)
                
                if resp.status_code != 200:
                    continue
                
                # Skip HTML pages (error pages, redirects)
                if self._is_html(resp):
                    continue
                
                content = resp.text[:2000]
                
                # Verify it looks like a log file
                log_indicators = [
                    'error', 'exception', 'warning', 'debug', 'info',
                    'stack trace', 'traceback', '[ERROR]', '[INFO]',
                    '[DEBUG]', '[WARN]', 'PHP Fatal', 'Undefined',
                    'mysqli', 'pdo', 'connection', 'timeout'
                ]
                
                if any(ind.lower() in content.lower() for ind in log_indicators) or len(content) > 100:
                    found_logs.append({
                        'url': url,
                        'size': len(resp.text),
                        'preview': content[:200].replace('\n', ' ')[:100]
                    })
                    print(f"[+] Found exposed log: {url}")
                    
            except:
                continue
        
        if found_logs:
            # Group and report
            severity = 'HIGH' if len(found_logs) >= 3 else 'MEDIUM'
            
            self._add_vuln(
                vtype='Exposed Log Files',
                severity=severity,
                description=f'Found {len(found_logs)} exposed log files that may contain sensitive information',
                recommendation='Move log files outside web root or block access via .htaccess/nginx config',
                verification=f"curl -s {found_logs[0]['url']} | head -20",
                evidence={
                    'files_found': len(found_logs),
                    'logs': [{'url': l['url'], 'size_bytes': l['size']} for l in found_logs[:5]]
                },
                tool='Log File Scanner',
                confidence=0.9
            )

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
