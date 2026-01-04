#!/usr/bin/env python3
"""
OpenVAS/GVM Scanner Integration
Enterprise-grade vulnerability scanner
"""

import subprocess
import json
import time
import os
import xml.etree.ElementTree as ET

# Import safe subprocess helper to avoid Celery file descriptor issues
try:
    from . import safe_subprocess_run
except ImportError:
    # Fallback if running standalone
    def safe_subprocess_run(cmd, timeout=60, cwd=None):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return result.returncode, result.stdout or '', result.stderr or ''

class OpenVASScanner:
    """OpenVAS/GVM integration for comprehensive vulnerability scanning"""

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.vulnerabilities = []
        self.target_id = None
        self.task_id = None

    def scan(self):
        """Main OpenVAS scanning function"""
        print(f"[*] Starting OpenVAS scan for {self.url}")

        try:
            if not self.check_openvas_available():
                print("[!] OpenVAS/GVM not installed or not running")
                print("[i] To install: apt-get install gvm OR use Docker: docker run -p 9390-9392:9390-9392 mikesplain/openvas")
                return []

            # Create target
            self.create_target()

            # Create and start scan task
            self.create_task()
            self.start_task()

            # Wait for completion
            self.wait_for_completion()

            # Get results
            self.get_results()

            self.generate_report()

        except Exception as e:
            print(f"[!] Error in OpenVAS scanning: {e}")

        return self.vulnerabilities

    def check_openvas_available(self):
        """Check if OpenVAS/GVM is installed and running"""
        try:
            # Try gvm-cli
            returncode, _, _ = safe_subprocess_run(['which', 'gvm-cli'], timeout=5)
            if returncode == 0:
                return True

            # Try docker
            returncode, stdout, _ = safe_subprocess_run(['docker', 'ps'], timeout=5)
            if 'openvas' in stdout.lower():
                return True

            return False

        except:
            return False

    def create_target(self):
        """Create scan target in OpenVAS"""
        print("[*] Creating OpenVAS target...")

        # Extract hostname from URL
        import urllib.parse
        hostname = urllib.parse.urlparse(self.url).netloc

        cmd = [
            'gvm-cli',
            'socket',
            '--xml',
            f'<create_target><name>{hostname}</name><hosts>{hostname}</hosts></create_target>'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=30)

            if returncode == 0:
                # Parse XML response to get target ID
                root = ET.fromstring(stdout)
                self.target_id = root.attrib.get('id')
                print(f"[+] Target created: {self.target_id}")
            else:
                print(f"[!] Failed to create target")

        except Exception as e:
            print(f"[!] Error creating target: {e}")

    def create_task(self, scan_mode='fast'):
        """Create scan task with optimized config"""
        if not self.target_id:
            print("[!] No target ID available")
            return

        print(f"[*] Creating {scan_mode} scan task...")

        # OPTIMIZED: Use faster scan configs
        scan_configs = {
            'fast': 'daba56c8-73ec-11df-a475-002264764cea',  # Full and fast (DEFAULT)
            'full': '085569ce-73ed-11df-83c3-002264764cea',   # Full and very deep
            'discovery': '8715c877-47a0-438d-98a3-27c7a6ab2196'  # Discovery only (fastest)
        }
        config_id = scan_configs.get(scan_mode, scan_configs['fast'])

        cmd = [
            'gvm-cli',
            'socket',
            '--xml',
            f'<create_task><name>OWASP Audit {self.url}</name><target id="{self.target_id}"/><config id="{config_id}"/></create_task>'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=30)

            if returncode == 0:
                root = ET.fromstring(stdout)
                self.task_id = root.attrib.get('id')
                print(f"[+] Task created: {self.task_id}")

        except Exception as e:
            print(f"[!] Error creating task: {e}")

    def start_task(self):
        """Start the scan task"""
        if not self.task_id:
            print("[!] No task ID available")
            return

        print("[*] Starting OpenVAS scan...")

        cmd = [
            'gvm-cli',
            'socket',
            '--xml',
            f'<start_task task_id="{self.task_id}"/>'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=30)

            if returncode == 0:
                print(f"[+] Scan started")
            else:
                print(f"[!] Failed to start scan")

        except Exception as e:
            print(f"[!] Error starting scan: {e}")

    def wait_for_completion(self, timeout=2700):  # OPTIMIZED: 45 min (was 60)
        """Wait for scan to complete"""
        if not self.task_id:
            return

        print("[*] Waiting for scan to complete (max 45 minutes)...")

        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                cmd = [
                    'gvm-cli',
                    'socket',
                    '--xml',
                    f'<get_tasks task_id="{self.task_id}"/>'
                ]

                returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=30)

                if returncode == 0:
                    root = ET.fromstring(stdout)
                    task = root.find('.//task')

                    if task is not None:
                        status = task.find('status').text
                        
                        # OPTIMIZED: Show progress
                        progress = task.find('progress')
                        if progress is not None:
                            print(f"[i] Scan progress: {progress.text}%", end='\r')

                        if status == 'Done':
                            print(f"\n[+] Scan completed!")
                            return
                        elif status in ['Stopped', 'Interrupted']:
                            print(f"\n[!] Scan stopped/interrupted")
                            return

                # OPTIMIZED: Check every 30s (was 60s)
                time.sleep(30)

            except Exception as e:
                print(f"[!] Error checking status: {e}")
                time.sleep(60)

        print("[!] Scan timeout reached")

    def get_results(self):
        """Get scan results"""
        if not self.task_id:
            return

        print("[*] Retrieving scan results...")

        cmd = [
            'gvm-cli',
            'socket',
            '--xml',
            f'<get_results task_id="{self.task_id}"/>'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=60)

            if returncode == 0:
                self.parse_results(stdout)

                # Save raw XML
                xml_file = os.path.join(self.output_dir, 'openvas_results.xml')
                with open(xml_file, 'w') as f:
                    f.write(stdout)

                print(f"[+] Results saved: {xml_file}")

        except Exception as e:
            print(f"[!] Error getting results: {e}")

    def parse_results(self, xml_data):
        """Parse OpenVAS XML results"""
        try:
            root = ET.fromstring(xml_data)

            for result in root.findall('.//result'):
                name = result.find('name')
                severity = result.find('severity')
                description = result.find('description')
                host = result.find('host')
                port = result.find('port')

                if name is not None and severity is not None:
                    severity_score = float(severity.text) if severity.text else 0

                    # Map severity
                    if severity_score >= 7.0:
                        sev = 'CRITICAL'
                    elif severity_score >= 4.0:
                        sev = 'HIGH'
                    elif severity_score >= 2.0:
                        sev = 'MEDIUM'
                    else:
                        sev = 'LOW'

                    self.vulnerabilities.append({
                        'type': name.text if name.text else 'Unknown',
                        'severity': sev,
                        'cvss_score': severity_score,
                        'description': description.text[:200] if description is not None and description.text else '',
                        'host': host.text if host is not None else '',
                        'port': port.text if port is not None else '',
                        'source': 'OpenVAS'
                    })

            print(f"[+] Parsed {len(self.vulnerabilities)} vulnerabilities")

        except Exception as e:
            print(f"[!] Error parsing results: {e}")

    def generate_report(self):
        """Generate OpenVAS scan report"""
        report_file = os.path.join(self.output_dir, 'openvas_scan.json')

        report = {
            'url': self.url,
            'vulnerabilities': self.vulnerabilities,
            'scan_type': 'OpenVAS/GVM',
            'total_findings': len(self.vulnerabilities),
            'critical': len([v for v in self.vulnerabilities if v['severity'] == 'CRITICAL']),
            'high': len([v for v in self.vulnerabilities if v['severity'] == 'HIGH']),
            'medium': len([v for v in self.vulnerabilities if v['severity'] == 'MEDIUM']),
            'low': len([v for v in self.vulnerabilities if v['severity'] == 'LOW'])
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] OpenVAS report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 openvas_scanner.py <url> [output_dir]")
        print("\nNote: Requires OpenVAS/GVM to be installed and running")
        print("Quick start with Docker:")
        print("  docker run -d -p 9390-9392:9390-9392 mikesplain/openvas")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = OpenVASScanner(url, output_dir)
    vulnerabilities = scanner.scan()

    print(f"\n[*] OpenVAS found {len(vulnerabilities)} vulnerabilities")
