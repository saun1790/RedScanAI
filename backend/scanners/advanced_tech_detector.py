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

# Sensitive paths by technology - commonly exposed with wrong permissions
TECH_SENSITIVE_PATHS = {
    'laravel': {
        'name': 'Laravel',
        'paths': [
            # Storage directory (commonly chmod 777)
            ('storage/', 'Storage directory exposed', 'HIGH'),
            ('storage/logs/', 'Laravel logs directory exposed', 'HIGH'),
            ('storage/logs/laravel.log', 'Laravel log file exposed', 'CRITICAL'),
            ('storage/app/', 'Storage app directory exposed', 'MEDIUM'),
            ('storage/framework/', 'Framework cache exposed', 'MEDIUM'),
            ('storage/framework/sessions/', 'Session files exposed', 'CRITICAL'),
            ('storage/framework/cache/', 'Cache files exposed', 'HIGH'),
            # Bootstrap cache
            ('bootstrap/cache/', 'Bootstrap cache exposed', 'MEDIUM'),
            ('bootstrap/cache/config.php', 'Cached config exposed', 'CRITICAL'),
            ('bootstrap/cache/routes.php', 'Cached routes exposed', 'MEDIUM'),
            # Vendor directory
            ('vendor/', 'Vendor directory exposed', 'LOW'),
            ('vendor/autoload.php', 'Autoload exposed - PHP version leak', 'LOW'),
            # Artisan & config
            ('artisan', 'Artisan console exposed', 'HIGH'),
            ('.env', 'Environment file exposed', 'CRITICAL'),
            ('.env.backup', 'Environment backup exposed', 'CRITICAL'),
            ('.env.example', 'Example env file', 'LOW'),
            ('config/app.php', 'App config exposed', 'HIGH'),
            ('config/database.php', 'Database config exposed', 'CRITICAL'),
            # Debug & testing
            ('_debugbar/', 'Debug bar exposed', 'HIGH'),
            ('telescope/', 'Laravel Telescope exposed', 'HIGH'),
            ('horizon/', 'Laravel Horizon exposed', 'MEDIUM'),
        ]
    },
    'symfony': {
        'name': 'Symfony',
        'paths': [
            ('var/log/', 'Var log directory exposed', 'HIGH'),
            ('var/cache/', 'Cache directory exposed', 'MEDIUM'),
            ('var/sessions/', 'Sessions directory exposed', 'CRITICAL'),
            ('config/packages/', 'Config packages exposed', 'HIGH'),
            ('config/secrets/', 'Secrets directory exposed', 'CRITICAL'),
            ('.env', 'Environment file exposed', 'CRITICAL'),
            ('.env.local', 'Local env file exposed', 'CRITICAL'),
            ('bin/console', 'Console exposed', 'HIGH'),
            ('_profiler/', 'Symfony profiler exposed', 'HIGH'),
            ('vendor/', 'Vendor directory exposed', 'LOW'),
        ]
    },
    'django': {
        'name': 'Django',
        'paths': [
            ('settings.py', 'Settings file exposed', 'CRITICAL'),
            ('local_settings.py', 'Local settings exposed', 'CRITICAL'),
            ('manage.py', 'Django manage.py exposed', 'HIGH'),
            ('__pycache__/', 'Python cache exposed', 'LOW'),
            ('migrations/', 'Database migrations exposed', 'MEDIUM'),
            ('media/', 'Media uploads directory', 'LOW'),
            ('static/', 'Static files directory', 'LOW'),
            ('.env', 'Environment file exposed', 'CRITICAL'),
            ('db.sqlite3', 'SQLite database exposed', 'CRITICAL'),
            ('admin/', 'Django admin panel', 'INFO'),
            ('debug/', 'Debug info exposed', 'HIGH'),
            ('requirements.txt', 'Python dependencies exposed', 'LOW'),
        ]
    },
    'flask': {
        'name': 'Flask',
        'paths': [
            ('app.py', 'Flask app source exposed', 'CRITICAL'),
            ('config.py', 'Config file exposed', 'CRITICAL'),
            ('instance/', 'Instance folder exposed', 'HIGH'),
            ('instance/config.py', 'Instance config exposed', 'CRITICAL'),
            ('.env', 'Environment file exposed', 'CRITICAL'),
            ('__pycache__/', 'Python cache exposed', 'LOW'),
            ('venv/', 'Virtual environment exposed', 'LOW'),
            ('requirements.txt', 'Dependencies exposed', 'LOW'),
            ('static/', 'Static directory', 'LOW'),
            ('templates/', 'Templates directory', 'LOW'),
        ]
    },
    'nodejs': {
        'name': 'Node.js',
        'paths': [
            ('node_modules/', 'Node modules exposed', 'LOW'),
            ('package.json', 'Package.json exposed', 'LOW'),
            ('package-lock.json', 'Package lock exposed', 'LOW'),
            ('.env', 'Environment file exposed', 'CRITICAL'),
            ('.env.local', 'Local env exposed', 'CRITICAL'),
            ('.env.development', 'Dev env exposed', 'HIGH'),
            ('.env.production', 'Production env exposed', 'CRITICAL'),
            ('config/', 'Config directory exposed', 'HIGH'),
            ('config/default.json', 'Default config exposed', 'HIGH'),
            ('config/production.json', 'Production config exposed', 'CRITICAL'),
            ('.npmrc', 'NPM config exposed', 'HIGH'),
            ('npm-debug.log', 'NPM debug log exposed', 'MEDIUM'),
            ('server.js', 'Server source exposed', 'CRITICAL'),
            ('app.js', 'App source exposed', 'CRITICAL'),
        ]
    },
    'express': {
        'name': 'Express.js',
        'paths': [
            ('routes/', 'Routes directory exposed', 'HIGH'),
            ('controllers/', 'Controllers exposed', 'HIGH'),
            ('models/', 'Models exposed', 'HIGH'),
            ('middleware/', 'Middleware exposed', 'HIGH'),
            ('config/', 'Config exposed', 'HIGH'),
            ('.env', 'Environment exposed', 'CRITICAL'),
            ('views/', 'Views directory', 'LOW'),
            ('public/', 'Public directory', 'LOW'),
        ]
    },
    'nextjs': {
        'name': 'Next.js',
        'paths': [
            ('.next/', 'Next.js build directory exposed', 'HIGH'),
            ('.next/server/', 'Server components exposed', 'CRITICAL'),
            ('.next/static/', 'Static assets exposed', 'LOW'),
            ('next.config.js', 'Next.js config exposed', 'MEDIUM'),
            ('.env.local', 'Local env exposed', 'CRITICAL'),
            ('pages/api/', 'API routes exposed', 'INFO'),
            ('out/', 'Static export exposed', 'LOW'),
        ]
    },
    'react': {
        'name': 'React',
        'paths': [
            ('build/', 'Build directory exposed', 'LOW'),
            ('build/static/js/*.map', 'Source maps exposed', 'HIGH'),
            ('.env', 'Environment exposed', 'CRITICAL'),
            ('.env.development', 'Dev env exposed', 'HIGH'),
            ('.env.production', 'Production env exposed', 'CRITICAL'),
            ('src/', 'Source code exposed', 'CRITICAL'),
        ]
    },
    'angular': {
        'name': 'Angular',
        'paths': [
            ('dist/', 'Distribution directory', 'LOW'),
            ('angular.json', 'Angular config exposed', 'LOW'),
            ('src/', 'Source code exposed', 'CRITICAL'),
            ('*.js.map', 'Source maps exposed', 'HIGH'),
            ('environment.ts', 'Environment config exposed', 'HIGH'),
            ('environment.prod.ts', 'Production env exposed', 'CRITICAL'),
        ]
    },
    'vue': {
        'name': 'Vue.js',
        'paths': [
            ('dist/', 'Distribution directory', 'LOW'),
            ('vue.config.js', 'Vue config exposed', 'LOW'),
            ('.env', 'Environment exposed', 'CRITICAL'),
            ('.env.local', 'Local env exposed', 'CRITICAL'),
            ('src/', 'Source code exposed', 'CRITICAL'),
            ('*.js.map', 'Source maps exposed', 'HIGH'),
        ]
    },
    'wordpress': {
        'name': 'WordPress',
        'paths': [
            ('wp-config.php', 'WP Config exposed', 'CRITICAL'),
            ('wp-config.php.bak', 'WP Config backup exposed', 'CRITICAL'),
            ('wp-config.php.old', 'WP Config old exposed', 'CRITICAL'),
            ('wp-config.php~', 'WP Config backup exposed', 'CRITICAL'),
            ('wp-content/uploads/', 'Uploads directory listing', 'LOW'),
            ('wp-content/debug.log', 'Debug log exposed', 'HIGH'),
            ('wp-content/backup/', 'Backups exposed', 'CRITICAL'),
            ('wp-content/backups/', 'Backups exposed', 'CRITICAL'),
            ('wp-includes/', 'WP Includes directory', 'LOW'),
            ('.htaccess', 'htaccess exposed', 'MEDIUM'),
            ('readme.html', 'WP version disclosure', 'LOW'),
            ('license.txt', 'WP version disclosure', 'LOW'),
            ('wp-admin/install.php', 'Installation script exposed', 'HIGH'),
            ('xmlrpc.php', 'XML-RPC enabled', 'MEDIUM'),
        ]
    },
    'drupal': {
        'name': 'Drupal',
        'paths': [
            ('sites/default/settings.php', 'Settings exposed', 'CRITICAL'),
            ('sites/default/files/', 'Files directory', 'LOW'),
            ('CHANGELOG.txt', 'Version disclosure', 'LOW'),
            ('core/CHANGELOG.txt', 'Version disclosure', 'LOW'),
            ('core/install.php', 'Install script exposed', 'HIGH'),
            ('update.php', 'Update script exposed', 'HIGH'),
        ]
    },
    'joomla': {
        'name': 'Joomla',
        'paths': [
            ('configuration.php', 'Config exposed', 'CRITICAL'),
            ('configuration.php.bak', 'Config backup exposed', 'CRITICAL'),
            ('administrator/', 'Admin panel', 'INFO'),
            ('tmp/', 'Temp directory exposed', 'MEDIUM'),
            ('logs/', 'Logs directory exposed', 'HIGH'),
        ]
    },
    'springboot': {
        'name': 'Spring Boot',
        'paths': [
            ('actuator/', 'Actuator endpoints exposed', 'HIGH'),
            ('actuator/health', 'Health endpoint', 'LOW'),
            ('actuator/env', 'Environment variables exposed', 'CRITICAL'),
            ('actuator/heapdump', 'Heap dump exposed', 'CRITICAL'),
            ('actuator/threaddump', 'Thread dump exposed', 'HIGH'),
            ('actuator/mappings', 'URL mappings exposed', 'MEDIUM'),
            ('actuator/configprops', 'Config properties exposed', 'CRITICAL'),
            ('actuator/beans', 'Spring beans exposed', 'MEDIUM'),
            ('actuator/metrics', 'Metrics exposed', 'LOW'),
            ('swagger-ui.html', 'Swagger UI exposed', 'MEDIUM'),
            ('v2/api-docs', 'API docs exposed', 'MEDIUM'),
            ('v3/api-docs', 'API docs exposed', 'MEDIUM'),
            ('application.properties', 'App properties exposed', 'CRITICAL'),
            ('application.yml', 'App config exposed', 'CRITICAL'),
        ]
    },
    'aspnet': {
        'name': 'ASP.NET',
        'paths': [
            ('web.config', 'Web config exposed', 'CRITICAL'),
            ('web.config.bak', 'Web config backup exposed', 'CRITICAL'),
            ('appsettings.json', 'App settings exposed', 'CRITICAL'),
            ('appsettings.Development.json', 'Dev settings exposed', 'CRITICAL'),
            ('elmah.axd', 'ELMAH error log exposed', 'HIGH'),
            ('trace.axd', 'Trace exposed', 'HIGH'),
            ('bin/', 'Binaries exposed', 'MEDIUM'),
            ('App_Data/', 'App data exposed', 'HIGH'),
        ]
    },
    'rails': {
        'name': 'Ruby on Rails',
        'paths': [
            ('config/database.yml', 'Database config exposed', 'CRITICAL'),
            ('config/secrets.yml', 'Secrets exposed', 'CRITICAL'),
            ('config/credentials.yml.enc', 'Encrypted credentials', 'LOW'),
            ('config/master.key', 'Master key exposed', 'CRITICAL'),
            ('.env', 'Environment exposed', 'CRITICAL'),
            ('db/schema.rb', 'Database schema exposed', 'MEDIUM'),
            ('db/seeds.rb', 'Database seeds exposed', 'MEDIUM'),
            ('log/', 'Logs directory exposed', 'HIGH'),
            ('log/production.log', 'Production log exposed', 'HIGH'),
            ('tmp/', 'Temp directory exposed', 'MEDIUM'),
            ('Gemfile', 'Dependencies exposed', 'LOW'),
            ('Gemfile.lock', 'Dependencies lock exposed', 'LOW'),
        ]
    },
    'php': {
        'name': 'PHP',
        'paths': [
            ('phpinfo.php', 'PHP info exposed', 'HIGH'),
            ('info.php', 'PHP info exposed', 'HIGH'),
            ('test.php', 'Test file exposed', 'MEDIUM'),
            ('debug.php', 'Debug file exposed', 'HIGH'),
            ('.htaccess', 'htaccess exposed', 'MEDIUM'),
            ('config.php', 'Config exposed', 'CRITICAL'),
            ('config.php.bak', 'Config backup exposed', 'CRITICAL'),
            ('config.inc.php', 'Config inc exposed', 'CRITICAL'),
            ('database.php', 'Database config exposed', 'CRITICAL'),
            ('db.php', 'DB config exposed', 'CRITICAL'),
            ('conn.php', 'Connection config exposed', 'CRITICAL'),
            ('connect.php', 'Connection config exposed', 'CRITICAL'),
            ('includes/', 'Includes directory exposed', 'MEDIUM'),
            ('inc/', 'Inc directory exposed', 'MEDIUM'),
            ('lib/', 'Lib directory exposed', 'MEDIUM'),
            ('backup/', 'Backup directory exposed', 'CRITICAL'),
            ('backups/', 'Backups directory exposed', 'CRITICAL'),
            ('sql/', 'SQL directory exposed', 'CRITICAL'),
            ('dump.sql', 'SQL dump exposed', 'CRITICAL'),
            ('database.sql', 'Database dump exposed', 'CRITICAL'),
            ('logs/', 'Logs directory exposed', 'HIGH'),
            ('log/', 'Log directory exposed', 'HIGH'),
            ('temp/', 'Temp directory exposed', 'MEDIUM'),
            ('tmp/', 'Tmp directory exposed', 'MEDIUM'),
            ('cache/', 'Cache directory exposed', 'MEDIUM'),
            ('upload/', 'Upload directory exposed', 'MEDIUM'),
            ('uploads/', 'Uploads directory exposed', 'MEDIUM'),
        ]
    },
    'codeigniter': {
        'name': 'CodeIgniter',
        'paths': [
            ('application/config/config.php', 'Config exposed', 'HIGH'),
            ('application/config/database.php', 'DB config exposed', 'CRITICAL'),
            ('application/logs/', 'Logs exposed', 'HIGH'),
            ('system/', 'System directory exposed', 'MEDIUM'),
            ('.env', 'Environment exposed', 'CRITICAL'),
        ]
    },
    'yii': {
        'name': 'Yii',
        'paths': [
            ('config/db.php', 'DB config exposed', 'CRITICAL'),
            ('config/web.php', 'Web config exposed', 'HIGH'),
            ('runtime/', 'Runtime directory exposed', 'HIGH'),
            ('runtime/logs/', 'Logs exposed', 'HIGH'),
        ]
    },
    'cakephp': {
        'name': 'CakePHP',
        'paths': [
            ('config/app.php', 'App config exposed', 'HIGH'),
            ('config/app_local.php', 'Local config exposed', 'CRITICAL'),
            ('logs/', 'Logs exposed', 'HIGH'),
            ('tmp/', 'Tmp directory exposed', 'MEDIUM'),
            ('tmp/cache/', 'Cache exposed', 'MEDIUM'),
            ('tmp/sessions/', 'Sessions exposed', 'CRITICAL'),
        ]
    },
}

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

    def _add_vuln(self, vuln_type: str, severity: str, description: str,
                  evidence: str = None, confidence: str = 'medium',
                  source: str = 'tech_detector', **extra):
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

    def detect_all(self, check_sensitive_paths=True):
        """Main detection function
        
        Args:
            check_sensitive_paths: If True, also check for technology-specific sensitive paths
        """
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

            # Detect GraphQL endpoints
            self.detect_graphql()

            # Check for known vulnerabilities
            self.check_vulnerabilities()
            
            # Check technology-specific sensitive paths
            if check_sensitive_paths:
                print(f"[*] Checking technology-specific sensitive paths...")
                exposed = self.check_tech_specific_paths()
                if exposed:
                    print(f"[!] Found {len(exposed)} exposed sensitive paths!")
                    for exp in exposed:
                        print(f"    [{exp['severity']}] {exp['full_url']} - {exp['description']}")

        except Exception as e:
            print(f"[!] Error detecting technologies: {e}")

        return self.technologies, self.vulnerabilities

    def detect_graphql(self):
        """Detect GraphQL endpoint presence"""
        graphql_paths = ['/graphql', '/api/graphql', '/v1/graphql', '/query', '/gql']
        
        for path in graphql_paths:
            try:
                test_url = urljoin(self.url, path)
                resp = self.session.post(
                    test_url,
                    json={'query': '{__typename}'},
                    timeout=5,
                    verify=False
                )
                
                if resp.status_code in [200, 400]:
                    try:
                        data = resp.json()
                        if 'data' in data or 'errors' in data:
                            print(f"[+] GraphQL endpoint detected: {test_url}")
                            self.technologies['frameworks'].append({
                                'name': 'GraphQL',
                                'endpoint': path,
                                'confidence': 'high',
                                'source': 'Endpoint probe'
                            })
                            return True
                    except:
                        pass
            except:
                continue
        
        return False

    def detect_from_cookies(self, cookies_dict):
        """Detect language/framework from cookies - HIGHLY RELIABLE"""
        cookie_signatures = {
            'JSESSIONID': ('Java', 'high', 'Session cookie indicates Java Servlet/JSP application'),
            'PHPSESSID': ('PHP', 'high', 'Session cookie indicates PHP application'),
            'ASP.NET_SessionId': ('.NET', 'high', 'Session cookie indicates ASP.NET application'),
            'ASPSESSIONID': ('.NET Classic ASP', 'high', 'Classic ASP session'),
            '__RequestVerificationToken': ('.NET MVC', 'high', 'ASP.NET MVC anti-forgery token'),
            'laravel_session': ('Laravel', 'high', 'Laravel framework session'),
            'XSRF-TOKEN': ('Laravel/Angular', 'medium', 'CSRF protection (Laravel or Angular)'),
            'connect.sid': ('Node.js/Express', 'high', 'Express.js session cookie'),
            'rack.session': ('Ruby/Rails', 'high', 'Ruby on Rails session'),
            '_session_id': ('Rails/Sinatra', 'high', 'Ruby framework session'),
            'sessionid': ('Django/Python', 'medium', 'Django or Python framework'),
            'csrftoken': ('Django', 'high', 'Django CSRF token'),
            '__cfduid': ('Cloudflare', 'high', 'Cloudflare CDN'),
            '_ga': ('Google Analytics', 'medium', 'Google Analytics tracking'),
            'AWSALB': ('AWS ALB', 'high', 'AWS Application Load Balancer'),
        }
        
        for cookie_name, (tech, confidence, description) in cookie_signatures.items():
            if cookie_name in cookies_dict:
                # Determine if it's language, framework, or server
                if tech in ['Java', 'PHP', '.NET', '.NET Classic ASP', 'Ruby', 'Python']:
                    if not any(t['name'] == tech for t in self.technologies['languages']):
                        self.technologies['languages'].append({
                            'name': tech,
                            'confidence': confidence,
                            'source': f'Cookie: {cookie_name}',
                            'evidence': description
                        })
                elif tech in ['Laravel', 'Rails', 'Django', 'Node.js/Express']:
                    if not any(t['name'] == tech for t in self.technologies['frameworks']):
                        self.technologies['frameworks'].append({
                            'name': tech,
                            'confidence': confidence,
                            'source': f'Cookie: {cookie_name}',
                            'evidence': description
                        })
                else:
                    if not any(t['name'] == tech for t in self.technologies['servers']):
                        self.technologies['servers'].append({
                            'name': tech,
                            'confidence': confidence,
                            'source': f'Cookie: {cookie_name}'
                        })
    
    def detect_from_headers(self, headers):
        """Detect from HTTP headers"""
        # Check cookies first - most reliable
        cookies_str = headers.get('Set-Cookie', '')
        cookies_dict = {}
        if cookies_str:
            for cookie_part in cookies_str.split(';'):
                if '=' in cookie_part:
                    key = cookie_part.split('=')[0].strip()
                    cookies_dict[key] = True
        self.detect_from_cookies(cookies_dict)
        
        # X-Powered-By header - direct language/framework detection
        if 'X-Powered-By' in headers:
            powered_by = headers['X-Powered-By']
            
            # PHP detection with version
            php_match = re.search(r'PHP[/\s]*([\d.]+)', powered_by, re.IGNORECASE)
            if php_match:
                version = php_match.group(1)
                self.technologies['languages'].append({
                    'name': 'PHP',
                    'version': version,
                    'confidence': 'high',
                    'source': 'X-Powered-By header'
                })
                # Check if PHP is outdated
                if version.startswith('5.') or version.startswith('7.0') or version.startswith('7.1'):
                    self._add_vuln(
                        'Outdated Software',
                        'HIGH',
                        f'PHP {version} is End-of-Life and unsupported',
                        f'X-Powered-By header or meta tag shows PHP/{version}',
                        'high',
                        'php version detection',
                        recommendation='Upgrade to PHP 8.1 or higher',
                        cve='Multiple CVEs exist for old PHP versions'
                    )
            
            # ASP.NET detection
            if 'ASP.NET' in powered_by:
                self.technologies['languages'].append({
                    'name': '.NET',
                    'confidence': 'high',
                    'source': 'X-Powered-By header'
                })
                if 'ASP.NET MVC' in powered_by:
                    self.technologies['frameworks'].append({
                        'name': 'ASP.NET MVC',
                        'confidence': 'high',
                        'source': 'X-Powered-By header'
                    })
        
        # X-AspNet-Version - .NET version
        if 'X-AspNet-Version' in headers:
            version = headers['X-AspNet-Version']
            self.technologies['languages'].append({
                'name': '.NET',
                'version': version,
                'confidence': 'high',
                'source': 'X-AspNet-Version header'
            })
        
        # X-AspNetMvc-Version - MVC version
        if 'X-AspNetMvc-Version' in headers:
            version = headers['X-AspNetMvc-Version']
            self.technologies['frameworks'].append({
                'name': 'ASP.NET MVC',
                'version': version,
                'confidence': 'high',
                'source': 'X-AspNetMvc-Version header'
            })
        
        # Server detection
        if 'Server' in headers:
            server = headers['Server']
            
            # Apache Tomcat (commonly used with Java)
            if 'Coyote' in server or 'Tomcat' in server:
                # Extract version if present
                tomcat_match = re.search(r'Tomcat[/\s]*([\d.]+)', server, re.IGNORECASE)
                if tomcat_match:
                    version = tomcat_match.group(1)
                    self.technologies['servers'].append({
                        'name': 'Apache Tomcat',
                        'version': version,
                        'confidence': 'high',
                        'source': 'Server header'
                    })
                else:
                    self.technologies['servers'].append({
                        'name': 'Apache Tomcat',
                        'confidence': 'high',
                        'source': 'Server header (Coyote connector)'
                    })
                
                # If Tomcat detected and no Java yet, add Java
                if not any(t['name'] == 'Java' for t in self.technologies['languages']):
                    self.technologies['languages'].append({
                        'name': 'Java',
                        'confidence': 'high',
                        'source': 'Apache Tomcat detected'
                    })
            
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
        
        # Detect PHP from .php file references in HTML
        if '.php' in html and not any(t['name'] == 'PHP' for t in self.technologies['languages']):
            self.technologies['languages'].append({
                'name': 'PHP',
                'confidence': 'medium',
                'source': '.php file references in HTML'
            })
        
        # Detect Java/JSP from .jsp file references
        if '.jsp' in html and not any(t['name'] == 'Java' for t in self.technologies['languages']):
            self.technologies['languages'].append({
                'name': 'Java',
                'confidence': 'high',
                'source': '.jsp file references in HTML'
            })
        
        # Detect ASP.NET from .aspx file references
        if '.aspx' in html and not any(t['name'] == '.NET' for t in self.technologies['languages']):
            self.technologies['languages'].append({
                'name': '.NET',
                'confidence': 'high',
                'source': '.aspx file references in HTML'
            })
        
        # Detect Ruby from .rb file references
        if '.rb' in html and not any(t['name'] == 'Ruby' for t in self.technologies['languages']):
            self.technologies['languages'].append({
                'name': 'Ruby',
                'confidence': 'medium',
                'source': '.rb file references in HTML'
            })
        
        # Detect Python from .py file references
        if '.py' in html and not any(t['name'] == 'Python' for t in self.technologies['languages']):
            self.technologies['languages'].append({
                'name': 'Python',
                'confidence': 'medium',
                'source': '.py file references in HTML'
            })
        
        # Detect databases from error messages or comments
        database_patterns = {
            'MySQL': [r'mysql', r'mysqli_', r'PDOException.*mysql'],
            'PostgreSQL': [r'postgresql', r'pg_query', r'PDOException.*pgsql'],
            'MongoDB': [r'mongodb', r'MongoClient', r'db\.collection'],
            'MSSQL': [r'microsoft sql server', r'mssql', r'sqlsrv_'],
            'Oracle': [r'oracle', r'oci_connect', r'ORA-\d+'],
            'Redis': [r'redis', r'REDIS', r'redis-server'],
            'SQLite': [r'sqlite', r'PDOException.*sqlite'],
        }
        
        html_lower = html.lower()
        for db_name, patterns in database_patterns.items():
            for pattern in patterns:
                if re.search(pattern, html_lower) and not any(t['name'] == db_name for t in self.technologies['databases']):
                    self.technologies['databases'].append({
                        'name': db_name,
                        'confidence': 'medium',
                        'source': 'Pattern match in HTML/errors'
                    })
                    break
        if re.search(r'\.php[\"\'\?\s>]', html):
            if not any(tech.get('name') == 'PHP' for tech in self.technologies['languages']):
                self.technologies['languages'].append({
                    'name': 'PHP',
                    'confidence': 'medium',
                    'source': '.php file references'
                })

    def detect_cms(self, html, headers):
        """Detect CMS by fingerprinting - more strict detection"""

        # WordPress detection - require multiple signs for high confidence
        wordpress_strong_signs = [
            '/wp-content/',
            '/wp-includes/',
            '/wp-json/',
            'wp-embed.min.js',
        ]
        wordpress_weak_signs = [
            'wp-',
            '/xmlrpc.php',
        ]

        # Need at least 2 strong signs OR 1 strong + 2 weak
        strong_count = sum(1 for sign in wordpress_strong_signs if sign in html.lower())
        weak_count = sum(1 for sign in wordpress_weak_signs if sign in html.lower())
        
        if strong_count >= 2 or (strong_count >= 1 and weak_count >= 2):
            if not any(tech.get('name') == 'WordPress' for tech in self.technologies['cms']):
                self.technologies['cms'].append({
                    'name': 'WordPress',
                    'confidence': 'high' if strong_count >= 2 else 'medium',
                    'source': 'content fingerprinting'
                })

        # Laravel detection
        laravel_signs = [
            'laravel_session',
            'XSRF-TOKEN',
            '/vendor/laravel',
        ]

        if any(sign in html.lower() for sign in laravel_signs):
            # If Laravel is detected, DON'T add WordPress/Joomla (they're incompatible)
            self.technologies['frameworks'].append({
                'name': 'Laravel',
                'confidence': 'high',
                'source': 'content fingerprinting'
            })
            self.technologies['languages'].append({
                'name': 'PHP',
                'confidence': 'high'
            })
            return  # Exit early - Laravel is the framework, not a CMS

        # Django detection
        if 'csrfmiddlewaretoken' in html.lower():
            self.technologies['frameworks'].append({
                'name': 'Django',
                'confidence': 'high'
            })
            self.technologies['languages'].append({
                'name': 'Python',
                'confidence': 'high'
            })
            return  # Exit early - Django is the framework

        # Joomla - require specific Joomla markers, not just /administrator/
        joomla_signs = [
            'joomla',
            '/components/com_',
            '/modules/mod_',
            'option=com_',
            'Itemid=',
        ]
        if sum(1 for sign in joomla_signs if sign.lower() in html.lower()) >= 2:
            if not any(tech.get('name') == 'Joomla' for tech in self.technologies['cms']):
                self.technologies['cms'].append({
                    'name': 'Joomla',
                    'confidence': 'medium',
                    'source': 'content fingerprinting'
                })

        # Ghost CMS - require specific Ghost markers
        ghost_signs = [
            'ghost.org',
            'ghost-',
            'content="Ghost',
            '/ghost/api/',
        ]
        if sum(1 for sign in ghost_signs if sign.lower() in html.lower()) >= 2:
            if not any(tech.get('name') == 'Ghost' for tech in self.technologies['cms']):
                self.technologies['cms'].append({
                    'name': 'Ghost',
                    'confidence': 'medium',
                    'source': 'content fingerprinting'
                })

        # REMOVED: Generic path detection (/admin/, /administrator/, /ghost/)
        # These are too generic and cause false positives

    def detect_js_frameworks(self, html):
        """Detect JavaScript frameworks - with stricter patterns"""

        # Each framework needs multiple indicators for high confidence
        frameworks = {
            # React - needs actual React references
            'React': {
                'strong': [r'react-dom', r'__REACT_DEVTOOLS', r'data-reactroot', r'data-reactid'],
                'weak': [r'react\.production\.min\.js', r'react\.development\.js'],
                'min_strong': 1,
            },
            # Vue.js - needs Vue-specific patterns
            'Vue.js': {
                'strong': [r'__VUE__', r'Vue\.createApp', r'v-cloak', r'v-if=', r'v-for=', r':is='],
                'weak': [r'vue\.js', r'vue\.min\.js', r'vue@'],
                'min_strong': 1,
            },
            # Angular - needs Angular-specific patterns (not just ng-)
            'Angular': {
                'strong': [r'ng-version=', r'<app-root', r'angular\.json', r'__ANGULAR_DEVTOOLS', r'\*ngFor', r'\*ngIf', r'ngModel'],
                'weak': [r'angular\.min\.js', r'@angular/core', r'zone\.js'],
                'min_strong': 1,
            },
            # jQuery - common
            'jQuery': {
                'strong': [r'jquery\.min\.js', r'jquery-\d', r'jQuery\.fn'],
                'weak': [r'jquery'],
                'min_strong': 1,
            },
            # Next.js
            'Next.js': {
                'strong': [r'__NEXT_DATA__', r'/_next/static', r'next/head'],
                'weak': [r'_next/'],
                'min_strong': 1,
            },
            # Nuxt.js
            'Nuxt.js': {
                'strong': [r'__NUXT__', r'nuxt\.config'],
                'weak': [r'/_nuxt/'],
                'min_strong': 1,
            },
            # Svelte
            'Svelte': {
                'strong': [r'__svelte', r'svelte-'],
                'weak': [r'svelte'],
                'min_strong': 1,
            },
        }

        for framework, patterns in frameworks.items():
            strong_count = sum(1 for p in patterns['strong'] if re.search(p, html, re.IGNORECASE))
            weak_count = sum(1 for p in patterns['weak'] if re.search(p, html, re.IGNORECASE))
            
            if strong_count >= patterns['min_strong'] or (strong_count > 0 and weak_count >= 2):
                if not any(tech.get('name') == framework for tech in self.technologies['frameworks']):
                    self.technologies['frameworks'].append({
                        'name': framework,
                        'confidence': 'high' if strong_count >= patterns['min_strong'] else 'medium',
                        'source': 'JavaScript detection'
                    })

        # Detect bundlers
        if 'webpack' in html.lower():
            self.technologies['libraries'].append({
                'name': 'Webpack',
                'confidence': 'high'
            })

        # Check for source maps (potential info leak)
        if '.map' in html and 'sourceMappingURL' in html:
            self._add_vuln(
                vuln_type='Information Disclosure',
                severity='LOW',
                description='Source maps exposed (may leak source code)',
                evidence='Found .map and sourceMappingURL in HTML response',
                confidence='high',
                source='source map detection',
                recommendation='Disable source maps in production'
            )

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

                    self._add_vuln(
                        vuln_type='Information Disclosure',
                        severity='MEDIUM',
                        description=f'Database error messages exposed ({db})',
                        evidence=f'Pattern "{pattern}" matched in page response',
                        confidence='high',
                        source='database error detection',
                        recommendation='Disable detailed error messages in production'
                    )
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
                    self._add_vuln(
                        vuln_type='Outdated Software',
                        severity='HIGH',
                        description=f'PHP {version} is End-of-Life and unsupported',
                        evidence=f'X-Powered-By header or meta tag shows PHP/{version}',
                        confidence='high',
                        source='php version detection',
                        recommendation='Upgrade to PHP 8.1 or higher',
                        cve='Multiple CVEs exist for old PHP versions'
                    )

        # Check WordPress versions
        for tech in self.technologies['cms']:
            if tech.get('name') == 'WordPress' and 'version' in tech:
                version = tech['version']
                # Latest WP version (as of 2025) is 6.x
                if version.startswith('4.') or version.startswith('5.'):
                    self._add_vuln(
                        vuln_type='Outdated CMS',
                        severity='CRITICAL',
                        description=f'WordPress {version} is outdated and vulnerable',
                        evidence=f'WordPress version {version} detected from HTML patterns',
                        confidence='high',
                        source='wordpress version detection',
                        recommendation='Update to WordPress 6.x immediately',
                        cve='Multiple CVEs - check https://wpvulndb.com'
                    )

    def check_tech_specific_paths(self, callback=None):
        """
        Check for technology-specific sensitive paths based on detected technologies.
        This is called after technology detection to check paths relevant to the stack.
        
        Args:
            callback: Optional callback function(path, status, severity) for progress updates
        
        Returns:
            List of exposed paths with details
        """
        exposed_paths = []
        
        # Map detected technologies to their path definitions
        tech_mapping = {
            'Laravel': 'laravel',
            'Symfony': 'symfony',
            'Django': 'django',
            'Flask': 'flask',
            'Node.js': 'nodejs',
            'Express': 'express',
            'Express.js': 'express',
            'Next.js': 'nextjs',
            'React': 'react',
            'Angular': 'angular',
            'Vue': 'vue',
            'Vue.js': 'vue',
            'WordPress': 'wordpress',
            'Drupal': 'drupal',
            'Joomla': 'joomla',
            'Spring Boot': 'springboot',
            'ASP.NET': 'aspnet',
            'Ruby on Rails': 'rails',
            'PHP': 'php',
            'CodeIgniter': 'codeigniter',
            'Yii': 'yii',
            'CakePHP': 'cakephp',
        }
        
        # Collect all detected technology names
        detected_tech_names = set()
        
        for category in ['cms', 'frameworks', 'languages', 'js_libraries']:
            for tech in self.technologies.get(category, []):
                name = tech.get('name', '')
                detected_tech_names.add(name)
        
        # Also check for common generic PHP check if PHP is detected
        if 'PHP' in detected_tech_names:
            detected_tech_names.add('PHP')
        
        # Map to our path definitions
        techs_to_check = set()
        for name in detected_tech_names:
            if name in tech_mapping:
                techs_to_check.add(tech_mapping[name])
        
        # Always check PHP paths for PHP-based technologies
        php_techs = ['laravel', 'symfony', 'wordpress', 'drupal', 'joomla', 'codeigniter', 'yii', 'cakephp']
        if any(t in techs_to_check for t in php_techs):
            techs_to_check.add('php')
        
        # If no specific tech detected, at least check common paths
        if not techs_to_check:
            # Check some generic paths that could exist on any site
            techs_to_check = {'php', 'nodejs'}
        
        # Check paths for each detected technology
        checked_paths = set()  # Avoid duplicates
        
        for tech_key in techs_to_check:
            if tech_key not in TECH_SENSITIVE_PATHS:
                continue
                
            tech_info = TECH_SENSITIVE_PATHS[tech_key]
            tech_name = tech_info['name']
            
            for path_tuple in tech_info['paths']:
                path, description, severity = path_tuple
                
                # Skip if already checked
                if path in checked_paths:
                    continue
                checked_paths.add(path)
                
                # Skip wildcard patterns (would need globbing)
                if '*' in path:
                    continue
                
                try:
                    full_url = urljoin(self.url if self.url.endswith('/') else self.url + '/', path)
                    
                    response = requests.get(
                        full_url, 
                        timeout=5,
                        headers={'User-Agent': 'Mozilla/5.0 Security Scanner'},
                        verify=False,
                        allow_redirects=False
                    )
                    
                    if callback:
                        callback(path, response.status_code, severity)
                    
                    # Check if accessible
                    is_exposed = False
                    evidence_details = ""
                    
                    if response.status_code == 200:
                        content = response.text
                        content_lower = content.lower()
                        content_type = response.headers.get('Content-Type', '').lower()
                        
                        # Validate it's not HTML/SPA fallback
                        is_spa_fallback = any([
                            '<app-root>' in content_lower,
                            '<div id="root">' in content_lower,
                            '<div id="app">' in content_lower,
                        ]) and all([
                            '<html' in content_lower,
                            '<head>' in content_lower or '<body>' in content_lower
                        ])
                        
                        if is_spa_fallback:
                            continue  # Skip SPA fallback responses
                        
                        # Directory listing detection
                        if 'Index of' in content or 'Directory listing' in content:
                            is_exposed = True
                            evidence_details = "Directory listing enabled"
                            if severity == 'LOW':
                                severity = 'MEDIUM'
                        
                        # .env file detection
                        elif path.endswith('.env') or '.env' in path:
                            if '=' in content and ('APP_KEY' in content or 'DB_' in content or 'SECRET' in content):
                                is_exposed = True
                                evidence_details = "Environment file with sensitive variables exposed"
                                severity = 'CRITICAL'
                        
                        # Log file detection
                        elif 'log' in path.lower():
                            if 'Stack trace' in content or 'Exception' in content or 'error' in content_lower:
                                is_exposed = True
                                evidence_details = "Log file with error details exposed"
                        
                        # Config file detection
                        elif 'config' in path.lower() or path.endswith('.php') or path.endswith('.yml') or path.endswith('.yaml'):
                            if ('<?php' in content or 'password' in content_lower or 
                                'database' in content_lower or 'secret' in content_lower):
                                is_exposed = True
                                evidence_details = "Configuration file with potential credentials exposed"
                        
                        # SQL file detection
                        elif path.endswith('.sql'):
                            if 'CREATE TABLE' in content or 'INSERT INTO' in content:
                                is_exposed = True
                                evidence_details = "SQL dump file exposed"
                                severity = 'CRITICAL'
                        
                        # JSON config detection
                        elif path.endswith('.json'):
                            if 'password' in content.lower() or 'secret' in content.lower() or 'key' in content.lower():
                                is_exposed = True
                                evidence_details = "JSON config with sensitive data exposed"
                        
                        # Default: if there's content and it's not an error page
                        elif len(content) > 100:
                            # Check it's not just an error page
                            error_indicators = ['404', 'not found', 'forbidden', 'error', 'denied']
                            if not any(ind in content.lower() for ind in error_indicators):
                                if 'application/' in content_type or 'text/' in content_type:
                                    is_exposed = True
                                    evidence_details = f"File accessible ({len(content)} bytes)"
                    
                    # 403 on directories could still indicate they exist
                    elif response.status_code == 403 and path.endswith('/'):
                        # Directory exists but listing disabled - note but lower severity
                        pass
                    
                    if is_exposed:
                        exposed_paths.append({
                            'path': path,
                            'full_url': full_url,
                            'technology': tech_name,
                            'description': description,
                            'severity': severity,
                            'evidence': evidence_details,
                            'status_code': response.status_code
                        })
                        
                        # Add as vulnerability
                        self._add_vuln(
                            vuln_type='Sensitive Path Exposure',
                            severity=severity,
                            description=f'{tech_name}: {description}',
                            evidence=f'Path: {full_url}\n{evidence_details}',
                            confidence='high',
                            source='tech_specific_path_scan',
                            recommendation=f'Restrict access to {path} via server configuration. Add to .htaccess or nginx config to deny access.',
                        )
                        
                except Exception as e:
                    # Path not accessible or timeout - that's fine
                    pass
        
        return exposed_paths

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
