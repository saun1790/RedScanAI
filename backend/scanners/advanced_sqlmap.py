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

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.vulnerabilities = []
        self.injection_points = []
        self.tested_targets = 0
        self.max_targets = 10  # Limit to top 10 targets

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

            # STEP 1: Smart crawling to find injection points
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
            summary = crawler.export_to_dict()['summary']
            print(f"\n[+] Injection points discovered:")
            print(f"    HIGH priority:   {summary['HIGH']:3} targets")
            print(f"    MEDIUM priority: {summary['MEDIUM']:3} targets")
            print(f"    LOW priority:    {summary['LOW']:3} targets")
            print(f"    TOTAL:           {len(self.injection_points):3} targets\n")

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
            print(f"[*] Executing: sqlmap -u {target['url']} -p {target['parameter']}...")

            # Set timeout based on priority
            timeout_seconds = 180 if target['priority'] == 'HIGH' else 120

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds
            )

            # Save output
            with open(output_file, 'w') as f:
                f.write(f"TARGET: {target}\n\n")
                f.write(result.stdout)
                f.write("\n\nSTDERR:\n")
                f.write(result.stderr)

            # Quick check for vulnerability
            if 'vulnerable' in result.stdout.lower():
                print(f"[+] ✓ SQL INJECTION FOUND in parameter: {target['parameter']}")
            elif 'not injectable' in result.stdout.lower():
                print(f"[-] ✗ Not vulnerable: {target['parameter']}")
            else:
                print(f"[?] ~ Inconclusive: {target['parameter']}")

        except subprocess.TimeoutExpired:
            print(f"[!] Timeout testing {target['parameter']} (>{timeout_seconds}s)")
        except Exception as e:
            print(f"[!] Error testing {target['parameter']}: {str(e)[:50]}")

    def _build_get_command(self, target, aggressive):
        """Build SQLMap command for GET request"""

        cmd = [
            'sqlmap',
            '-u', target['url'],
            '-p', target['parameter'],  # Test ONLY this parameter
            '--batch',
            '--random-agent',
            '--level=2',
            '--risk=2',
            '--threads=4',
            '--timeout=20',
            '--retries=1',
            '--output-dir', self.output_dir
        ]

        if aggressive:
            cmd.extend([
                '--level=3',
                '--risk=2',
                '--tamper=space2comment'
            ])

        return cmd

    def _build_post_command(self, target, aggressive):
        """Build SQLMap command for POST request"""

        # For POST forms, we need to provide the URL and data
        # SQLMap will test the specified parameter in POST data

        cmd = [
            'sqlmap',
            '-u', target['url'],
            '--method=POST',
            '-p', target['parameter'],  # Test ONLY this parameter
            '--batch',
            '--random-agent',
            '--level=2',
            '--risk=2',
            '--threads=4',
            '--timeout=20',
            '--retries=1',
            '--output-dir', self.output_dir
        ]

        if aggressive:
            cmd.extend([
                '--level=3',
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
