"""
Form Detector - Intelligent Form and Endpoint Discovery
Detects login, registration, search, and other interactive forms
Parses fields, actions, methods, and security features (CSRF, CAPTCHA)
Supports JavaScript-rendered SPAs via Playwright (optional)
"""

import re
import json
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import logging

# Try to import Playwright for SPA support
try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FormField:
    """Represents a form field"""
    name: str
    type: str
    id: Optional[str] = None
    placeholder: Optional[str] = None
    required: bool = False
    pattern: Optional[str] = None
    autocomplete: Optional[str] = None
    value: Optional[str] = None


@dataclass
class DetectedForm:
    """Represents a detected form with all its properties"""
    url: str
    action: str
    method: str
    form_type: str  # login, register, search, contact, password_reset, other
    fields: List[FormField]
    has_csrf: bool
    csrf_field: Optional[str] = None
    has_captcha: bool = False
    captcha_type: Optional[str] = None  # recaptcha, hcaptcha, custom
    has_honeypot: bool = False
    submit_button_text: Optional[str] = None
    enctype: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            **asdict(self),
            'fields': [asdict(f) for f in self.fields]
        }


class FormDetector:
    """
    Intelligent form detector that crawls pages and identifies
    interactive forms with their security features
    """
    
    # Patterns to identify form types
    LOGIN_PATTERNS = [
        r'login', r'signin', r'sign-in', r'log-in', r'iniciar.?sesion',
        r'autenticar', r'authenticate', r'acceder', r'entrar'
    ]
    
    REGISTER_PATTERNS = [
        r'register', r'signup', r'sign-up', r'registr', r'crear.?cuenta',
        r'create.?account', r'join', r'inscri'
    ]
    
    PASSWORD_RESET_PATTERNS = [
        r'forgot', r'reset', r'recover', r'password', r'olvidaste',
        r'recuperar', r'restablecer'
    ]
    
    SEARCH_PATTERNS = [
        r'search', r'buscar', r'busqueda', r'query', r'find'
    ]
    
    CONTACT_PATTERNS = [
        r'contact', r'contacto', r'mensaje', r'message', r'feedback',
        r'support', r'soporte'
    ]
    
    # CAPTCHA detection patterns
    CAPTCHA_PATTERNS = {
        'recaptcha': [r'g-recaptcha', r'recaptcha', r'grecaptcha'],
        'hcaptcha': [r'h-captcha', r'hcaptcha'],
        'cloudflare': [r'cf-turnstile', r'turnstile'],
        'custom': [r'captcha', r'verify.?human']
    }
    
    # CSRF token field patterns - comprehensive list for all frameworks
    CSRF_PATTERNS = [
        # Generic
        r'csrf', r'xsrf', r'_token',
        # PHP - Laravel, Symfony, CodeIgniter
        r'csrf_token', r'_csrf_token', r'ci_csrf_token',
        # Python - Django, Flask
        r'csrfmiddlewaretoken', r'g-csrf-token',
        # Ruby - Rails
        r'authenticity_token',
        # Java - Spring
        r'_csrf', r'x-csrf-token',
        # .NET - ASP.NET
        r'__requestverificationtoken', r'antiforgery', r'requestverificationtoken',
        # JavaScript - Angular
        r'xsrf-token', r'x-xsrf-token',
        # WordPress
        r'_wpnonce', r'wp_nonce',
        # Drupal
        r'form_token', r'form_build_id',
        # Node.js - csurf
        r'csurf',
    ]
    
    # Honeypot field patterns (hidden fields to trap bots)
    HONEYPOT_PATTERNS = [
        r'honeypot', r'hp_', r'trap', r'website', r'url',
        r'fax', r'phone2', r'address2'
    ]
    
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url
        self.timeout = timeout
        self.discovered_forms: List[DetectedForm] = []
        self.visited_urls: set = set()
        self.session: Optional[aiohttp.ClientSession] = None
        self.detected_frameworks: List[str] = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )
        return self
        
    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()
    
    def detect_framework_from_html(self, html: str, headers: dict = None) -> List[str]:
        """
        Detect frameworks/technologies from HTML and headers
        Returns list of detected framework names
        """
        detected = []
        html_lower = html.lower()
        
        # Check each framework's indicators
        framework_checks = {
            # PHP
            'laravel': [r'laravel', r'csrf-token.*content', r'laravel_session'],
            'symfony': [r'symfony', r'_symfony'],
            'codeigniter': [r'codeigniter', r'ci_session'],
            'wordpress': [r'wp-content', r'wp-includes', r'wordpress'],
            'drupal': [r'drupal', r'sites/default', r'sites/all'],
            'joomla': [r'joomla', r'com_content', r'/components/'],
            # Python
            'django': [r'csrfmiddlewaretoken', r'django', r'__admin__'],
            'flask': [r'werkzeug', r'flask'],
            'fastapi': [r'fastapi', r'starlette'],
            # Java
            'spring': [r'spring', r'j_spring_security', r'_csrf'],
            'struts': [r'struts', r's:form', r'\.action'],
            # JavaScript Frontend
            'vue': [r'vue\.js', r'vue\.min\.js', r'v-model', r'v-bind', r'__VUE__', r'<div id="app"'],
            'react': [r'react\.', r'react-dom', r'data-reactroot', r'__REACT', r'<div id="root"'],
            'angular': [r'angular\.', r'ng-version', r'ng-app', r'<app-root', r'zone\.js'],
            'svelte': [r'svelte', r'__svelte'],
            # JavaScript Backend/Fullstack
            'nextjs': [r'__NEXT_DATA__', r'/_next/', r'next\.js'],
            'nuxtjs': [r'__NUXT__', r'/_nuxt/', r'nuxt\.js'],
            'express': [r'express', r'x-powered-by.*express'],
            'nestjs': [r'nestjs', r'@nestjs'],
            # Ruby
            'rails': [r'authenticity_token', r'rails', r'turbolinks'],
            # .NET
            'aspnet': [r'__VIEWSTATE', r'__EVENTVALIDATION', r'asp\.net', r'aspnetcore'],
        }
        
        for framework, patterns in framework_checks.items():
            for pattern in patterns:
                if re.search(pattern, html_lower, re.IGNORECASE):
                    if framework not in detected:
                        detected.append(framework)
                    break
        
        # Check headers for additional clues
        if headers:
            powered_by = headers.get('X-Powered-By', '').lower()
            server = headers.get('Server', '').lower()
            
            header_map = {
                'php': ['laravel', 'symfony', 'codeigniter'],
                'express': ['express', 'nodejs'],
                'asp.net': ['aspnet'],
                'next.js': ['nextjs'],
                'nuxt': ['nuxtjs'],
            }
            
            for key, frameworks in header_map.items():
                if key in powered_by or key in server:
                    for fw in frameworks:
                        if fw not in detected:
                            detected.append(fw)
        
        if detected:
            logger.info(f"Detected frameworks: {', '.join(detected)}")
        
        self.detected_frameworks = detected
        return detected
    
    async def detect_all(self, max_pages: int = 30, detected_tech: List[str] = None) -> List[DetectedForm]:
        """
        Main method: crawl site and detect all forms
        detected_tech: List of detected technologies (e.g., ['laravel', 'vue'])
        """
        logger.info(f"Starting form detection on {self.base_url}")
        
        # Auto-detect framework from main page if not provided
        if not detected_tech:
            try:
                async with self.session.get(self.base_url, allow_redirects=True, ssl=False) as response:
                    if response.status == 200:
                        html = await response.text()
                        headers = dict(response.headers)
                        detected_tech = self.detect_framework_from_html(html, headers)
            except Exception as e:
                logger.debug(f"Could not auto-detect framework: {e}")
        
        # Start with common auth endpoints - expanded list
        common_paths = [
            # Root
            '',
            # Login variants
            '/login', '/signin', '/sign-in', '/log-in', '/iniciar-sesion',
            '/auth/login', '/user/login', '/users/login', '/account/login',
            '/accounts/login', '/member/login', '/members/login',
            '/session/new', '/sessions/new', '/api/login', '/api/auth/login',
            # Register variants
            '/register', '/signup', '/sign-up', '/registrar', '/crear-cuenta',
            '/auth/register', '/user/register', '/users/register',
            '/account/register', '/accounts/register', '/join',
            '/member/register', '/members/register', '/api/register',
            # Password reset
            '/forgot-password', '/password/reset', '/password/forgot',
            '/reset-password', '/forgot', '/recover', '/recuperar',
            '/auth/forgot-password', '/auth/reset-password',
            '/user/password', '/account/password',
            # Admin
            '/admin', '/admin/login', '/administrator', '/panel',
            '/backend', '/dashboard/login', '/cp', '/controlpanel',
            # CMS specific
            '/wp-login.php', '/wp-admin', '/administrator/index.php',
            '/admin.php', '/user', '/users/sign_in', '/usuarios/login',
            # Laravel specific
            '/nova/login', '/horizon/login', '/telescope/login',
            # Other
            '/contact', '/contacto', '/search', '/api/auth',
            '/oauth/authorize', '/sso/login', '/saml/login',
        ]
        
        # Add framework-specific paths based on detected technology
        if detected_tech:
            for tech in detected_tech:
                tech_lower = tech.lower()
                if tech_lower in self.FRAMEWORK_FORM_PATTERNS:
                    patterns = self.FRAMEWORK_FORM_PATTERNS[tech_lower]
                    if 'login_paths' in patterns:
                        common_paths.extend(patterns['login_paths'])
                    if 'register_paths' in patterns:
                        common_paths.extend(patterns['register_paths'])
                    logger.info(f"Added {tech} framework-specific paths")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_paths = []
        for path in common_paths:
            if path not in seen:
                seen.add(path)
                unique_paths.append(path)
        
        urls_to_check = [urljoin(self.base_url, path) for path in unique_paths]
        
        pages_checked = 0
        
        for url in urls_to_check:
            if pages_checked >= max_pages:
                break
            if url in self.visited_urls:
                continue
                
            try:
                forms = await self._check_page(url)
                self.discovered_forms.extend(forms)
                pages_checked += 1
                
                # Small delay to be polite
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.debug(f"Error checking {url}: {e}")
        
        # Deduplicate forms by action URL
        unique_forms = {}
        for form in self.discovered_forms:
            key = f"{form.action}:{form.method}"
            if key not in unique_forms:
                unique_forms[key] = form
        
        self.discovered_forms = list(unique_forms.values())
        
        logger.info(f"Detected {len(self.discovered_forms)} unique forms")
        return self.discovered_forms
    
    async def _check_page(self, url: str, use_js_render: bool = False) -> List[DetectedForm]:
        """Check a single page for forms"""
        self.visited_urls.add(url)
        forms = []
        
        try:
            # Try JavaScript rendering first for SPAs
            if use_js_render and PLAYWRIGHT_AVAILABLE:
                html = await self._get_rendered_html(url)
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    for form_tag in soup.find_all('form'):
                        detected = self._parse_form(form_tag, url)
                        if detected:
                            forms.append(detected)
                    
                    # Also check for JS forms
                    js_forms = self._detect_js_forms(html, url)
                    forms.extend(js_forms)
                    return forms
            
            # Fallback to regular HTTP request
            async with self.session.get(url, allow_redirects=True, ssl=False) as response:
                if response.status != 200:
                    return forms
                
                content_type = response.headers.get('content-type', '')
                if 'text/html' not in content_type:
                    return forms
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Check if it's a SPA (no forms in HTML but has Vue/React/Angular)
                is_spa = self._detect_spa(html)
                if is_spa and PLAYWRIGHT_AVAILABLE:
                    logger.info(f"SPA detected at {url}, using JS rendering...")
                    rendered_html = await self._get_rendered_html(url)
                    if rendered_html:
                        soup = BeautifulSoup(rendered_html, 'html.parser')
                        logger.info(f"Playwright rendered {len(rendered_html)} bytes, found {len(soup.find_all('form'))} forms")
                    else:
                        logger.warning(f"Playwright rendering returned None for {url}")
                
                # Find all forms
                for form_tag in soup.find_all('form'):
                    detected = self._parse_form(form_tag, url)
                    if detected:
                        logger.info(f"Found {detected.form_type} form: {detected.action} with {len(detected.fields)} fields")
                        forms.append(detected)
                
                # Also look for JavaScript-based forms (React, Vue, Angular)
                js_forms = self._detect_js_forms(html, url)
                forms.extend(js_forms)
                
        except Exception as e:
            logger.error(f"Error parsing {url}: {e}")
        
        return forms
    
    # Framework-specific form patterns
    FRAMEWORK_FORM_PATTERNS = {
        # PHP Frameworks
        'laravel': {
            'csrf_fields': ['_token', 'csrf_token'],
            'form_indicators': [r'@csrf', r'csrf_field\(\)', r'laravel_session'],
            'login_paths': ['/login', '/admin/login', '/nova/login', '/filament/login'],
            'register_paths': ['/register'],
        },
        'symfony': {
            'csrf_fields': ['_csrf_token', '_token'],
            'form_indicators': [r'symfony', r'form\[_token\]'],
            'login_paths': ['/login', '/admin/login', '/login_check'],
            'register_paths': ['/register', '/registration'],
        },
        'codeigniter': {
            'csrf_fields': ['csrf_token_name', 'ci_csrf_token'],
            'form_indicators': [r'csrf_hash', r'csrf_cookie_name'],
            'login_paths': ['/login', '/auth/login', '/user/login'],
        },
        'wordpress': {
            'csrf_fields': ['_wpnonce', 'wp-submit'],
            'form_indicators': [r'wp-login\.php', r'wordpress', r'wp-content'],
            'login_paths': ['/wp-login.php', '/wp-admin/', '/login/'],
        },
        'drupal': {
            'csrf_fields': ['form_token', 'form_build_id', 'form_id'],
            'form_indicators': [r'drupal', r'form_token'],
            'login_paths': ['/user/login', '/user', '/admin'],
        },
        'joomla': {
            'csrf_fields': ['jform', 'task', 'return'],
            'form_indicators': [r'joomla', r'com_users'],
            'login_paths': ['/administrator/', '/index.php/component/users/'],
        },
        # Python Frameworks
        'django': {
            'csrf_fields': ['csrfmiddlewaretoken'],
            'form_indicators': [r'csrfmiddlewaretoken', r'django'],
            'login_paths': ['/admin/login/', '/accounts/login/', '/login/'],
            'register_paths': ['/accounts/signup/', '/register/'],
        },
        'flask': {
            'csrf_fields': ['csrf_token', 'g-csrf-token'],
            'form_indicators': [r'flask', r'wtforms', r'csrf_token'],
            'login_paths': ['/login', '/auth/login', '/user/login'],
        },
        'fastapi': {
            'csrf_fields': ['csrf_token'],
            'form_indicators': [r'fastapi', r'starlette'],
            'login_paths': ['/api/login', '/auth/login', '/token'],
        },
        # Java Frameworks
        'spring': {
            'csrf_fields': ['_csrf', 'X-CSRF-TOKEN'],
            'form_indicators': [r'spring', r'_csrf\.token', r'thymeleaf'],
            'login_paths': ['/login', '/j_spring_security_check', '/perform_login'],
            'register_paths': ['/register', '/signup'],
        },
        'struts': {
            'csrf_fields': ['struts.token', 'token'],
            'form_indicators': [r'struts', r's:form', r's:token'],
            'login_paths': ['/login.action', '/j_security_check'],
        },
        # JavaScript Frameworks (frontend)
        'vue': {
            'csrf_fields': ['_token', 'csrf-token'],
            'form_indicators': [r'v-model', r'vue', r'@submit', r'v-on:submit'],
            'spa_markers': [r'<div id="app"', r'vue\.js', r'vue\.min\.js', r'__VUE__'],
        },
        'react': {
            'csrf_fields': ['csrf_token', '_csrf'],
            'form_indicators': [r'react', r'onChange=', r'onSubmit='],
            'spa_markers': [r'<div id="root"', r'react\.', r'data-reactroot', r'__REACT_DEVTOOLS__'],
        },
        'angular': {
            'csrf_fields': ['XSRF-TOKEN', 'X-XSRF-TOKEN'],
            'form_indicators': [r'ng-model', r'formControlName', r'\(ngSubmit\)'],
            'spa_markers': [r'<app-root', r'ng-app=', r'angular\.', r'ng-version'],
        },
        'svelte': {
            'csrf_fields': ['csrf_token'],
            'form_indicators': [r'svelte', r'on:submit'],
            'spa_markers': [r'__svelte', r'svelte\.'],
        },
        # Node.js Backend Frameworks
        'express': {
            'csrf_fields': ['_csrf', 'csrf'],
            'form_indicators': [r'express', r'csurf'],
            'login_paths': ['/login', '/auth/login', '/api/login', '/api/auth/login'],
        },
        'nestjs': {
            'csrf_fields': ['csrf_token', '_csrf'],
            'form_indicators': [r'nestjs', r'@nestjs'],
            'login_paths': ['/auth/login', '/api/auth/login', '/api/v1/auth/login'],
        },
        'nextjs': {
            'csrf_fields': ['csrf_token'],
            'form_indicators': [r'__NEXT_DATA__', r'next\.js', r'_next'],
            'spa_markers': [r'__NEXT_DATA__', r'/_next/'],
            'login_paths': ['/login', '/auth/signin', '/api/auth/signin'],
        },
        'nuxtjs': {
            'csrf_fields': ['csrf_token'],
            'form_indicators': [r'__NUXT__', r'nuxt\.js', r'_nuxt'],
            'spa_markers': [r'__NUXT__', r'/_nuxt/'],
            'login_paths': ['/login', '/auth/login'],
        },
        # Ruby
        'rails': {
            'csrf_fields': ['authenticity_token'],
            'form_indicators': [r'authenticity_token', r'rails', r'ruby'],
            'login_paths': ['/users/sign_in', '/login', '/sessions/new'],
            'register_paths': ['/users/sign_up', '/register'],
        },
        # .NET
        'aspnet': {
            'csrf_fields': ['__RequestVerificationToken', 'AntiForgeryToken'],
            'form_indicators': [r'__VIEWSTATE', r'__EVENTVALIDATION', r'aspnet'],
            'login_paths': ['/Account/Login', '/login', '/Identity/Account/Login'],
            'register_paths': ['/Account/Register', '/Identity/Account/Register'],
        },
        'aspnet_core': {
            'csrf_fields': ['__RequestVerificationToken', 'RequestVerificationToken'],
            'form_indicators': [r'asp-for=', r'asp-action=', r'asp-controller='],
            'login_paths': ['/Identity/Account/Login', '/Account/Login'],
        },
    }
    
    def _detect_spa(self, html: str) -> bool:
        """
        Detect if the page needs JavaScript rendering.
        More aggressive detection - if SPA indicators present and no forms, use Playwright.
        """
        html_lower = html.lower()
        
        # Count forms in raw HTML
        form_count = html_lower.count('<form')
        
        # Framework-specific SPA indicators
        spa_indicators = [
            # Vue.js - more flexible patterns
            r'<div[^>]*id="app"[^>]*>\s*</div>',  # Empty app div
            r'<div[^>]*id="app"[^>]*>[\s\n]*</div>',  # With newlines
            r'/vue/', r'vue\.js', r'vue\.min\.js', r'vue@', r'__VUE__',
            # React
            r'<div[^>]*id="root"[^>]*>\s*</div>',
            r'react\.js', r'react\.min\.js', r'react-dom', r'data-reactroot',
            # Angular
            r'<app-root[^>]*>', r'ng-app=', r'ng-version=', r'angular\.js',
            # Svelte / Next / Nuxt
            r'__svelte', r'__NEXT_DATA__', r'__NUXT__',
            # Generic bundled SPA
            r'/static/vue/', r'/static/react/', r'/static/angular/',
            r'window\.__INITIAL_STATE__', r'window\.__PRELOADED_STATE__',
        ]
        
        # Check framework indicators
        for pattern in spa_indicators:
            if re.search(pattern, html, re.IGNORECASE):
                if form_count < 1:
                    logger.info(f"SPA detected (pattern: {pattern[:30]}..., no forms)")
                    return True
                # Empty forms = SPA
                if re.search(r'<form[^>]*>\s*</form>', html, re.IGNORECASE):
                    return True
        
        # NEW: Auth keywords but no form = probably SPA login
        auth_keywords = ['login', 'signin', 'password', 'contraseña', 'iniciar sesión', 
                        'autenticar', 'credentials', 'authenticate']
        has_auth_keywords = sum(1 for kw in auth_keywords if kw in html_lower) >= 2
        
        if has_auth_keywords and form_count < 1:
            logger.info("Auth keywords found but no forms - likely SPA, will use Playwright")
            return True
        
        # NEW: Has JS bundle files but no forms
        has_js_bundle = bool(re.search(r'\.(bundle|chunk|main)\.js', html_lower))
        if has_js_bundle and form_count < 1:
            return True
        
        return False
    
    async def _get_rendered_html(self, url: str) -> Optional[str]:
        """Get JavaScript-rendered HTML using Playwright"""
        if not PLAYWRIGHT_AVAILABLE:
            return None
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    ignore_https_errors=True,
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                page = await context.new_page()
                
                # Navigate and wait for content
                await page.goto(url, wait_until='networkidle', timeout=15000)
                
                # Wait for forms to appear
                try:
                    await page.wait_for_selector('form, input[type="password"], input[type="email"]', timeout=5000)
                except:
                    pass  # No forms found, that's OK
                
                # Get rendered HTML
                html = await page.content()
                
                await browser.close()
                return html
                
        except Exception as e:
            logger.debug(f"Playwright rendering failed for {url}: {e}")
            return None
    
    def _parse_form(self, form_tag, page_url: str) -> Optional[DetectedForm]:
        """Parse a form tag and extract all relevant information"""
        
        # Get form attributes
        action = form_tag.get('action', '')
        if not action:
            action = page_url
        else:
            action = urljoin(page_url, action)
        
        method = form_tag.get('method', 'GET').upper()
        enctype = form_tag.get('enctype')
        
        # Parse fields
        fields = []
        for input_tag in form_tag.find_all(['input', 'textarea', 'select']):
            field = self._parse_field(input_tag)
            if field:
                fields.append(field)
        
        if not fields:
            return None
        
        # Detect form type
        form_type = self._identify_form_type(form_tag, fields, page_url)
        
        # Detect CSRF
        has_csrf, csrf_field = self._detect_csrf(fields)
        
        # Detect CAPTCHA
        has_captcha, captcha_type = self._detect_captcha(form_tag)
        
        # Detect honeypot
        has_honeypot = self._detect_honeypot(form_tag, fields)
        
        # Get submit button text
        submit_text = self._get_submit_text(form_tag)
        
        return DetectedForm(
            url=page_url,
            action=action,
            method=method,
            form_type=form_type,
            fields=fields,
            has_csrf=has_csrf,
            csrf_field=csrf_field,
            has_captcha=has_captcha,
            captcha_type=captcha_type,
            has_honeypot=has_honeypot,
            submit_button_text=submit_text,
            enctype=enctype
        )
    
    def _parse_field(self, tag) -> Optional[FormField]:
        """Parse an input/textarea/select tag into a FormField"""
        field_type = tag.get('type', 'text')
        if tag.name == 'textarea':
            field_type = 'textarea'
        elif tag.name == 'select':
            field_type = 'select'
        
        # Skip submit buttons, etc.
        if field_type in ['submit', 'button', 'image', 'reset']:
            return None
        
        # Get name - for SPAs that use v-model/ng-model, try id or generate from type
        name = tag.get('name')
        if not name:
            # Try to get name from id (common in SPAs)
            name = tag.get('id')
        if not name:
            # Try placeholder as hint
            placeholder = tag.get('placeholder', '')
            if placeholder:
                name = placeholder.lower().replace(' ', '_')[:30]
        if not name:
            # Use type-based name for password/email (important for auth testing)
            if field_type == 'password':
                name = 'password'
            elif field_type == 'email':
                name = 'email'
            elif tag.get('autocomplete'):
                name = tag.get('autocomplete')
            else:
                # Skip truly anonymous fields
                return None
        
        return FormField(
            name=name,
            type=field_type,
            id=tag.get('id'),
            placeholder=tag.get('placeholder'),
            required=tag.has_attr('required'),
            pattern=tag.get('pattern'),
            autocomplete=tag.get('autocomplete'),
            value=tag.get('value')
        )
    
    def _identify_form_type(self, form_tag, fields: List[FormField], url: str) -> str:
        """
        Identify form type using SIMPLE logic:
        - Has password field + any other input = login (or register if 2+ passwords)
        - No complex field name matching needed
        """
        
        form_text = str(form_tag).lower()
        url_lower = url.lower()
        field_names = [f.name.lower() for f in fields]
        field_types = [f.type for f in fields]
        
        # Detect password fields broadly
        has_password_field = (
            'password' in field_types or
            any('password' in n or 'clave' in n or 'contrase' in n or 'pwd' in n for n in field_names) or
            any((getattr(f, 'autocomplete', '') or '').lower() in ['current-password', 'new-password'] for f in fields)
        )
        
        # Count password-like fields
        password_count = sum(1 for f in fields if 
            f.type == 'password' or 
            'password' in f.name.lower() or 
            'clave' in f.name.lower() or
            (getattr(f, 'autocomplete', '') or '').lower() in ['current-password', 'new-password']
        )
        
        # Has any text/email input field (potential username/credential field)
        has_text_input = any(t in ['text', 'email', 'tel', 'number'] for t in field_types)
        
        # Get form action for more precise matching
        form_action = (form_tag.get('action') or '').lower()
        
        # SIMPLE LOGIC: password + text input = authentication form
        if has_password_field and has_text_input:
            # Check URL and form action for login patterns FIRST (more specific)
            for pattern in self.LOGIN_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_action):
                    return 'login'
            
            # Check URL and form action for register patterns
            for pattern in self.REGISTER_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_action):
                    return 'register'
            
            # 2+ password fields = likely registration (password + confirm)
            if password_count >= 2:
                return 'register'
            
            # Default: single password = login
            return 'login'
        
        # Password reset: has text/email but NO password
        if has_text_input and not has_password_field:
            for pattern in self.PASSWORD_RESET_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_text):
                    return 'password_reset'
        
        # Check for search
        for pattern in self.SEARCH_PATTERNS:
            if re.search(pattern, url_lower) or re.search(pattern, form_text):
                return 'search'
        
        # Check for contact
        field_names = [f.name.lower() for f in fields]
        has_message = any('message' in n or 'mensaje' in n or 'textarea' in f.type 
                         for n, f in zip(field_names, fields))
        for pattern in self.CONTACT_PATTERNS:
            if (re.search(pattern, url_lower) or re.search(pattern, form_text)) and has_message:
                return 'contact'
        
        return 'other'
    
    def _detect_csrf(self, fields: List[FormField]) -> tuple:
        """Detect if form has CSRF protection"""
        for field in fields:
            if field.type == 'hidden':
                for pattern in self.CSRF_PATTERNS:
                    if re.search(pattern, field.name.lower()):
                        return True, field.name
        return False, None
    
    def _detect_captcha(self, form_tag) -> tuple:
        """Detect if form has CAPTCHA"""
        form_html = str(form_tag).lower()
        
        # Also check parent and sibling elements
        parent = form_tag.parent
        if parent:
            form_html += str(parent).lower()
        
        for captcha_type, patterns in self.CAPTCHA_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, form_html):
                    return True, captcha_type
        
        return False, None
    
    def _detect_honeypot(self, form_tag, fields: List[FormField]) -> bool:
        """Detect honeypot fields (anti-bot traps)"""
        for field in fields:
            if field.type == 'hidden':
                for pattern in self.HONEYPOT_PATTERNS:
                    if re.search(pattern, field.name.lower()):
                        return True
        
        # Check for hidden fields with suspicious styles
        form_html = str(form_tag).lower()
        if 'display:none' in form_html or 'visibility:hidden' in form_html:
            for pattern in self.HONEYPOT_PATTERNS:
                if re.search(pattern, form_html):
                    return True
        
        return False
    
    def _get_submit_text(self, form_tag) -> Optional[str]:
        """Get the text of the submit button"""
        # Check for input[type=submit]
        submit = form_tag.find('input', {'type': 'submit'})
        if submit:
            return submit.get('value')
        
        # Check for button[type=submit]
        button = form_tag.find('button', {'type': 'submit'})
        if button:
            return button.get_text(strip=True)
        
        # Check for any button
        button = form_tag.find('button')
        if button:
            return button.get_text(strip=True)
        
        return None
    
    def _detect_js_forms(self, html: str, url: str) -> List[DetectedForm]:
        """
        Detect forms that might be rendered by JavaScript frameworks.
        Also detects standalone inputs (password + text) not inside <form> tags.
        """
        forms = []
        html_lower = html.lower()
        soup = BeautifulSoup(html, 'html.parser')
        
        # 1. Detect API endpoints in JavaScript code
        js_auth_patterns = [
            r'api/auth/login', r'api/login', r'api/signin',
            r'/auth/token', r'api/register', r'api/signup',
        ]
        
        for pattern in js_auth_patterns:
            if re.search(pattern, html_lower):
                form_type = 'register' if 'register' in pattern or 'signup' in pattern else 'login'
                forms.append(DetectedForm(
                    url=url,
                    action=urljoin(self.base_url, pattern.replace(r'\\', '')),
                    method='POST',
                    form_type=form_type,
                    fields=[
                        FormField(name='email', type='email'),
                        FormField(name='password', type='password')
                    ],
                    has_csrf=False,
                    has_captcha=False,
                    submit_button_text='Submit (JS API detected)'
                ))
        
        # 2. NEW: Detect standalone inputs NOT inside forms (common in SPAs)
        all_inputs = soup.find_all('input')
        forms_in_page = soup.find_all('form')
        
        # Get inputs that are NOT inside any form
        orphan_inputs = []
        for inp in all_inputs:
            # Check if this input is inside a form
            parent_form = inp.find_parent('form')
            if parent_form is None:
                orphan_inputs.append(inp)
        
        if orphan_inputs:
            # Analyze orphan inputs
            password_inputs = [i for i in orphan_inputs 
                              if i.get('type') == 'password' 
                              or 'password' in (i.get('name') or '').lower()
                              or 'clave' in (i.get('name') or '').lower()]
            
            text_inputs = [i for i in orphan_inputs 
                          if i.get('type') in ['text', 'email', 'tel']]
            
            # If we have password + text inputs outside forms = SPA login
            if password_inputs and text_inputs:
                logger.info(f"Detected {len(password_inputs)} password + {len(text_inputs)} text orphan inputs - SPA auth form")
                
                # Build field list from actual inputs
                fields = []
                for inp in text_inputs[:1]:  # First text input
                    fields.append(FormField(
                        name=inp.get('name') or inp.get('id') or 'username',
                        type=inp.get('type', 'text'),
                        placeholder=inp.get('placeholder')
                    ))
                for inp in password_inputs[:2]:  # Up to 2 password fields
                    fields.append(FormField(
                        name=inp.get('name') or inp.get('id') or 'password',
                        type='password',
                        placeholder=inp.get('placeholder')
                    ))
                
                form_type = 'register' if len(password_inputs) >= 2 else 'login'
                
                forms.append(DetectedForm(
                    url=url,
                    action=url,  # SPA - submit to same URL
                    method='POST',
                    form_type=form_type,
                    fields=fields,
                    has_csrf=False,
                    has_captcha=False,
                    submit_button_text='Submit (SPA detected)'
                ))
        
        return forms
    
    def get_summary(self) -> Dict:
        """Get a summary of detected forms"""
        summary = {
            'total_forms': len(self.discovered_forms),
            'by_type': {},
            'security_features': {
                'with_csrf': 0,
                'with_captcha': 0,
                'with_honeypot': 0
            },
            'testable_forms': []
        }
        
        for form in self.discovered_forms:
            # Count by type
            summary['by_type'][form.form_type] = summary['by_type'].get(form.form_type, 0) + 1
            
            # Count security features
            if form.has_csrf:
                summary['security_features']['with_csrf'] += 1
            if form.has_captcha:
                summary['security_features']['with_captcha'] += 1
            if form.has_honeypot:
                summary['security_features']['with_honeypot'] += 1
            
            # Forms that can be tested (no captcha)
            if not form.has_captcha and form.form_type in ['login', 'register', 'password_reset']:
                summary['testable_forms'].append({
                    'type': form.form_type,
                    'action': form.action,
                    'method': form.method,
                    'fields': len(form.fields),
                    'has_csrf': form.has_csrf
                })
        
        return summary


async def detect_forms(url: str) -> Dict:
    """
    Main entry point for form detection
    Returns forms and summary for AI analysis
    """
    async with FormDetector(url) as detector:
        forms = await detector.detect_all()
        summary = detector.get_summary()
        
        return {
            'forms': [f.to_dict() for f in forms],
            'summary': summary
        }


# Synchronous wrapper for Celery tasks
def detect_forms_sync(url: str) -> Dict:
    """Synchronous wrapper for use in Celery tasks"""
    return asyncio.run(detect_forms(url))


if __name__ == '__main__':
    # Test the detector
    import sys
    
    test_url = sys.argv[1] if len(sys.argv) > 1 else 'https://testproveedores.cajamag.com.co'
    
    result = asyncio.run(detect_forms(test_url))
    print(json.dumps(result, indent=2, ensure_ascii=False))
