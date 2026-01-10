#!/usr/bin/env python3
"""
Intelligent SQLMap Integration with Smart Crawling
Uses SmartCrawler to find injection points BEFORE running SQLMap
"""

import subprocess
import json
import os
import re
import time
from .smart_crawler import SmartCrawler


class AdvancedSQLMap:
    """Intelligent SQLMap scanner with smart target discovery"""

    def __init__(self, url, output_dir, database_type=None, katana_urls=None):
        self.url = url
        self.output_dir = output_dir
        self.database_type = database_type  # mysql, postgresql, mssql, oracle, etc.
        self.katana_urls = katana_urls  # Pre-discovered URLs from Katana crawler
        self.vulnerabilities = []
        self.injection_points = []
        self.tested_targets = 0
        self.max_targets = 5  # Reduced from 10 to 5 for speed
        self.time_per_target = 60  # Max 60 seconds per target (reduced from 120-180)

    def scan(self, aggressive=False):
        """
        Main SQLMap scanning function with intelligent crawling
        aggressive: Enable more aggressive/evasive techniques
        """
        print(f"\n{'='*70}")
        print(f"INTELLIGENT SQLMAP SCAN - {self.url}")
        print(f"{'='*70}\n")

        try:
            if not self.check_sqlmap_available():
                print("[!] SQLMap not installed - skipping")
                return []

            # STEP 1: Get injection points (from Katana or SmartCrawler)
            if self.katana_urls:
                print("[STEP 1/3] Using pre-discovered URLs from Katana crawler...")
                print(f"           (Skipping crawl - using {len(self.katana_urls)} URLs from Phase 1)")
                print()
                
                # Parse Katana URLs into injection points
                self.injection_points = self._parse_katana_urls(self.katana_urls)
                
                if self.injection_points:
                    print(f"[+] Extracted {len(self.injection_points)} injection points from Katana")
                else:
                    print("[!] No parameters found in Katana URLs, falling back to SmartCrawler")
                    crawler = SmartCrawler(self.url, max_pages=50, timeout=10)
                    self.injection_points = crawler.crawl()
            else:
                # Fallback to SmartCrawler if no Katana URLs provided
                print("[STEP 1/3] Smart crawling to discover injection points...")
                print(f"           (This finds forms & parameters BEFORE testing)")
                print()

                crawler = SmartCrawler(self.url, max_pages=50, timeout=10)
                self.injection_points = crawler.crawl()

            if not self.injection_points:
                print("[!] No injection points found. No forms or parameters discovered.")
                print("    The site may be:")
                print("    - Static HTML with no forms")
                print("    - Using JavaScript for all interactions (SPA)")
                print("    - Behind aggressive WAF/rate limiting")
                return []

            # Show summary
            if hasattr(self, '_injection_summary'):
                summary = self._injection_summary
                print(f"\n[+] Injection points discovered:")
                print(f"    HIGH priority:   {summary.get('HIGH', 0):3} targets")
                print(f"    MEDIUM priority: {summary.get('MEDIUM', 0):3} targets")
                print(f"    LOW priority:    {summary.get('LOW', 0):3} targets")
                print(f"    TOTAL:           {len(self.injection_points):3} targets\n")
            else:
                print(f"\n[+] Total injection points: {len(self.injection_points)}\n")

            # STEP 2: Prioritize and select top targets
            print("[STEP 2/3] Selecting top targets for SQLMap testing...")
            print(f"           (Testing only top {self.max_targets} most promising targets)")
            print()

            top_targets = self.injection_points[:self.max_targets]

            for i, target in enumerate(top_targets, 1):
                print(f"  {i:2}. [{target['priority']:6}] {target['method']:6} | "
                      f"{target['parameter']:20} | {target['url'][:50]}")

            print()

            # STEP 3: Run SQLMap on selected targets
            print(f"[STEP 3/3] Running SQLMap on {len(top_targets)} targets...")
            print(f"           (This will take ~2-5 minutes per target)")
            print()

            for i, target in enumerate(top_targets, 1):
                print(f"\n{'─'*70}")
                print(f"[{i}/{len(top_targets)}] Testing: {target['parameter']} on {target['url'][:50]}")
                print(f"        Method: {target['method']} | Priority: {target['priority']}")
                print(f"{'─'*70}")

                self._test_injection_point(target, aggressive)
                self.tested_targets += 1

                # Brief pause between targets
                if i < len(top_targets):
                    time.sleep(2)

            # Parse all results
            self.parse_results()
            self.generate_report()

            # Final summary
            print(f"\n{'='*70}")
            print(f"SCAN COMPLETE")
            print(f"{'='*70}")
            print(f"Targets tested:       {self.tested_targets}")
            print(f"Vulnerabilities found: {len(self.vulnerabilities)}")
            print(f"{'='*70}\n")

        except Exception as e:
            print(f"[!] Error in SQLMap scanning: {e}")

        return self.vulnerabilities

    def _test_injection_point(self, target, aggressive=False):
        """Test a specific injection point with SQLMap"""

        # Build SQLMap command for this specific target
        if target['method'] == 'POST':
            # For POST forms, we need to construct data parameter
            cmd = self._build_post_command(target, aggressive)
        else:
            # For GET parameters
            cmd = self._build_get_command(target, aggressive)

        output_file = os.path.join(
            self.output_dir,
            f"sqlmap_{target['parameter']}_{self.tested_targets}.txt"
        )

        try:
            # Use the actual URL that will be tested (from GET command builder)
            if target['method'] == 'GET':
                from urllib.parse import urlparse, parse_qs
                parsed = urlparse(target['url'])
                params = parse_qs(parsed.query)
                if target['parameter'] not in params:
                    test_url = f"{target['url']}?{target['parameter']}=1" if not params else f"{target['url']}&{target['parameter']}=1"
                else:
                    test_url = target['url']
                print(f"[*] Executing: sqlmap -u '{test_url}' -p {target['parameter']}...")
            else:
                print(f"[*] Executing: sqlmap -u {target['url']} -p {target['parameter']}...")

            # FIXED: Increased timeout to prevent false negatives
            timeout_seconds = self.time_per_target * 2  # 120 seconds (was 60)

            # FIX: Use Popen with explicit pipes to avoid "Bad file descriptor" error in Celery
            # The issue occurs because Celery workers don't have proper stdin/stdout
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,  # Prevents stdin issues
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env={**os.environ, 'PYTHONUNBUFFERED': '1'}  # Ensure Python output is not buffered
            )
            
            try:
                stdout, stderr = process.communicate(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                raise

            # Save output
            with open(output_file, 'w') as f:
                f.write(f"TARGET: {target}\n\n")
                f.write(stdout or '')
                f.write("\n\nSTDERR:\n")
                f.write(stderr or '')

            # Quick check for vulnerability
            if stdout and 'vulnerable' in stdout.lower():
                print(f"[+] ✓ SQL INJECTION FOUND in parameter: {target['parameter']}")
            elif stdout and 'not injectable' in stdout.lower():
                print(f"[-] ✗ Not vulnerable: {target['parameter']}")
            else:
                print(f"[?] ~ Inconclusive: {target['parameter']}")

        except subprocess.TimeoutExpired:
            print(f"[!] Timeout testing {target['parameter']} (>{timeout_seconds}s)")
        except Exception as e:
            print(f"[!] Error testing {target['parameter']}: {str(e)[:50]}")

    def _build_get_command(self, target, aggressive):
        """Build SQLMap command for GET request (OPTIMIZED)"""

        # FIX: Ensure URL includes the parameter if not already present
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

        parsed = urlparse(target['url'])
        params = parse_qs(parsed.query)

        # If parameter not in URL, add it with value=1
        if target['parameter'] not in params:
            if params:
                # Already has parameters, add another
                test_url = f"{target['url']}&{target['parameter']}=1"
            else:
                # No parameters, add first one
                test_url = f"{target['url']}?{target['parameter']}=1"
        else:
            # Parameter already in URL
            test_url = target['url']

        cmd = [
            'sqlmap',
            '-u', test_url,  # FIX: Use URL with parameter
            '-p', target['parameter'],  # Test ONLY this parameter
            '--batch',
            '--random-agent',
            '--technique=BEUST',  # OPTIMIZED: All efficient techniques
            '--level=1',      # OPTIMIZED: Level 1 for speed
            '--risk=1',       # OPTIMIZED: Risk 1 for safety
            '--threads=5',    # BALANCED for 16GB RAM (reduced from 10)
            '-o',             # OPTIMIZED: Bundle optimization (keep-alive + null-connection)
            '--time-sec=3',   # OPTIMIZED: Reduced delay
            '--timeout=15',   # OPTIMIZED: 15 second timeout
            '--retries=1',    # OPTIMIZED: Single retry
            '--skip-static',  # OPTIMIZED: Skip static content
            '--smart',        # OPTIMIZED: Smart heuristics
            '--output-dir', self.output_dir
        ]

        # DEBUG: Verify the URL has parameters
        print(f"[DEBUG] _build_get_command: Original URL: {target['url']}")
        print(f"[DEBUG] _build_get_command: Test URL: {test_url}")
        print(f"[DEBUG] _build_get_command: Parameter: {target['parameter']}")
        print(f"[DEBUG] _build_get_command: Has param in URL: {target['parameter'] in params}")

        # Add database type if known (speeds up testing)
        if self.database_type:
            cmd.extend(['--dbms', self.database_type.lower()])

        # ADVANCED: WAF bypass with tamper scripts
        if aggressive:
            cmd.extend([
                '--level=2',
                '--risk=2',
                '--tamper=space2comment,between,randomcase',
                '--delay=1',
                '--randomize=parameter'
            ])

        return cmd

    def _build_post_command(self, target, aggressive):
        """Build SQLMap command for POST request (OPTIMIZED)"""

        # For POST forms, we need to provide the URL and data
        # SQLMap will test the specified parameter in POST data

        cmd = [
            'sqlmap',
            '-u', target['url'],
            '--method=POST',
            '-p', target['parameter'],  # Test ONLY this parameter
            '--batch',
            '--random-agent',
            '--technique=B',  # OPTIMIZED: Boolean-based only (fastest)
            '--level=1',      # OPTIMIZED: Reduced from 2 to 1
            '--risk=1',       # OPTIMIZED: Reduced from 2 to 1
            '--threads=5',    # OPTIMIZED: Increased from 4 to 5
            '--timeout=15',   # OPTIMIZED: Reduced from 20 to 15
            '--retries=1',
            '--skip-static',  # OPTIMIZED: Skip static content
            '--smart',        # OPTIMIZED: Smart heuristics
            '--output-dir', self.output_dir
        ]

        # Add database type if known (speeds up testing)
        if self.database_type:
            cmd.extend(['--dbms', self.database_type.lower()])

        if aggressive:
            cmd.extend([
                '--level=2',  # OPTIMIZED: Max level 2 (was 3)
                '--risk=2',
                '--tamper=space2comment'
            ])

        return cmd

    def check_sqlmap_available(self):
        """Check if sqlmap is available"""
        try:
            result = subprocess.run(['which', 'sqlmap'], capture_output=True, timeout=5)
            return result.returncode == 0
        except:
            return False

    def parse_results(self):
        """Parse SQLMap results from all tested targets"""
        print("\n[*] Parsing SQLMap results...")

        # Check all sqlmap output files
        for filename in os.listdir(self.output_dir):
            if filename.startswith('sqlmap_') and filename.endswith('.txt'):
                filepath = os.path.join(self.output_dir, filename)

                try:
                    with open(filepath, 'r') as f:
                        content = f.read()

                    # Skip if explicitly says NOT injectable
                    if 'not appear to be injectable' in content.lower() or \
                       'no parameter' in content.lower():
                        continue

                    # Look for ACTUAL vulnerabilities with strict matching
                    # Must have "Parameter: X" AND "Type: Y" (confirmed injection)
                    param_match = re.search(r"Parameter:\s+([^\s\n]+)\s+\(", content)
                    type_match = re.search(r"Type:\s+([^\n]+)", content)

                    if param_match and type_match:
                        param = param_match.group(1)
                        inj_type = type_match.group(1).strip()

                        # Extract database
                        db_match = re.search(r"back-end DBMS:\s+([^\n]+)", content)
                        database = db_match.group(1).strip() if db_match else 'Unknown'

                        # Extract payload if available
                        payload_match = re.search(r"Payload:\s+([^\n]+)", content)
                        payload = payload_match.group(1).strip() if payload_match else None

                        # Extract URL from target info
                        url_match = re.search(r"'url':\s*'([^']+)'", content)
                        url = url_match.group(1) if url_match else self.url

                        vuln = {
                            'type': 'SQL Injection',
                            'severity': 'CRITICAL',
                            'name': f'SQL Injection in parameter: {param}',
                            'description': f'Parameter "{param}" is vulnerable to {inj_type} SQL injection. Database: {database}',
                            'database': database,
                            'parameter': param,
                            'injection_type': inj_type,
                            'recommendation': (
                                '1. Use prepared statements/parameterized queries\n'
                                '2. Never concatenate user input into SQL queries\n'
                                '3. Implement input validation and sanitization\n'
                                '4. Use ORM frameworks with built-in protection\n'
                                '5. Apply principle of least privilege to database accounts\n'
                                '6. Enable database query logging and monitoring'
                            ),
                            'cwe_id': 'CWE-89',
                            'tool': 'SQLMap (Intelligent)',
                            'source': 'SQLMap Advanced',
                            'url': url,
                            'file': filepath
                        }

                        if payload:
                            vuln['payload'] = payload
                            vuln['verification'] = f"sqlmap -u '{url}' -p {param} --batch"
                            vuln['testing_command'] = f"# Test SQL Injection\ncurl '{url}' --data '{param}={payload[:50]}'"

                        self.vulnerabilities.append(vuln)
                        print(f"    [+] Confirmed SQLi: {param} ({inj_type})")

                except Exception as e:
                    print(f"[!] Error parsing {filename}: {e}")

    def generate_report(self):
        """Generate intelligent SQLMap report"""
        report_file = os.path.join(self.output_dir, 'sqlmap_intelligent.json')

        crawler_summary = {
            'total_injection_points_found': len(self.injection_points),
            'targets_tested': self.tested_targets,
            'vulnerabilities_confirmed': len(self.vulnerabilities)
        }

        report = {
            'url': self.url,
            'scan_type': 'Intelligent SQLMap with Smart Crawling',
            'crawler_summary': crawler_summary,
            'vulnerabilities': self.vulnerabilities,
            'total_findings': len(self.vulnerabilities)
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Intelligent SQLMap report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

    def _parse_katana_urls(self, katana_urls):
        """
        Parse Katana URLs and extract injection points (URLs with parameters)
        
        Args:
            katana_urls: List of URLs discovered by Katana
            
        Returns:
            List of injection point dictionaries with priority scoring
        """
        from urllib.parse import urlparse, parse_qs
        
        injection_points = []
        priority_counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
        
        for url in katana_urls:
            try:
                parsed = urlparse(url)
                params = parse_qs(parsed.query)
                
                # Only include URLs with parameters (potential injection points)
                if params:
                    for param_name in params.keys():
                        # Assign priority based on parameter name (common SQLi targets)
                        sqli_keywords = ['id', 'user', 'page', 'cat', 'item', 'product', 'search', 
                                        'query', 'article', 'post', 'view', 'file', 'download',
                                        'artist', 'album', 'author', 'category', 'ref']
                        
                        if param_name.lower() in sqli_keywords:
                            priority = 'HIGH'
                        elif any(keyword in param_name.lower() for keyword in ['name', 'type', 'sort', 'order']):
                            priority = 'MEDIUM'
                        else:
                            priority = 'LOW'
                        
                        priority_counts[priority] += 1

                        injection_points.append({
                            'url': url,  # FIX: Keep full URL with parameters (SQLMap needs them)
                            'parameter': param_name,
                            'method': 'GET',  # Katana primarily finds GET params
                            'priority': priority,
                            'source': 'katana'
                        })
            except Exception as e:
                # Skip malformed URLs
                continue
        
        # Sort by priority: HIGH > MEDIUM > LOW
        priority_order = {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}
        injection_points.sort(key=lambda x: priority_order[x['priority']])
        
        # Store summary for display
        self._injection_summary = priority_counts
        
        print(f"[+] Parsed Katana URLs:")
        print(f"    Total URLs processed: {len(katana_urls)}")
        print(f"    URLs with parameters: {len(injection_points)}")
        print(f"    HIGH priority params: {priority_counts['HIGH']}")
        print(f"    MEDIUM priority params: {priority_counts['MEDIUM']}")
        print(f"    LOW priority params: {priority_counts['LOW']}")
        print()
        
        return injection_points


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 advanced_sqlmap.py <url> [output_dir] [--aggressive]")
        print()
        print("This scanner uses intelligent crawling to find forms & parameters")
        print("BEFORE running SQLMap, making it 10-20x faster than blind scanning.")
        print()
        print("  --aggressive: Enable level 3 testing and tamper scripts")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else '.'
    aggressive = '--aggressive' in sys.argv

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = AdvancedSQLMap(url, output_dir)
    vulnerabilities = scanner.scan(aggressive=aggressive)

    print(f"\n{'='*70}")
    print(f"FINAL RESULT: {len(vulnerabilities)} SQL injection vulnerabilities found")
    print(f"{'='*70}")

    for i, vuln in enumerate(vulnerabilities, 1):
        print(f"\n{i}. {vuln['parameter']} - {vuln['injection_type']}")
        print(f"   Database: {vuln['database']}")
        print(f"   URL: {vuln['url'][:70]}")
