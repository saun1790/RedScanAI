#!/usr/bin/env python3
"""
OWASP ZAP Scanner Integration
Automated web application security scanner
"""

import subprocess
import json
import time
import os
import requests

# Import safe subprocess helper to avoid Celery file descriptor issues
try:
    from . import safe_subprocess_run
except ImportError:
    # Fallback if running standalone
    def safe_subprocess_run(cmd, timeout=60, cwd=None):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return result.returncode, result.stdout or '', result.stderr or ''

class ZAPScanner:
    """OWASP ZAP integration for automated scanning"""

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.zap_port = 8090
        self.api_key = "changeme"
        self.zap_process = None
        self.vulnerabilities = []

    def scan(self, mode='baseline'):
        """
        Main ZAP scanning function
        mode: 'baseline' (fast) or 'full' (comprehensive)
        """
        print(f"[*] Starting OWASP ZAP scan for {self.url}")

        try:
            # Check if ZAP is available
            if not self.check_zap_available():
                print("[!] OWASP ZAP not installed - skipping")
                return []

            if mode == 'baseline':
                self.baseline_scan()
            elif mode == 'full':
                self.full_scan()

            self.generate_report()

        except Exception as e:
            print(f"[!] Error in ZAP scanning: {e}")

        return self.vulnerabilities

    def check_zap_available(self):
        """Check if OWASP ZAP is installed"""
        try:
            # Try zap.sh (Linux/Mac)
            returncode, _, _ = safe_subprocess_run(['which', 'zap.sh'], timeout=5)
            if returncode == 0:
                return True

            # Try zap-cli
            returncode, _, _ = safe_subprocess_run(['which', 'zap-cli'], timeout=5)
            if returncode == 0:
                return True

            # Try docker
            returncode, stdout, _ = safe_subprocess_run(['docker', 'images', 'owasp/zap2docker-stable'], timeout=5)
            if 'owasp/zap2docker' in stdout:
                return True

            return False

        except:
            return False

    def baseline_scan(self):
        """Run ZAP baseline scan (fast, ~5 minutes)"""
        print("[*] Running ZAP baseline scan (fast mode)...")

        output_file = os.path.join(self.output_dir, 'zap_baseline.html')
        json_file = os.path.join(self.output_dir, 'zap_baseline.json')

        try:
            # Try Docker first (most common deployment)
            cmd = [
                'docker', 'run', '--rm',
                '-v', f'{self.output_dir}:/zap/wrk:rw',
                'owasp/zap2docker-stable',
                'zap-baseline.py',
                '-t', self.url,
                '-J', 'zap_baseline.json',
                '-r', 'zap_baseline.html'
            ]

            print(f"[*] Running: {' '.join(cmd[:6])}...")
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=600)

            if returncode in [0, 1, 2]:  # ZAP returns 1-2 for vulnerabilities found
                print(f"[+] ZAP baseline scan completed")
                self.parse_zap_report(json_file)
            else:
                print(f"[!] ZAP scan failed with code {returncode}")

        except subprocess.TimeoutExpired:
            print("[!] ZAP scan timed out (>10 minutes)")
        except FileNotFoundError:
            # Try native ZAP
            self.baseline_scan_native()
        except Exception as e:
            print(f"[!] Error running ZAP baseline: {e}")

    def baseline_scan_native(self):
        """Run ZAP using native installation"""
        print("[*] Trying native ZAP installation...")

        output_file = os.path.join(self.output_dir, 'zap_baseline.html')

        try:
            cmd = [
                'zap-baseline.py',
                '-t', self.url,
                '-r', output_file
            ]

            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=600)

            if returncode in [0, 1, 2]:
                print(f"[+] ZAP baseline scan completed")
                self.parse_html_report(output_file)

        except Exception as e:
            print(f"[!] Error running native ZAP: {e}")

    def full_scan(self):
        """Run ZAP full scan (comprehensive, may take 20-30 min)"""
        print("[*] Running ZAP full scan (this may take 20-30 minutes)...")

        output_file = os.path.join(self.output_dir, 'zap_full.html')
        json_file = os.path.join(self.output_dir, 'zap_full.json')

        try:
            cmd = [
                'docker', 'run', '--rm',
                '-v', f'{self.output_dir}:/zap/wrk:rw',
                'owasp/zap2docker-stable',
                'zap-full-scan.py',
                '-t', self.url,
                '-J', 'zap_full.json',
                '-r', 'zap_full.html'
            ]

            print(f"[*] Running full ZAP scan...")
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=2400)  # 40 min

            if returncode in [0, 1, 2]:
                print(f"[+] ZAP full scan completed")
                self.parse_zap_report(json_file)

        except subprocess.TimeoutExpired:
            print("[!] ZAP full scan timed out (>40 minutes)")
        except Exception as e:
            print(f"[!] Error running ZAP full scan: {e}")

    def parse_zap_report(self, json_file):
        """Parse ZAP JSON report"""
        try:
            if not os.path.exists(json_file):
                print(f"[!] ZAP report not found: {json_file}")
                return

            with open(json_file, 'r') as f:
                data = json.load(f)

            # ZAP report structure
            if 'site' in data:
                for site in data['site']:
                    if 'alerts' in site:
                        for alert in site['alerts']:
                            severity = self.map_zap_severity(alert.get('riskcode', '0'))

                            self.vulnerabilities.append({
                                'type': alert.get('alert', 'Unknown'),
                                'severity': severity,
                                'description': alert.get('desc', ''),
                                'url': alert.get('url', ''),
                                'solution': alert.get('solution', ''),
                                'reference': alert.get('reference', ''),
                                'cwe': alert.get('cweid', ''),
                                'wasc': alert.get('wascid', ''),
                                'source': 'OWASP ZAP'
                            })

            print(f"[+] Parsed {len(self.vulnerabilities)} vulnerabilities from ZAP report")

        except Exception as e:
            print(f"[!] Error parsing ZAP report: {e}")

    def parse_html_report(self, html_file):
        """Parse ZAP HTML report (fallback)"""
        try:
            if not os.path.exists(html_file):
                return

            with open(html_file, 'r') as f:
                html = f.read()

            # Simple parsing - count high/medium/low findings
            high_count = html.count('risk-high')
            medium_count = html.count('risk-medium')
            low_count = html.count('risk-low')

            print(f"[+] ZAP found: {high_count} high, {medium_count} medium, {low_count} low")

            if high_count > 0:
                self.vulnerabilities.append({
                    'type': 'OWASP ZAP High Risk Findings',
                    'severity': 'HIGH',
                    'description': f'ZAP detected {high_count} high-risk vulnerabilities',
                    'recommendation': f'Review {html_file} for details',
                    'source': 'OWASP ZAP'
                })

        except Exception as e:
            print(f"[!] Error parsing HTML report: {e}")

    def map_zap_severity(self, riskcode):
        """Map ZAP risk codes to severity"""
        severity_map = {
            '3': 'HIGH',
            '2': 'MEDIUM',
            '1': 'LOW',
            '0': 'INFO'
        }
        return severity_map.get(str(riskcode), 'MEDIUM')

    def generate_report(self):
        """Generate ZAP scan report"""
        report_file = os.path.join(self.output_dir, 'zap_scan.json')

        report = {
            'url': self.url,
            'vulnerabilities': self.vulnerabilities,
            'scan_type': 'OWASP ZAP',
            'total_findings': len(self.vulnerabilities)
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] ZAP report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving ZAP report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 zap_scanner.py <url> [output_dir] [mode]")
        print("  mode: 'baseline' (fast, default) or 'full' (comprehensive)")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
    mode = sys.argv[3] if len(sys.argv) > 3 else 'baseline'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = ZAPScanner(url, output_dir)
    vulnerabilities = scanner.scan(mode=mode)

    print(f"\n[*] ZAP found {len(vulnerabilities)} vulnerabilities")
