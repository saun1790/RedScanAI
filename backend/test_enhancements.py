#!/usr/bin/env python3
"""
Test script to add the 6 enhancements to an existing ai_analysis.json
"""
import json
import sys

def add_enhancements(scan_id):
    file_path = f"/Users/saloaun/vulnerabilidades/storage/scans/{scan_id}/ai_analysis.json"
    
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        print(f"✓ Loaded {file_path}")
        print(f"  Total validations: {len(data.get('validations', []))}")
        
        enhanced_count = 0
        for validation in data.get('validations', []):
            original_vuln = validation.get('original_vulnerability', {})
            vuln_type = validation.get('vulnerability_type', '')
            vuln_url = original_vuln.get('url', '')
            vuln_desc = original_vuln.get('description', '')
            severity = original_vuln.get('severity', 'MEDIUM')
            
            # 1. Add CVSS scoring if missing
            if 'cvss_vector' not in validation:
                severity_upper = severity.upper()
                if severity_upper == 'CRITICAL':
                    validation['cvss_vector'] = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
                    validation['cvss_score'] = 9.8
                elif severity_upper == 'HIGH':
                    validation['cvss_vector'] = "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"
                    validation['cvss_score'] = 8.8
                elif severity_upper == 'MEDIUM':
                    validation['cvss_vector'] = "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N"
                    validation['cvss_score'] = 6.1
                elif severity_upper == 'LOW':
                    validation['cvss_vector'] = "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:N/A:N"
                    validation['cvss_score'] = 3.1
                else:  # INFO
                    validation['cvss_vector'] = "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:N/I:L/A:N"
                    validation['cvss_score'] = 2.6
                validation['cvss_severity'] = severity_upper
            
            # 2. Add contextual analysis if missing
            if 'contextual_analysis' not in validation:
                location_type = "public endpoint"
                sensitivity = "low"
                vuln_url_lower = str(vuln_url).lower()
                
                if any(kw in vuln_url_lower for kw in ['login', 'auth', 'signin', 'session']):
                    location_type = "authentication flow"
                    sensitivity = "high"
                elif any(kw in vuln_url_lower for kw in ['payment', 'checkout', 'billing']):
                    location_type = "payment process"
                    sensitivity = "high"
                elif any(kw in vuln_url_lower for kw in ['admin', 'dashboard', 'panel']):
                    location_type = "admin panel"
                    sensitivity = "high"
                elif 'api' in vuln_url_lower:
                    location_type = "api"
                    sensitivity = "medium"
                
                validation['contextual_analysis'] = {
                    "location": location_type,
                    "sensitivity": sensitivity,
                    "original_severity": severity,
                    "adjusted_severity": validation.get("severity_adjustment", severity),
                    "reasoning": f"Found in {location_type} with {sensitivity} sensitivity"
                }
            
            # 3. Add exploitation assessment if missing
            if 'exploitation_assessment' not in validation:
                requires_auth = any(kw in str(vuln_url).lower() for kw in ['login', 'auth', 'dashboard', 'admin'])
                waf_detected = 'cloudflare' in str(vuln_desc).lower() or 'waf' in str(vuln_desc).lower()
                
                validation['exploitation_assessment'] = {
                    "requires_auth": requires_auth,
                    "waf_detected": waf_detected,
                    "waf_type": "cloudflare" if waf_detected else "none",
                    "rate_limit": False,
                    "complexity": "HIGH" if waf_detected or requires_auth else "LOW",
                    "time_to_exploit": "< 5 minutes",
                    "skill_required": "intermediate",
                    "public_exploits": False
                }
            
            # 4. Add references if missing
            if 'references' not in validation or not validation['references']:
                vuln_type_lower = vuln_type.lower()
                desc_lower = str(vuln_desc).lower()
                refs = []
                
                if 'sql' in vuln_type_lower or 'sql' in desc_lower:
                    refs = ["CWE-89: SQL Injection", "OWASP A03:2021 - Injection", "CAPEC-66: SQL Injection"]
                elif 'xss' in vuln_type_lower or 'cross-site scripting' in desc_lower:
                    refs = ["CWE-79: Cross-site Scripting", "OWASP A03:2021 - Injection", "CAPEC-86: XSS"]
                elif 'csrf' in vuln_type_lower or 'cross-site request' in desc_lower:
                    refs = ["CWE-352: Cross-Site Request Forgery", "OWASP A01:2021 - Broken Access Control", "CAPEC-62: CSRF"]
                elif 'auth' in vuln_type_lower or 'authentication' in desc_lower:
                    refs = ["CWE-287: Improper Authentication", "OWASP A07:2021 - Identification and Authentication Failures", "CAPEC-114: Authentication Abuse"]
                elif 'header' in vuln_type_lower or 'header' in desc_lower or 'csp' in vuln_type_lower:
                    refs = ["CWE-693: Protection Mechanism Failure", "OWASP A05:2021 - Security Misconfiguration"]
                elif 'xxe' in vuln_type_lower or 'xml' in desc_lower:
                    refs = ["CWE-611: Improper Restriction of XML External Entity", "OWASP A05:2021 - Security Misconfiguration", "CAPEC-221: XXE"]
                elif 'path' in vuln_type_lower or 'traversal' in desc_lower:
                    refs = ["CWE-22: Path Traversal", "OWASP A01:2021 - Broken Access Control", "CAPEC-126: Path Traversal"]
                elif 'ssrf' in vuln_type_lower:
                    refs = ["CWE-918: Server-Side Request Forgery", "OWASP A10:2021 - Server-Side Request Forgery", "CAPEC-664: SSRF"]
                elif 'deserial' in vuln_type_lower:
                    refs = ["CWE-502: Deserialization of Untrusted Data", "OWASP A08:2021 - Software and Data Integrity Failures", "CAPEC-586: Object Injection"]
                elif 'disclosure' in vuln_type_lower or 'information' in vuln_type_lower:
                    refs = ["CWE-200: Exposure of Sensitive Information", "OWASP A02:2021 - Cryptographic Failures", "CAPEC-116: Information Disclosure"]
                else:
                    refs = ["CWE-693: Protection Mechanism Failure", "OWASP A05:2021 - Security Misconfiguration"]
                
                validation['references'] = refs
            
            enhanced_count += 1
        
        # Add attack_chains at top level if missing
        if 'attack_chains' not in data:
            data['attack_chains'] = []
        
        # Save enhanced file
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✓ Enhanced {enhanced_count} validations")
        print(f"✓ Saved to {file_path}")
        print(f"\n🎉 Done! Now refresh the page: http://localhost:3000/dashboard/scans/{scan_id}")
        
    except FileNotFoundError:
        print(f"❌ File not found: {file_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_enhancements.py <scan_id>")
        sys.exit(1)
    
    scan_id = sys.argv[1]
    add_enhancements(scan_id)
