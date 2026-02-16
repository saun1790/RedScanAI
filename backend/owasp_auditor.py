#!/usr/bin/env python3
"""
OWASP Top 10 Security Auditor
Complete security audit tool integrating Kali Linux tools
Based on OWASP Top 10 2021
"""

import sys
import os
import subprocess
import json
import time
import signal
import re
from datetime import datetime
from urllib.parse import urlparse
import shutil

# Import vulnerability deduplicator
try:
    from vulnerability_deduplicator import deduplicate_vulnerabilities
    DEDUPLICATOR_AVAILABLE = True
except ImportError:
    DEDUPLICATOR_AVAILABLE = False
    print("[!] Warning: Vulnerability deduplicator not found, duplicates may appear")

# Import intelligent scanners
try:
    from scanners.advanced_tech_detector import TechDetector
    from scanners.wordpress_scanner import WordPressScanner
    from scanners.laravel_scanner import LaravelScanner
    from scanners.nodejs_scanner import NodeJSScanner
    from scanners.generic_web_scanner import GenericWebScanner
    from scanners.waf_evasion import WAFEvasion
    from scanners.advanced_sqlmap import AdvancedSQLMap
    from scanners.openvas_scanner import OpenVASScanner
    from scanners.nuclei_scanner import NucleiScanner
    from scanners.ssl_certificate_scanner import SSLCertificateScanner
    # New v6.0 scanners
    from scanners.nosql_scanner import NoSQLScanner
    from scanners.xxe_scanner import XXEScanner
    from scanners.ssti_scanner import SSTIScanner
    from scanners.graphql_scanner import GraphQLScanner
    from scanners.jwt_scanner import JWTScanner
    from scanners.springboot_scanner import SpringBootScanner
    from scanners.django_scanner import DjangoScanner
    from scanners.flask_scanner import FlaskScanner
    # New v7.0 scanners - Enhanced detection
    from scanners.source_map_analyzer import SourceMapAnalyzer, analyze_source_maps_sync
    from scanners.exposed_config_analyzer import ExposedConfigAnalyzer, analyze_exposed_configs_sync
    from ai_vulnerability_analyzer import AIVulnerabilityAnalyzer
    INTELLIGENT_SCANNERS_AVAILABLE = True
except ImportError as e:
    INTELLIGENT_SCANNERS_AVAILABLE = False
    print(f"[!] Warning: Intelligent scanners not found ({e}), some features will be limited")

class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

class OWASPAuditor:
    """OWASP Top 10 Security Auditor"""

    def __init__(
        self,
        target: str,
        output_dir: str = None,
        options: dict = None,
        verify_ssl: bool = True,
        command_timeout: int = 300,
        command_retries: int = 0,
        process_tracker: dict | None = None,
        skip_confirmation: bool = False,
    ):
        self.target = target
        self.domain = urlparse(target).netloc or target
        self.output_dir = os.path.abspath(output_dir) if output_dir else f"audit_{self.domain}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.skip_confirmation = skip_confirmation
        self.results = {}
        self.tools_available = {}
        self.vulnerabilities = []  # Store vulnerabilities as instance attribute

        self.verify_ssl = verify_ssl
        self.command_timeout = int(command_timeout)
        self.command_retries = int(command_retries)
        self.process_tracker = process_tracker or {}

        # Parse scan options
        self.options = options or {}
        self.target_type = self.options.get('target_type', 'web')
        self.technologies = self.options.get('technologies', [])
        self.database_type = self.options.get('database', None)

        # Tuning flags
        self.deep_scan = bool(self.options.get('deep_scan', False))
        self.sqlmap_level = int(self.options.get('sqlmap_level', 3 if self.deep_scan else 1))
        self.sqlmap_risk = int(self.options.get('sqlmap_risk', 2 if self.deep_scan else 1))
        self.sqlmap_crawl = int(self.options.get('sqlmap_crawl', 3 if self.deep_scan else 2))
        self.sqlmap_timeout = int(self.options.get('sqlmap_timeout', self.command_timeout))
        self.sqlmap_techniques = self.options.get('sqlmap_techniques')

        self.nuclei_rate_limit = int(self.options.get('nuclei_rate_limit', 100 if self.deep_scan else 100))  # BALANCED for 16GB RAM (with 14GB used)
        self.nuclei_concurrency = int(self.options.get('nuclei_concurrency', 15 if self.deep_scan else 15))  # BALANCED for 16GB RAM
        self.nuclei_tags = self.options.get('nuclei_tags', 'cve,misconfig,exposure,default-logins')

        self.httpx_rate = int(self.options.get('httpx_rate', 50 if self.deep_scan else 30))
        self.httpx_ports = self.options.get('httpx_ports', '80,443,8080,8443,8000,9000')

        self.ffuf_rate = int(self.options.get('ffuf_rate', 50 if self.deep_scan else 30))

        self.katana_depth = int(self.options.get('katana_depth', 3 if self.deep_scan else 2))
        self.katana_concurrency = int(self.options.get('katana_concurrency', 10 if self.deep_scan else 5))

        self.naabu_rate = int(self.options.get('naabu_rate', 1000 if self.deep_scan else 500))
        self.naabu_top_ports = int(self.options.get('naabu_top_ports', 200 if self.deep_scan else 100))
        self.naabu_port_list = self.options.get('naabu_ports')  # Optional comma-separated ports

        # Print configuration
        print(f"{Colors.CYAN}[*] Scan Configuration:{Colors.RESET}")
        print(f"    Target Type: {self.target_type}")
        if self.technologies:
            print(f"    Technologies: {', '.join(self.technologies)}")
        if self.database_type:
            print(f"    Database: {self.database_type}")
        print()

        os.makedirs(self.output_dir, exist_ok=True)
        self.check_tools()

    def check_tools(self):
        """Check which Kali tools are available (including venv Python tools)"""
        tools = [
            'nmap', 'nikto', 'sqlmap', 'dirb', 'gobuster',
            'testssl.sh', 'whatweb', 'wafw00f', 'sslyze', 'nuclei',
            'ffuf', 'subfinder', 'httpx', 'wapiti', 'commix', 'naabu', 'katana',
            'dalfox', 'arjun', 'ghauri', 'dirsearch'
        ]
        
        # Python tools that may be installed in venv
        # NOTE: httpx from ProjectDiscovery is a GO tool, not Python - use system binary
        python_tools = ['arjun', 'ghauri', 'dirsearch', 'wafw00f', 'commix', 'wapiti']
        
        # Get venv bin path (relative to this script)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        venv_bin = os.path.join(script_dir, 'venv', 'bin')

        print(f"{Colors.CYAN}[*] Checking available tools...{Colors.RESET}")
        for tool in tools:
            tool_path = None
            
            # For Python tools, prioritize venv over system PATH
            if tool in python_tools:
                venv_tool_path = os.path.join(venv_bin, tool)
                if os.path.isfile(venv_tool_path) and os.access(venv_tool_path, os.X_OK):
                    tool_path = venv_tool_path
            
            # If not found in venv (or not a Python tool), check system PATH
            if not tool_path:
                tool_path = shutil.which(tool)
            
            self.tools_available[tool] = tool_path is not None
            # Store the actual path for Python tools
            if tool_path and tool in python_tools:
                setattr(self, f'{tool}_path', tool_path)
            
            status = f"{Colors.GREEN}✓{Colors.RESET}" if self.tools_available[tool] else f"{Colors.RED}✗{Colors.RESET}"
            suffix = " (venv)" if tool_path and venv_bin in str(tool_path) else ""
            print(f"  {status} {tool}{suffix}")
        print()

    def print_banner(self):
        """Print audit banner"""
        banner = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════╗
║{Colors.BOLD}           OWASP TOP 10 SECURITY AUDITOR v4.0                   {Colors.RESET}{Colors.CYAN}║
║         🧠 AI Analysis + Nuclei (9,000+ Templates) + ZAP            ║
║                    Comprehensive Web Security Testing               ║
╚═══════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.YELLOW}Target:{Colors.RESET} {self.target}
{Colors.YELLOW}Domain:{Colors.RESET} {self.domain}
{Colors.YELLOW}Output:{Colors.RESET} {self.output_dir}
{Colors.YELLOW}Date:{Colors.RESET} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{Colors.CYAN}{'═' * 70}{Colors.RESET}
"""
        print(banner)

    def run_lfi_scanner(self):
        """
        Custom LFI/Path Traversal Scanner
        Uses Katana URLs to find file inclusion vulnerabilities
        """
        vulnerabilities = []

        # LFI-prone parameter names
        lfi_params = ['file', 'path', 'page', 'doc', 'document', 'folder', 'root',
                      'pg', 'style', 'pdf', 'template', 'php_path', 'panel']

        # Path traversal payloads
        payloads = [
            '../../../etc/passwd',
            '....//....//....//etc/passwd',
            '/etc/passwd',
            '..%2F..%2F..%2Fetc%2Fpasswd',
            '....\\\\....\\\\....\\\\windows\\\\win.ini',
            '../../../../../../../etc/passwd',
            'php://filter/convert.base64-encode/resource=/etc/passwd',
            'file:///etc/passwd'
        ]

        # Signatures to detect successful LFI
        lfi_signatures = [
            'root:x:0:0',           # Linux /etc/passwd
            'root:.*:0:0',          # Linux /etc/passwd (regex)
            'daemon:',              # Linux /etc/passwd
            'bin:',                 # Linux /etc/passwd
            'nobody:',              # Linux /etc/passwd
            'for 16-bit app support',  # Windows win.ini
            '[fonts]',              # Windows win.ini
            '[extensions]'          # Windows win.ini
        ]

        try:
            # Read Katana URLs
            katana_file = os.path.join(self.output_dir, 'katana_scan.txt')
            if not os.path.exists(katana_file):
                print(f"{Colors.YELLOW}[!] Katana results not found, skipping LFI scan{Colors.RESET}")
                return []

            with open(katana_file, 'r', errors='ignore') as f:
                katana_output = f.read()

            # Extract URLs with LFI-prone parameters
            from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
            import re

            test_urls = []
            for line in katana_output.split('\n'):
                if not line.strip().startswith('http') or '?' not in line:
                    continue

                url = line.strip()
                parsed = urlparse(url)
                params = parse_qs(parsed.query)

                # Check if URL has LFI-prone parameters
                for param_name in params.keys():
                    if any(lfi_param in param_name.lower() for lfi_param in lfi_params):
                        test_urls.append((url, param_name, params))
                        break

            if not test_urls:
                print(f"{Colors.YELLOW}[!] No LFI-prone parameters found in Katana URLs{Colors.RESET}")
                return []

            print(f"{Colors.GREEN}[+] Found {len(test_urls)} URLs with LFI-prone parameters{Colors.RESET}")

            # Test each URL with payloads
            for original_url, param_name, params in test_urls[:10]:  # Limit to 10 URLs
                parsed = urlparse(original_url)

                for payload in payloads:
                    # Build test URL
                    test_params = params.copy()
                    test_params[param_name] = [payload]
                    test_query = urlencode(test_params, doseq=True)
                    test_url = urlunparse((
                        parsed.scheme,
                        parsed.netloc,
                        parsed.path,
                        parsed.params,
                        test_query,
                        ''
                    ))

                    try:
                        # Test with curl (safer than requests)
                        result = subprocess.run(
                            ['curl', '-s', '-L', '--max-time', '10', test_url],
                            capture_output=True,
                            text=True,
                            timeout=15
                        )

                        response = result.stdout

                        # Check for LFI signatures
                        for signature in lfi_signatures:
                            if re.search(signature, response, re.IGNORECASE):
                                vuln = {
                                    'type': 'Local File Inclusion (LFI)',
                                    'severity': 'CRITICAL',
                                    'url': original_url,
                                    'parameter': param_name,
                                    'payload': payload,
                                    'test_url': test_url,
                                    'description': f'Parameter "{param_name}" is vulnerable to Local File Inclusion',
                                    'evidence': response[:500],  # First 500 chars
                                    'signature_matched': signature,
                                    'recommendation': (
                                        '1. Never use user input directly in file paths\n'
                                        '2. Use whitelist of allowed files\n'
                                        '3. Use basename() to strip directory traversal\n'
                                        '4. Disable allow_url_fopen and allow_url_include in PHP\n'
                                        '5. Run web server with minimal file system permissions'
                                    ),
                                    'cwe_id': 'CWE-22',
                                    'verification': f'curl -s "{test_url}" | head -20',
                                    'tool': 'Custom LFI Scanner'
                                }
                                vulnerabilities.append(vuln)
                                print(f"{Colors.RED}[!] LFI FOUND: {param_name} in {parsed.path}{Colors.RESET}")
                                break  # Don't test more payloads for this param

                    except subprocess.TimeoutExpired:
                        continue
                    except Exception as e:
                        continue

        except Exception as e:
            print(f"{Colors.YELLOW}[!] LFI Scanner error: {e}{Colors.RESET}")

        return vulnerabilities

    def run_command(self, cmd: list, output_file: str, description: str, timeout: int | None = None) -> dict:
        """Run a command with retries, process-group isolation, and saved output."""
        print(f"{Colors.MAGENTA}[*] {description}{Colors.RESET}")
        print(f"    Command: {' '.join(cmd)}")

        output_path = os.path.join(self.output_dir, output_file)
        effective_timeout = timeout or self.command_timeout
        attempts = max(1, self.command_retries + 1)

        for attempt in range(1, attempts + 1):
            try:
                start = time.time()
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    start_new_session=True,
                )

                if self.process_tracker.get("register"):
                    try:
                        self.process_tracker["register"](proc.pid)
                    except Exception:
                        pass

                try:
                    stdout, stderr = proc.communicate(timeout=effective_timeout)
                except subprocess.TimeoutExpired:
                    print(f"  {Colors.RED}✗ Timeout after {effective_timeout}s (intento {attempt}/{attempts}){Colors.RESET}")
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except Exception:
                        pass
                    time.sleep(1)
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except Exception:
                        pass
                    if self.process_tracker.get("unregister"):
                        try:
                            self.process_tracker["unregister"](proc.pid)
                        except Exception:
                            pass
                    if attempt == attempts:
                        return {'success': False, 'error': 'timeout'}
                    continue
                finally:
                    if self.process_tracker.get("unregister"):
                        try:
                            self.process_tracker["unregister"](proc.pid)
                        except Exception:
                            pass

                elapsed = time.time() - start

                with open(output_path, 'w') as f:
                    f.write(f"Command: {' '.join(cmd)}\n")
                    f.write(f"Exit Code: {proc.returncode}\n")
                    f.write(f"Duration: {elapsed:.2f}s\n")
                    f.write(f"Attempt: {attempt}/{attempts}\n")
                    f.write(f"\n{'='*70}\nSTDOUT:\n{'='*70}\n")
                    f.write(stdout or "")
                    f.write(f"\n{'='*70}\nSTDERR:\n{'='*70}\n")
                    f.write(stderr or "")

                status_ok = proc.returncode == 0
                status = f"{Colors.GREEN}✓{Colors.RESET}" if status_ok else f"{Colors.YELLOW}⚠{Colors.RESET}"
                print(f"  {status} Completado en {elapsed:.2f}s (intento {attempt}/{attempts})")
                print()

                if status_ok or attempt == attempts:
                    return {
                        'success': status_ok,
                        'elapsed': elapsed,
                        'output_file': output_path,
                        'stdout': stdout,
                        'stderr': stderr
                    }

                # Retry on non-zero exit if attempts remain
                time.sleep(1)

            except Exception as e:  # noqa: BLE001
                print(f"  {Colors.RED}✗ Error: {e}{Colors.RESET}")
                if attempt == attempts:
                    return {'success': False, 'error': str(e)}
                time.sleep(1)

        return {'success': False, 'error': 'unknown'}

    def phase_00_intelligent_detection(self):
        """Phase 0: Intelligent Technology Detection & Targeted Scanning"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 0: INTELLIGENT DETECTION (TechDetector, GenericScanner, WP/Laravel/Node.js scanners)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        if not INTELLIGENT_SCANNERS_AVAILABLE:
            print(f"{Colors.YELLOW}[!] Intelligent scanners not available, skipping...{Colors.RESET}\n")
            self.results['intelligent_detection'] = phase_results
            return phase_results

        # 0.1 Generic Web Security Scan (ALWAYS RUNS for any website)
        print(f"{Colors.CYAN}[*] Running generic web security scan (works for ALL sites)...{Colors.RESET}")
        try:
            generic_scanner = GenericWebScanner(self.target, self.output_dir)
            generic_vulns = generic_scanner.scan()

            print(f"{Colors.GREEN}[✓] Generic scan completed - Found {len(generic_vulns)} common web vulnerabilities{Colors.RESET}")
            phase_results['generic_scan'] = {
                'success': True,
                'vulnerabilities': len(generic_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in generic scanning: {e}{Colors.RESET}")
            phase_results['generic_scan'] = {'success': False, 'error': str(e)}

        # 0.2 Technology Detection (Auto + User-Specified)
        print(f"\n{Colors.CYAN}[*] Processing technology information...{Colors.RESET}")

        # Use user-specified technologies if provided
        if self.technologies:
            print(f"{Colors.YELLOW}[*] User-specified technologies: {', '.join(self.technologies)}{Colors.RESET}")
            technologies = {'cms': [], 'frameworks': [], 'languages': [], 'user_specified': self.technologies}
            tech_vulns = []
        else:
            # Auto-detect if not specified
            print(f"{Colors.CYAN}[*] Running advanced technology detection...{Colors.RESET}")
            try:
                tech_detector = TechDetector(self.target)
                technologies, tech_vulns = tech_detector.detect_all()

                # Save technology detection report
                tech_report = tech_detector.generate_report()
                tech_report_file = os.path.join(self.output_dir, 'technology_detection.json')
                with open(tech_report_file, 'w') as f:
                    json.dump(tech_report, f, indent=2)

                print(f"{Colors.GREEN}[✓] Technology detection completed{Colors.RESET}")
                print(f"    Detected technologies saved to: technology_detection.json")

                # Print detected technologies
                print(f"\n{Colors.BOLD}Detected Technologies:{Colors.RESET}")
                for category, techs in technologies.items():
                    if techs:
                        print(f"  {Colors.CYAN}{category.upper()}:{Colors.RESET}")
                        for tech in techs[:3]:  # Show first 3
                            name = tech.get('name', 'Unknown')
                            version = f" v{tech['version']}" if 'version' in tech else ""
                            confidence = tech.get('confidence', 'unknown')
                            print(f"    - {name}{version} (confidence: {confidence})")

                phase_results['tech_detection'] = {
                    'success': True,
                    'technologies': technologies,
                    'vulnerabilities': tech_vulns
                }

            except Exception as e:
                print(f"{Colors.RED}[!] Error in technology detection: {e}{Colors.RESET}")
                phase_results['tech_detection'] = {'success': False, 'error': str(e)}
                technologies = {'cms': [], 'frameworks': [], 'languages': []}
                tech_vulns = []

        # 0.3 WordPress-Specific Scanning
        wordpress_specified = 'WordPress' in self.technologies
        wordpress_detected = any(tech.get('name') == 'WordPress' for tech in technologies.get('cms', []))
        wordpress_found = wordpress_specified or wordpress_detected
        if wordpress_found:
            print(f"\n{Colors.GREEN}[+] WordPress detected - Running WordPress-specific scanner{Colors.RESET}")
            try:
                wp_scanner = WordPressScanner(self.target, self.output_dir)
                wp_vulns = wp_scanner.scan()

                print(f"{Colors.GREEN}[✓] WordPress scan completed - Found {len(wp_vulns)} WordPress-specific vulnerabilities{Colors.RESET}")
                phase_results['wordpress_scan'] = {
                    'success': True,
                    'vulnerabilities': len(wp_vulns)
                }
            except Exception as e:
                print(f"{Colors.RED}[!] Error in WordPress scanning: {e}{Colors.RESET}")
                phase_results['wordpress_scan'] = {'success': False, 'error': str(e)}

        # 0.4 Laravel/PHP-Specific Scanning
        laravel_specified = 'Laravel' in self.technologies
        php_specified = 'PHP' in self.technologies
        laravel_detected = any(tech.get('name') == 'Laravel' for tech in technologies.get('frameworks', []))
        php_detected = any(tech.get('name') == 'PHP' for tech in technologies.get('languages', []))

        if laravel_specified or php_specified or laravel_detected or php_detected:
            print(f"\n{Colors.GREEN}[+] Laravel/PHP detected - Running Laravel/PHP-specific scanner{Colors.RESET}")
            try:
                # Get PHP version if available
                php_version = None
                for tech in technologies.get('languages', []):
                    if tech.get('name') == 'PHP' and 'version' in tech:
                        php_version = tech['version']

                laravel_scanner = LaravelScanner(self.target, self.output_dir, php_version)
                laravel_vulns = laravel_scanner.scan()

                print(f"{Colors.GREEN}[✓] Laravel/PHP scan completed - Found {len(laravel_vulns)} Laravel/PHP-specific vulnerabilities{Colors.RESET}")
                phase_results['laravel_scan'] = {
                    'success': True,
                    'vulnerabilities': len(laravel_vulns)
                }
            except Exception as e:
                print(f"{Colors.RED}[!] Error in Laravel/PHP scanning: {e}{Colors.RESET}")
                phase_results['laravel_scan'] = {'success': False, 'error': str(e)}

        # 0.5 Node.js/React/JavaScript-Specific Scanning
        js_frameworks = ['React', 'Vue', 'Angular', 'Node.js', 'Express']
        js_specified = any(tech in js_frameworks for tech in self.technologies)
        js_detected = any(
            any(tech.get('name') in ['React', 'Vue.js', 'Angular', 'Next.js', 'Express.js', 'Node.js'] for tech in technologies.get(cat, []))
            for cat in ['frameworks', 'languages']
        )

        if js_specified or js_detected:
            print(f"\n{Colors.GREEN}[+] JavaScript framework detected - Running Node.js/JavaScript-specific scanner{Colors.RESET}")
            try:
                nodejs_scanner = NodeJSScanner(self.target, self.output_dir)
                nodejs_vulns = nodejs_scanner.scan()

                print(f"{Colors.GREEN}[✓] Node.js/JavaScript scan completed - Found {len(nodejs_vulns)} JavaScript-specific vulnerabilities{Colors.RESET}")
                phase_results['nodejs_scan'] = {
                    'success': True,
                    'vulnerabilities': len(nodejs_vulns)
                }
            except Exception as e:
                print(f"{Colors.RED}[!] Error in Node.js/JavaScript scanning: {e}{Colors.RESET}")
                phase_results['nodejs_scan'] = {'success': False, 'error': str(e)}

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 0 Summary:{Colors.RESET}")
        generic_vulns = phase_results.get('generic_scan', {}).get('vulnerabilities', 0)
        total_specialized = sum(1 for key in ['wordpress_scanner', 'laravel_scan', 'nodejs_scan'] if key in phase_results and phase_results[key].get('success'))
        print(f"  ✓ Generic web scan: {generic_vulns} vulnerabilities found")
        print(f"  ✓ Technology detection: Complete")
        print(f"  ✓ Specialized scanners run: {total_specialized}")
        print(f"  {Colors.CYAN}→ Phase 0 works for ANY website!{Colors.RESET}")

        self.results['intelligent_detection'] = phase_results
        return phase_results

    def phase_01_reconnaissance(self):
        """Phase 1: Reconnaissance & Information Gathering"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 1: RECONNAISSANCE (subfinder, httpx, naabu, katana, nmap)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 1.1 DNS Enumeration - OPTIMIZED for 8GB RAM
        if self.tools_available.get('nmap'):
            phase_results['dns_enum'] = self.run_command(
                ['nmap', '-sn', '-T4', '--min-rate', '100', '--max-retries', '2', '--dns-servers', '8.8.8.8', self.domain],
                'nmap_dns_enum.txt',
                'DNS Enumeration (Optimized)',
                60  # Reduced from 120 to 60 seconds
            )

        # 1.2 Subdomain Discovery - DISABLED (not used in current workflow)
        # Uncomment if implementing wildcard domain scanning
        # if self.tools_available.get('subfinder'):
        #     phase_results['subdomains'] = self.run_command(
        #         ['subfinder', '-d', self.domain, '-silent'],
        #         'subdomains.txt',
        #         'Subdomain Discovery',
        #         180
        #     )

        # 1.3 Technology Detection
        if self.tools_available.get('whatweb'):
            phase_results['tech_detection'] = self.run_command(
                ['whatweb', '-v', '-a', '3', self.target],
                'whatweb_tech.txt',
                'Technology Detection',
                120
            )

        # 1.4 WAF Detection
        if self.tools_available.get('wafw00f'):
            wafw00f_bin = getattr(self, 'wafw00f_path', 'wafw00f')
            phase_results['waf_detection'] = self.run_command(
                [wafw00f_bin, self.target],
                'waf_detection.txt',
                'WAF Detection',
                60
            )

        # 1.5 HTTP probing (tech, TLS, titles) across common web ports - OPTIMIZED
        if self.tools_available.get('httpx'):
            httpx_threads = 100 if self.deep_scan else 75
            phase_results['httpx'] = self.run_command(
                [
                    'httpx',
                    '-u', self.target,
                    '-ports', self.httpx_ports,
                    '-status-code', '-title', '-tech-detect', '-tls-probe', '-csp-probe',
                    '-rate-limit', str(self.httpx_rate),
                    '-threads', str(httpx_threads),          # More threads for faster scanning
                    '-follow-redirects',
                    '-retries', '2',                         # Retry failed requests
                    '-timeout', '10',                        # Timeout per request
                    '-max-redirects', '3',                   # Limit redirect chains
                    '-pipeline',                             # HTTP pipelining for speed
                    '-random-agent',                         # Rotate User-Agent
                    '-silent'                                # Clean output
                ],
                'httpx_scan.txt',
                'HTTP probing (httpx) - OPTIMIZED',
                180
            )

        # 1.6 Fast TCP port discovery (naabu) - OPTIMIZED
        if self.tools_available.get('naabu'):
            naabu_rate = 2000 if self.deep_scan else 1500  # Faster rate
            naabu_cmd = [
                'naabu',
                '-host', self.domain,
                '-rate', str(naabu_rate),                # Increased rate for speed
                '-c', '50',                              # 50 concurrent workers
                '-retries', '2',                         # Retry closed ports
                '-timeout', '3000',                      # 3s timeout (ms)
                '-warm-up-time', '2',                    # Quick warm-up
                '-stats',                                # Show statistics
                '-silent'
            ]

            if self.naabu_port_list:
                naabu_cmd.extend(['-p', self.naabu_port_list])
            else:
                # FIXED: -tp requires specific values: full, 100, 1000 (not arbitrary numbers)
                naabu_cmd.extend(['-tp', '1000'])  # Top 1000 ports

            phase_results['naabu'] = self.run_command(
                naabu_cmd,
                'naabu_scan.txt',
                'Naabu Fast Port Scan - OPTIMIZED',
                240
            )

        # 1.7 Web crawling for endpoints (katana) - OPTIMIZED
        if self.tools_available.get('katana'):
            katana_depth = 5 if self.deep_scan else 3
            katana_concurrency = 20 if self.deep_scan else 15
            katana_cmd = [
                'katana',
                '-u', self.target,
                '-d', str(katana_depth),                 # Depth 3-5
                '-c', str(katana_concurrency),           # Concurrency 15-20
                '-jc',                                   # JavaScript crawling (find dynamic content)
                '-kf', 'all',                            # Known files filter (robots.txt, sitemap.xml)
                '-fx',                                   # Extract forms
                '-timeout', '10',                        # Request timeout
                '-retry', '2',                           # Retry failed requests
                '-rl', '150',                            # Rate limit 150 req/s
                '-aff',                                  # Automatic form filling
                '-silent'
            ]

            phase_results['katana'] = self.run_command(
                katana_cmd,
                'katana_scan.txt',
                'Katana Web Crawler - OPTIMIZED',
                300 if self.deep_scan else 210
            )

        # 1.8 Port Scanning - Comprehensive scan of top 1000 ports - OPTIMIZED
        if self.tools_available.get('nmap'):
            # Optimized nmap: faster timing, efficient service detection, script scanning
            nmap_top_ports = '1000' if self.deep_scan else '500'
            phase_results['port_scan'] = self.run_command(
                [
                    'nmap',
                    '-sV',                                   # Service version detection
                    '--top-ports', nmap_top_ports,           # Top 500-1000 ports
                    '--open',                                # Only open ports
                    '-T4',                                   # Aggressive timing
                    '--version-intensity', '4',              # Balance speed/accuracy (was 5)
                    '--max-retries', '2',                    # Retry only twice
                    '--host-timeout', '5m',                  # 5min max per host
                    '-Pn',                                   # Skip ping (assume host up)
                    self.domain
                ],
                'nmap_scan.txt',
                'Port Scan (top ports + service detection) - OPTIMIZED',
                300  # 5 minutes max for comprehensive scan
            )

        # 1.9 SSL/TLS Certificate Validation
        if self.target.startswith('https://') or ':443' in self.target:
            print(f"{Colors.CYAN}[*] Validating SSL/TLS certificate...{Colors.RESET}")
            try:
                ssl_scanner = SSLCertificateScanner(self.target, self.output_dir)
                ssl_vulns = ssl_scanner.scan()

                print(f"{Colors.GREEN}[✓] SSL certificate validation completed - Found {len(ssl_vulns)} issues{Colors.RESET}")
                phase_results['ssl_certificate'] = {
                    'success': True,
                    'vulnerabilities': len(ssl_vulns)
                }
            except Exception as e:
                print(f"{Colors.RED}[!] Error validating SSL certificate: {e}{Colors.RESET}")
                phase_results['ssl_certificate'] = {'success': False, 'error': str(e)}

        # 1.10 Arjun - Hidden HTTP Parameter Discovery (from WebHackersWeapons) - OPTIMIZED
        if self.tools_available.get('arjun'):
            print(f"{Colors.MAGENTA}[*] Running Arjun Parameter Discovery{Colors.RESET}")
            arjun_bin = getattr(self, 'arjun_path', 'arjun')
            arjun_threads = 10 if self.deep_scan else 5
            arjun_cmd = [
                arjun_bin,
                '-u', self.target,
                '-t', str(arjun_threads),                # Concurrent threads (5-10)
                '-d', '2',                               # Delay 2s between requests (avoid WAF)
                '--stable',                              # Stable mode for fewer false positives
                '-oJ', os.path.join(self.output_dir, 'arjun.json'),  # JSON output (combines -o and -oJ)
                '-q'                                     # Quiet mode
            ]
            arjun_result = self.run_command(
                arjun_cmd,
                'arjun_scan.txt',
                'Arjun - HTTP Parameter Discovery - OPTIMIZED',
                300
            )

            # Check if Arjun failed (commonly due to WAF blocking or rate limiting)
            if arjun_result and not arjun_result.get('success'):
                stderr = arjun_result.get('stderr', '')
                if 'AttributeError' in stderr and 'status_code' in stderr:
                    print(f"{Colors.YELLOW}[!] Arjun failed - Target may be protected by WAF or rate limiting{Colors.RESET}")
                    arjun_result['error'] = 'Arjun incompatible with target (WAF/rate-limiting likely)'
                    arjun_result['skipped_reason'] = 'tool_incompatibility'

            phase_results['arjun'] = arjun_result

        self.results['reconnaissance'] = phase_results
        return phase_results

    def phase_02_vulnerability_scanning(self):
        """Phase 2: Vulnerability Scanning (OWASP A05 - Security Misconfiguration)"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 2: VULNERABILITY SCANNING (nikto, nuclei, sslyze)")
        print(f"OWASP A05:2021 - Security Misconfiguration")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 2.1 Nikto Web Server Scanner
        if self.tools_available.get('nikto'):
            try:
                # Optimized Nikto command based on best practices:
                # -ssl: Force SSL/TLS mode (only for HTTPS targets)
                # -Tuning 2b3: Focus on misconfig(2), software id(b), info disclosure(3)
                # -timeout: OPTIMIZADO - 15s (reducido de 30s) para evitar hangs
                # -Pause: OPTIMIZADO - 2s (aumentado de 1s) para evitar rate limiting
                # -maxtime: OPTIMIZADO - 5m (reducido de 10m) para scans más rápidos
                # -followredirects: Follow 301/302 to scan real target
                # -Display V: Verbose output for debugging

                # Determinar si target usa HTTPS
                from urllib.parse import urlparse
                parsed_target = urlparse(self.target)
                is_https = parsed_target.scheme == 'https'

                nikto_cmd = [
                    'nikto',
                    '-h', self.target
                ]

                # Solo agregar -ssl si el target es HTTPS
                if is_https:
                    nikto_cmd.append('-ssl')

                nikto_cmd.extend([
                    '-Tuning', '1245789',  # FIXED: 1=Interesting, 2=Misconfig, 4=Injection, 5=RFI, 7=RFI-Wide, 8=RCE, 9=SQLi (exclude 6=DoS, 0=Upload, x=reverse)
                    '-timeout', '15',      # OPTIMIZADO: Reducido de 30 a 15
                    '-Pause', '2',         # OPTIMIZADO: Aumentado de 1 a 2
                    '-maxtime', '5m',      # OPTIMIZADO: Reducido de 10m a 5m
                    '-followredirects',
                    '-Display', 'V'
                ])
                
                phase_results['nikto'] = self.run_command(
                    nikto_cmd,
                    'nikto_scan.txt',
                    'Nikto Web Server Scan (misconfig + fingerprint + info disclosure)',
                    900  # 15 minutes (increased from 11min to prevent timeouts)
                )
            except Exception as e:
                print(f"{Colors.RED}[!] Nikto failed: {e} - Continuing with other tools{Colors.RESET}")
                phase_results['nikto'] = {'success': False, 'error': str(e)}

        # 2.2 Nuclei Template-based Scanning (OPTIMIZED)
        if self.tools_available.get('nuclei'):
            try:
                # Optimized Nuclei configuration based on ProjectDiscovery docs:
                # -as (automatic-scan): Auto technology detection and matching templates
                # -severity: OPTIMIZADO - Incluye INFO para información valiosa (headers, tech stack)
                # BALANCED for 16GB RAM (with heavy usage) - Reduced from aggressive settings
                # -ss host-spray: Reduce memory by scanning all templates per host
                # -c 15: Balanced concurrency (reduced from 25)
                # -bs 15: Balanced bulk size (reduced from 25)
                # -rl 100: Balanced rate limit (reduced from 200)
                # -timeout 15: Optimal timeout
                # -retries 1: Reduced retries for speed
                # -etags dos: Exclude DoS tests
                # -mhe 10: Max host errors tolerance
                nuclei_cmd = [
                    'nuclei',
                    '-u', self.target,
                    '-as',  # Automatic scan with tech detection
                    '-severity', 'critical,high,medium,low,info',
                    '-etags', 'dos',  # Exclude DoS tests
                    '-ss', 'host-spray',  # OPTIMIZED: Scan strategy for lower memory
                    '-timeout', '15',  # OPTIMIZED for balance
                    '-retries', '1',   # OPTIMIZED for speed
                    '-rl', str(self.nuclei_rate_limit),  # 100 for balance
                    '-c', str(self.nuclei_concurrency),   # 15 for balance
                    '-bs', '15',  # BALANCED (was 25)
                    '-mhe', '10',
                    '-silent',
                    '-jsonl',
                    '-o', os.path.join(self.output_dir, 'nuclei_scan.jsonl')
                ]

                # Allow custom templates override
                if self.options.get('nuclei_templates'):
                    nuclei_cmd.extend(['-t', str(self.options['nuclei_templates'])])
                else:
                    # OPTIMIZADO: Más tags para mejor cobertura
                    nuclei_cmd.extend([
                        '-tags', 'exposure,misconfig,cve,xss,sqli,lfi,rce,ssrf,idor,redirect,injection,disclosure,default-login'
                    ])

                    # OPTIMIZADO: Para deep_scan, agregar templates específicos de CVEs antiguos
                    if self.deep_scan:
                        nuclei_cmd.extend([
                            '-t', 'http/cves/2024/',    # Solo últimos 2-3 años
                            '-t', 'http/cves/2023/',
                            '-t', 'http/cves/2022/',    # Opcional: agregar 2022 si necesario
                            '-t', 'http/vulnerabilities/',
                            '-t', 'http/exposures/',
                            '-t', 'http/misconfiguration/'
                        ])

                phase_results['nuclei'] = self.run_command(
                    nuclei_cmd,
                    'nuclei_scan.txt',
                    'Nuclei Template Scan (auto-detect + optimized)',
                    1200  # 20 minutes (increased from 10min to prevent timeouts)
                )
            except Exception as e:
                print(f"{Colors.RED}[!] Nuclei failed: {e} - Continuing with other tools{Colors.RESET}")
                phase_results['nuclei'] = {'success': False, 'error': str(e)}

        # 2.3 SSL/TLS Testing
        if self.tools_available.get('testssl.sh'):
            try:
                # Solo ejecutar testssl.sh en targets HTTPS
                from urllib.parse import urlparse
                parsed = urlparse(self.target)
                if parsed.scheme == 'https':
                    # Comando optimizado (sin --fast que está deprecated)
                    # --quiet: Reduce output verbosity
                    # --jsonfile: Output JSON for parsing
                    # --warnings off: No interactive warnings
                    phase_results['ssl_test'] = self.run_command(
                        ['testssl.sh', '--quiet', '--warnings', 'off', '--jsonfile', os.path.join(self.output_dir, 'testssl.json'), self.target],
                        'ssl_test.txt',
                        'SSL/TLS Security Test',
                        300
                    )
                else:
                    print(f"{Colors.YELLOW}[!] Skipping testssl.sh - target is not HTTPS{Colors.RESET}")
                    phase_results['ssl_test'] = {'success': False, 'error': 'Target is not HTTPS'}
            except Exception as e:
                print(f"{Colors.RED}[!] testssl.sh failed: {e} - Continuing{Colors.RESET}")
                phase_results['ssl_test'] = {'success': False, 'error': str(e)}
        elif self.tools_available.get('sslyze'):
            try:
                phase_results['ssl_test'] = self.run_command(
                    ['sslyze', '--regular', self.target],
                    'sslyze_scan.txt',
                    'SSLyze Security Test',
                    180
                )
            except Exception as e:
                print(f"{Colors.RED}[!] sslyze failed: {e} - Continuing{Colors.RESET}")
                phase_results['ssl_test'] = {'success': False, 'error': str(e)}

        # 2.4 Source Map Analysis (v7.0) - Check for exposed .map files and analyze for secrets
        print(f"\n{Colors.CYAN}[*] Checking for exposed source maps...{Colors.RESET}")
        try:
            source_map_results = analyze_source_maps_sync(self.target, timeout=30)
            
            if source_map_results.get('source_maps_found', 0) > 0:
                print(f"{Colors.YELLOW}[!] Found {source_map_results['source_maps_found']} exposed source maps!{Colors.RESET}")
                
                # Convert findings to vulnerability format
                for finding in source_map_results.get('findings', []):
                    self.vulnerabilities.append({
                        'type': finding['finding_type'],
                        'severity': finding['severity'],
                        'description': finding['description'],
                        'evidence': finding['evidence'],
                        'url': finding.get('file_path', self.target),
                        'recommendation': finding['recommendation'],
                        'source': 'SourceMapAnalyzer',
                        'confidence': 'high'
                    })
                
                phase_results['source_maps'] = {
                    'success': True,
                    'maps_found': source_map_results['source_maps_found'],
                    'findings': len(source_map_results.get('findings', []))
                }
                print(f"{Colors.GREEN}[✓] Source map analysis: {len(source_map_results.get('findings', []))} security findings{Colors.RESET}")
            else:
                print(f"{Colors.GREEN}[✓] No exposed source maps found{Colors.RESET}")
                phase_results['source_maps'] = {'success': True, 'maps_found': 0, 'findings': 0}
        except Exception as e:
            print(f"{Colors.RED}[!] Source map analysis failed: {e}{Colors.RESET}")
            phase_results['source_maps'] = {'success': False, 'error': str(e)}

        # 2.5 Exposed Config Analysis (v7.0) - Check for exposed .env, nginx.conf, docker-compose.yml
        print(f"\n{Colors.CYAN}[*] Checking for exposed configuration files...{Colors.RESET}")
        try:
            config_results = analyze_exposed_configs_sync(self.target, timeout=30)
            
            if config_results.get('files_exposed', 0) > 0:
                print(f"{Colors.YELLOW}[!] Found {config_results['files_exposed']} exposed config files!{Colors.RESET}")
                
                # Convert findings to vulnerability format
                for finding in config_results.get('findings', []):
                    self.vulnerabilities.append({
                        'type': finding['finding_type'],
                        'severity': finding['severity'],
                        'description': finding['description'],
                        'evidence': finding['evidence'],
                        'url': finding.get('file_url', self.target),
                        'recommendation': finding['recommendation'],
                        'source': 'ExposedConfigAnalyzer',
                        'confidence': 'high',
                        'cwe': finding.get('cwe')
                    })
                
                phase_results['exposed_configs'] = {
                    'success': True,
                    'files_exposed': config_results['files_exposed'],
                    'findings': len(config_results.get('findings', []))
                }
                print(f"{Colors.GREEN}[✓] Config analysis: {len(config_results.get('findings', []))} security findings{Colors.RESET}")
            else:
                print(f"{Colors.GREEN}[✓] No exposed configuration files found{Colors.RESET}")
                phase_results['exposed_configs'] = {'success': True, 'files_exposed': 0, 'findings': 0}
        except Exception as e:
            print(f"{Colors.RED}[!] Config analysis failed: {e}{Colors.RESET}")
            phase_results['exposed_configs'] = {'success': False, 'error': str(e)}

        self.results['vulnerability_scanning'] = phase_results
        return phase_results

    def phase_03_injection_testing(self):
        """Phase 3: Injection Testing (OWASP A03 - Injection)"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 3: INJECTION TESTING (commix, wapiti, custom SQLi/XSS)")
        print(f"OWASP A03:2021 - Injection (SQLi, XSS, Command Injection)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 3.1 SQLMap - MOVED TO PHASE 8 (Advanced Tools)
        # SQLMap is now executed ONLY in Phase 8 with AdvancedSQLMap which uses Katana URLs
        # This avoids duplicate SQLi testing and makes scans faster
        print(f"{Colors.CYAN}[i] SQLMap testing moved to Phase 8 (Advanced Tools) with Katana integration{Colors.RESET}")
        print(f"{Colors.CYAN}[i] Phase 3 focuses on: Commix (CMDi), Dalfox (XSS), Ghauri (SQLi alternative){Colors.RESET}\n")

        # 3.2 Commix - Command Injection (OPTIMIZED)
        if self.tools_available.get('commix'):
            phase_results['commix'] = self.run_command(
                ['commix', '--url', self.target, '--batch', '--level', '2', '--skip-empty', '--delay', '0'],
                'commix_scan.txt',
                'Commix - Command Injection Scan',
                300
            )

        # 3.3 Wapiti - All-in-one Scanner
        if self.tools_available.get('wapiti'):
            phase_results['wapiti'] = self.run_command(
                ['wapiti', '-u', self.target, '--scope', 'url', '-f', 'json', '-o', os.path.join(self.output_dir, 'wapiti.json')],
                'wapiti_scan.txt',
                'Wapiti - Web Application Scanner',
                900  # 15 minutes (increased from 10min to prevent timeouts)
            )

        # 3.4 Python-based scanners (our custom tools)
        print(f"{Colors.MAGENTA}[*] Running custom Python scanners{Colors.RESET}")

        # SQL Injection Scanner
        if os.path.exists('sql_injection_scanner.py'):
            phase_results['custom_sqli'] = self.run_command(
                ['python3', 'sql_injection_scanner.py', '-u', self.target, '-o', os.path.join(self.output_dir, 'custom_sqli.json')],
                'custom_sqli_scan.txt',
                'Custom SQL Injection Scanner',
                300
            )

        # XSS Scanner
        if os.path.exists('xss_scanner.py'):
            phase_results['custom_xss'] = self.run_command(
                ['python3', 'xss_scanner.py', '-u', self.target, '-o', os.path.join(self.output_dir, 'custom_xss.json')],
                'custom_xss_scan.txt',
                'Custom XSS Scanner',
                300
            )

        # 3.5 Dalfox - Advanced XSS Scanner (from WebHackersWeapons - OPTIMIZED)
        if self.tools_available.get('dalfox'):
            print(f"{Colors.MAGENTA}[*] Running Dalfox XSS Scanner{Colors.RESET}")

            # OPTIMIZADO: Usar URLs de Katana con parámetros si están disponibles
            katana_file = os.path.join(self.output_dir, 'katana_scan.txt')
            katana_urls_file = os.path.join(self.output_dir, 'katana_urls_with_params.txt')

            # Extraer solo URLs con parámetros de Katana
            if os.path.exists(katana_file):
                try:
                    with open(katana_file, 'r', errors='ignore') as f:
                        katana_output = f.read()

                    # Extraer URLs (líneas que empiezan con http y contienen ?)
                    urls_with_params = [
                        line.strip()
                        for line in katana_output.split('\n')
                        if line.strip().startswith('http') and '?' in line
                    ]

                    if urls_with_params:
                        # Guardar URLs con parámetros en archivo
                        with open(katana_urls_file, 'w') as f:
                            f.write('\n'.join(urls_with_params))

                        print(f"{Colors.GREEN}[+] Using {len(urls_with_params)} URLs from Katana for XSS testing{Colors.RESET}")
                        use_file_mode = True
                    else:
                        use_file_mode = False
                except Exception as e:
                    print(f"{Colors.YELLOW}[!] Could not parse Katana URLs: {e}{Colors.RESET}")
                    use_file_mode = False
            else:
                use_file_mode = False

            # Construir comando dalfox
            if use_file_mode:
                # Modo file: Usar URLs de Katana
                dalfox_cmd = [
                    'dalfox',
                    'file', katana_urls_file,  # OPTIMIZADO: Usar archivo con URLs
                    '--silence',
                    '--no-color',
                    '--skip-bav',               # Skip browser verification
                    '--worker', '15',           # OPTIMIZADO: Más workers (de 10 a 15)
                    '--mining-dom',             # Discover hidden DOM parameters
                    '--blind',                  # Include blind XSS detection
                    '--only-poc',               # OPTIMIZADO: Solo POCs confirmados
                    '-o', os.path.join(self.output_dir, 'dalfox.txt')
                ]
            else:
                # Modo URL: Fallback a target directo
                print(f"{Colors.YELLOW}[!] Katana URLs not available, using target URL{Colors.RESET}")
                dalfox_cmd = [
                    'dalfox',
                    'url', self.target,
                    '--silence',
                    '--no-color',
                    '--skip-bav',
                    '--worker', '15',           # OPTIMIZADO: Más workers
                    '--mining-dom',
                    '--blind',
                    '--only-poc',               # OPTIMIZADO: Solo POCs confirmados
                    '-o', os.path.join(self.output_dir, 'dalfox.txt')
                ]

            phase_results['dalfox'] = self.run_command(
                dalfox_cmd,
                'dalfox_scan.txt',
                'Dalfox - Advanced XSS Scanner',
                600
            )

        # 3.5.1 LFI/Path Traversal Scanner (NEW - OPTIMIZED)
        print(f"{Colors.MAGENTA}[*] Running LFI/Path Traversal Scanner{Colors.RESET}")
        lfi_results = self.run_lfi_scanner()
        if lfi_results:
            phase_results['lfi_scanner'] = {
                'success': True,
                'vulnerabilities_found': len(lfi_results)
            }
            # Guardar resultados
            lfi_output_file = os.path.join(self.output_dir, 'lfi_scan.json')
            with open(lfi_output_file, 'w') as f:
                json.dump({
                    'url': self.target,
                    'vulnerabilities': lfi_results,
                    'total_findings': len(lfi_results)
                }, f, indent=2)
            print(f"{Colors.GREEN}[+] LFI Scanner found {len(lfi_results)} vulnerabilities{Colors.RESET}")
        else:
            phase_results['lfi_scanner'] = {'success': True, 'vulnerabilities_found': 0}

        # 3.6 Ghauri - Advanced SQL Injection (SQLMap alternative - OPTIMIZED)
        if self.tools_available.get('ghauri'):
            # Solo ejecutar Ghauri si el target tiene parámetros GET
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(self.target)
            has_params = bool(parsed.query and parse_qs(parsed.query))

            if has_params:
                print(f"{Colors.MAGENTA}[*] Running Ghauri SQLi Scanner{Colors.RESET}")
                ghauri_bin = getattr(self, 'ghauri_path', 'ghauri')
                ghauri_cmd = [
                    ghauri_bin,
                    '-u', self.target,
                    '--batch',
                    '--level', str(self.sqlmap_level),
                    '--threads', '3',           # Concurrent requests (50% faster)
                    '--confirm'                 # Validate injected payloads
                ]
                phase_results['ghauri'] = self.run_command(
                    ghauri_cmd,
                    'ghauri_scan.txt',
                    'Ghauri - Advanced SQL Injection Scanner',
                    600
                )
            else:
                print(f"{Colors.YELLOW}[!] Skipping Ghauri - No GET parameters found in target URL{Colors.RESET}")
                print(f"{Colors.YELLOW}    Ghauri needs parameters to test (e.g., ?id=1). Use Arjun first to discover parameters.{Colors.RESET}")
                phase_results['ghauri'] = {'success': False, 'error': 'No GET parameters found'}

        self.results['injection_testing'] = phase_results
        return phase_results

    def phase_04_authentication_testing(self):
        """Phase 4: Authentication Testing (OWASP A07 - Auth Failures) - OPTIMIZED"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 4: AUTHENTICATION TESTING (auth bypass, brute force protection)")
        print(f"OWASP A07:2021 - Identification and Authentication Failures")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 4.1 Authentication Scanner using scanners/auth_tester.py
        auth_tester_path = os.path.join(os.path.dirname(__file__), 'scanners', 'auth_tester.py')
        if os.path.exists(auth_tester_path):
            print(f"[*] Running Authentication Tester (OPTIMIZED v2.0)...")
            try:
                from scanners.auth_tester import AuthTester
                auth_tester = AuthTester(self.target, self.output_dir)
                
                # Discover login forms first
                login_forms = auth_tester.discover_login_forms()
                print(f"[+] Found {len(login_forms)} login forms")
                
                # Test each form
                for i, form in enumerate(login_forms[:3]):  # Limit to 3 forms max
                    print(f"\n[*] Testing form {i+1}/{min(3, len(login_forms))}: {form.get('url', 'unknown')}")
                    
                    # Test common credentials (optimized list)
                    auth_results = auth_tester.test_common_credentials(
                        form['url'],
                        form.get('username_field', 'username'),
                        form.get('password_field', 'password')
                    )
                    
                    # Test authentication bypass techniques
                    bypass_results = auth_tester.test_bypass_techniques(form['url'])
                    
                    phase_results[f'auth_form_{i+1}'] = {
                        'url': form['url'],
                        'credentials_tested': len(auth_results),
                        'bypass_attempts': len(bypass_results),
                        'vulnerabilities_found': sum(1 for r in auth_results + bypass_results if r.get('success'))
                    }
                
                print(f"[✓] Authentication testing completed")
            except Exception as e:
                print(f"[!] Error in authentication testing: {e}")
                phase_results['auth_testing'] = {'success': False, 'error': str(e)}
        else:
            print(f"[!] Authentication tester not found at {auth_tester_path}")
            print(f"[i] Skipping Phase 4 - Authentication Testing")

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 4 Summary:{Colors.RESET}")
        total_forms = len([k for k in phase_results.keys() if k.startswith('auth_form_')])
        total_vulns = sum(r.get('vulnerabilities_found', 0) for r in phase_results.values() if isinstance(r, dict))
        print(f"  ✓ Login forms tested: {total_forms}")
        print(f"  ✓ Vulnerabilities found: {total_vulns}")

        self.results['authentication_testing'] = phase_results
        return phase_results

    def phase_05_directory_enumeration(self):
        """Phase 5: Directory & File Enumeration (OWASP A01 - Broken Access Control)"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 5: DIRECTORY ENUMERATION (gobuster, ffuf, dirb)")
        print(f"OWASP A01:2021 - Broken Access Control")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 5.1 Gobuster - Directory Brute Force (OPTIMIZED)
        if self.tools_available.get('gobuster'):
            wordlist = '/usr/share/wordlists/dirb/common.txt'
            if os.path.exists(wordlist):
                gobuster_threads = 50 if self.deep_scan else 30  # Increase threads for faster scanning
                phase_results['gobuster'] = self.run_command(
                    [
                        'gobuster', 'dir',
                        '-u', self.target,
                        '-w', wordlist,
                        '-t', str(gobuster_threads),  # Concurrent threads (default: 10, optimized: 30-50)
                        '--timeout', '5s',             # Connection timeout (avoid slow targets)
                        '--no-error',                  # Don't display errors
                        '-q',                          # Quiet mode
                        '-o', os.path.join(self.output_dir, 'gobuster.txt')
                    ],
                    'gobuster_scan.txt',
                    'Gobuster Directory Enumeration',
                    300
                )

        # 5.2 FFUF - Fast Fuzzing
        if self.tools_available.get('ffuf'):
            wordlist = '/usr/share/seclists/Discovery/Web-Content/raft-medium-directories.txt' if self.deep_scan else '/usr/share/wordlists/dirb/common.txt'
            if not os.path.exists(wordlist):
                # Fallback to common list if preferred list missing
                wordlist = '/usr/share/wordlists/dirb/common.txt'

            if os.path.exists(wordlist):
                ffuf_threads = 80 if self.deep_scan else 50  # More threads than default 40
                ffuf_cmd = [
                    'ffuf',
                    '-u', f"{self.target}/FUZZ",
                    '-w', wordlist,
                    '-t', str(ffuf_threads),           # Concurrent threads (default: 40, optimized: 50-80)
                    '-ac',                             # Auto-calibration to filter false positives
                    '-mc', '200,301,302,307,401,403',  # Match codes
                    '-fc', '404',                      # Filter 404
                    '-o', os.path.join(self.output_dir, 'ffuf.json'),
                    '-of', 'json',
                    '-s',                              # Silent mode
                    '-rate', str(self.ffuf_rate),      # Rate limiting
                    '-se'                              # Stop on spurious errors (avoid rate limiting blocks)
                ]

                phase_results['ffuf'] = self.run_command(
                    ffuf_cmd,
                    'ffuf_scan.txt',
                    'FFUF Fast Fuzzing',
                    300 if not self.deep_scan else 480
                )

        # 5.3 Dirb - Classic Directory Scanner
        if self.tools_available.get('dirb'):
            wordlist = '/usr/share/wordlists/dirb/common.txt'
            if os.path.exists(wordlist):
                phase_results['dirb'] = self.run_command(
                    ['dirb', self.target, wordlist, '-S', '-o', os.path.join(self.output_dir, 'dirb.txt')],
                    'dirb_scan.txt',
                    'Dirb Directory Scan',
                    300
                )

        # 5.4 Dirsearch - Fast Directory Scanner (from WebHackersWeapons)
        if self.tools_available.get('dirsearch'):
            print(f"{Colors.MAGENTA}[*] Running Dirsearch Directory Scanner{Colors.RESET}")
            dirsearch_bin = getattr(self, 'dirsearch_path', 'dirsearch')
            dirsearch_threads = 30 if self.deep_scan else 20  # More threads than default 25
            dirsearch_cmd = [
                dirsearch_bin,
                '-u', self.target,
                '-t', str(dirsearch_threads),      # Concurrent threads (default: 25, optimized: 20-30)
                '--random-agent',                  # Randomize User-Agent (WAF evasion)
                '-q',                              # Quiet mode
                '--crawl',                         # Crawl for new paths in responses (discover more)
                '--max-time', '300',               # Maximum 5 minutes per target
                '-o', os.path.join(self.output_dir, 'dirsearch.txt')
            ]
            phase_results['dirsearch'] = self.run_command(
                dirsearch_cmd,
                'dirsearch_scan.txt',
                'Dirsearch - Directory Scanner',
                300
            )

        # 5.5 Custom False Positive Detector
        if os.path.exists('verify_false_positives.py'):
            phase_results['false_positives'] = self.run_command(
                ['python3', 'verify_false_positives.py', '-u', self.target, '-f', 'suspicious_paths.txt', '-o', os.path.join(self.output_dir, 'false_positives.json')],
                'false_positive_check.txt',
                'False Positive Detection',
                180
            )

        self.results['directory_enumeration'] = phase_results
        return phase_results

    def phase_06_cms_detection(self):
        """Phase 6: CMS Detection & Scanning (OWASP A06 - Vulnerable Components)"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 6: CMS DETECTION (Custom WordPress scanner, Laravel, Drupal, Joomla)")
        print(f"OWASP A06:2021 - Vulnerable and Outdated Components")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # Check if WordPress is specified or detected
        is_wordpress = 'WordPress' in self.technologies or any('wp-' in tech for tech in self.technologies)
        is_laravel = 'Laravel' in self.technologies
        is_drupal = 'Drupal' in self.technologies
        is_joomla = 'Joomla' in self.technologies

        # 6.1 WordPress Scan - Custom Scanner (Better than WPScan)
        if is_wordpress:
            print(f"{Colors.YELLOW}[*] WordPress detected - running Custom WordPress Scanner{Colors.RESET}")
            try:
                from scanners.wordpress_scanner import WordPressScanner
                wp_scanner = WordPressScanner(self.target, self.output_dir)
                wp_vulns = wp_scanner.scan()
                
                phase_results['wordpress_scanner'] = {
                    'success': True,
                    'vulnerabilities': len(wp_vulns),
                    'wordpress_version': wp_scanner.wp_version,
                    'plugins_found': len(wp_scanner.plugins),
                    'themes_found': len(wp_scanner.themes)
                }
                print(f"{Colors.GREEN}[✓] WordPress scan completed - Found {len(wp_vulns)} vulnerabilities{Colors.RESET}")
                print(f"    WordPress Version: {wp_scanner.wp_version or 'Unknown'}")
                print(f"    Plugins: {len(wp_scanner.plugins)}, Themes: {len(wp_scanner.themes)}")
                
            except Exception as e:
                print(f"{Colors.RED}[!] Error in WordPress scanning: {e}{Colors.RESET}")
                phase_results['wordpress_scanner'] = {'success': False, 'error': str(e)}

        # 6.2 Laravel-specific checks
        if is_laravel:
            print(f"{Colors.YELLOW}[*] Laravel detected - running specialized tests{Colors.RESET}")
            # Laravel-specific vulnerability checks can be added here

        # 6.3 Drupal-specific checks
        if is_drupal:
            print(f"{Colors.YELLOW}[*] Drupal detected - running specialized tests{Colors.RESET}")

        # 6.4 Joomla-specific checks
        if is_joomla:
            print(f"{Colors.YELLOW}[*] Joomla detected - running specialized tests{Colors.RESET}")

        # If no specific CMS is specified, run generic detection
        if not self.technologies or not (is_wordpress or is_laravel or is_drupal or is_joomla):
            print(f"{Colors.CYAN}[*] No specific CMS specified - running generic detection{Colors.RESET}")
            # Generic CMS detection can run here

        self.results['cms_detection'] = phase_results
        return phase_results

    def phase_07_api_testing(self):
        """Phase 7: API Security Testing & Discovery - ADVANCED"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"PHASE 7: API TESTING (ffuf discovery, Swagger hunting, auth bypass)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # 7.1 Search for Swagger/OpenAPI Documentation
        print(f"[*] Hunting for API documentation (Swagger, OpenAPI)...")
        swagger_paths = [
            '/swagger.json', '/swagger.yaml', '/openapi.json', '/openapi.yaml',
            '/api-docs', '/api-docs.json', '/swagger-ui.html', '/swagger/index.html',
            '/api/swagger.json', '/api/swagger-ui.html', '/api/v1/swagger.json',
            '/docs', '/api/docs', '/redoc', '/api.json', '/v1/api-docs',
            '/.well-known/openid-configuration', '/graphql', '/graphiql'
        ]
        
        swagger_found = []
        for path in swagger_paths:
            test_url = f"{self.target.rstrip('/')}{path}"
            try:
                import requests
                resp = requests.get(test_url, timeout=3, allow_redirects=True)
                if resp.status_code == 200:
                    # Check if it's actually API documentation
                    content_lower = resp.text.lower()
                    if any(keyword in content_lower for keyword in ['swagger', 'openapi', 'api', 'paths', 'graphql']):
                        swagger_found.append({
                            'url': test_url,
                            'type': 'swagger' if 'swagger' in content_lower else 'openapi' if 'openapi' in content_lower else 'graphql' if 'graphql' in content_lower else 'api-docs',
                            'size': len(resp.content)
                        })
                        print(f"  {Colors.GREEN}[+] Found API docs: {path}{Colors.RESET}")
            except:
                pass
        
        phase_results['swagger_discovery'] = {
            'paths_tested': len(swagger_paths),
            'found': len(swagger_found),
            'documentation': swagger_found
        }
        
        # 7.2 ffuf - Fast API Endpoint Discovery
        if self.tools_available.get('ffuf'):
            print(f"\n[*] Running ffuf for API endpoint fuzzing...")
            # Create custom API wordlist
            api_wordlist = os.path.join(self.output_dir, 'api_wordlist.txt')
            api_keywords = [
                # Common API paths
                'api', 'api/v1', 'api/v2', 'api/v3', 'v1', 'v2', 'v3', 'rest', 'graphql',
                # Auth endpoints
                'auth', 'login', 'logout', 'register', 'signup', 'signin', 'oauth', 'token',
                'refresh', 'verify', 'forgot-password', 'reset-password', 'me', 'profile',
                # User management
                'users', 'user', 'account', 'accounts', 'admin', 'administrator', 'members',
                # Common resources
                'customers', 'products', 'orders', 'items', 'cart', 'checkout', 'payment',
                'payments', 'invoices', 'transactions', 'subscriptions',
                # System endpoints
                'health', 'healthz', 'ready', 'readiness', 'liveness', 'status', 'ping',
                'version', 'info', 'config', 'settings', 'metrics', 'debug', 'env',
                # Documentation
                'docs', 'swagger', 'swagger.json', 'swagger.yaml', 'openapi', 'openapi.json',
                'api-docs', 'api-doc', 'redoc', 'graphiql', 'playground',
                # Common actions
                'search', 'upload', 'download', 'export', 'import', 'sync', 'webhook',
                'webhooks', 'callback', 'notify', 'notifications', 'messages', 'events',
                # Internal/Debug
                'internal', 'private', 'test', 'dev', 'debug', 'console', 'shell', 'exec',
                'actuator', 'actuator/health', 'actuator/env', 'actuator/beans', 'manage',
                # Files
                'files', 'file', 'media', 'images', 'assets', 'static', 'public', 'uploads'
            ]
            with open(api_wordlist, 'w') as f:
                f.write('\n'.join(api_keywords))
            
            ffuf_output = os.path.join(self.output_dir, 'ffuf_api.json')
            ffuf_cmd = [
                'ffuf',
                '-u', f"{self.target}/FUZZ",
                '-w', api_wordlist,
                '-mc', '200,201,204,301,302,307,401,403',  # Include auth errors
                '-t', '20',  # 20 threads
                '-timeout', '3',
                '-o', ffuf_output,
                '-of', 'json',
                '-s'  # Silent mode
            ]
            phase_results['ffuf_discovery'] = self.run_command(
                ffuf_cmd,
                'ffuf_api_discovery.txt',
                'ffuf API Endpoint Discovery',
                60  # 1 minute max
            )
        
        # 7.3 Test Authentication on discovered endpoints
        print(f"\n[*] Testing API authentication mechanisms...")
        auth_test_results = []
        test_endpoints = [f"{self.target.rstrip('/')}/api", f"{self.target.rstrip('/')}/api/v1"]
        
        for endpoint in test_endpoints:
            try:
                import requests
                # Test 1: No authentication
                resp_no_auth = requests.get(endpoint, timeout=3)
                
                # Test 2: Invalid token
                resp_invalid_token = requests.get(
                    endpoint, 
                    headers={'Authorization': 'Bearer invalid_token_12345'},
                    timeout=3
                )
                
                # Test 3: Check for authentication headers
                resp_options = requests.options(endpoint, timeout=3)
                
                auth_test_results.append({
                    'endpoint': endpoint,
                    'no_auth_status': resp_no_auth.status_code,
                    'invalid_token_status': resp_invalid_token.status_code,
                    'requires_auth': resp_no_auth.status_code in [401, 403],
                    'auth_headers': dict(resp_options.headers) if resp_options.status_code == 200 else {}
                })
                
                if resp_no_auth.status_code == 200:
                    print(f"  {Colors.RED}[!] VULNERABLE: {endpoint} accessible without auth!{Colors.RESET}")
                elif resp_no_auth.status_code in [401, 403]:
                    print(f"  {Colors.GREEN}[✓] Protected: {endpoint} requires authentication{Colors.RESET}")
                
            except:
                pass
        
        phase_results['auth_testing'] = {
            'endpoints_tested': len(auth_test_results),
            'results': auth_test_results,
            'vulnerable': [r for r in auth_test_results if not r.get('requires_auth')]
        }
        
        # 7.4 Nuclei - API Security Templates
        if self.tools_available.get('nuclei'):
            print(f"\n[*] Running Nuclei API security templates...")
            nuclei_output = os.path.join(self.output_dir, 'nuclei_api.json')
            nuclei_cmd = [
                'nuclei',
                '-u', self.target,
                '-tags', 'api,swagger,graphql,jwt,oauth',
                '-o', nuclei_output,
                '-jsonl',
                '-silent',
                '-timeout', '5'
            ]
            phase_results['nuclei_api'] = self.run_command(
                nuclei_cmd,
                'nuclei_api_scan.txt',
                'Nuclei API Security Templates',
                120  # 2 minutes max
            )
        
        # 7.5 Arjun - Hidden Parameter Discovery
        if self.tools_available.get('arjun'):
            print(f"\n[*] Running Arjun for hidden parameter discovery...")
            arjun_output = os.path.join(self.output_dir, 'arjun_params.txt')
            arjun_cmd = [
                'python3', '-m', 'arjun',
                '-u', self.target,
                '-oT', arjun_output,
                '--stable'
            ]
            arjun_result = self.run_command(
                arjun_cmd,
                'arjun_discovery.txt',
                'Hidden Parameter Discovery',
                90  # 1.5 minutes
            )

            # Check if Arjun failed (commonly due to WAF blocking or rate limiting)
            if arjun_result and not arjun_result.get('success'):
                stderr = arjun_result.get('stderr', '')
                if 'AttributeError' in stderr and 'status_code' in stderr:
                    print(f"{Colors.YELLOW}[!] Arjun failed - Target may be protected by WAF or rate limiting{Colors.RESET}")
                    arjun_result['error'] = 'Arjun incompatible with target (WAF/rate-limiting likely)'
                    arjun_result['skipped_reason'] = 'tool_incompatibility'

            phase_results['arjun'] = arjun_result

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 7 Summary:{Colors.RESET}")
        print(f"  ✓ Swagger/API docs found: {phase_results.get('swagger_discovery', {}).get('found', 0)}")
        if self.tools_available.get('ffuf'):
            print(f"  ✓ ffuf endpoint discovery: completed")
        vuln_count = len(phase_results.get('auth_testing', {}).get('vulnerable', []))
        print(f"  ✓ Auth bypass vulnerabilities: {vuln_count}")
        if self.tools_available.get('nuclei'):
            print(f"  ✓ Nuclei API templates: completed")
        if self.tools_available.get('arjun'):
            print(f"  ✓ Arjun parameter discovery: completed")

        self.results['api_testing'] = phase_results
        return phase_results

    def phase_08_advanced_tools(self):
        """Phase 8: Advanced Professional Tools (ZAP, OpenVAS, WAF Evasion)"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 8: ADVANCED TOOLS (WAF Evasion + Advanced SQLMap)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # Try advanced tools first, fall back to basic tools
        advanced_available = True
        try:
            from scanners.advanced_sqlmap import AdvancedSQLMap
        except ImportError:
            advanced_available = False
            
        if not advanced_available:
            print(f"{Colors.YELLOW}[!] Advanced tools not available, using basic alternatives...{Colors.RESET}\n")
            # Use basic WAF detection that already works
            phase_results['waf_detection'] = {'available': True}
            # Use basic SQLMap that already works in Phase 3
            phase_results['sqlmap_basic'] = {'available': True}
        else:
            print(f"{Colors.GREEN}[+] Advanced tools available{Colors.RESET}\n")

        # 8.1 WAF/Firewall Evasion Testing
        print(f"{Colors.CYAN}[*] Testing WAF/Firewall evasion techniques...{Colors.RESET}")
        try:
            waf_scanner = WAFEvasion(self.target, self.output_dir)
            waf_vulns = waf_scanner.scan()

            print(f"{Colors.GREEN}[✓] WAF evasion testing completed - Found {len(waf_vulns)} findings{Colors.RESET}")
            phase_results['waf_evasion'] = {
                'success': True,
                'findings': len(waf_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in WAF evasion testing: {e}{Colors.RESET}")
            phase_results['waf_evasion'] = {'success': False, 'error': str(e)}

        # 8.2 Advanced SQLMap with Evasion (OPTIMIZED v6.0)
        # ENABLED: Now optimized for speed (5 targets, 60s timeout, --technique=B)
        # Expected time: 5-7 minutes (was 15-20 minutes)
        print(f"\n{Colors.CYAN}[*] Starting OPTIMIZED SQLMap scan (v6.0)...{Colors.RESET}")
        if self.database_type:
            print(f"{Colors.YELLOW}[i] Targeting {self.database_type} database (faster testing){Colors.RESET}")
        
        # Parse Katana results to get discovered URLs (if available)
        katana_urls = None
        katana_file = os.path.join(self.output_dir, 'katana_scan.txt')
        if os.path.exists(katana_file):
            try:
                with open(katana_file, 'r') as f:
                    katana_output = f.read()
                    # Extract URLs from katana output (they're in STDOUT section)
                    if 'STDOUT:' in katana_output:
                        stdout_section = katana_output.split('STDOUT:')[1]
                        if 'STDERR:' in stdout_section:
                            stdout_section = stdout_section.split('STDERR:')[0]
                        katana_urls = [line.strip() for line in stdout_section.strip().split('\n') 
                                      if line.strip() and line.strip().startswith('http')]
                        print(f"{Colors.GREEN}[✓] Loaded {len(katana_urls)} URLs from Katana (Phase 1){Colors.RESET}")
                        print(f"    SQLMap will test these URLs directly (no crawling needed)")
            except Exception as e:
                print(f"{Colors.YELLOW}[!] Could not parse Katana results: {e}{Colors.RESET}")
                print(f"    Falling back to SQLMap's internal crawler")
        
        try:
            sqlmap_scanner = AdvancedSQLMap(
                self.target, 
                self.output_dir, 
                database_type=self.database_type,
                katana_urls=katana_urls  # Pass Katana URLs if available
            )
            sqlmap_vulns = sqlmap_scanner.scan(aggressive=self.deep_scan)
            print(f"{Colors.GREEN}[✓] Advanced SQLMap completed - Found {len(sqlmap_vulns)} SQL injection vulnerabilities{Colors.RESET}")
            phase_results['advanced_sqlmap'] = {
                'success': True,
                'vulnerabilities': len(sqlmap_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in advanced SQLMap: {e}{Colors.RESET}")
            phase_results['advanced_sqlmap'] = {'success': False, 'error': str(e)}

        # 8.4 OpenVAS (Optional - muy pesado, solo si está instalado)
        print(f"\n{Colors.CYAN}[*] Checking for OpenVAS/GVM...{Colors.RESET}")
        try:
            openvas_scanner = OpenVASScanner(self.target, self.output_dir)
            if openvas_scanner.check_openvas_available():
                print(f"{Colors.YELLOW}[i] OpenVAS detected - Starting comprehensive scan (may take 30-60 min)...{Colors.RESET}")
                openvas_vulns = openvas_scanner.scan()

                print(f"{Colors.GREEN}[✓] OpenVAS scan completed - Found {len(openvas_vulns)} vulnerabilities{Colors.RESET}")
                phase_results['openvas_scan'] = {
                    'success': True,
                    'vulnerabilities': len(openvas_vulns)
                }
            else:
                print(f"{Colors.YELLOW}[i] OpenVAS/GVM not installed - skipping{Colors.RESET}")
                phase_results['openvas_scan'] = {'success': False, 'reason': 'not_installed'}

        except Exception as e:
            print(f"{Colors.RED}[!] Error in OpenVAS scanning: {e}{Colors.RESET}")
            phase_results['openvas_scan'] = {'success': False, 'error': str(e)}

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 8 Summary:{Colors.RESET}")
        total_tools_run = sum(1 for key in ['waf_evasion', 'advanced_sqlmap', 'openvas_scan']
                              if key in phase_results and phase_results[key].get('success'))
        print(f"  ✓ Advanced tools run: {total_tools_run}/3")
        print(f"  ✓ WAF evasion tests: {phase_results.get('waf_evasion', {}).get('findings', 0)} findings")
        print(f"  ✓ SQLMap (advanced): {phase_results.get('advanced_sqlmap', {}).get('vulnerabilities', 0)}")
        
        if phase_results.get('openvas_scan', {}).get('success'):
            print(f"  ✓ OpenVAS vulnerabilities: {phase_results.get('openvas_scan', {}).get('vulnerabilities', 0)}")

        self.results['advanced_tools'] = phase_results
        return phase_results

    def phase_09_nuclei_scanning(self):
        """Phase 9: Nuclei - Fast Vulnerability Scanner (9,000+ Templates)"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 9: NUCLEI SCANNING (nuclei with 9,000+ templates)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # Check if nuclei binary is available (not just Python imports)
        nuclei_available = self.tools_available.get('nuclei')

        if not nuclei_available:
            print(f"{Colors.YELLOW}[!] Nuclei binary not available, using alternative templates...{Colors.RESET}\n")
            # Use basic nuclei scan that already works in earlier phases
            phase_results['nuclei_basic'] = self.results.get('injection_testing', {}).get('nuclei', {})
        else:
            print(f"{Colors.GREEN}[+] Nuclei scanner available{Colors.RESET}\n")

        # Run Nuclei scan
        print(f"{Colors.CYAN}[*] Running Nuclei with 9,000+ vulnerability templates...{Colors.RESET}")
        try:
            nuclei_scanner = NucleiScanner(self.target, self.output_dir)
            nuclei_vulns = nuclei_scanner.scan(severity='medium,high,critical')

            print(f"{Colors.GREEN}[✓] Nuclei scan completed - Found {len(nuclei_vulns)} vulnerabilities{Colors.RESET}")
            phase_results['nuclei_scan'] = {
                'success': True,
                'vulnerabilities': len(nuclei_vulns),
                'critical': len([v for v in nuclei_vulns if v.get('severity') == 'CRITICAL']),
                'high': len([v for v in nuclei_vulns if v.get('severity') == 'HIGH']),
                'medium': len([v for v in nuclei_vulns if v.get('severity') == 'MEDIUM'])
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in Nuclei scanning: {e}{Colors.RESET}")
            phase_results['nuclei_scan'] = {'success': False, 'error': str(e)}

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 9 Summary:{Colors.RESET}")
        if phase_results.get('nuclei_scan', {}).get('success'):
            print(f"  ✓ Total vulnerabilities: {phase_results['nuclei_scan']['vulnerabilities']}")
            print(f"  ✓ Critical: {phase_results['nuclei_scan']['critical']}")
            print(f"  ✓ High: {phase_results['nuclei_scan']['high']}")
            print(f"  ✓ Medium: {phase_results['nuclei_scan']['medium']}")
        else:
            print(f"  ✗ Nuclei scan failed or not available")

        self.results['nuclei_scanning'] = phase_results
        return phase_results

    def phase_10_advanced_injection_testing(self):
        """Phase 10: Advanced Injection Testing (v6.0 - NoSQL, XXE, SSTI, GraphQL)"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 10: ADVANCED INJECTION TESTING (v6.0)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        if not INTELLIGENT_SCANNERS_AVAILABLE:
            print(f"{Colors.YELLOW}[!] Advanced scanners not available, skipping...{Colors.RESET}\n")
            self.results['advanced_injection'] = phase_results
            return phase_results

        # NOTE: These scanners are SMART - they auto-detect if technology is present
        # They will return empty results if technology is not found, so safe to run always

        # 10.1 NoSQL Injection Scanner (auto-detects MongoDB, Redis, CouchDB)
        print(f"\n{Colors.CYAN}[*] Testing NoSQL injection (auto-detecting MongoDB, Redis, CouchDB)...{Colors.RESET}")
        try:
            nosql_scanner = NoSQLScanner(self.target, self.output_dir)
            nosql_vulns = nosql_scanner.scan()
            
            if nosql_vulns:
                print(f"{Colors.GREEN}[✓] NoSQL scan completed - Found {len(nosql_vulns)} vulnerabilities{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}[i] No NoSQL database detected or no vulnerabilities found{Colors.RESET}")
            
            phase_results['nosql_injection'] = {
                'success': True,
                'vulnerabilities': len(nosql_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in NoSQL scanning: {e}{Colors.RESET}")
            phase_results['nosql_injection'] = {'success': False, 'error': str(e)}

        # 10.2 XXE Scanner (auto-detects XML endpoints)
        print(f"\n{Colors.CYAN}[*] Testing XXE (auto-detecting XML endpoints)...{Colors.RESET}")
        try:
            xxe_scanner = XXEScanner(self.target, self.output_dir)
            xxe_vulns = xxe_scanner.scan()
            
            if xxe_vulns:
                print(f"{Colors.GREEN}[✓] XXE scan completed - Found {len(xxe_vulns)} vulnerabilities{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}[i] No XML endpoints detected or no vulnerabilities found{Colors.RESET}")
            
            phase_results['xxe_injection'] = {
                'success': True,
                'vulnerabilities': len(xxe_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in XXE scanning: {e}{Colors.RESET}")
            phase_results['xxe_injection'] = {'success': False, 'error': str(e)}

        # 10.3 SSTI Scanner (auto-detects template engines)
        print(f"\n{Colors.CYAN}[*] Testing SSTI (auto-detecting template engines)...{Colors.RESET}")
        try:
            ssti_scanner = SSTIScanner(self.target, self.output_dir)
            ssti_vulns = ssti_scanner.scan()
            
            if ssti_vulns:
                print(f"{Colors.GREEN}[✓] SSTI scan completed - Found {len(ssti_vulns)} vulnerabilities{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}[i] No template engine detected or no vulnerabilities found{Colors.RESET}")
            
            phase_results['ssti_injection'] = {
                'success': True,
                'vulnerabilities': len(ssti_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in SSTI scanning: {e}{Colors.RESET}")
            phase_results['ssti_injection'] = {'success': False, 'error': str(e)}

        # 10.4 GraphQL Scanner (auto-detects GraphQL endpoints)
        print(f"\n{Colors.CYAN}[*] Testing GraphQL security (auto-detecting endpoints)...{Colors.RESET}")
        try:
            graphql_scanner = GraphQLScanner(self.target, self.output_dir)
            graphql_vulns = graphql_scanner.scan()
            
            if graphql_vulns:
                print(f"{Colors.GREEN}[✓] GraphQL scan completed - Found {len(graphql_vulns)} vulnerabilities{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}[i] No GraphQL endpoint detected or no vulnerabilities found{Colors.RESET}")
            
            phase_results['graphql_security'] = {
                'success': True,
                'vulnerabilities': len(graphql_vulns)
            }
        except Exception as e:
            print(f"{Colors.RED}[!] Error in GraphQL scanning: {e}{Colors.RESET}")
            phase_results['graphql_security'] = {'success': False, 'error': str(e)}
        # JWT Security Scan
        print(f"\n{Colors.CYAN}[*] Testing JWT security...{Colors.RESET}")
        try:
            jwt_scanner = JWTScanner(self.target, self.output_dir)
            jwt_vulns = jwt_scanner.scan()
            if jwt_vulns:
                print(f"{Colors.GREEN}[+] JWT scan found {len(jwt_vulns)} issues{Colors.RESET}")
                for v in jwt_vulns:
                    self.vulnerabilities.append(v)
            phase_results['jwt_security'] = {'success': True, 'vulnerabilities': len(jwt_vulns)}
        except Exception as e:
            print(f"{Colors.YELLOW}[!] JWT scan error: {e}{Colors.RESET}")
            phase_results['jwt_security'] = {'success': False, 'error': str(e)}


        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 10 Summary:{Colors.RESET}")
        total_vulns = sum(phase_results.get(k, {}).get('vulnerabilities', 0) 
                         for k in ['nosql_injection', 'xxe_injection', 'ssti_injection', 'graphql_security'])
        scanners_found_vulns = sum(1 for k in ['nosql_injection', 'xxe_injection', 'ssti_injection', 'graphql_security']
                                   if phase_results.get(k, {}).get('vulnerabilities', 0) > 0)
        print(f"  ✓ Scanners that found issues: {scanners_found_vulns}/4")
        print(f"  ✓ Total advanced injection vulnerabilities: {total_vulns}")
        if total_vulns > 0:
            print(f"  ✓ NoSQL injection: {phase_results.get('nosql_injection', {}).get('vulnerabilities', 0)}")
            print(f"  ✓ XXE vulnerabilities: {phase_results.get('xxe_injection', {}).get('vulnerabilities', 0)}")
            print(f"  ✓ SSTI vulnerabilities: {phase_results.get('ssti_injection', {}).get('vulnerabilities', 0)}")
            print(f"  ✓ GraphQL issues: {phase_results.get('graphql_security', {}).get('vulnerabilities', 0)}")

        self.results['advanced_injection'] = phase_results
        return phase_results

    def phase_11_framework_detection(self):
        """Phase 11: Framework-Specific Security Testing (v6.0 - Spring Boot, Django, Flask)"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 11: FRAMEWORK-SPECIFIC TESTING (v6.0)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        if not INTELLIGENT_SCANNERS_AVAILABLE:
            print(f"{Colors.YELLOW}[!] Framework scanners not available, skipping...{Colors.RESET}\n")
            self.results['framework_testing'] = phase_results
            return phase_results

        # NOTE: These scanners AUTO-DETECT their framework first
        # They return empty [] if framework not detected, so safe to always run

        # 11.1 Spring Boot Scanner (auto-detects Spring Boot)
        print(f"\n{Colors.CYAN}[*] Testing Spring Boot security (auto-detecting)...{Colors.RESET}")
        try:
            spring_scanner = SpringBootScanner(self.target, self.output_dir)
            spring_vulns = spring_scanner.scan()
            
            if spring_vulns:
                print(f"{Colors.GREEN}[✓] Spring Boot detected - Found {len(spring_vulns)} vulnerabilities{Colors.RESET}")
                phase_results['springboot'] = {
                    'success': True,
                    'detected': True,
                    'vulnerabilities': len(spring_vulns)
                }
            else:
                print(f"{Colors.YELLOW}[i] Spring Boot not detected{Colors.RESET}")
                phase_results['springboot'] = {'success': True, 'detected': False, 'vulnerabilities': 0}
        except Exception as e:
            print(f"{Colors.RED}[!] Error in Spring Boot scanning: {e}{Colors.RESET}")
            phase_results['springboot'] = {'success': False, 'error': str(e)}

        # 11.2 Django Scanner (auto-detects Django)
        print(f"\n{Colors.CYAN}[*] Testing Django security (auto-detecting)...{Colors.RESET}")
        try:
            django_scanner = DjangoScanner(self.target, self.output_dir)
            django_vulns = django_scanner.scan()
            
            if django_vulns:
                print(f"{Colors.GREEN}[✓] Django detected - Found {len(django_vulns)} vulnerabilities{Colors.RESET}")
                phase_results['django'] = {
                    'success': True,
                    'detected': True,
                    'vulnerabilities': len(django_vulns)
                }
            else:
                print(f"{Colors.YELLOW}[i] Django not detected{Colors.RESET}")
                phase_results['django'] = {'success': True, 'detected': False, 'vulnerabilities': 0}
        except Exception as e:
            print(f"{Colors.RED}[!] Error in Django scanning: {e}{Colors.RESET}")
            phase_results['django'] = {'success': False, 'error': str(e)}

        # 11.3 Flask Scanner (auto-detects Flask)
        print(f"\n{Colors.CYAN}[*] Testing Flask security (auto-detecting)...{Colors.RESET}")
        try:
            flask_scanner = FlaskScanner(self.target, self.output_dir)
            flask_vulns = flask_scanner.scan()
            
            if flask_vulns:
                print(f"{Colors.GREEN}[✓] Flask detected - Found {len(flask_vulns)} vulnerabilities{Colors.RESET}")
                phase_results['flask'] = {
                    'success': True,
                    'detected': True,
                    'vulnerabilities': len(flask_vulns)
                }
            else:
                print(f"{Colors.YELLOW}[i] Flask not detected{Colors.RESET}")
                phase_results['flask'] = {'success': True, 'detected': False, 'vulnerabilities': 0}
        except Exception as e:
            print(f"{Colors.RED}[!] Error in Flask scanning: {e}{Colors.RESET}")
            phase_results['flask'] = {'success': False, 'error': str(e)}

        # Summary
        print(f"\n{Colors.BOLD}{Colors.GREEN}Phase 11 Summary:{Colors.RESET}")
        frameworks_detected = sum(1 for k in ['springboot', 'django', 'flask'] 
                                 if phase_results.get(k, {}).get('detected'))
        total_vulns = sum(phase_results.get(k, {}).get('vulnerabilities', 0) 
                         for k in ['springboot', 'django', 'flask'])
        
        print(f"  ✓ Frameworks detected: {frameworks_detected}/3")
        print(f"  ✓ Total framework vulnerabilities: {total_vulns}")
        
        if phase_results.get('springboot', {}).get('detected'):
            print(f"  ✓ Spring Boot issues: {phase_results['springboot']['vulnerabilities']}")
        if phase_results.get('django', {}).get('detected'):
            print(f"  ✓ Django issues: {phase_results['django']['vulnerabilities']}")
        if phase_results.get('flask', {}).get('detected'):
            print(f"  ✓ Flask issues: {phase_results['flask']['vulnerabilities']}")
        
        if frameworks_detected == 0:
            print(f"  {Colors.YELLOW}→ No specialized frameworks detected (Spring/Django/Flask){Colors.RESET}")

        self.results['framework_testing'] = phase_results
        return phase_results

    def phase_12_ai_analysis(self):
        """Phase 12: AI-Powered Vulnerability Analysis"""
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}{'='*70}")
        print(f"PHASE 12: AI ANALYSIS (OpenAI/Anthropic/Gemini for prioritization)")
        print(f"{'='*70}{Colors.RESET}\n")

        phase_results = {}

        # Try to import AI analyzer with better error handling
        ai_available = True
        try:
            # Fix import path issues
            import sys
            if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            
            from ai_vulnerability_analyzer import AIVulnerabilityAnalyzer
        except ImportError as e:
            print(f"{Colors.YELLOW}[!] AI analyzer import failed: {e}{Colors.RESET}\n")
            ai_available = False
            
        if not ai_available:
            print(f"{Colors.YELLOW}[!] AI analyzer not available, generating basic report...{Colors.RESET}\n")
            phase_results['ai_analysis'] = {'available': False, 'error': 'Import failed'}
        else:
            print(f"{Colors.GREEN}[+] AI analyzer available{Colors.RESET}\n")

        # Run AI analysis with timeout and error handling
        try:
            import signal
            
            def ai_timeout_handler(signum, frame):
                raise TimeoutError("AI analysis timed out after 5 minutes")
            
            # Set timeout for AI analysis (5 minutes max)
            signal.signal(signal.SIGALRM, ai_timeout_handler)
            signal.alarm(300)  # 5 minutes timeout
            
            try:
                print(f"{Colors.CYAN}[*] Starting AI analysis (max 5 minutes)...{Colors.RESET}")
                analyzer = AIVulnerabilityAnalyzer(self.output_dir)
                analysis = analyzer.analyze(self.target)
                
                print(f"{Colors.GREEN}[✓] AI analysis completed successfully{Colors.RESET}")
                phase_results['ai_analysis'] = {
                    'success': True,
                    'total_analyzed': analysis.get('statistics', {}).get('total_vulnerabilities', 0)
                }
            finally:
                signal.alarm(0)  # Cancel timeout
                
        except TimeoutError:
            print(f"{Colors.YELLOW}[!] AI analysis timed out after 5 minutes{Colors.RESET}")
            phase_results['ai_analysis'] = {
                'success': False,
                'error': 'Timeout after 5 minutes',
                'total_analyzed': 0
            }

            # Display key insights
            if 'top_priorities' in analysis:
                print(f"\n{Colors.BOLD}{Colors.YELLOW}🎯 Top 3 Critical Priorities:{Colors.RESET}")
                for item in analysis['top_priorities'][:3]:
                    print(f"  {item['rank']}. [{item['severity']}] {item['type']}")

            if 'attack_chains' in analysis and analysis['attack_chains']:
                print(f"\n{Colors.BOLD}{Colors.RED}⚠️  Potential Attack Chains Detected:{Colors.RESET}")
                for chain in analysis['attack_chains'][:3]:
                    print(f"  [{chain['risk']}] {chain['chain']}")

        except Exception as e:
            print(f"{Colors.RED}[!] Error in AI analysis: {e}{Colors.RESET}")
            phase_results['ai_analysis'] = {
                'success': False,
                'error': str(e)[:200],  # Truncate long error messages
                'total_analyzed': 0
            }

        self.results['ai_analysis'] = phase_results
        return phase_results

    def analyze_results(self):
        """Analyze scan results and categorize findings"""
        findings = {
            'security_headers': {'score': 0, 'issues': [], 'emoji': '🛡️'},
            'ssl_tls': {'score': 0, 'issues': [], 'emoji': '🔒'},
            'cookies': {'score': 0, 'issues': [], 'emoji': '🍪'},
            'information_disclosure': {'score': 0, 'issues': [], 'emoji': '📝'},
            'injection': {'score': 0, 'issues': [], 'emoji': '💉'},
            'authentication': {'score': 0, 'issues': [], 'emoji': '🔐'},
            'access_control': {'score': 0, 'issues': [], 'emoji': '🚪'},
            'cors': {'score': 0, 'issues': [], 'emoji': '🌐'},
        }

        # Analyze SSL/TLS
        ssl_files = ['testssl.txt', 'sslyze_scan.txt', 'ssl_test.txt']
        for file in ssl_files:
            path = os.path.join(self.output_dir, file)
            if os.path.exists(path):
                with open(path, 'r', errors='ignore') as f:
                    content = f.read().lower()
                    if 'vulnerable' in content or 'weak' in content or 'insecure' in content:
                        findings['ssl_tls']['issues'].append('Weak SSL/TLS configuration detected')
                        findings['ssl_tls']['score'] = max(findings['ssl_tls']['score'], 50)
                    if 'tls 1.3' in content or 'strong' in content:
                        findings['ssl_tls']['score'] = min(findings['ssl_tls']['score'] + 30, 100)
                    if not findings['ssl_tls']['issues']:
                        findings['ssl_tls']['score'] = 100

        # Analyze Nikto output for headers and info disclosure
        nikto_file = os.path.join(self.output_dir, 'nikto_scan.txt')
        if os.path.exists(nikto_file):
            with open(nikto_file, 'r', errors='ignore') as f:
                content = f.read().lower()
                if 'x-frame-options' not in content or 'missing' in content:
                    findings['security_headers']['issues'].append('Missing security headers')
                    findings['security_headers']['score'] = 40
                if 'x-content-type-options' in content:
                    findings['security_headers']['score'] += 20
                if 'strict-transport-security' in content:
                    findings['security_headers']['score'] += 20
                if 'content-security-policy' in content:
                    findings['security_headers']['score'] += 20

                if 'server:' in content or 'x-powered-by' in content:
                    findings['information_disclosure']['issues'].append('Server version disclosure')
                    findings['information_disclosure']['score'] = 50

        # Analyze SQL injection results
        sqli_files = ['sqlmap_scan.txt', 'custom_sqli.json', 'wapiti.json']
        for file in sqli_files:
            path = os.path.join(self.output_dir, file)
            if os.path.exists(path):
                with open(path, 'r', errors='ignore') as f:
                    content = f.read().lower()
                    if 'injectable' in content or 'vulnerable' in content or '"vulnerable": true' in content:
                        findings['injection']['issues'].append('SQL injection vulnerability found')
                        findings['injection']['score'] = 0
                    elif 'not injectable' in content or 'not vulnerable' in content:
                        findings['injection']['score'] = 100

        # Analyze authentication
        auth_file = os.path.join(self.output_dir, 'auth_test.json')
        if os.path.exists(auth_file):
            try:
                with open(auth_file, 'r') as f:
                    data = json.load(f)
                    if 'bypassed' in str(data).lower() or 'weak' in str(data).lower():
                        findings['authentication']['issues'].append('Weak authentication detected')
                        findings['authentication']['score'] = 30
                    else:
                        findings['authentication']['score'] = 90
            except:
                findings['authentication']['score'] = 70

        # Analyze directory enumeration for access control
        dir_files = ['gobuster.txt', 'ffuf.json', 'false_positives.json']
        for file in dir_files:
            path = os.path.join(self.output_dir, file)
            if os.path.exists(path):
                with open(path, 'r', errors='ignore') as f:
                    content = f.read()
                    lines = content.split('\n')
                    exposed_files = [l for l in lines if 'admin' in l.lower() or 'backup' in l.lower() or '.env' in l.lower()]
                    if len(exposed_files) > 3:
                        findings['access_control']['issues'].append(f'{len(exposed_files)} sensitive paths exposed')
                        findings['access_control']['score'] = 40
                    elif len(exposed_files) > 0:
                        findings['access_control']['score'] = 70
                    else:
                        findings['access_control']['score'] = 100

        # Default scores for categories not tested
        for category in findings:
            if findings[category]['score'] == 0 and not findings[category]['issues']:
                findings[category]['score'] = 75  # Neutral score if not tested

        return findings

    def extract_vulnerabilities(self):
        """Extract vulnerabilities from scan results with verification commands"""
        vulnerabilities = []

        # 1. Extract from Nikto scan
        nikto_file = os.path.join(self.output_dir, 'nikto_scan.txt')
        if os.path.exists(nikto_file):
            with open(nikto_file, 'r', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
                for line in lines:
                    if '+ OSVDB' in line or 'CVE' in line or 'vulnerability' in line.lower():
                        vulnerabilities.append({
                            'type': 'Web Server Vulnerability',
                            'severity': 'MEDIUM',
                            'description': line.strip(),
                            'source': 'Nikto',
                            'url': self.target,
                            'verification': f"nikto -h {self.target} -Tuning 6",
                            'emoji': '🔍'
                        })

        # 2. Extract from SQLMap - Only CONFIRMED vulnerabilities
        sqlmap_file = os.path.join(self.output_dir, 'sqlmap_scan.txt')
        if os.path.exists(sqlmap_file):
            with open(sqlmap_file, 'r', errors='ignore') as f:
                content = f.read()
                
                # Skip if SQLMap found nothing - check for explicit failure messages
                failure_indicators = [
                    'not appear to be injectable',
                    'does not seem to be injectable',
                    'all tested parameters do not appear to be injectable',
                    'might not be injectable',  # This is a WARNING, not confirmed
                    'no parameter(s) found'
                ]
                if any(indicator in content.lower() for indicator in failure_indicators):
                    # Check if there's a confirmed vulnerability despite warnings
                    # SQLMap confirms with "Parameter: X (Type)" AND "Type: Y"
                    has_confirmed = bool(
                        re.search(r"Parameter:\s+\S+\s+\(", content) and 
                        re.search(r"Type:\s+[a-zA-Z]", content)
                    )
                    if not has_confirmed:
                        pass  # Skip - no confirmed SQLi
                elif 'is vulnerable' in content.lower():
                    # Extract the vulnerable parameter - must be an actual confirmation
                    for line in content.split('\n'):
                        # Only match CONFIRMED vulnerabilities (not warnings)
                        if ('parameter' in line.lower() and 
                            'is vulnerable' in line.lower() and
                            'might' not in line.lower() and 
                            'not' not in line.lower()):
                            vulnerabilities.append({
                                'type': 'SQL Injection',
                                'severity': 'CRITICAL',
                                'description': line.strip(),
                                'source': 'SQLMap',
                                'url': self.target,
                                'verification': f"sqlmap -u {self.target} --batch --dbs",
                                'manual': [
                                    f"1. Test payload: {self.target}?id=1' OR '1'='1",
                                    f"2. Check for SQL errors in response",
                                    f"3. Run: sqlmap -u '{self.target}?id=1' --batch --dbs"
                                ],
                                'emoji': '💉'
                            })

        # 2.5 Extract from SQLMap Intelligent (JSON format)
        sqlmap_intelligent = os.path.join(self.output_dir, 'sqlmap_intelligent.json')
        if os.path.exists(sqlmap_intelligent):
            try:
                with open(sqlmap_intelligent, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            vulnerabilities.append({
                                'type': 'SQL Injection',
                                'severity': 'CRITICAL',
                                'name': vuln.get('name', 'SQL Injection'),
                                'description': vuln.get('description', 'SQL Injection vulnerability detected'),
                                'database': vuln.get('database', 'Unknown'),
                                'parameter': vuln.get('parameter'),
                                'injection_type': vuln.get('injection_type', 'Unknown'),
                                'url': vuln.get('url', self.target),
                                'payload': vuln.get('payload', ''),
                                'source': 'SQLMap (Intelligent)',
                                'verification': vuln.get('verification', f"sqlmap -u '{vuln.get('url', self.target)}' -p {vuln.get('parameter', 'id')} --batch"),
                                'recommendation': vuln.get('recommendation', 'Use prepared statements'),
                                'cwe_id': vuln.get('cwe_id', 'CWE-89'),
                                'emoji': '💉'
                            })
            except Exception as e:
                print(f"{Colors.YELLOW}[!] Error parsing SQLMap Intelligent: {e}{Colors.RESET}")

        # 3. Extract from custom SQLi scanner
        custom_sqli = os.path.join(self.output_dir, 'custom_sqli.json')
        if os.path.exists(custom_sqli):
            try:
                with open(custom_sqli, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            vulnerabilities.append({
                                'type': 'SQL Injection',
                                'severity': 'CRITICAL',
                                'description': f"Found in {vuln.get('url', 'unknown')}",
                                'source': 'Custom Scanner',
                                'verification': f"curl -X POST {vuln.get('url', self.target)} -d \"param=' OR '1'='1\"",
                                'manual': [
                                    f"1. Open: {vuln.get('url', self.target)}",
                                    "2. Inject: ' OR '1'='1",
                                    "3. Check for database errors"
                                ],
                                'emoji': '💉'
                            })
            except:
                pass

        # 4. Extract from custom XSS scanner
        custom_xss = os.path.join(self.output_dir, 'custom_xss.json')
        if os.path.exists(custom_xss):
            try:
                with open(custom_xss, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            vulnerabilities.append({
                                'type': 'Cross-Site Scripting (XSS)',
                                'severity': 'HIGH',
                                'description': f"Found in {vuln.get('url', 'unknown')} - {vuln.get('parameter', 'unknown parameter')}",
                                'source': 'Custom Scanner',
                                'verification': f"curl '{vuln.get('url', self.target)}?{vuln.get('parameter', 'q')}=<script>alert(1)</script>'",
                                'manual': [
                                    f"1. Open: {vuln.get('url', self.target)}",
                                    f"2. Inject in {vuln.get('parameter', 'parameter')}: <script>alert(document.domain)</script>",
                                    "3. Check if alert appears (XSS confirmed)"
                                ],
                                'emoji': '🔓'
                            })
            except:
                pass

        # 4.5 Extract from Dalfox (XSS Scanner)
        dalfox_file = os.path.join(self.output_dir, 'dalfox.txt')
        if os.path.exists(dalfox_file):
            try:
                with open(dalfox_file, 'r') as f:
                    for line in f:
                        # Parse Dalfox POC format: [POC][V][GET][inHTML-URL] http://...
                        if line.startswith('[POC]'):
                            try:
                                parts = line.strip().split('] ')
                                if len(parts) >= 2:
                                    # Extract POC type: V (Verified) or R (Reflected)
                                    poc_info = line[1:line.index(']', 1)]  # Gets [POC][V][GET][inHTML-URL
                                    verified = '[V]' in poc_info

                                    # Extract URL (last part after all brackets)
                                    url = parts[-1].strip()

                                    # Extract parameter from URL
                                    param = 'unknown'
                                    if '?' in url:
                                        param_part = url.split('?')[1]
                                        if '=' in param_part:
                                            param = param_part.split('=')[0]

                                    vulnerabilities.append({
                                        'type': 'Cross-Site Scripting (XSS)',
                                        'severity': 'HIGH',
                                        'description': f"XSS found in parameter '{param}' - {'Verified POC' if verified else 'Reflected'}",
                                        'parameter': param,
                                        'url': url.split('?')[0] if '?' in url else url,
                                        'poc_url': url,
                                        'verification_status': 'Verified' if verified else 'Reflected',
                                        'source': 'Dalfox',
                                        'verification': f"curl '{url}'",
                                        'recommendation': '1. Sanitize user input\n2. Use Content-Security-Policy headers\n3. Encode output data\n4. Validate input on server-side',
                                        'cwe_id': 'CWE-79',
                                        'emoji': '⚡'
                                    })
                            except Exception as e:
                                print(f"{Colors.YELLOW}[!] Error parsing Dalfox line: {e}{Colors.RESET}")
            except Exception as e:
                print(f"{Colors.YELLOW}[!] Error reading Dalfox file: {e}{Colors.RESET}")

        # 4.1 Extract from LFI Scanner (NEW)
        lfi_scan = os.path.join(self.output_dir, 'lfi_scan.json')
        if os.path.exists(lfi_scan):
            try:
                with open(lfi_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            vulnerabilities.append({
                                'type': vuln.get('type', 'Local File Inclusion (LFI)'),
                                'severity': vuln.get('severity', 'CRITICAL'),
                                'description': vuln.get('description', 'LFI vulnerability detected'),
                                'parameter': vuln.get('parameter'),
                                'payload': vuln.get('payload'),
                                'url': vuln.get('url', self.target),
                                'evidence': vuln.get('evidence', ''),
                                'source': 'Custom LFI Scanner',
                                'verification': vuln.get('verification', f"curl '{vuln.get('test_url', self.target)}' | head -20"),
                                'recommendation': vuln.get('recommendation', 'Validate and sanitize file path inputs'),
                                'cwe_id': vuln.get('cwe_id', 'CWE-22'),
                                'manual': [
                                    f"1. Test URL: {vuln.get('test_url', self.target)}",
                                    f"2. Parameter: {vuln.get('parameter', 'unknown')}",
                                    f"3. Payload: {vuln.get('payload', '../../../etc/passwd')}",
                                    "4. Check if sensitive files are accessible"
                                ],
                                'emoji': '📁'
                            })
            except Exception as e:
                print(f"{Colors.YELLOW}[!] Error parsing LFI scan: {e}{Colors.RESET}")

        # 5. Extract from Nuclei (JSON Lines format with ALL severities)
        nuclei_jsonl = os.path.join(self.output_dir, 'nuclei_scan.jsonl')
        nuclei_txt = os.path.join(self.output_dir, 'nuclei_scan.txt')

        # Try JSONL first (structured data)
        if os.path.exists(nuclei_jsonl):
            try:
                with open(nuclei_jsonl, 'r', errors='ignore') as f:
                    for line in f:
                        if line.strip():
                            try:
                                finding = json.loads(line)
                                # Map nuclei severity to our format
                                severity_map = {
                                    'critical': 'CRITICAL',
                                    'high': 'HIGH',
                                    'medium': 'MEDIUM',
                                    'low': 'LOW',
                                    'info': 'INFO'
                                }
                                severity = severity_map.get(finding.get('info', {}).get('severity', 'info').lower(), 'INFO')

                                # Determine vulnerability type
                                vuln_type = finding.get('info', {}).get('name', 'Template Vulnerability')
                                template_id = finding.get('template-id', '')

                                # Categorize by template ID or tags
                                if 'cve' in template_id.lower():
                                    vuln_type = f"CVE: {vuln_type}"
                                elif 'ssh' in template_id.lower():
                                    vuln_type = f"SSH: {vuln_type}"
                                elif 'smb' in template_id.lower():
                                    vuln_type = f"SMB: {vuln_type}"
                                elif 'ssl' in template_id.lower() or 'tls' in template_id.lower():
                                    vuln_type = f"SSL/TLS: {vuln_type}"
                                elif 'xss' in template_id.lower():
                                    vuln_type = f"XSS: {vuln_type}"
                                elif 'sql' in template_id.lower():
                                    vuln_type = f"SQLi: {vuln_type}"

                                description = finding.get('info', {}).get('description', '')
                                if not description:
                                    description = finding.get('matched-at', template_id)

                                vulnerabilities.append({
                                    'type': vuln_type,
                                    'severity': severity,
                                    'description': description[:500],  # Limit length
                                    'source': 'Nuclei',
                                    'template_id': template_id,
                                    'matched_at': finding.get('matched-at', ''),
                                    'url': finding.get('matched-at') or finding.get('host') or finding.get('url') or self.target,
                                    'verification': f"nuclei -u {self.target} -t {template_id}",
                                    'emoji': '⚠️'
                                })
                            except json.JSONDecodeError:
                                continue
            except Exception as e:
                print(f"{Colors.YELLOW}[!] Error parsing Nuclei JSONL: {e}{Colors.RESET}")

        # Fallback to TXT format (extract ALL severities, not just CRITICAL/HIGH)
        elif os.path.exists(nuclei_txt):
            with open(nuclei_txt, 'r', errors='ignore') as f:
                content = f.read()
                for line in content.split('\n'):
                    # Extract ALL severity levels
                    severity = None
                    if '[critical]' in line.lower():
                        severity = 'CRITICAL'
                    elif '[high]' in line.lower():
                        severity = 'HIGH'
                    elif '[medium]' in line.lower():
                        severity = 'MEDIUM'
                    elif '[low]' in line.lower():
                        severity = 'LOW'
                    elif '[info]' in line.lower():
                        severity = 'INFO'

                    if severity:
                        vulnerabilities.append({
                            'type': 'Template Vulnerability',
                            'severity': severity,
                            'description': line.strip(),
                            'source': 'Nuclei',
                            'verification': f"nuclei -u {self.target} -t ~/nuclei-templates/",
                            'emoji': '⚠️'
                        })

        # 6. Extract exposed paths
        gobuster_file = os.path.join(self.output_dir, 'gobuster.txt')
        ffuf_file = os.path.join(self.output_dir, 'ffuf.json')

        sensitive_paths = []
        for file in [gobuster_file, ffuf_file]:
            if os.path.exists(file):
                with open(file, 'r', errors='ignore') as f:
                    content = f.read()
                    for sensitive in ['admin', 'backup', '.env', '.git', 'config', 'phpinfo']:
                        if sensitive in content.lower():
                            lines = [l for l in content.split('\n') if sensitive in l.lower()]
                            for line in lines[:3]:  # Max 3 per type
                                if 'Status: 200' in line or '"status":200' in line or '"status": 200' in line:
                                    path = line.split()[0] if ' ' in line else sensitive
                                    sensitive_paths.append({
                                        'type': 'Exposed Sensitive Path',
                                        'severity': 'HIGH',
                                        'description': f"Accessible: {path}",
                                        'source': 'Directory Enumeration',
                                        'verification': f"curl -I {self.target}/{path}",
                                        'manual': [
                                            f"1. Open browser: {self.target}/{path}",
                                            "2. Check if page is accessible",
                                            "3. Review exposed information"
                                        ],
                                        'emoji': '🚪'
                                    })

        vulnerabilities.extend(sensitive_paths[:5])  # Add max 5 sensitive paths

        # 7. Extract from Custom WordPress Scanner
        wordpress_scan = os.path.join(self.output_dir, 'wordpress_scan.json')
        if os.path.exists(wordpress_scan):
            try:
                with open(wordpress_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:10]:  # Max 10 WordPress vulns
                            # Add emoji based on type
                            emoji = '🔓'
                            if 'SQL' in vuln.get('type', ''):
                                emoji = '💉'
                            elif 'XSS' in vuln.get('type', '') or 'Cross-Site' in vuln.get('type', ''):
                                emoji = '🔓'
                            elif 'Config' in vuln.get('type', '') or 'Exposed' in vuln.get('type', ''):
                                emoji = '📝'
                            elif 'Outdated' in vuln.get('type', ''):
                                emoji = '⚠️'

                            vuln_entry = {
                                'type': f"WordPress: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'WordPress Scanner',
                                'emoji': emoji
                            }

                            # Add verification if available
                            if vuln.get('verification'):
                                vuln_entry['verification'] = vuln['verification']
                            if vuln.get('url'):
                                vuln_entry['url'] = vuln['url']

                            vulnerabilities.append(vuln_entry)
            except Exception as e:
                print(f"[!] Error parsing Custom WordPress scan results: {e}")

        # 8. Extract from Laravel/PHP scanner
        laravel_scan = os.path.join(self.output_dir, 'laravel_scan.json')
        if os.path.exists(laravel_scan):
            try:
                with open(laravel_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:10]:  # Max 10 Laravel vulns
                            # Add emoji based on type
                            emoji = '🔓'
                            if 'Debug' in vuln.get('type', ''):
                                emoji = '🚨'
                            elif 'Outdated' in vuln.get('type', ''):
                                emoji = '⚠️'
                            elif '.env' in vuln.get('type', ''):
                                emoji = '🔑'
                            elif 'Log' in vuln.get('type', ''):
                                emoji = '📝'

                            vuln_entry = {
                                'type': f"Laravel/PHP: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'Laravel/PHP Scanner',
                                'emoji': emoji
                            }

                            # Add verification if available
                            if vuln.get('verification'):
                                vuln_entry['verification'] = vuln['verification']
                            if vuln.get('url'):
                                vuln_entry['url'] = vuln['url']

                            vulnerabilities.append(vuln_entry)
            except Exception as e:
                print(f"[!] Error extracting Laravel/PHP vulnerabilities: {e}")

        # 9. Extract from Node.js/JavaScript scanner
        nodejs_scan = os.path.join(self.output_dir, 'nodejs_scan.json')
        if os.path.exists(nodejs_scan):
            try:
                with open(nodejs_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:10]:  # Max 10 Node.js vulns
                            # Add emoji based on type
                            emoji = '📦'
                            if 'Source Map' in vuln.get('type', ''):
                                emoji = '📝'
                            elif 'NPM Package' in vuln.get('type', '') or 'Vulnerable' in vuln.get('type', ''):
                                emoji = '⚠️'
                            elif 'Git' in vuln.get('type', ''):
                                emoji = '🔑'
                            elif 'API' in vuln.get('type', ''):
                                emoji = '🌐'

                            vuln_entry = {
                                'type': f"Node.js/JS: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'Node.js/JavaScript Scanner',
                                'emoji': emoji
                            }

                            # Add verification if available
                            if vuln.get('verification'):
                                vuln_entry['verification'] = vuln['verification']
                            if vuln.get('url'):
                                vuln_entry['url'] = vuln['url']

                            vulnerabilities.append(vuln_entry)
            except Exception as e:
                print(f"[!] Error extracting Node.js/JavaScript vulnerabilities: {e}")

        # 10. Extract from SSL Certificate Scanner
        ssl_cert_scan = os.path.join(self.output_dir, 'ssl_certificate_scan.json')
        if os.path.exists(ssl_cert_scan):
            try:
                with open(ssl_cert_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            # Add emoji based on type
                            emoji = '🔒'
                            if 'Expired' in vuln.get('type', ''):
                                emoji = '❌'
                            elif 'Expiring' in vuln.get('type', ''):
                                emoji = '⏰'
                            elif 'Self-Signed' in vuln.get('type', ''):
                                emoji = '⚠️'
                            elif 'Weak' in vuln.get('type', ''):
                                emoji = '🔓'

                            vuln_entry = {
                                'type': vuln.get('type', 'SSL/TLS Issue'),
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'SSL Certificate Scanner',
                                'emoji': emoji
                            }

                            # Add additional fields if available
                            if vuln.get('recommendation'):
                                vuln_entry['recommendation'] = vuln['recommendation']
                            if vuln.get('testing_command'):
                                vuln_entry['verification'] = vuln['testing_command']
                            if vuln.get('url'):
                                vuln_entry['url'] = vuln['url']
                            if vuln.get('owasp_category'):
                                vuln_entry['owasp_category'] = vuln['owasp_category']
                            if vuln.get('cwe_id'):
                                vuln_entry['cwe_id'] = vuln['cwe_id']
                            if vuln.get('impact'):
                                vuln_entry['impact'] = vuln['impact']
                            if vuln.get('references'):
                                vuln_entry['references'] = vuln['references']

                            vulnerabilities.append(vuln_entry)
            except Exception as e:
                print(f"[!] Error extracting SSL certificate vulnerabilities: {e}")

        # 10. Extract from technology detection
        tech_detection = os.path.join(self.output_dir, 'technology_detection.json')
        if os.path.exists(tech_detection):
            try:
                with open(tech_detection, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:5]:  # Max 5 tech detection vulns
                            vulnerabilities.append({
                                'type': vuln.get('type', 'Technology Vulnerability'),
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'Technology Detector',
                                'emoji': '🔍'
                            })
            except Exception as e:
                print(f"[!] Error extracting technology detection vulnerabilities: {e}")

        # 11. Extract from generic web scanner (ALWAYS runs)
        generic_scan = os.path.join(self.output_dir, 'generic_web_scan.json')
        if os.path.exists(generic_scan):
            try:
                with open(generic_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:15]:  # Max 15 generic vulns
                            # Add emoji based on type
                            emoji = '🔒'
                            if 'Header' in vuln.get('type', ''):
                                emoji = '🛡️'
                            elif 'SSL' in vuln.get('type', '') or 'TLS' in vuln.get('type', ''):
                                emoji = '🔒'
                            elif 'File' in vuln.get('type', '') or 'Exposed' in vuln.get('type', ''):
                                emoji = '📁'
                            elif 'Cookie' in vuln.get('type', ''):
                                emoji = '🍪'
                            elif 'CORS' in vuln.get('type', ''):
                                emoji = '🌐'
                            elif 'Disclosure' in vuln.get('type', ''):
                                emoji = '📝'

                            vuln_entry = {
                                'type': f"Web Security: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'Generic Web Scanner',
                                'emoji': emoji
                            }

                            # Add verification if available
                            if vuln.get('verification'):
                                vuln_entry['verification'] = vuln['verification']
                            # Use URL from vulnerability or from document root
                            vuln_entry['url'] = vuln.get('url') or data.get('url') or self.target
                            if vuln.get('recommendation'):
                                vuln_entry['manual'] = [vuln['recommendation']]

                            vulnerabilities.append(vuln_entry)
            except Exception as e:
                print(f"[!] Error extracting generic web vulnerabilities: {e}")

        # 12. Extract from WAF evasion testing
        waf_scan = os.path.join(self.output_dir, 'waf_evasion.json')
        if os.path.exists(waf_scan):
            try:
                with open(waf_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:10]:
                            vulnerabilities.append({
                                'type': f"WAF/Firewall: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', ''),
                                'source': 'WAF Evasion Testing',
                                'emoji': '🛡️'
                            })
            except Exception as e:
                print(f"[!] Error extracting WAF evasion findings: {e}")

        # 13. Extract from OWASP ZAP
        zap_scan = os.path.join(self.output_dir, 'zap_scan.json')
        if os.path.exists(zap_scan):
            try:
                with open(zap_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:20]:  # Max 20 ZAP findings
                            vulnerabilities.append({
                                'type': f"OWASP ZAP: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', '')[:200],
                                'source': 'OWASP ZAP',
                                'emoji': '🔍'
                            })
            except Exception as e:
                print(f"[!] Error extracting ZAP vulnerabilities: {e}")

        # 14. Extract from advanced SQLMap
        sqlmap_advanced = os.path.join(self.output_dir, 'sqlmap_advanced.json')
        if os.path.exists(sqlmap_advanced):
            try:
                with open(sqlmap_advanced, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities']:
                            vulnerabilities.append({
                                'type': f"Advanced SQLMap: {vuln.get('type', 'SQL Injection')}",
                                'severity': vuln.get('severity', 'CRITICAL'),
                                'description': vuln.get('description', ''),
                                'source': 'SQLMap with Evasion',
                                'emoji': '💉'
                            })
            except Exception as e:
                print(f"[!] Error extracting advanced SQLMap findings: {e}")

        # 15. Extract from OpenVAS
        openvas_scan = os.path.join(self.output_dir, 'openvas_scan.json')
        if os.path.exists(openvas_scan):
            try:
                with open(openvas_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:25]:  # Max 25 OpenVAS findings
                            vulnerabilities.append({
                                'type': f"OpenVAS: {vuln.get('type', 'Unknown')}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', '')[:200],
                                'source': 'OpenVAS',
                                'emoji': '🔬'
                            })
            except Exception as e:
                print(f"[!] Error extracting OpenVAS vulnerabilities: {e}")

        # 16. Extract from Nuclei
        nuclei_scan = os.path.join(self.output_dir, 'nuclei_scan.json')
        if os.path.exists(nuclei_scan):
            try:
                with open(nuclei_scan, 'r') as f:
                    data = json.load(f)
                    if data.get('vulnerabilities'):
                        for vuln in data['vulnerabilities'][:30]:  # Max 30 Nuclei findings
                            cve_info = ''
                            if 'cve' in vuln:
                                cves = vuln['cve'] if isinstance(vuln['cve'], list) else [vuln['cve']]
                                cve_info = f" [{', '.join(cves[:2])}]"

                            vulnerabilities.append({
                                'type': f"Nuclei: {vuln.get('type', 'Unknown')}{cve_info}",
                                'severity': vuln.get('severity', 'MEDIUM'),
                                'description': vuln.get('description', '')[:200],
                                'source': 'Nuclei',
                                'template_id': vuln.get('template_id', ''),
                                'emoji': '🚀'
                            })
            except Exception as e:
                print(f"[!] Error extracting Nuclei vulnerabilities: {e}")

        # 17. Extract from Nmap port scan
        nmap_file = os.path.join(self.output_dir, 'nmap_scan.txt')
        if os.path.exists(nmap_file):
            try:
                with open(nmap_file, 'r', errors='ignore') as f:
                    content = f.read()
                    lines = content.split('\n')
                    
                    for line in lines:
                        # Parse lines like: "80/tcp   open  http     Cloudflare http proxy"
                        if '/tcp' in line and 'open' in line:
                            parts = line.split()
                            if len(parts) >= 3:
                                port_info = parts[0]  # e.g., "80/tcp"
                                state = parts[1]      # e.g., "open"
                                
                                # Extract port number
                                port = port_info.split('/')[0]
                                
                                # Get service and version info (everything after "open")
                                service_info = ' '.join(parts[2:]) if len(parts) > 2 else 'unknown service'
                                
                                # Only add if port is actually open
                                if state == 'open':
                                    vulnerabilities.append({
                                        'type': 'Information: Open Port',
                                        'severity': 'INFO',
                                        'description': f"Port {port}/tcp is open - {service_info}",
                                        'source': 'Nmap',
                                        'port': port,
                                        'service': service_info,
                                        'verification': f"nmap -p {port} -sV {self.target.replace('https://', '').replace('http://', '').split('/')[0]}",
                                        'emoji': '🔓'
                                    })
            except Exception as e:
                print(f"[!] Error extracting Nmap port scan results: {e}")

        return vulnerabilities

    def print_vulnerabilities(self, vulnerabilities):
        """Print found vulnerabilities with verification commands"""
        if not vulnerabilities:
            return

        print(f"\n{Colors.BOLD}{Colors.RED}╔═══════════════════════════════════════════════════════════════════╗")
        print(f"║                 ⚠️  VULNERABILITIES FOUND ({len(vulnerabilities)})                  ║")
        print(f"╚═══════════════════════════════════════════════════════════════════╝{Colors.RESET}\n")

        for i, vuln in enumerate(vulnerabilities, 1):
            # Severity color
            if vuln['severity'] == 'CRITICAL':
                sev_color = Colors.RED
            elif vuln['severity'] == 'HIGH':
                sev_color = Colors.YELLOW
            else:
                sev_color = Colors.CYAN

            print(f"{Colors.BOLD}[{i}] {vuln['emoji']} {vuln['type']}{Colors.RESET}")
            print(f"    {sev_color}Severity: {vuln['severity']}{Colors.RESET}")

            # Show which scanners found this vulnerability
            if 'found_by' in vuln and isinstance(vuln['found_by'], list) and len(vuln['found_by']) > 1:
                # Multiple scanners found the same vulnerability
                scanners = ', '.join(vuln['found_by'])
                print(f"    {Colors.YELLOW}Found by: {scanners} (merged from {len(vuln['found_by'])} sources){Colors.RESET}")
            elif 'found_by' in vuln:
                print(f"    Source: {vuln['found_by'][0] if isinstance(vuln['found_by'], list) else vuln['found_by']}")
            else:
                print(f"    Source: {vuln.get('source', 'unknown')}")

            print(f"    {vuln['description']}")
            print()
            print(f"    {Colors.GREEN}🔍 Verification Command:{Colors.RESET}")
            print(f"    {Colors.CYAN}{vuln.get('verification', 'No verification command available')}{Colors.RESET}")

            if vuln.get('manual'):
                print(f"\n    {Colors.YELLOW}📋 Manual Verification Steps:{Colors.RESET}")
                for step in vuln['manual']:
                    print(f"       {step}")

            if vuln.get('file'):
                print(f"\n    {Colors.MAGENTA}📁 Evidence: {vuln['file']}{Colors.RESET}")
            print(f"{Colors.CYAN}{'─' * 70}{Colors.RESET}\n")

    def print_visual_summary(self, findings):
        """Print beautiful visual summary"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════╗")
        print(f"║                    🔍 SECURITY AUDIT SUMMARY                     ║")
        print(f"╚═══════════════════════════════════════════════════════════════════╝{Colors.RESET}\n")

        print(f"{Colors.BOLD}Target:{Colors.RESET} {Colors.CYAN}{self.target}{Colors.RESET}")
        print(f"{Colors.BOLD}Date:{Colors.RESET} {Colors.CYAN}{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}\n")

        print(f"{Colors.CYAN}{'─' * 70}{Colors.RESET}\n")

        # Calculate overall score
        total_score = sum(f['score'] for f in findings.values()) / len(findings)

        # Print each category
        for category, data in findings.items():
            score = data['score']
            emoji = data['emoji']
            issues = data['issues']

            # Determine status and color
            if score >= 80:
                status = f"{Colors.GREEN}✓ GOOD{Colors.RESET}"
                bar_color = Colors.GREEN
            elif score >= 60:
                status = f"{Colors.YELLOW}⚠ FAIR{Colors.RESET}"
                bar_color = Colors.YELLOW
            else:
                status = f"{Colors.RED}✗ POOR{Colors.RESET}"
                bar_color = Colors.RED

            # Create progress bar
            bar_length = 30
            filled = int(bar_length * score / 100)
            bar = f"{bar_color}{'█' * filled}{'░' * (bar_length - filled)}{Colors.RESET}"

            # Format category name
            cat_name = category.replace('_', ' ').title().ljust(25)

            print(f"  {emoji}  {Colors.BOLD}{cat_name}{Colors.RESET} {bar} {score:3.0f}% {status}")

            # Print issues if any
            for issue in issues:
                print(f"      {Colors.RED}→{Colors.RESET} {issue}")

        print(f"\n{Colors.CYAN}{'─' * 70}{Colors.RESET}\n")

        # Overall score with visual indicator
        if total_score >= 80:
            grade = "A"
            grade_color = Colors.GREEN
            emoji_grade = "🎉"
            message = "Excellent security posture!"
        elif total_score >= 70:
            grade = "B"
            grade_color = Colors.GREEN
            emoji_grade = "👍"
            message = "Good security, minor improvements needed"
        elif total_score >= 60:
            grade = "C"
            grade_color = Colors.YELLOW
            emoji_grade = "⚠️"
            message = "Fair security, several issues to address"
        elif total_score >= 50:
            grade = "D"
            grade_color = Colors.YELLOW
            emoji_grade = "⚠️"
            message = "Poor security, immediate action required"
        else:
            grade = "F"
            grade_color = Colors.RED
            emoji_grade = "🚨"
            message = "Critical security issues detected!"

        print(f"{Colors.BOLD}Overall Security Score:{Colors.RESET}")
        print(f"  {emoji_grade}  {grade_color}{Colors.BOLD}Grade: {grade} ({total_score:.1f}/100){Colors.RESET}")
        print(f"  {Colors.BOLD}{message}{Colors.RESET}\n")

        # Summary statistics
        print(f"{Colors.CYAN}{'─' * 70}{Colors.RESET}\n")
        print(f"{Colors.BOLD}📊 Testing Summary:{Colors.RESET}\n")

        phases_run = len([k for k, v in self.results.items() if v])
        total_phases = len(self.results)
        tools_used = len([k for k, v in self.tools_available.items() if v])
        total_tools = len(self.tools_available)

        print(f"  ✓ {Colors.GREEN}{phases_run}/{total_phases}{Colors.RESET} audit phases completed")
        print(f"  ✓ {Colors.GREEN}{tools_used}/{total_tools}{Colors.RESET} security tools available")

        total_issues = sum(len(f['issues']) for f in findings.values())
        critical_issues = sum(1 for f in findings.values() if f['score'] < 50)

        if critical_issues > 0:
            print(f"  ✗ {Colors.RED}{critical_issues}{Colors.RESET} critical security issues")
        if total_issues > 0:
            print(f"  ⚠ {Colors.YELLOW}{total_issues}{Colors.RESET} total findings")
        else:
            print(f"  ✓ {Colors.GREEN}No major vulnerabilities detected{Colors.RESET}")

        print(f"\n{Colors.CYAN}{'─' * 70}{Colors.RESET}\n")
        print(f"{Colors.BOLD}📁 Detailed Results:{Colors.RESET} {Colors.CYAN}{self.output_dir}/{Colors.RESET}\n")

    def generate_report(self, findings=None, vulnerabilities=None):
        """Generate comprehensive audit report"""
        # Skip Markdown report generation unless explicitly enabled
        if os.environ.get('GENERATE_MD_REPORT', '0').lower() not in ('1', 'true', 'yes', 'on'):
            print("[i] Markdown report generation disabled (set GENERATE_MD_REPORT=1 to enable).")
            return

        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"GENERATING COMPREHENSIVE AUDIT REPORT")
        print(f"{'='*70}{Colors.RESET}\n")

        report_file = os.path.join(self.output_dir, 'AUDIT_REPORT.md')

        with open(report_file, 'w') as f:
            f.write(f"# 🔍 OWASP TOP 10 SECURITY AUDIT REPORT\n\n")
            f.write(f"**Target:** {self.target}\n")
            f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Auditor:** OWASP Auditor v2.0\n\n")
            f.write(f"---\n\n")

            # Add visual summary if findings are provided
            if findings:
                total_score = sum(f['score'] for f in findings.values()) / len(findings)

                if total_score >= 80:
                    grade = "A"
                    emoji = "🎉"
                elif total_score >= 70:
                    grade = "B"
                    emoji = "👍"
                elif total_score >= 60:
                    grade = "C"
                    emoji = "⚠️"
                elif total_score >= 50:
                    grade = "D"
                    emoji = "⚠️"
                else:
                    grade = "F"
                    emoji = "🚨"

                f.write(f"## {emoji} SECURITY SCORE: {grade} ({total_score:.1f}/100)\n\n")

                f.write(f"### Security Categories Assessment\n\n")
                f.write(f"| Category | Score | Status | Issues |\n")
                f.write(f"|----------|-------|--------|--------|\n")

                for category, data in findings.items():
                    score = data['score']
                    emoji_cat = data['emoji']
                    issues = data['issues']

                    if score >= 80:
                        status = "✅ GOOD"
                    elif score >= 60:
                        status = "⚠️ FAIR"
                    else:
                        status = "❌ POOR"

                    cat_name = category.replace('_', ' ').title()
                    issues_str = ', '.join(issues) if issues else "None"

                    f.write(f"| {emoji_cat} {cat_name} | {score:.0f}% | {status} | {issues_str} |\n")

                f.write(f"\n---\n\n")

            f.write(f"## EXECUTIVE SUMMARY\n\n")
            f.write(f"This report contains the results of a comprehensive security audit based on OWASP Top 10 2021.\n\n")

            f.write(f"### Phases Completed:\n\n")
            for phase, results in self.results.items():
                status = "✅ COMPLETED" if results else "⏭ SKIPPED"
                f.write(f"- {status} - {phase.replace('_', ' ').title()}\n")

            f.write(f"\n### Files Generated:\n\n")
            for root, dirs, files in os.walk(self.output_dir):
                for file in files:
                    if file != 'AUDIT_REPORT.md':
                        f.write(f"- `{file}`\n")

            # Add vulnerabilities section
            if vulnerabilities:
                f.write(f"\n---\n\n")
                f.write(f"## ⚠️ VULNERABILITIES FOUND ({len(vulnerabilities)})\n\n")

                for i, vuln in enumerate(vulnerabilities, 1):
                    severity_emoji = {
                        'CRITICAL': '🚨',
                        'HIGH': '⚠️',
                        'MEDIUM': '⚡',
                        'LOW': 'ℹ️'
                    }.get(vuln['severity'], '❓')

                    f.write(f"### {i}. {vuln['emoji']} {vuln['type']}\n\n")
                    f.write(f"- **Severity:** {severity_emoji} {vuln['severity']}\n")
                    f.write(f"- **Source:** {vuln['source']}\n")
                    f.write(f"- **Description:** {vuln['description']}\n\n")

                    f.write(f"**🔍 Verification Command:**\n\n")
                    f.write(f"```bash\n{vuln.get('verification', 'No verification command available')}\n```\n\n")

                    if vuln.get('manual'):
                        f.write(f"**📋 Manual Verification Steps:**\n\n")
                        for step in vuln['manual']:
                            f.write(f"{step}\n\n")

                    if vuln.get('file'):
                        f.write(f"**📁 Evidence File:** `{os.path.basename(vuln['file'])}`\n\n")
                    f.write(f"---\n\n")

            f.write(f"\n## DETAILED FINDINGS\n\n")

            # OWASP Top 10 Mapping
            f.write(f"### OWASP Top 10 2021 Coverage:\n\n")
            f.write(f"| # | Category | Tested | Status |\n")
            f.write(f"|---|----------|--------|--------|\n")
            f.write(f"| A01 | Broken Access Control | ✓ | Phase 5 |\n")
            f.write(f"| A02 | Cryptographic Failures | ✓ | Phase 2 |\n")
            f.write(f"| A03 | Injection | ✓ | Phase 3 |\n")
            f.write(f"| A04 | Insecure Design | ✓ | All Phases |\n")
            f.write(f"| A05 | Security Misconfiguration | ✓ | Phase 2 |\n")
            f.write(f"| A06 | Vulnerable Components | ✓ | Phase 6 |\n")
            f.write(f"| A07 | Auth Failures | ✓ | Phase 4 |\n")
            f.write(f"| A08 | Data Integrity Failures | ✓ | Phase 2 |\n")
            f.write(f"| A09 | Logging Failures | ✓ | Phase 2 |\n")
            f.write(f"| A10 | SSRF | ✓ | Phase 7 |\n")

            f.write(f"\n---\n\n")
            f.write(f"## TOOLS USED\n\n")
            for tool, available in self.tools_available.items():
                status = "✅" if available else "❌"
                f.write(f"- {status} {tool}\n")

            f.write(f"\n---\n\n")
            f.write(f"*Report generated by OWASP Auditor v2.0*\n")

        # Save JSON summary
        summary_file = os.path.join(self.output_dir, 'audit_summary.json')
        with open(summary_file, 'w') as f:
            json.dump({
                'target': self.target,
                'timestamp': datetime.now().isoformat(),
                'tools_available': self.tools_available,
                'results': {k: bool(v) for k, v in self.results.items()}
            }, f, indent=2)

        print(f"{Colors.GREEN}[✓] Report generated: {report_file}{Colors.RESET}")
        print(f"{Colors.GREEN}[✓] JSON summary: {summary_file}{Colors.RESET}")

    def run_full_audit(self):
        """Run complete security audit"""
        self.print_banner()

        # Ask user confirmation (skip if skip_confirmation=True)
        if not self.skip_confirmation:
            print(f"{Colors.YELLOW}[!] This audit will perform active security testing on the target.{Colors.RESET}")
            print(f"{Colors.YELLOW}[!] Only run this against systems you have permission to test.{Colors.RESET}\n")

            response = input(f"{Colors.CYAN}Do you want to continue? (yes/no): {Colors.RESET}").strip().lower()
            if response not in ['yes', 'y']:
                print(f"{Colors.RED}[!] Audit cancelled{Colors.RESET}")
                sys.exit(0)

        print(f"\n{Colors.GREEN}[✓] Starting audit...{Colors.RESET}\n")

        # Run all phases (starting with intelligent detection)
        self.phase_00_intelligent_detection()  # Intelligent technology detection
        self.phase_01_reconnaissance()
        self.phase_02_vulnerability_scanning()
        self.phase_03_injection_testing()
        self.phase_04_authentication_testing()
        self.phase_05_directory_enumeration()
        self.phase_06_cms_detection()
        self.phase_07_api_testing()
        self.phase_08_advanced_tools()         # Advanced professional tools (ZAP, OpenVAS, SQLMap, WAF)
        self.phase_09_nuclei_scanning()        # Nuclei with 9,000+ templates
        self.phase_10_advanced_injection_testing()  # v6.0: NoSQL, XXE, SSTI, GraphQL
        self.phase_11_framework_detection()    # v6.0: Spring Boot, Django, Flask
        self.phase_12_ai_analysis()            # AI-powered analysis and prioritization

        # Analyze results
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}")
        print(f"ANALYZING SECURITY FINDINGS")
        print(f"{'='*70}{Colors.RESET}\n")
        findings = self.analyze_results()

        # Extract vulnerabilities
        print(f"{Colors.YELLOW}[*] Extracting vulnerabilities from scan results...{Colors.RESET}\n")
        raw_vulnerabilities = self.extract_vulnerabilities()

        # Deduplicate vulnerabilities
        if DEDUPLICATOR_AVAILABLE and raw_vulnerabilities:
            print(f"{Colors.CYAN}[*] Deduplicating vulnerabilities from multiple scanners...{Colors.RESET}")
            original_count = len(raw_vulnerabilities)
            self.vulnerabilities, dedup_stats = deduplicate_vulnerabilities(raw_vulnerabilities)
            duplicates_removed = original_count - len(self.vulnerabilities)

            if duplicates_removed > 0:
                print(f"{Colors.GREEN}[✓] Removed {duplicates_removed} duplicate(s) - {len(self.vulnerabilities)} unique vulnerabilities remain{Colors.RESET}")
                print(f"{Colors.CYAN}    Deduplication rate: {dedup_stats['deduplication_rate']}{Colors.RESET}\n")
            else:
                print(f"{Colors.GREEN}[✓] No duplicates found - all {len(self.vulnerabilities)} vulnerabilities are unique{Colors.RESET}\n")
        else:
            self.vulnerabilities = raw_vulnerabilities
            if not DEDUPLICATOR_AVAILABLE:
                print(f"{Colors.YELLOW}[!] Deduplicator not available - vulnerabilities may contain duplicates{Colors.RESET}\n")

        # Generate report with findings and vulnerabilities
        self.generate_report(findings, self.vulnerabilities)

        # Print vulnerabilities first (most important)
        self.print_vulnerabilities(self.vulnerabilities)

        # Print visual summary
        self.print_visual_summary(findings)

        # Final message
        print(f"{Colors.BOLD}{Colors.GREEN}╔═══════════════════════════════════════════════════════════════════╗")
        print(f"║                  ✓ AUDIT COMPLETED SUCCESSFULLY ✓                ║")
        print(f"╚═══════════════════════════════════════════════════════════════════╝{Colors.RESET}\n")


def main():
    """Main function"""
    # Check if arguments provided (CLI mode)
    if len(sys.argv) > 1:
        # CLI mode
        target = sys.argv[1]
        
        # Parse additional arguments
        phase = None
        skip_confirmation = False
        
        for i, arg in enumerate(sys.argv[2:], start=2):
            if arg == '--phase' and i + 1 < len(sys.argv):
                phase = int(sys.argv[i + 1])
            elif arg in ['--yes', '--batch', '-y']:
                skip_confirmation = True
        
        # Ensure URL has protocol
        if not target.startswith(('http://', 'https://')):
            target = f"https://{target}"
        
        # Initialize auditor with skip_confirmation
        auditor = OWASPAuditor(target, skip_confirmation=skip_confirmation)
        auditor.check_tools()
        
        # Run specific phase or full audit
        if phase is not None:
            auditor.print_banner()
            
            if not skip_confirmation:
                print(f"{Colors.YELLOW}[!] This audit will perform active security testing on the target.{Colors.RESET}")
                print(f"{Colors.YELLOW}[!] Only run this against systems you have permission to test.{Colors.RESET}\n")
                response = input(f"{Colors.CYAN}Do you want to continue? (yes/no): {Colors.RESET}").strip().lower()
                if response not in ['yes', 'y']:
                    print(f"{Colors.RED}[!] Audit cancelled{Colors.RESET}")
                    sys.exit(0)
            
            print(f"\n{Colors.GREEN}[✓] Starting Phase {phase}...{Colors.RESET}\n")
            
            # Run specific phase
            phase_methods = {
                0: auditor.phase_00_intelligent_detection,
                1: auditor.phase_01_reconnaissance,
                2: auditor.phase_02_vulnerability_scanning,
                3: auditor.phase_03_injection_testing,
                4: auditor.phase_04_authentication_testing,
                5: auditor.phase_05_directory_enumeration,
                6: auditor.phase_06_cms_detection,
                7: auditor.phase_07_api_testing,
                8: auditor.phase_08_advanced_tools,
                9: auditor.phase_09_nuclei_scanning,
                10: auditor.phase_10_advanced_injection_testing,
                11: auditor.phase_11_framework_detection,
                12: auditor.phase_12_ai_analysis,
            }
            
            if phase in phase_methods:
                phase_methods[phase]()
                auditor.analyze_results()
            else:
                print(f"{Colors.RED}[!] Invalid phase: {phase}{Colors.RESET}")
                sys.exit(1)
        else:
            auditor.run_full_audit()
        
        return
    
    # Interactive mode (original behavior)
    print(f"{Colors.BOLD}{Colors.CYAN}")
    print("╔═══════════════════════════════════════════════════════════════════╗")
    print("║           OWASP TOP 10 SECURITY AUDITOR v3.1                     ║")
    print("║                                                                   ║")
    print("║  🧠 Intelligent Technology Detection & Targeted Scanning         ║")
    print("║  🔬 Advanced Tools: ZAP, OpenVAS, WAF Evasion, SQLMap            ║")
    print("║  Comprehensive Web Application Security Testing Framework        ║")
    print("║  Based on OWASP Top 10 2021                                      ║")
    print("╚═══════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}\n")

    # Interactive domain input
    target = input(f"{Colors.CYAN}{Colors.BOLD}Enter target domain/URL to audit: {Colors.RESET}").strip()

    if not target:
        print(f"{Colors.RED}[!] No target provided{Colors.RESET}")
        sys.exit(1)

    # Ensure URL has protocol
    if not target.startswith(('http://', 'https://')):
        target = f"https://{target}"

    print(f"\n{Colors.GREEN}[✓] Target set to: {target}{Colors.RESET}\n")

    # Optional: custom output directory
    custom_output = input(f"{Colors.CYAN}Custom output directory (press Enter for default): {Colors.RESET}").strip()

    # Initialize auditor
    auditor = OWASPAuditor(target, custom_output if custom_output else None)

    # Run audit
    auditor.run_full_audit()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}[!] Audit interrupted by user{Colors.RESET}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}[!] Fatal error: {e}{Colors.RESET}")
        sys.exit(1)
