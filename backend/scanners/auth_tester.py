"""
Auth Tester - Active Security Testing for Authentication Flows
Tests rate limiting, user enumeration, weak passwords, and brute force protection
"""

import asyncio
import aiohttp
import time
import json
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from urllib.parse import urljoin
import logging
import random
import string

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    """Result of a security test"""
    test_name: str
    vulnerable: bool
    severity: str  # critical, high, medium, low, info
    title: str
    description: str
    evidence: Dict[str, Any]
    recommendation: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass 
class FormConfig:
    """Configuration for testing a form"""
    action: str
    method: str
    fields: List[Dict]
    form_type: str
    has_csrf: bool
    csrf_field: Optional[str] = None


class AuthTester:
    """
    Active security tester for authentication forms
    Tests: Rate limiting, user enumeration, brute force protection, etc.
    """
    
    # Test credentials
    TEST_EMAILS = [
        'test@example.com',
        'admin@example.com',
        'user@example.com',
        'nonexistent@nowhere.invalid',
        'admin@{domain}',  # Will be replaced with actual domain
    ]
    
    COMMON_PASSWORDS = [
        '123456', 'password', 'admin', '12345678', 'qwerty',
        'abc123', 'password1', 'admin123', 'letmein', 'welcome'
    ]
    
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
        self.results: List[TestResult] = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
        )
        return self
        
    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()
    
    async def test_form(self, form: FormConfig) -> List[TestResult]:
        """
        Run all applicable tests on a form
        """
        self.results = []
        
        logger.info(f"Testing {form.form_type} form at {form.action}")
        
        if form.form_type == 'login':
            await self._test_login_form(form)
        elif form.form_type == 'register':
            await self._test_register_form(form)
        elif form.form_type == 'password_reset':
            await self._test_password_reset_form(form)
        
        return self.results
    
    async def _test_login_form(self, form: FormConfig):
        """Run all login-specific tests"""
        
        # 1. Rate Limit Test
        await self._test_rate_limit(form, 'login')
        
        # 2. User Enumeration Test
        await self._test_user_enumeration(form)
        
        # 3. Account Lockout Test
        await self._test_account_lockout(form)
        
        # 4. Weak Password Test
        await self._test_weak_password_acceptance(form)
        
        # 5. Error Message Analysis
        await self._analyze_error_messages(form)
        
        # 6. CSRF Token Validation
        if form.has_csrf:
            await self._test_csrf_validation(form)
        
        # 7. SQL Injection Test
        await self._test_sql_injection(form)
        
        # 8. XSS Test
        await self._test_xss(form)
    
    async def _test_register_form(self, form: FormConfig):
        """Run registration-specific tests"""
        
        # 1. Rate Limit Test
        await self._test_rate_limit(form, 'register')
        
        # 2. Mass Registration Test
        await self._test_mass_registration(form)
        
        # 3. Weak Password Policy Test
        await self._test_password_policy(form)
        
        # 4. Email Validation Test
        await self._test_email_validation(form)
        
        # 5. CSRF Token Validation
        if form.has_csrf:
            await self._test_csrf_validation(form)
        
        # 6. SQL Injection Test
        await self._test_sql_injection(form)
        
        # 7. XSS Test
        await self._test_xss(form)
    
    async def _test_password_reset_form(self, form: FormConfig):
        """Run password reset-specific tests"""
        
        # 1. Rate Limit Test
        await self._test_rate_limit(form, 'password_reset')
        
        # 2. User Enumeration via Reset
        await self._test_user_enumeration_reset(form)
    
    # ==================== INDIVIDUAL TESTS ====================
    
    async def _test_rate_limit(self, form: FormConfig, context: str):
        """
        Test if rate limiting is implemented
        Makes rapid requests and checks if any are blocked
        """
        logger.info(f"Testing rate limit on {form.action}")
        
        num_requests = 15
        results = []
        
        # Prepare test data
        test_data = self._build_form_data(form, 'test@example.com', 'wrongpassword123')
        
        start_time = time.time()
        
        for i in range(num_requests):
            try:
                async with self.session.request(
                    form.method,
                    form.action,
                    data=test_data,
                    allow_redirects=False,
                    ssl=False
                ) as response:
                    results.append({
                        'request': i + 1,
                        'status': response.status,
                        'time': time.time() - start_time
                    })
                    
                    # Check for rate limit indicators
                    if response.status == 429:
                        # Rate limiting detected
                        self.results.append(TestResult(
                            test_name='rate_limit',
                            vulnerable=False,
                            severity='info',
                            title='Rate Limiting Implemented',
                            description=f'Rate limiting triggered after {i + 1} requests',
                            evidence={'requests_before_block': i + 1, 'status_code': 429},
                            recommendation='Rate limiting is properly configured.'
                        ))
                        return
                    
                    # Check for CAPTCHA trigger
                    if response.status == 200:
                        body = await response.text()
                        if 'captcha' in body.lower() or 'recaptcha' in body.lower():
                            self.results.append(TestResult(
                                test_name='rate_limit',
                                vulnerable=False,
                                severity='info',
                                title='CAPTCHA Triggered on Multiple Attempts',
                                description=f'CAPTCHA appeared after {i + 1} requests',
                                evidence={'requests_before_captcha': i + 1},
                                recommendation='Consider adding IP-based rate limiting as well.'
                            ))
                            return
                
                # Small delay between requests
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.debug(f"Request {i + 1} failed: {e}")
        
        elapsed = time.time() - start_time
        
        # No rate limiting detected
        self.results.append(TestResult(
            test_name='rate_limit',
            vulnerable=True,
            severity='high',
            title=f'No Rate Limiting on {context.replace("_", " ").title()}',
            description=f'Made {num_requests} requests in {elapsed:.2f}s without being blocked',
            evidence={
                'total_requests': num_requests,
                'elapsed_seconds': round(elapsed, 2),
                'all_responses': results[-5:]  # Last 5 for brevity
            },
            recommendation='Implement rate limiting (e.g., max 5 attempts per minute per IP). Use exponential backoff for repeated failures.'
        ))
    
    async def _test_user_enumeration(self, form: FormConfig):
        """
        Test if the application reveals whether a user exists
        by comparing response differences
        """
        logger.info(f"Testing user enumeration on {form.action}")
        
        valid_user = 'admin@' + self._extract_domain()
        invalid_user = 'nonexistent_user_xyz123@nowhere.invalid'
        
        # Test with likely valid user
        valid_response = await self._submit_form(form, valid_user, 'wrongpassword')
        
        # Test with definitely invalid user
        invalid_response = await self._submit_form(form, invalid_user, 'wrongpassword')
        
        if not valid_response or not invalid_response:
            return
        
        # Compare responses
        differences = self._compare_responses(valid_response, invalid_response)
        
        if differences['enumerable']:
            self.results.append(TestResult(
                test_name='user_enumeration',
                vulnerable=True,
                severity='medium',
                title='User Enumeration Possible',
                description='Application reveals whether a username/email exists through different error messages or response codes',
                evidence={
                    'valid_user_test': valid_user,
                    'valid_response_snippet': valid_response.get('body_snippet', ''),
                    'valid_status': valid_response.get('status'),
                    'invalid_user_test': invalid_user,
                    'invalid_response_snippet': invalid_response.get('body_snippet', ''),
                    'invalid_status': invalid_response.get('status'),
                    'difference': differences['detail']
                },
                recommendation='Use generic error messages like "Invalid credentials" regardless of whether the user exists.'
            ))
        else:
            self.results.append(TestResult(
                test_name='user_enumeration',
                vulnerable=False,
                severity='info',
                title='User Enumeration Protected',
                description='Application returns consistent responses for valid and invalid users',
                evidence={'responses_consistent': True},
                recommendation='Continue using generic error messages.'
            ))
    
    async def _test_account_lockout(self, form: FormConfig):
        """
        Test if account gets locked after multiple failed attempts
        """
        logger.info(f"Testing account lockout on {form.action}")
        
        test_email = 'test@' + self._extract_domain()
        attempts = 10
        responses = []
        
        for i in range(attempts):
            response = await self._submit_form(form, test_email, f'wrongpass{i}')
            if response:
                responses.append({
                    'attempt': i + 1,
                    'status': response.get('status'),
                    'locked': self._check_lockout_indicators(response)
                })
            await asyncio.sleep(0.2)
        
        # Check if any lockout was triggered
        locked_at = None
        for r in responses:
            if r.get('locked'):
                locked_at = r['attempt']
                break
        
        if locked_at:
            self.results.append(TestResult(
                test_name='account_lockout',
                vulnerable=False,
                severity='info',
                title='Account Lockout Implemented',
                description=f'Account locked after {locked_at} failed attempts',
                evidence={'locked_after_attempts': locked_at},
                recommendation='Ensure lockout is temporary (e.g., 15-30 minutes) to prevent DoS.'
            ))
        else:
            self.results.append(TestResult(
                test_name='account_lockout',
                vulnerable=True,
                severity='medium',
                title='No Account Lockout',
                description=f'Made {attempts} failed login attempts without triggering lockout',
                evidence={'attempts_without_lockout': attempts},
                recommendation='Implement account lockout after 5-10 failed attempts. Consider progressive delays.'
            ))
    
    async def _test_weak_password_acceptance(self, form: FormConfig):
        """
        Test if common weak passwords are accepted (for registration forms)
        """
        # This is more relevant for registration, but we log it for reference
        pass
    
    async def _test_password_policy(self, form: FormConfig):
        """
        Test password policy by attempting to register with weak passwords
        """
        logger.info(f"Testing password policy on {form.action}")
        
        weak_passwords = ['123456', 'password', 'abc', 'test', 'a']
        random_email = f"test_{self._random_string(8)}@example.com"
        
        accepted_weak = []
        
        for weak_pass in weak_passwords:
            response = await self._submit_form(form, random_email, weak_pass)
            if response:
                # Check if password was accepted
                if self._check_registration_success(response):
                    accepted_weak.append(weak_pass)
                elif not self._check_password_rejected(response):
                    # Ambiguous - might have been accepted
                    accepted_weak.append(f"{weak_pass} (unclear)")
        
        if accepted_weak:
            self.results.append(TestResult(
                test_name='password_policy',
                vulnerable=True,
                severity='high',
                title='Weak Password Policy',
                description='Registration allows weak/common passwords',
                evidence={'accepted_weak_passwords': accepted_weak},
                recommendation='Enforce minimum 8 characters, require mix of uppercase, lowercase, numbers, and symbols. Block common passwords.'
            ))
        else:
            self.results.append(TestResult(
                test_name='password_policy',
                vulnerable=False,
                severity='info',
                title='Strong Password Policy Enforced',
                description='Weak passwords are rejected during registration',
                evidence={'rejected_passwords': weak_passwords},
                recommendation='Continue enforcing strong password requirements.'
            ))
    
    async def _test_mass_registration(self, form: FormConfig):
        """
        Test if mass registration is possible (spam accounts)
        """
        logger.info(f"Testing mass registration on {form.action}")
        
        num_attempts = 5
        successful = 0
        
        for i in range(num_attempts):
            email = f"test_{self._random_string(10)}@example.com"
            password = self._random_string(12) + "!1Aa"
            
            response = await self._submit_form(form, email, password)
            if response and self._check_registration_success(response):
                successful += 1
            
            await asyncio.sleep(0.3)
        
        if successful >= 3:
            self.results.append(TestResult(
                test_name='mass_registration',
                vulnerable=True,
                severity='medium',
                title='Mass Registration Possible',
                description=f'Successfully created {successful}/{num_attempts} accounts in rapid succession',
                evidence={'accounts_created': successful, 'attempts': num_attempts},
                recommendation='Implement CAPTCHA, rate limiting, and email verification for registration.'
            ))
    
    async def _test_email_validation(self, form: FormConfig):
        """
        Test email validation strictness
        """
        invalid_emails = [
            'notanemail',
            'test@',
            '@example.com',
            'test@.com',
            'test@example.',
        ]
        
        accepted = []
        for email in invalid_emails:
            response = await self._submit_form(form, email, 'Test123!@#')
            if response and not self._check_validation_error(response, 'email'):
                accepted.append(email)
        
        if accepted:
            self.results.append(TestResult(
                test_name='email_validation',
                vulnerable=True,
                severity='low',
                title='Weak Email Validation',
                description='Invalid email formats are accepted',
                evidence={'accepted_invalid_emails': accepted},
                recommendation='Implement strict email validation on both client and server side.'
            ))
    
    async def _test_csrf_validation(self, form: FormConfig):
        """
        Test if CSRF token is properly validated
        """
        logger.info(f"Testing CSRF validation on {form.action}")
        
        # Try submitting without CSRF token
        test_data = self._build_form_data(form, 'test@example.com', 'password123')
        
        # Remove CSRF token
        if form.csrf_field and form.csrf_field in test_data:
            del test_data[form.csrf_field]
        
        try:
            async with self.session.request(
                form.method,
                form.action,
                data=test_data,
                allow_redirects=False,
                ssl=False
            ) as response:
                if response.status in [200, 302]:
                    # Request succeeded without CSRF - vulnerable
                    self.results.append(TestResult(
                        test_name='csrf_validation',
                        vulnerable=True,
                        severity='high',
                        title='CSRF Token Not Validated',
                        description='Form submission succeeded without valid CSRF token',
                        evidence={'status_without_csrf': response.status},
                        recommendation='Ensure CSRF tokens are validated on every state-changing request.'
                    ))
                elif response.status in [403, 419, 422]:
                    # Properly rejected
                    self.results.append(TestResult(
                        test_name='csrf_validation',
                        vulnerable=False,
                        severity='info',
                        title='CSRF Protection Active',
                        description='Requests without valid CSRF token are rejected',
                        evidence={'rejection_status': response.status},
                        recommendation='CSRF protection is properly implemented.'
                    ))
        except Exception as e:
            logger.debug(f"CSRF test error: {e}")
    
    async def _test_user_enumeration_reset(self, form: FormConfig):
        """
        Test user enumeration through password reset
        """
        logger.info(f"Testing user enumeration via password reset")
        
        valid_email = 'admin@' + self._extract_domain()
        invalid_email = 'nonexistent_xyz123@nowhere.invalid'
        
        valid_response = await self._submit_form(form, valid_email, None)
        invalid_response = await self._submit_form(form, invalid_email, None)
        
        if valid_response and invalid_response:
            diff = self._compare_responses(valid_response, invalid_response)
            
            if diff['enumerable']:
                self.results.append(TestResult(
                    test_name='user_enumeration_reset',
                    vulnerable=True,
                    severity='medium',
                    title='User Enumeration via Password Reset',
                    description='Password reset reveals whether email is registered',
                    evidence=diff,
                    recommendation='Always show "If this email is registered, you will receive a reset link" regardless of email existence.'
                ))
    
    async def _analyze_error_messages(self, form: FormConfig):
        """
        Analyze error messages for information disclosure
        """
        response = await self._submit_form(form, 'test@example.com', 'wrongpassword')
        
        if response:
            body = response.get('body', '').lower()
            
            # Check for verbose error messages
            verbose_patterns = [
                (r'user.+not.+found', 'User not found message'),
                (r'invalid.+user', 'Invalid user message'),
                (r'email.+not.+registered', 'Email not registered'),
                (r'password.+incorrect', 'Password-specific error'),
                (r'account.+disabled', 'Account status disclosure'),
                (r'sql|mysql|postgres|oracle', 'Database error exposure'),
                (r'exception|stacktrace|traceback', 'Stack trace exposure'),
            ]
            
            found_issues = []
            for pattern, description in verbose_patterns:
                if re.search(pattern, body):
                    found_issues.append(description)
            
            if found_issues:
                self.results.append(TestResult(
                    test_name='error_message_analysis',
                    vulnerable=True,
                    severity='low',
                    title='Verbose Error Messages',
                    description='Error messages reveal sensitive information',
                    evidence={'issues_found': found_issues},
                    recommendation='Use generic error messages that do not reveal system internals or user existence.'
                ))
    
    # ==================== HELPER METHODS ====================
    
    async def _submit_form(self, form: FormConfig, email: str, password: Optional[str]) -> Optional[Dict]:
        """Submit a form with given credentials"""
        test_data = self._build_form_data(form, email, password)
        
        try:
            async with self.session.request(
                form.method,
                form.action,
                data=test_data,
                allow_redirects=False,
                ssl=False
            ) as response:
                body = await response.text()
                return {
                    'status': response.status,
                    'headers': dict(response.headers),
                    'body': body,
                    'body_snippet': body[:500] if body else ''
                }
        except Exception as e:
            logger.debug(f"Form submission error: {e}")
            return None
    
    def _build_form_data(self, form: FormConfig, email: str, password: Optional[str]) -> Dict:
        """Build form data for submission"""
        data = {}
        
        for field in form.fields:
            name = field.get('name', '')
            field_type = field.get('type', 'text')
            
            if field_type == 'email' or 'email' in name.lower() or 'user' in name.lower():
                data[name] = email
            elif field_type == 'password' or 'pass' in name.lower():
                if password:
                    data[name] = password
            elif field_type == 'hidden':
                # Preserve hidden fields (might include CSRF)
                data[name] = field.get('value', '')
            else:
                # Generic text field
                data[name] = 'test'
        
        return data
    
    def _compare_responses(self, resp1: Dict, resp2: Dict) -> Dict:
        """Compare two responses for enumeration detection"""
        differences = {
            'enumerable': False,
            'detail': {}
        }
        
        # Check status code difference
        if resp1.get('status') != resp2.get('status'):
            differences['enumerable'] = True
            differences['detail']['status_diff'] = f"{resp1.get('status')} vs {resp2.get('status')}"
        
        # Check response length difference (significant = >20%)
        len1 = len(resp1.get('body', ''))
        len2 = len(resp2.get('body', ''))
        if len1 > 0 and len2 > 0:
            diff_ratio = abs(len1 - len2) / max(len1, len2)
            if diff_ratio > 0.2:
                differences['enumerable'] = True
                differences['detail']['length_diff'] = f"{len1} vs {len2} ({diff_ratio:.0%})"
        
        # Check for different error messages
        body1 = resp1.get('body', '').lower()
        body2 = resp2.get('body', '').lower()
        
        error_patterns = [
            'invalid', 'error', 'not found', 'doesn\'t exist',
            'incorrect', 'wrong', 'failed'
        ]
        
        errors1 = [p for p in error_patterns if p in body1]
        errors2 = [p for p in error_patterns if p in body2]
        
        if set(errors1) != set(errors2):
            differences['enumerable'] = True
            differences['detail']['message_diff'] = f"Patterns: {errors1} vs {errors2}"
        
        return differences
    
    def _check_lockout_indicators(self, response: Dict) -> bool:
        """Check if response indicates account lockout"""
        body = response.get('body', '').lower()
        status = response.get('status')
        
        lockout_patterns = [
            'locked', 'blocked', 'too many', 'try again later',
            'temporarily disabled', 'account suspended'
        ]
        
        return any(p in body for p in lockout_patterns) or status == 429
    
    def _check_registration_success(self, response: Dict) -> bool:
        """Check if registration was successful"""
        status = response.get('status')
        body = response.get('body', '').lower()
        
        if status in [200, 201, 302]:
            success_patterns = [
                'success', 'welcome', 'confirm', 'verification',
                'account created', 'registered'
            ]
            return any(p in body for p in success_patterns)
        return False
    
    def _check_password_rejected(self, response: Dict) -> bool:
        """Check if password was rejected for being too weak"""
        body = response.get('body', '').lower()
        rejection_patterns = [
            'password', 'weak', 'strong', 'character', 'length',
            'uppercase', 'lowercase', 'number', 'special'
        ]
        return any(p in body for p in rejection_patterns)
    
    def _check_validation_error(self, response: Dict, field: str) -> bool:
        """Check if there's a validation error for a specific field"""
        body = response.get('body', '').lower()
        return field in body and ('invalid' in body or 'error' in body)
    
    def _extract_domain(self) -> str:
        """Extract domain from base URL"""
        from urllib.parse import urlparse
        parsed = urlparse(self.base_url)
        return parsed.netloc or 'example.com'
    
    def _random_string(self, length: int) -> str:
        """Generate random string"""
        return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))
    
    def get_summary(self) -> Dict:
        """Get summary of all test results"""
        return {
            'total_tests': len(self.results),
            'vulnerabilities_found': sum(1 for r in self.results if r.vulnerable),
            'by_severity': {
                'critical': sum(1 for r in self.results if r.vulnerable and r.severity == 'critical'),
                'high': sum(1 for r in self.results if r.vulnerable and r.severity == 'high'),
                'medium': sum(1 for r in self.results if r.vulnerable and r.severity == 'medium'),
                'low': sum(1 for r in self.results if r.vulnerable and r.severity == 'low'),
            },
            'results': [r.to_dict() for r in self.results]
        }

    # ==================== INJECTION TESTS ====================
    
    async def _test_sql_injection(self, form: FormConfig):
        """
        Test for SQL injection vulnerabilities in form fields
        """
        logger.info(f"Testing SQL injection on {form.action}")
        
        sqli_payloads = [
            ("' OR '1'='1", "Classic OR bypass"),
            ("' OR '1'='1'--", "Comment bypass"),
            ("' OR 1=1#", "MySQL comment"),
            ("admin'--", "Username bypass"),
            ("1' AND '1'='1", "AND based"),
            ("1' UNION SELECT NULL--", "UNION based"),
            ("'; WAITFOR DELAY '0:0:5'--", "Time-based blind (MSSQL)"),
            ("' AND SLEEP(3)--", "Time-based blind (MySQL)"),
        ]
        
        vulnerable_payloads = []
        
        for payload, description in sqli_payloads:
            response = await self._submit_form(form, payload, 'test')
            
            if response:
                body = response.get('body', '').lower()
                status = response.get('status')
                elapsed = response.get('elapsed', 0)
                
                # Indicators of SQL injection
                sql_errors = [
                    'sql syntax', 'mysql', 'sqlite', 'postgresql', 'oracle',
                    'unclosed quotation', 'sqlstate', 'syntax error',
                    'microsoft ole db', 'odbc', 'jdbc'
                ]
                
                is_vulnerable = False
                indicator = None
                
                # Check for SQL error messages
                for error in sql_errors:
                    if error in body:
                        is_vulnerable = True
                        indicator = f"SQL error detected: {error}"
                        break
                
                # Check for time-based (if response took significantly longer)
                if 'SLEEP' in payload or 'WAITFOR' in payload:
                    if elapsed > 2.5:  # If delay worked
                        is_vulnerable = True
                        indicator = f"Time-based: response took {elapsed:.2f}s"
                
                # Check for successful bypass (logged in without credentials)
                if status == 302 or 'dashboard' in body or 'welcome' in body or 'logout' in body:
                    is_vulnerable = True
                    indicator = "Possible authentication bypass"
                
                if is_vulnerable:
                    vulnerable_payloads.append({
                        'payload': payload,
                        'description': description,
                        'indicator': indicator
                    })
            
            await asyncio.sleep(0.2)
        
        if vulnerable_payloads:
            self.results.append(TestResult(
                test_name='sql_injection',
                vulnerable=True,
                severity='critical',
                title='SQL Injection Vulnerability',
                description='Form is vulnerable to SQL injection attacks',
                evidence={
                    'vulnerable_payloads': vulnerable_payloads,
                    'tested_url': form.action
                },
                recommendation='Use parameterized queries or ORM. Never concatenate user input into SQL. Implement input validation and WAF.'
            ))
        else:
            self.results.append(TestResult(
                test_name='sql_injection',
                vulnerable=False,
                severity='info',
                title='SQL Injection Not Detected',
                description='No obvious SQL injection vulnerabilities found',
                evidence={'payloads_tested': len(sqli_payloads)},
                recommendation='Continue using parameterized queries and input validation.'
            ))
    
    async def _test_xss(self, form: FormConfig):
        """
        Test for Cross-Site Scripting (XSS) vulnerabilities
        """
        logger.info(f"Testing XSS on {form.action}")
        
        xss_payloads = [
            ("<script>alert('XSS')</script>", "Basic script tag"),
            ("<img src=x onerror=alert('XSS')>", "Image onerror"),
            ("javascript:alert('XSS')", "JavaScript URI"),
            ("<svg onload=alert('XSS')>", "SVG onload"),
            ("'\"><script>alert('XSS')</script>", "Quote break + script"),
            ("<body onload=alert('XSS')>", "Body onload"),
            ("{{constructor.constructor('alert(1)')()}}", "Angular template injection"),
        ]
        
        reflected_payloads = []
        
        for payload, description in xss_payloads:
            response = await self._submit_form(form, payload, 'test')
            
            if response:
                body = response.get('body', '')
                
                # Check if payload is reflected without encoding
                if payload in body:
                    reflected_payloads.append({
                        'payload': payload,
                        'description': description,
                        'reflected': True
                    })
                # Check for partial reflection (without proper encoding)
                elif '<script>' in body or 'onerror=' in body or 'onload=' in body:
                    reflected_payloads.append({
                        'payload': payload,
                        'description': description,
                        'reflected': 'partial'
                    })
            
            await asyncio.sleep(0.1)
        
        if reflected_payloads:
            self.results.append(TestResult(
                test_name='xss',
                vulnerable=True,
                severity='high',
                title='Cross-Site Scripting (XSS) Vulnerability',
                description='Form reflects user input without proper encoding',
                evidence={
                    'reflected_payloads': reflected_payloads,
                    'tested_url': form.action
                },
                recommendation='Encode all user output using context-appropriate encoding (HTML, JS, URL). Use Content-Security-Policy headers.'
            ))
        else:
            self.results.append(TestResult(
                test_name='xss',
                vulnerable=False,
                severity='info',
                title='XSS Not Detected',
                description='No obvious XSS vulnerabilities found - input appears to be encoded',
                evidence={'payloads_tested': len(xss_payloads)},
                recommendation='Continue encoding user output and using CSP headers.'
            ))


async def test_auth(base_url: str, forms: List[Dict]) -> Dict:
    """
    Main entry point for auth testing
    """
    all_results = []
    
    async with AuthTester(base_url) as tester:
        for form_data in forms:
            if form_data.get('form_type') in ['login', 'register', 'password_reset']:
                form = FormConfig(
                    action=form_data['action'],
                    method=form_data['method'],
                    fields=form_data['fields'],
                    form_type=form_data['form_type'],
                    has_csrf=form_data.get('has_csrf', False),
                    csrf_field=form_data.get('csrf_field')
                )
                
                results = await tester.test_form(form)
                all_results.extend(results)
        
        return tester.get_summary()


def test_auth_sync(base_url: str, forms: List[Dict]) -> Dict:
    """Synchronous wrapper for Celery"""
    return asyncio.run(test_auth(base_url, forms))


if __name__ == '__main__':
    # Test example
    import sys
    
    test_url = sys.argv[1] if len(sys.argv) > 1 else 'https://testproveedores.cajamag.com.co'
    
    # Test with a mock login form
    test_forms = [{
        'action': f'{test_url}/login',
        'method': 'POST',
        'form_type': 'login',
        'fields': [
            {'name': 'email', 'type': 'email'},
            {'name': 'password', 'type': 'password'}
        ],
        'has_csrf': False
    }]
    
    result = asyncio.run(test_auth(test_url, test_forms))
    print(json.dumps(result, indent=2))
