"""
SSL/TLS Certificate Scanner
Validates SSL certificates for expiration, validity, and common security issues
"""

import ssl
import socket
import json
from datetime import datetime, timedelta
from urllib.parse import urlparse
from typing import List, Dict, Optional
from cryptography import x509
from cryptography.hazmat.backends import default_backend


class SSLCertificateScanner:
    """Scanner for SSL/TLS certificate validation"""
    
    def __init__(self, target: str, output_dir: str):
        self.target = target
        self.output_dir = output_dir
        self.vulnerabilities = []
        
        # Parse target to get hostname
        parsed = urlparse(target if '://' in target else f'https://{target}')
        self.hostname = parsed.netloc or parsed.path
        # Remove port if present
        self.hostname = self.hostname.split(':')[0]
        self.port = parsed.port or 443

    def _add_vuln(self, vuln_type: str, severity: str, description: str,
                  evidence: str = None, confidence: str = 'high',
                  source: str = 'ssl_scanner', **extra):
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
        
    def scan(self) -> List[Dict]:
        """Perform SSL/TLS certificate validation"""
        print(f"[*] Scanning SSL certificate for: {self.hostname}:{self.port}")
        
        try:
            # Create SSL context that doesn't verify certificates (so we can analyze expired ones)
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE  # Don't verify to allow expired certs
            
            # Get certificate
            with socket.create_connection((self.hostname, self.port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=self.hostname) as ssock:
                    # Get certificate in binary form (DER format)
                    cert_der = ssock.getpeercert(binary_form=True)
                    cipher = ssock.cipher()
                    ssl_version = ssock.version()
                    
                    # Parse certificate using cryptography library
                    cert = x509.load_der_x509_certificate(cert_der, default_backend())
                    
                    # Validate certificate
                    self._validate_certificate_x509(cert, cipher, ssl_version)
                    
        except ssl.SSLError as e:
            error_msg = str(e)
            # Check if it's specifically a certificate verification error
            if 'certificate verify failed' in error_msg.lower():
                # Try to get more details about why it failed
                if 'expired' in error_msg.lower():
                    self._add_vuln(
                        vuln_type='Expired SSL Certificate',
                        severity='CRITICAL',
                        description=f'SSL certificate has expired: {error_msg}',
                        evidence=f'SSLError: {error_msg}',
                        confidence='high',
                        source='ssl connection error',
                        url=self.target,
                        recommendation='Renew SSL certificate immediately',
                        impact='Browsers will show security warnings, users cannot access site securely',
                        owasp_category='A02:2021 - Cryptographic Failures',
                        cwe_id='CWE-295'
                    )
                else:
                    self._add_vuln(
                        vuln_type='SSL Certificate Verification Failed',
                        severity='HIGH',
                        description=f'SSL certificate verification failed: {error_msg}',
                        evidence=f'SSLError: {error_msg}',
                        confidence='high',
                        source='ssl connection error',
                        url=self.target,
                        recommendation='Verify SSL/TLS configuration and certificate chain',
                        owasp_category='A02:2021 - Cryptographic Failures'
                    )
            else:
                self._add_vuln(
                    vuln_type='SSL/TLS Connection Error',
                    severity='HIGH',
                    description=f'SSL/TLS connection failed: {error_msg}',
                    evidence=f'SSLError: {error_msg}',
                    confidence='high',
                    source='ssl connection error',
                    url=self.target,
                    recommendation='Verify SSL/TLS configuration and ensure valid certificate is installed',
                    owasp_category='A02:2021 - Cryptographic Failures'
                )
        except socket.gaierror as e:
            print(f"[!] DNS resolution failed for {self.hostname}: {e}")
        except socket.timeout:
            print(f"[!] Connection timeout for {self.hostname}:{self.port}")
        except ConnectionRefusedError:
            print(f"[!] Connection refused for {self.hostname}:{self.port} (HTTPS might not be available)")
        except Exception as e:
            print(f"[!] Error scanning SSL certificate: {e}")
            
        # Save results
        self._save_results()
        
        return self.vulnerabilities
    
    def _validate_certificate_x509(self, cert: x509.Certificate, cipher: tuple, ssl_version: str):
        """Validate certificate details using x509 object"""
        
        # 1. Check certificate expiration
        not_after = cert.not_valid_after
        not_before = cert.not_valid_before
        
        days_until_expiry = (not_after - datetime.utcnow()).days
        
        if days_until_expiry < 0:
            self._add_vuln(
                vuln_type='Expired SSL Certificate',
                severity='CRITICAL',
                description=f'SSL certificate expired {abs(days_until_expiry)} days ago on {not_after.strftime("%Y-%m-%d")}',
                evidence=f'Certificate not_after: {not_after.isoformat()}, current: {datetime.utcnow().isoformat()}',
                confidence='high',
                source='x509 certificate analysis',
                url=self.target,
                recommendation='Renew SSL certificate immediately to maintain secure HTTPS connections',
                impact='Browsers will show security warnings, users cannot access site securely',
                owasp_category='A02:2021 - Cryptographic Failures',
                cwe_id='CWE-295',
                testing_command=f'echo | openssl s_client -connect {self.hostname}:{self.port} 2>/dev/null | openssl x509 -noout -dates',
                references='https://cwe.mitre.org/data/definitions/295.html'
            )
            print(f"[!] CRITICAL: Certificate expired {abs(days_until_expiry)} days ago!")
            
        elif days_until_expiry < 7:
            # Less than 7 days - HIGH (urgent action needed)
            self._add_vuln(
                vuln_type='SSL Certificate Expiring Imminent',
                severity='HIGH',
                description=f'SSL certificate will expire in {days_until_expiry} days on {not_after.strftime("%Y-%m-%d")}',
                evidence=f'Certificate not_after: {not_after.isoformat()}, {days_until_expiry} days remaining',
                confidence='high',
                source='x509 certificate analysis',
                url=self.target,
                recommendation='Renew SSL certificate IMMEDIATELY to avoid service disruption',
                impact='Certificate will expire within a week, causing security warnings',
                owasp_category='A02:2021 - Cryptographic Failures',
                testing_command=f'echo | openssl s_client -connect {self.hostname}:{self.port} 2>/dev/null | openssl x509 -noout -dates'
            )
            print(f"[!] HIGH: Certificate expires in {days_until_expiry} days!")
            
        elif days_until_expiry < 30:
            # Less than 30 days - INFO (informational, plan renewal)
            self._add_vuln(
                vuln_type='SSL Certificate Expiring Soon',
                severity='INFO',
                description=f'SSL certificate will expire in {days_until_expiry} days on {not_after.strftime("%Y-%m-%d")}',
                evidence=f'Certificate not_after: {not_after.isoformat()}, {days_until_expiry} days remaining',
                confidence='high',
                source='x509 certificate analysis',
                url=self.target,
                recommendation='Plan SSL certificate renewal to avoid future disruption',
                testing_command=f'echo | openssl s_client -connect {self.hostname}:{self.port} 2>/dev/null | openssl x509 -noout -dates'
            )
            print(f"[*] INFO: Certificate expires in {days_until_expiry} days")
        
        # Certificates with > 30 days are considered valid and not reported
        else:
            print(f"[✓] Certificate is valid for {days_until_expiry} days")
        
        # 2. Check certificate validity start date
        if not_before > datetime.utcnow():
            self._add_vuln(
                vuln_type='SSL Certificate Not Yet Valid',
                severity='HIGH',
                description=f'SSL certificate is not valid until {not_before.strftime("%Y-%m-%d")}',
                evidence=f'Certificate not_before: {not_before.isoformat()}, current: {datetime.utcnow().isoformat()}',
                confidence='high',
                source='x509 certificate analysis',
                url=self.target,
                recommendation='Verify system time or replace certificate with currently valid one',
                owasp_category='A02:2021 - Cryptographic Failures',
                cwe_id='CWE-295'
            )
        
        # 3. Check SSL/TLS version
        if ssl_version:
            if 'TLSv1.0' in ssl_version or 'TLSv1.1' in ssl_version or 'SSLv' in ssl_version:
                self._add_vuln(
                    vuln_type='Weak SSL/TLS Version',
                    severity='HIGH',
                    description=f'Server supports weak SSL/TLS version: {ssl_version}',
                    evidence=f'Negotiated protocol: {ssl_version}',
                    confidence='high',
                    source='tls version detection',
                    url=self.target,
                    recommendation='Disable TLS 1.0, TLS 1.1, and all SSL versions. Use TLS 1.2 or TLS 1.3 only',
                    impact='Vulnerable to protocol downgrade attacks',
                    owasp_category='A02:2021 - Cryptographic Failures',
                    cwe_id='CWE-327',
                    testing_command=f'nmap --script ssl-enum-ciphers -p {self.port} {self.hostname}'
                )
            else:
                print(f"[✓] Using secure TLS version: {ssl_version}")
        
        # 4. Check cipher suite
        if cipher:
            cipher_name = cipher[0]
            cipher_bits = cipher[2]
            
            # Check for weak ciphers
            weak_ciphers = ['RC4', 'DES', '3DES', 'MD5', 'NULL', 'EXPORT', 'anon']
            if any(weak in cipher_name for weak in weak_ciphers):
                self._add_vuln(
                    vuln_type='Weak Cipher Suite',
                    severity='HIGH',
                    description=f'Server uses weak cipher suite: {cipher_name}',
                    evidence=f'Negotiated cipher: {cipher_name} ({cipher_bits} bits)',
                    confidence='high',
                    source='cipher suite analysis',
                    url=self.target,
                    recommendation='Configure server to use only strong cipher suites (AES-GCM, ChaCha20)',
                    owasp_category='A02:2021 - Cryptographic Failures',
                    cwe_id='CWE-327'
                )
            
            # Check key length
            if cipher_bits and cipher_bits < 128:
                self._add_vuln(
                    vuln_type='Weak Encryption Key Length',
                    severity='MEDIUM',
                    description=f'Cipher uses weak key length: {cipher_bits} bits',
                    evidence=f'Cipher {cipher_name} uses {cipher_bits}-bit key',
                    confidence='high',
                    source='cipher key length analysis',
                    url=self.target,
                    recommendation='Use ciphers with at least 128-bit keys (preferably 256-bit)',
                    owasp_category='A02:2021 - Cryptographic Failures'
                )
        
        # 5. Check subject alternative names
        try:
            san_ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            san_names = san_ext.value.get_values_for_type(x509.DNSName)
            if not san_names:
                self._add_vuln(
                    vuln_type='Missing Subject Alternative Name',
                    severity='LOW',
                    description='SSL certificate does not contain Subject Alternative Name (SAN)',
                    evidence='Certificate SAN extension present but empty',
                    confidence='high',
                    source='certificate extension analysis',
                    url=self.target,
                    recommendation='Modern certificates should include SAN for better compatibility',
                    owasp_category='A02:2021 - Cryptographic Failures'
                )
        except x509.ExtensionNotFound:
            self._add_vuln(
                vuln_type='Missing Subject Alternative Name',
                severity='LOW',
                description='SSL certificate does not contain Subject Alternative Name (SAN)',
                evidence='Certificate SAN extension not found',
                confidence='high',
                source='certificate extension analysis',
                url=self.target,
                recommendation='Modern certificates should include SAN for better compatibility',
                owasp_category='A02:2021 - Cryptographic Failures'
            )
        
        # 6. Check certificate issuer (self-signed check)
        is_self_signed = cert.issuer == cert.subject
        
        if is_self_signed:
            self._add_vuln(
                vuln_type='Self-Signed Certificate',
                severity='MEDIUM',
                description='Server uses a self-signed SSL certificate',
                evidence=f'Issuer == Subject: {cert.issuer.rfc4514_string()[:100]}',
                confidence='high',
                source='certificate issuer analysis',
                url=self.target,
                recommendation='Use a certificate from a trusted Certificate Authority (CA) for production',
                impact='Browsers will show security warnings to users',
                owasp_category='A02:2021 - Cryptographic Failures',
                cwe_id='CWE-295'
            )
        
        # 7. Check certificate name matches hostname (CRITICAL SECURITY CHECK)
        cert_cn = None
        try:
            # Get Common Name from subject
            for attribute in cert.subject:
                if attribute.oid == x509.NameOID.COMMON_NAME:
                    cert_cn = attribute.value
                    break
        except Exception:
            pass
        
        # Get all valid hostnames (CN + SANs)
        valid_hostnames = set()
        if cert_cn:
            valid_hostnames.add(cert_cn)
        
        try:
            san_ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            san_names = san_ext.value.get_values_for_type(x509.DNSName)
            valid_hostnames.update(san_names)
        except x509.ExtensionNotFound:
            pass
        
        # Check if current hostname matches any valid hostname (including wildcards)
        hostname_matches = False
        matched_name = None
        
        for valid_hostname in valid_hostnames:
            if valid_hostname.startswith('*.'):
                # Wildcard certificate - check if domain matches
                wildcard_domain = valid_hostname[2:]  # Remove *.
                if self.hostname.endswith(wildcard_domain) or self.hostname == wildcard_domain:
                    hostname_matches = True
                    matched_name = valid_hostname
                    break
            elif valid_hostname == self.hostname:
                hostname_matches = True
                matched_name = valid_hostname
                break
        
        if not hostname_matches:
            cert_names = ', '.join(valid_hostnames) if valid_hostnames else 'None'
            self._add_vuln(
                vuln_type='Certificate Name Mismatch',
                severity='CRITICAL',
                description=f'SSL certificate is issued for "{cert_names}" but site is accessed via "{self.hostname}". This is a critical security issue.',
                evidence=f'Certificate valid for: {cert_names}. Requested hostname: {self.hostname}',
                confidence='high',
                source='hostname verification',
                url=self.target,
                recommendation='Obtain a valid SSL certificate for this domain or access the site using the correct domain name',
                impact='Browsers will show "Your connection is not private" warning. Users cannot access site securely. Possible man-in-the-middle attack.',
                owasp_category='A02:2021 - Cryptographic Failures',
                cwe_id='CWE-295',
                testing_command=f'echo | openssl s_client -connect {self.hostname}:{self.port} -servername {self.hostname} 2>&1 | grep -E "subject=|issuer="',
                references='https://owasp.org/www-community/vulnerabilities/Improper_Certificate_Validation'
            )
            print(f"[!] CRITICAL: Certificate name mismatch! Certificate is for '{cert_names}' but accessed via '{self.hostname}'")
        else:
            print(f"[✓] Certificate hostname matches: {matched_name}")
        
        # Print certificate info
        subject_cn = cert.subject.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)
        issuer_cn = cert.issuer.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)
        
        print(f"[*] Certificate Info:")
        print(f"    Subject: {subject_cn[0].value if subject_cn else 'N/A'}")
        print(f"    Issuer: {issuer_cn[0].value if issuer_cn else 'N/A'}")
        print(f"    Valid From: {not_before.strftime('%Y-%m-%d')}")
        print(f"    Valid Until: {not_after.strftime('%Y-%m-%d')}")
        print(f"    SSL/TLS Version: {ssl_version}")
        print(f"    Cipher: {cipher_name if cipher else 'N/A'}")
        if is_self_signed:
            print(f"    [!] Self-Signed Certificate")
    
    def _save_results(self):
        """Save scan results to JSON file"""
        output_file = f'{self.output_dir}/ssl_certificate_scan.json'
        try:
            with open(output_file, 'w') as f:
                json.dump({
                    'target': self.target,
                    'hostname': self.hostname,
                    'port': self.port,
                    'scan_time': datetime.now().isoformat(),
                    'vulnerabilities': self.vulnerabilities,
                    'total_issues': len(self.vulnerabilities)
                }, f, indent=2)
            print(f"[✓] SSL scan results saved to: {output_file}")
        except Exception as e:
            print(f"[!] Error saving SSL scan results: {e}")


def main():
    """Test the scanner"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python ssl_certificate_scanner.py <target>")
        sys.exit(1)
    
    target = sys.argv[1]
    scanner = SSLCertificateScanner(target, './output')
    results = scanner.scan()
    
    print(f"\n[*] Found {len(results)} SSL/TLS issues")
    for vuln in results:
        print(f"  - [{vuln['severity']}] {vuln['type']}: {vuln['description']}")


if __name__ == '__main__':
    main()
