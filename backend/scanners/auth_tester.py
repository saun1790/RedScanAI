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
        
        # 7. XSS Test (SQL Injection is handled by SQLMap scanner)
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
        
        # 6. XSS Test (SQL Injection is handled by SQLMap scanner)
        await self._test_xss(form)
    
    async def _test_password_reset_form(self, form: FormConfig):
        """Run password reset-specific tests"""
        
        # 1. Rate Limit Test
        await self._test_rate_limit(form, 'password_reset')
        
        # 2. User Enumeration via Reset
        await self._test_user_enumeration_reset(form)
    
    # ==================== INDIVIDUAL TESTS ====================
    
    # Application-level lockout patterns (for detecting rate limiting in response body)
    LOCKOUT_PATTERNS = [
        r'(\d+)\s*(attempts?|tries?)\s*remaining',
        r'account.*(locked|blocked|suspended|disabled)',
        r'too many.*(requests?|attempts?|tries?|logins?)',
        r'try again.*(in|after)\s*\d+',
        r'(temporarily|temp)\s*(locked|blocked|disabled)',
        r'lockout',
        r'rate.?limit',
        r'exceeded.*(limit|maximum|max)',
        r'please wait',
        r'slow down',
        r'blocked.*(temporarily|for\s*\d+)',
    ]
    
    # Common API login endpoints for SPAs
    COMMON_API_LOGIN_ENDPOINTS = [
        '/api/auth/login',
        '/api/login',
        '/api/v1/auth/login',
        '/api/v1/login',
        '/api/v2/auth/login',
        '/api/users/login',
        '/api/session',
        '/api/sessions',
        '/auth/login',
        '/auth/signin',
        '/login/api',
        '/graphql',  # GraphQL often handles auth
    ]
    
    async def _detect_spa(self, url: str) -> bool:
        """
        Detect if the URL serves a Single Page Application.
        SPAs typically return the same HTML shell for all routes.
        """
        try:
            async with self.session.get(url, ssl=False) as response:
                if response.status != 200:
                    return False
                    
                body = await response.text()
                content_type = response.headers.get('Content-Type', '')
                
                # SPA indicators
                spa_indicators = [
                    'id="root"' in body or 'id="app"' in body,  # React/Vue mount points
                    '<script src=' in body and '.js' in body,   # JS bundles
                    'window.__INITIAL' in body,                  # SSR hydration
                    'data-reactroot' in body,                    # React
                    'ng-app' in body or 'ng-version' in body,   # Angular
                    '__NEXT_DATA__' in body,                     # Next.js
                    '<div id="__nuxt">' in body,                 # Nuxt.js
                ]
                
                # If HTML response with SPA indicators, it's likely a SPA
                if 'text/html' in content_type and sum(spa_indicators) >= 2:
                    return True
                    
        except Exception as e:
            logger.debug(f"SPA detection failed: {e}")
        
        return False
    
    async def _find_api_login_endpoint(self, frontend_url: str) -> Optional[str]:
        """
        Try to find the actual API login endpoint for a SPA.
        Tests common API paths and returns the first one that accepts POST.
        """
        from urllib.parse import urlparse, urljoin
        
        parsed = urlparse(frontend_url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        
        for endpoint in self.COMMON_API_LOGIN_ENDPOINTS:
            test_url = urljoin(base_url, endpoint)
            try:
                # Try OPTIONS or POST to see if endpoint exists
                async with self.session.post(
                    test_url,
                    json={'email': 'test@test.com', 'password': 'test'},
                    ssl=False,
                    headers={'Content-Type': 'application/json'}
                ) as response:
                    # If we get anything other than 404/405, the endpoint exists
                    if response.status not in (404, 405, 502, 503):
                        logger.info(f"[+] Found API login endpoint: {test_url} (status {response.status})")
                        return test_url
            except Exception as e:
                logger.debug(f"API endpoint check failed for {test_url}: {e}")
                continue
        
        return None
    
    async def _test_rate_limit(self, form: FormConfig, context: str):
        """
        Test if rate limiting is implemented
        Makes rapid requests and checks if any are blocked
        
        IMPROVED: Now checks both HTTP 429 AND response body for lockout messages
        Also detects SPAs and tries common API endpoints
        """
        logger.info(f"Testing rate limit on {form.action}")
        
        # Detect if this is a SPA (Single Page Application)
        # SPAs return HTML for all routes and the real login is via API
        is_spa = await self._detect_spa(form.action)
        
        # If SPA, try to find the real API login endpoint
        test_url = form.action
        if is_spa:
            api_endpoint = await self._find_api_login_endpoint(form.action)
            if api_endpoint:
                logger.info(f"[*] SPA detected, testing API endpoint: {api_endpoint}")
                test_url = api_endpoint
            else:
                # SPA but couldn't find API - mark as inconclusive, not vulnerable
                self.results.append(TestResult(
                    test_name='rate_limit',
                    vulnerable=False,
                    severity='info',
                    title=f'Rate Limiting Test Inconclusive (SPA Detected)',
                    description=f'Target appears to be a Single Page Application. The login page ({form.action}) is just HTML/JS. Rate limiting should be tested on the actual API endpoint (e.g., /api/auth/login). Unable to auto-detect API endpoint.',
                    evidence={
                        'spa_detected': True,
                        'frontend_url': form.action,
                        'suggestion': 'Manually test the API login endpoint for rate limiting'
                    },
                    recommendation='Identify the API login endpoint and test rate limiting there. Common endpoints: /api/auth/login, /api/login, /api/v1/auth/login'
                ))
                return
        
        num_requests = 15
        results = []
        
        start_time = time.time()
        
        for i in range(num_requests):
            try:
                # Get fresh CSRF token for each request if needed
                fresh_csrf = None
                if form.has_csrf and form.csrf_field:
                    fresh_csrf = await self._get_fresh_csrf_token(form)
                
                test_data = self._build_form_data(form, 'test@example.com', 'wrongpassword123', fresh_csrf)
                
                async with self.session.request(
                    form.method,
                    test_url,
                    data=test_data,
                    allow_redirects=False,
                    ssl=False
                ) as response:
                    body = await response.text()
                    
                    results.append({
                        'request': i + 1,
                        'status': response.status,
                        'time': time.time() - start_time
                    })
                    
                    # Skip 405 Method Not Allowed (SPA serving HTML, not API)
                    if response.status == 405:
                        self.results.append(TestResult(
                            test_name='rate_limit',
                            vulnerable=False,
                            severity='info',
                            title=f'Rate Limiting Test Inconclusive (405 Method Not Allowed)',
                            description=f'POST to {test_url} returned 405. This URL is likely serving static content (SPA) and not a real login API.',
                            evidence={'status': 405, 'url': test_url},
                            recommendation='Identify and test the actual API login endpoint for rate limiting.'
                        ))
                        return
                    
                    # Check for HTTP 429 rate limit
                    if response.status == 429:
                        self.results.append(TestResult(
                            test_name='rate_limit',
                            vulnerable=False,
                            severity='info',
                            title='Rate Limiting Implemented (HTTP 429)',
                            description=f'Rate limiting triggered after {i + 1} requests',
                            evidence={'requests_before_block': i + 1, 'status_code': 429, 'method': 'http_status'},
                            recommendation='Rate limiting is properly configured.'
                        ))
                        return
                    
                    # Check for CAPTCHA trigger
                    if 'captcha' in body.lower() or 'recaptcha' in body.lower():
                        self.results.append(TestResult(
                            test_name='rate_limit',
                            vulnerable=False,
                            severity='info',
                            title='CAPTCHA Triggered on Multiple Attempts',
                            description=f'CAPTCHA appeared after {i + 1} requests',
                            evidence={'requests_before_captcha': i + 1, 'method': 'captcha'},
                            recommendation='Consider adding IP-based rate limiting as well.'
                        ))
                        return
                    
                    # NEW: Check for application-level lockout messages in response body
                    for pattern in self.LOCKOUT_PATTERNS:
                        match = re.search(pattern, body, re.IGNORECASE)
                        if match:
                            matched_text = match.group(0)
                            self.results.append(TestResult(
                                test_name='rate_limit',
                                vulnerable=False,
                                severity='info',
                                title='Application-Level Rate Limiting Detected',
                                description=f'Lockout message detected after {i + 1} requests: "{matched_text}"',
                                evidence={
                                    'requests_before_lockout': i + 1,
                                    'lockout_message': matched_text,
                                    'method': 'application_level',
                                    'pattern_matched': pattern
                                },
                                recommendation='Application has rate limiting/lockout protection. Consider also adding HTTP 429 responses for API clients.'
                            ))
                            logger.info(f"[+] Application-level rate limiting detected: {matched_text}")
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
            description=f'Made {num_requests} requests in {elapsed:.2f}s without being blocked. No HTTP 429 or lockout messages detected.',
            evidence={
                'total_requests': num_requests,
                'elapsed_seconds': round(elapsed, 2),
                'all_responses': results[-5:],
                'checks_performed': ['http_429', 'captcha', 'lockout_patterns']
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
        Test if mass registration is possible using smart form filling
        Uses MassRegistrationTester for intelligent field detection
        """
        logger.info(f"Testing mass registration on {form.action}")
        
        try:
            from .mass_registration_tester import MassRegistrationTester
            from urllib.parse import urlparse
            
            # Obtener URL base
            parsed = urlparse(form.url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            
            tester = MassRegistrationTester(base_url, timeout=30)
            result = await tester.test_mass_registration(attempts=5, parallel=False)
            
            if result.vulnerability_found:
                self.results.append(TestResult(
                    test_name='mass_registration',
                    vulnerable=True,
                    severity=result.severity,
                    title='Mass Registration Vulnerability',
                    description=f'Successfully created {result.successful}/{result.total_attempts} accounts in {result.total_time:.1f}s without rate limiting',
                    evidence={
                        'accounts_created': result.successful,
                        'attempts': result.total_attempts,
                        'time_seconds': round(result.total_time, 2),
                        'avg_response_time': round(result.avg_response_time, 2),
                        'form_fields_detected': list(result.form_analysis.get('field_types', {}).keys())
                    },
                    recommendation='Implement CAPTCHA (reCAPTCHA/hCaptcha), rate limiting, email verification, and IP-based throttling for registration.'
                ))
            elif result.rate_limited > 0:
                self.results.append(TestResult(
                    test_name='mass_registration',
                    vulnerable=False,
                    severity='info',
                    title='Rate Limiting Active on Registration',
                    description=f'Registration rate limiting detected: {result.rate_limited}/{result.total_attempts} requests blocked',
                    evidence={'rate_limited': result.rate_limited},
                    recommendation='Rate limiting is working. Consider also adding CAPTCHA for additional protection.'
                ))
        except Exception as e:
            logger.error(f"Error in mass registration test: {e}")
            # Fallback to simple test
            await self._test_mass_registration_simple(form)
    
    async def _test_mass_registration_simple(self, form: FormConfig):
        """Fallback simple mass registration test"""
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
        # Get fresh CSRF token if form has CSRF protection
        fresh_csrf = None
        if form.has_csrf and form.csrf_field:
            fresh_csrf = await self._get_fresh_csrf_token(form)
        
        test_data = self._build_form_data(form, email, password, fresh_csrf)
        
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
    
    async def _get_fresh_csrf_token(self, form: FormConfig) -> Optional[str]:
        """Fetch the form page and extract a fresh CSRF token"""
        try:
            # GET the form page to get fresh CSRF
            page_url = form.action if form.action.startswith('http') else self.base_url
            
            async with self.session.get(page_url, ssl=False) as response:
                if response.status == 200:
                    html = await response.text()
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for CSRF token in hidden input
                    if form.csrf_field:
                        csrf_input = soup.find('input', {'name': form.csrf_field})
                        if csrf_input and csrf_input.get('value'):
                            logger.debug(f"Got fresh CSRF token: {csrf_input['value'][:20]}...")
                            return csrf_input['value']
                    
                    # Try common CSRF field patterns
                    csrf_patterns = ['_token', 'csrf', 'csrfmiddlewaretoken', '_csrf', 'authenticity_token']
                    for pattern in csrf_patterns:
                        csrf_input = soup.find('input', {'name': lambda x: x and pattern in x.lower()})
                        if csrf_input and csrf_input.get('value'):
                            return csrf_input['value']
                            
        except Exception as e:
            logger.debug(f"Failed to get fresh CSRF: {e}")
        return None
    
    def _build_form_data(self, form: FormConfig, email: str, password: Optional[str], fresh_csrf: Optional[str] = None) -> Dict:
        """Build form data for submission with optional fresh CSRF token"""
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
                # Use fresh CSRF if available for CSRF fields
                if form.csrf_field and name == form.csrf_field and fresh_csrf:
                    data[name] = fresh_csrf
                else:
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
    # NOTE: SQL Injection testing is handled by SQLMap scanner (advanced_sqlmap.py)
    # which provides more comprehensive testing with 100+ techniques
    
    async def _test_xss(self, form: FormConfig):
        """
        Test for Cross-Site Scripting (XSS) vulnerabilities
        Uses unique markers to detect reflection
        """
        logger.info(f"Testing XSS on {form.action}")
        
        # Use unique markers to detect exact reflection
        import random
        import string
        marker = ''.join(random.choices(string.ascii_lowercase, k=8))
        
        xss_payloads = [
            (f"<script>alert('{marker}')</script>", "Basic script tag", f"alert('{marker}')"),
            (f"<img src=x onerror=alert('{marker}')>", "Image onerror", f"onerror=alert('{marker}')"),
            (f"<svg onload=alert('{marker}')>", "SVG onload", f"onload=alert('{marker}')"),
            (f"'\"><script>alert('{marker}')</script>", "Quote break + script", f"alert('{marker}')"),
        ]
        
        reflected_payloads = []
        
        for payload, description, detection_pattern in xss_payloads:
            response = await self._submit_form(form, payload, 'test')
            
            if response:
                body = response.get('body', '')
                
                # Check if OUR unique payload is reflected (not just any script tag)
                if detection_pattern in body:
                    reflected_payloads.append({
                        'payload': payload,
                        'description': description,
                        'reflected': True,
                        'detection': detection_pattern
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
