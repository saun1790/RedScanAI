"""
Form Detector - Intelligent Form and Endpoint Discovery
Detects login, registration, search, and other interactive forms
Parses fields, actions, methods, and security features (CSRF, CAPTCHA)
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
    
    # CSRF token field patterns
    CSRF_PATTERNS = [
        r'csrf', r'_token', r'authenticity_token', r'xsrf',
        r'__requestverificationtoken', r'antiforgery'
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
    
    async def detect_all(self, max_pages: int = 20) -> List[DetectedForm]:
        """
        Main method: crawl site and detect all forms
        """
        logger.info(f"Starting form detection on {self.base_url}")
        
        # Start with common auth endpoints
        urls_to_check = [
            self.base_url,
            urljoin(self.base_url, '/login'),
            urljoin(self.base_url, '/signin'),
            urljoin(self.base_url, '/register'),
            urljoin(self.base_url, '/signup'),
            urljoin(self.base_url, '/auth/login'),
            urljoin(self.base_url, '/auth/register'),
            urljoin(self.base_url, '/user/login'),
            urljoin(self.base_url, '/account/login'),
            urljoin(self.base_url, '/forgot-password'),
            urljoin(self.base_url, '/password/reset'),
            urljoin(self.base_url, '/contact'),
            urljoin(self.base_url, '/search'),
            urljoin(self.base_url, '/admin'),
            urljoin(self.base_url, '/admin/login'),
            urljoin(self.base_url, '/wp-login.php'),
            urljoin(self.base_url, '/wp-admin'),
        ]
        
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
    
    async def _check_page(self, url: str) -> List[DetectedForm]:
        """Check a single page for forms"""
        self.visited_urls.add(url)
        forms = []
        
        try:
            async with self.session.get(url, allow_redirects=True, ssl=False) as response:
                if response.status != 200:
                    return forms
                
                content_type = response.headers.get('content-type', '')
                if 'text/html' not in content_type:
                    return forms
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all forms
                for form_tag in soup.find_all('form'):
                    detected = self._parse_form(form_tag, url)
                    if detected:
                        forms.append(detected)
                
                # Also look for JavaScript-based forms (React, Vue, Angular)
                js_forms = self._detect_js_forms(html, url)
                forms.extend(js_forms)
                
        except Exception as e:
            logger.debug(f"Error parsing {url}: {e}")
        
        return forms
    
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
        name = tag.get('name')
        if not name:
            return None
        
        field_type = tag.get('type', 'text')
        if tag.name == 'textarea':
            field_type = 'textarea'
        elif tag.name == 'select':
            field_type = 'select'
        
        # Skip hidden submit buttons, etc.
        if field_type in ['submit', 'button', 'image', 'reset']:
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
        """Identify what type of form this is based on context"""
        
        # Combine all text for pattern matching
        form_text = str(form_tag).lower()
        url_lower = url.lower()
        field_names = [f.name.lower() for f in fields]
        field_types = [f.type for f in fields]
        
        # Check for login forms
        has_password = 'password' in field_types
        has_email_or_user = any(n in field_names for n in ['email', 'user', 'username', 'login', 'usuario'])
        
        if has_password and has_email_or_user:
            # Distinguish login from registration
            password_fields = sum(1 for f in fields if f.type == 'password')
            
            if password_fields >= 2:
                return 'register'  # Has password confirmation
            
            # Check URL and text patterns
            for pattern in self.REGISTER_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_text):
                    return 'register'
            
            for pattern in self.LOGIN_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_text):
                    return 'login'
            
            # Default: single password = login
            return 'login' if password_fields == 1 else 'register'
        
        # Check for password reset
        if has_email_or_user and not has_password:
            for pattern in self.PASSWORD_RESET_PATTERNS:
                if re.search(pattern, url_lower) or re.search(pattern, form_text):
                    return 'password_reset'
        
        # Check for search
        for pattern in self.SEARCH_PATTERNS:
            if re.search(pattern, url_lower) or re.search(pattern, form_text):
                return 'search'
        
        # Check for contact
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
        """Detect forms that might be rendered by JavaScript frameworks"""
        forms = []
        html_lower = html.lower()
        
        # Detect Angular/React/Vue login patterns in JavaScript
        js_auth_patterns = [
            r'api/auth/login',
            r'api/login',
            r'api/signin',
            r'/auth/token',
            r'api/register',
            r'api/signup',
        ]
        
        for pattern in js_auth_patterns:
            if re.search(pattern, html_lower):
                # Infer form type from pattern
                if 'register' in pattern or 'signup' in pattern:
                    form_type = 'register'
                else:
                    form_type = 'login'
                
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
                    submit_button_text='Submit (JS detected)'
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
