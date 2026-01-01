#!/usr/bin/env python3
"""
Nuclei Scanner Integration
Fast vulnerability scanner with 9,000+ community templates
ProjectDiscovery - 22.9k GitHub stars
"""

import subprocess
import json
import os
import re

# Import safe subprocess helper to avoid Celery file descriptor issues
try:
    from . import safe_subprocess_run
except ImportError:
    # Fallback if running standalone
    def safe_subprocess_run(cmd, timeout=60, cwd=None):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return result.returncode, result.stdout or '', result.stderr or ''

class NucleiScanner:
    """Nuclei integration for comprehensive vulnerability scanning"""

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.vulnerabilities = []

    def scan(self, severity='medium,high,critical'):
        """
        Main Nuclei scanning function
        severity: Comma-separated severity levels to scan for
        """
        print(f"[*] Starting Nuclei scan for {self.url}")

        try:
            if not self.check_nuclei_available():
                print("[!] Nuclei not installed")
                print("[i] To install: go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest")
                print("[i] Or with brew: brew install nuclei")
                return []

            # Update nuclei templates first
            self.update_templates()

            # Run different scan types
            self.basic_scan(severity)
            self.technology_specific_scan()
            self.cve_scan()
            self.exposed_panels_scan()
            self.misconfiguration_scan()

            self.parse_results()
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in Nuclei scanning: {e}")

        return self.vulnerabilities

    def check_nuclei_available(self):
        """Check if Nuclei is installed"""
        try:
            returncode, _, _ = safe_subprocess_run(['which', 'nuclei'], timeout=5)
            return returncode == 0
        except:
            return False

    def update_templates(self):
        """Update Nuclei templates to latest version"""
        print("[*] Updating Nuclei templates...")

        try:
            cmd = ['nuclei', '-update-templates', '-silent']
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=120)

            if returncode == 0:
                print("[+] Nuclei templates updated successfully")
            else:
                print("[!] Warning: Could not update templates, using existing ones")

        except subprocess.TimeoutExpired:
            print("[!] Template update timed out")
        except Exception as e:
            print(f"[!] Error updating templates: {e}")

    def basic_scan(self, severity):
        """Run basic Nuclei scan with severity filtering"""
        print(f"[*] Running Nuclei basic scan (severity: {severity})...")

        output_file = os.path.join(self.output_dir, 'nuclei_basic.json')

        cmd = [
            'nuclei',
            '-u', self.url,
            '-severity', severity,
            '-json',
            '-o', output_file,
            '-stats',
            '-silent'
        ]

        try:
            print(f"[*] Command: nuclei -u {self.url} -severity {severity}")
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=600)

            if os.path.exists(output_file):
                print(f"[+] Basic scan completed, results saved")
            else:
                print(f"[!] No vulnerabilities found in basic scan")

        except subprocess.TimeoutExpired:
            print("[!] Basic Nuclei scan timed out (>10 minutes)")
        except Exception as e:
            print(f"[!] Error in basic scan: {e}")

    def technology_specific_scan(self):
        """Run technology-specific templates"""
        print("[*] Running technology-specific scans...")

        output_file = os.path.join(self.output_dir, 'nuclei_tech.json')

        # Common web technologies
        tech_tags = [
            'wordpress', 'joomla', 'drupal',  # CMS
            'apache', 'nginx', 'iis',          # Web servers
            'php', 'asp', 'tomcat',            # App servers
            'mysql', 'postgresql', 'mongodb',  # Databases
            'jenkins', 'gitlab', 'grafana'     # DevOps tools
        ]

        cmd = [
            'nuclei',
            '-u', self.url,
            '-tags', ','.join(tech_tags),
            '-json',
            '-o', output_file,
            '-silent'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=300)

            if os.path.exists(output_file):
                print(f"[+] Technology scan completed")

        except subprocess.TimeoutExpired:
            print("[!] Technology scan timed out")
        except Exception as e:
            print(f"[!] Error in technology scan: {e}")

    def cve_scan(self):
        """Scan for known CVEs"""
        print("[*] Scanning for known CVEs...")

        output_file = os.path.join(self.output_dir, 'nuclei_cve.json')

        cmd = [
            'nuclei',
            '-u', self.url,
            '-tags', 'cve',
            '-severity', 'high,critical',
            '-json',
            '-o', output_file,
            '-silent'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=300)

            if os.path.exists(output_file):
                # Count CVEs
                try:
                    with open(output_file, 'r') as f:
                        cve_count = sum(1 for line in f if line.strip())
                    if cve_count > 0:
                        print(f"[+] CVE scan completed - Found {cve_count} CVEs")
                    else:
                        print(f"[+] CVE scan completed - No CVEs found")
                except:
                    print(f"[+] CVE scan completed")

        except subprocess.TimeoutExpired:
            print("[!] CVE scan timed out")
        except Exception as e:
            print(f"[!] Error in CVE scan: {e}")

    def exposed_panels_scan(self):
        """Scan for exposed admin panels and dashboards"""
        print("[*] Scanning for exposed panels and dashboards...")

        output_file = os.path.join(self.output_dir, 'nuclei_panels.json')

        cmd = [
            'nuclei',
            '-u', self.url,
            '-tags', 'panel,exposure,login',
            '-json',
            '-o', output_file,
            '-silent'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=180)

            if os.path.exists(output_file):
                print(f"[+] Panel scan completed")

        except subprocess.TimeoutExpired:
            print("[!] Panel scan timed out")
        except Exception as e:
            print(f"[!] Error in panel scan: {e}")

    def misconfiguration_scan(self):
        """Scan for common misconfigurations"""
        print("[*] Scanning for misconfigurations...")

        output_file = os.path.join(self.output_dir, 'nuclei_misconfig.json')

        cmd = [
            'nuclei',
            '-u', self.url,
            '-tags', 'misconfiguration,misconfig,config',
            '-json',
            '-o', output_file,
            '-silent'
        ]

        try:
            returncode, stdout, stderr = safe_subprocess_run(cmd, timeout=180)

            if os.path.exists(output_file):
                print(f"[+] Misconfiguration scan completed")

        except subprocess.TimeoutExpired:
            print("[!] Misconfiguration scan timed out")
        except Exception as e:
            print(f"[!] Error in misconfiguration scan: {e}")

    def parse_results(self):
        """Parse all Nuclei JSON results"""
        print("[*] Parsing Nuclei results...")

        json_files = [
            'nuclei_basic.json',
            'nuclei_tech.json',
            'nuclei_cve.json',
            'nuclei_panels.json',
            'nuclei_misconfig.json'
        ]

        for filename in json_files:
            filepath = os.path.join(self.output_dir, filename)

            if not os.path.exists(filepath):
                continue

            try:
                with open(filepath, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue

                        try:
                            result = json.loads(line)

                            # Extract vulnerability details
                            template_id = result.get('template-id', 'unknown')
                            template_name = result.get('info', {}).get('name', 'Unknown')
                            severity = result.get('info', {}).get('severity', 'medium').upper()
                            matched_at = result.get('matched-at', result.get('host', ''))
                            description = result.get('info', {}).get('description', '')
                            tags = result.get('info', {}).get('tags', [])
                            reference = result.get('info', {}).get('reference', [])
                            cve_id = result.get('info', {}).get('classification', {}).get('cve-id', [])

                            # Extract CVE IDs from tags as well
                            cve_from_tags = [tag for tag in tags if tag.startswith('cve-')]

                            vuln = {
                                'type': template_name,
                                'severity': severity,
                                'description': description or f'Nuclei template: {template_id}',
                                'matched_at': matched_at,
                                'template_id': template_id,
                                'tags': tags if isinstance(tags, list) else [],
                                'source': 'Nuclei'
                            }

                            # Add CVE information if available
                            if cve_id:
                                vuln['cve'] = cve_id if isinstance(cve_id, list) else [cve_id]
                            elif cve_from_tags:
                                vuln['cve'] = [cve.upper() for cve in cve_from_tags]

                            # Add references if available
                            if reference:
                                vuln['reference'] = reference if isinstance(reference, list) else [reference]

                            self.vulnerabilities.append(vuln)

                        except json.JSONDecodeError:
                            continue

            except Exception as e:
                print(f"[!] Error parsing {filename}: {e}")

        # Remove duplicates based on template_id and matched_at
        seen = set()
        unique_vulns = []
        for vuln in self.vulnerabilities:
            key = (vuln.get('template_id'), vuln.get('matched_at'))
            if key not in seen:
                seen.add(key)
                unique_vulns.append(vuln)

        self.vulnerabilities = unique_vulns
        print(f"[+] Parsed {len(self.vulnerabilities)} unique vulnerabilities from Nuclei")

    def generate_report(self):
        """Generate Nuclei scan report"""
        report_file = os.path.join(self.output_dir, 'nuclei_scan.json')

        # Count by severity
        severity_counts = {
            'CRITICAL': len([v for v in self.vulnerabilities if v['severity'] == 'CRITICAL']),
            'HIGH': len([v for v in self.vulnerabilities if v['severity'] == 'HIGH']),
            'MEDIUM': len([v for v in self.vulnerabilities if v['severity'] == 'MEDIUM']),
            'LOW': len([v for v in self.vulnerabilities if v['severity'] == 'LOW']),
            'INFO': len([v for v in self.vulnerabilities if v['severity'] == 'INFO'])
        }

        # Count CVEs
        cve_count = len([v for v in self.vulnerabilities if 'cve' in v])

        report = {
            'url': self.url,
            'vulnerabilities': self.vulnerabilities,
            'scan_type': 'Nuclei',
            'total_findings': len(self.vulnerabilities),
            'severity_breakdown': severity_counts,
            'cve_count': cve_count,
            'template_stats': {
                'basic_scan': os.path.exists(os.path.join(self.output_dir, 'nuclei_basic.json')),
                'tech_scan': os.path.exists(os.path.join(self.output_dir, 'nuclei_tech.json')),
                'cve_scan': os.path.exists(os.path.join(self.output_dir, 'nuclei_cve.json')),
                'panel_scan': os.path.exists(os.path.join(self.output_dir, 'nuclei_panels.json')),
                'misconfig_scan': os.path.exists(os.path.join(self.output_dir, 'nuclei_misconfig.json'))
            }
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] Nuclei report saved: {report_file}")

            # Print summary
            print(f"\n[*] Nuclei Scan Summary:")
            print(f"    Total Findings: {len(self.vulnerabilities)}")
            if cve_count > 0:
                print(f"    CVEs Found: {cve_count}")
            for sev, count in severity_counts.items():
                if count > 0:
                    print(f"    {sev}: {count}")

        except Exception as e:
            print(f"[!] Error saving Nuclei report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 nuclei_scanner.py <url> [output_dir] [severity]")
        print("  severity: Comma-separated list (e.g., 'medium,high,critical')")
        print("\nNote: Requires Nuclei to be installed")
        print("  Install: go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest")
        print("  Or: brew install nuclei")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
    severity = sys.argv[3] if len(sys.argv) > 3 else 'medium,high,critical'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = NucleiScanner(url, output_dir)
    vulnerabilities = scanner.scan(severity=severity)

    print(f"\n[*] Nuclei found {len(vulnerabilities)} vulnerabilities")
