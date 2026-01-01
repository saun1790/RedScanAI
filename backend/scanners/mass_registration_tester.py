#!/usr/bin/env python3
"""
Automated Mass Registration Tester
Detecta formularios de registro y prueba automáticamente si hay rate limiting
"""

import asyncio
import aiohttp
from bs4 import BeautifulSoup
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from urllib.parse import urljoin

from .smart_form_filler import SmartFormFiller

logger = logging.getLogger(__name__)


@dataclass
class RegistrationResult:
    """Resultado de un intento de registro"""
    attempt: int
    email: str
    success: bool
    status_code: int
    response_time: float
    error: Optional[str] = None
    final_url: str = ''


@dataclass 
class MassRegistrationTestResult:
    """Resultado del test de registro masivo"""
    url: str
    form_action: str
    total_attempts: int
    successful: int
    failed: int
    rate_limited: int
    total_time: float
    avg_response_time: float
    vulnerability_found: bool
    severity: str
    details: List[RegistrationResult] = field(default_factory=list)
    form_analysis: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            'url': self.url,
            'form_action': self.form_action,
            'total_attempts': self.total_attempts,
            'successful': self.successful,
            'failed': self.failed,
            'rate_limited': self.rate_limited,
            'total_time': f'{self.total_time:.2f}s',
            'avg_response_time': f'{self.avg_response_time:.2f}s',
            'vulnerability_found': self.vulnerability_found,
            'severity': self.severity,
            'form_analysis': self.form_analysis,
            'details': [
                {
                    'attempt': r.attempt,
                    'email': r.email,
                    'success': r.success,
                    'status': r.status_code,
                    'time': f'{r.response_time:.2f}s'
                } for r in self.details
            ]
        }


class MassRegistrationTester:
    """
    Tester automático de registro masivo
    Detecta formularios, genera datos y prueba rate limiting
    """
    
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.register_paths = [
            '/register', '/signup', '/sign-up', '/registro', '/registrarse',
            '/create-account', '/join', '/auth/register', '/user/register',
            '/account/register', '/users/register'
        ]
    
    async def find_registration_form(self) -> Optional[Dict]:
        """
        Busca y analiza el formulario de registro
        
        Returns:
            Información del formulario o None si no se encuentra
        """
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            # Probar cada path de registro
            for path in self.register_paths:
                url = f'{self.base_url}{path}'
                try:
                    async with session.get(url) as resp:
                        if resp.status == 200:
                            html = await resp.text()
                            form_info = self._parse_registration_form(html, url)
                            if form_info:
                                logger.info(f"Formulario de registro encontrado en {url}")
                                return form_info
                except Exception as e:
                    logger.debug(f"Error probando {url}: {e}")
                    continue
        
        return None
    
    def _parse_registration_form(self, html: str, url: str) -> Optional[Dict]:
        """Parsea el HTML y extrae información del formulario"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Buscar formularios
        forms = soup.find_all('form')
        
        for form in forms:
            # Verificar si es formulario de registro
            action = form.get('action', url)
            method = form.get('method', 'POST').upper()
            
            # Solo nos interesan POST
            if method != 'POST':
                continue
            
            # Extraer campos
            fields = []
            inputs = form.find_all(['input', 'select', 'textarea'])
            
            has_password = False
            has_email = False
            
            for inp in inputs:
                field_info = {
                    'name': inp.get('name', ''),
                    'type': inp.get('type', inp.name),
                    'value': inp.get('value', ''),
                    'required': inp.has_attr('required'),
                    'options': []
                }
                
                # Si es select, obtener opciones
                if inp.name == 'select':
                    options = inp.find_all('option')
                    field_info['options'] = [
                        {'value': opt.get('value', ''), 'text': opt.get_text(strip=True)}
                        for opt in options if opt.get('value')
                    ]
                
                if field_info['name']:
                    fields.append(field_info)
                    
                    # Verificar campos clave
                    name_lower = field_info['name'].lower()
                    if 'password' in name_lower:
                        has_password = True
                    if 'email' in name_lower or field_info['type'] == 'email':
                        has_email = True
            
            # Debe tener al menos email y password para ser registro
            if has_email and has_password and len(fields) >= 3:
                # Resolver action URL
                if action and not action.startswith('http'):
                    action = urljoin(url, action)
                
                return {
                    'url': url,
                    'action': action or url,
                    'method': method,
                    'fields': fields,
                    'csrf_field': self._find_csrf_field(fields)
                }
        
        return None
    
    def _find_csrf_field(self, fields: List[Dict]) -> Optional[str]:
        """Encuentra el campo CSRF token"""
        csrf_names = ['_token', 'csrf', 'csrf_token', '_csrf', 'csrfmiddlewaretoken']
        for field in fields:
            if field['name'].lower() in csrf_names:
                return field['name']
        return None
    
    async def _get_fresh_csrf(self, session: aiohttp.ClientSession, 
                              url: str, csrf_field: str) -> Optional[str]:
        """Obtiene un CSRF token fresco"""
        try:
            async with session.get(url) as resp:
                html = await resp.text()
                soup = BeautifulSoup(html, 'html.parser')
                csrf_input = soup.find('input', {'name': csrf_field})
                if csrf_input:
                    return csrf_input.get('value')
        except Exception as e:
            logger.error(f"Error obteniendo CSRF: {e}")
        return None
    
    async def _attempt_registration(self, session: aiohttp.ClientSession,
                                    form_info: Dict, attempt: int) -> RegistrationResult:
        """Intenta un registro individual"""
        # Generar datos únicos para este intento
        filler = SmartFormFiller()
        
        # Obtener CSRF fresco
        csrf_token = None
        if form_info.get('csrf_field'):
            csrf_token = await self._get_fresh_csrf(
                session, form_info['url'], form_info['csrf_field']
            )
        
        # Generar datos del formulario
        form_data = filler.fill_form(form_info['fields'], csrf_token)
        email = form_data.get('email', f'test_{attempt}@test.com')
        
        start = time.time()
        
        try:
            async with session.post(
                form_info['action'], 
                data=form_data, 
                allow_redirects=True
            ) as resp:
                elapsed = time.time() - start
                final_url = str(resp.url)
                status = resp.status
                body = await resp.text()
                
                # Detectar rate limiting primero
                if status == 429 or 'too many' in body.lower() or 'rate limit' in body.lower():
                    return RegistrationResult(
                        attempt=attempt,
                        email=email,
                        success=False,
                        status_code=429,
                        response_time=elapsed,
                        error='Rate limited',
                        final_url=final_url
                    )
                
                # Verificar si podemos acceder a área autenticada
                success = await self._verify_authenticated(session, form_info['url'])
                
                return RegistrationResult(
                    attempt=attempt,
                    email=email,
                    success=success,
                    status_code=status,
                    response_time=elapsed,
                    final_url=final_url
                )
                
        except Exception as e:
            elapsed = time.time() - start
            return RegistrationResult(
                attempt=attempt,
                email=email,
                success=False,
                status_code=0,
                response_time=elapsed,
                error=str(e)
            )
    
    async def _verify_authenticated(self, session: aiohttp.ClientSession, 
                                     base_url: str) -> bool:
        """Verifica si la sesión está autenticada intentando acceder a /home"""
        # Extraer base URL
        from urllib.parse import urlparse
        parsed = urlparse(base_url)
        home_url = f"{parsed.scheme}://{parsed.netloc}/home"
        
        try:
            async with session.get(home_url, allow_redirects=True) as resp:
                final_url = str(resp.url).lower()
                # Si termina en /home o área autenticada, está logueado
                if 'home' in final_url or 'dashboard' in final_url:
                    return True
                # Si redirige a login, no está autenticado
                if 'login' in final_url or 'signin' in final_url:
                    return False
                # Si no redirige, probablemente está autenticado
                if resp.status == 200 and 'login' not in final_url:
                    body = await resp.text()
                    if 'logout' in body.lower():
                        return True
        except:
            pass
        return False
    
    async def test_mass_registration(self, attempts: int = 5, 
                                     parallel: bool = False) -> MassRegistrationTestResult:
        """
        Ejecuta el test de registro masivo
        
        Args:
            attempts: Número de intentos de registro
            parallel: Si ejecutar en paralelo (más agresivo)
        
        Returns:
            Resultado completo del test
        """
        # Primero encontrar el formulario
        form_info = await self.find_registration_form()
        
        if not form_info:
            logger.warning(f"No se encontró formulario de registro en {self.base_url}")
            return MassRegistrationTestResult(
                url=self.base_url,
                form_action='',
                total_attempts=0,
                successful=0,
                failed=0,
                rate_limited=0,
                total_time=0,
                avg_response_time=0,
                vulnerability_found=False,
                severity='info',
                form_analysis={'error': 'No registration form found'}
            )
        
        # Analizar el formulario
        filler = SmartFormFiller()
        form_analysis = filler.analyze_form(form_info['fields'])
        
        logger.info(f"Probando registro masivo en {form_info['action']}")
        logger.info(f"Campos detectados: {form_analysis['field_types']}")
        
        # Ejecutar intentos
        connector = aiohttp.TCPConnector(ssl=False)
        jar = aiohttp.CookieJar(unsafe=True)
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        
        results: List[RegistrationResult] = []
        start_time = time.time()
        
        if parallel:
            # Ejecutar en paralelo (cada intento con su propia sesión)
            async def single_attempt(attempt_num):
                async with aiohttp.ClientSession(
                    connector=aiohttp.TCPConnector(ssl=False),
                    cookie_jar=aiohttp.CookieJar(unsafe=True),
                    timeout=timeout
                ) as session:
                    return await self._attempt_registration(session, form_info, attempt_num)
            
            tasks = [single_attempt(i) for i in range(1, attempts + 1)]
            results = await asyncio.gather(*tasks)
        else:
            # Ejecutar secuencialmente
            for i in range(1, attempts + 1):
                async with aiohttp.ClientSession(
                    connector=aiohttp.TCPConnector(ssl=False),
                    cookie_jar=aiohttp.CookieJar(unsafe=True),
                    timeout=timeout
                ) as session:
                    result = await self._attempt_registration(session, form_info, i)
                    results.append(result)
                    logger.info(f"Intento {i}/{attempts}: {'✅' if result.success else '❌'}")
                    await asyncio.sleep(0.1)  # Pequeña pausa
        
        total_time = time.time() - start_time
        
        # Calcular estadísticas
        successful = sum(1 for r in results if r.success)
        rate_limited = sum(1 for r in results if r.status_code == 429)
        failed = len(results) - successful - rate_limited
        avg_time = sum(r.response_time for r in results) / len(results) if results else 0
        
        # Determinar vulnerabilidad
        vulnerability_found = False
        severity = 'info'
        
        if successful >= attempts * 0.8:  # 80% o más exitosos
            vulnerability_found = True
            severity = 'critical' if parallel else 'high'
        elif successful >= attempts * 0.5:  # 50% o más
            vulnerability_found = True
            severity = 'medium'
        elif rate_limited > 0:
            # Tiene rate limiting
            severity = 'info'
        
        return MassRegistrationTestResult(
            url=form_info['url'],
            form_action=form_info['action'],
            total_attempts=attempts,
            successful=successful,
            failed=failed,
            rate_limited=rate_limited,
            total_time=total_time,
            avg_response_time=avg_time,
            vulnerability_found=vulnerability_found,
            severity=severity,
            details=results,
            form_analysis=form_analysis
        )


async def test_registration_rate_limit(url: str, attempts: int = 5, 
                                       parallel: bool = False) -> Dict:
    """
    Función de conveniencia para probar rate limiting en registro
    
    Args:
        url: URL base del sitio
        attempts: Número de intentos
        parallel: Si ejecutar en paralelo
    
    Returns:
        Resultado del test como diccionario
    """
    tester = MassRegistrationTester(url)
    result = await tester.test_mass_registration(attempts, parallel)
    return result.to_dict()


# Para uso directo desde línea de comandos
if __name__ == '__main__':
    import sys
    
    async def main():
        if len(sys.argv) < 2:
            print("Uso: python mass_registration_tester.py <url> [attempts] [--parallel]")
            return
        
        url = sys.argv[1]
        attempts = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 5
        parallel = '--parallel' in sys.argv
        
        print(f"\n{'='*60}")
        print(f"  TEST DE REGISTRO MASIVO AUTOMÁTICO")
        print(f"{'='*60}")
        print(f"  URL: {url}")
        print(f"  Intentos: {attempts}")
        print(f"  Modo: {'Paralelo' if parallel else 'Secuencial'}")
        print(f"{'='*60}\n")
        
        result = await test_registration_rate_limit(url, attempts, parallel)
        
        print(f"\n{'='*60}")
        print(f"  RESULTADOS")
        print(f"{'='*60}")
        print(f"  Formulario: {result['form_action']}")
        print(f"  Exitosos: {result['successful']}/{result['total_attempts']}")
        print(f"  Rate Limited: {result['rate_limited']}")
        print(f"  Tiempo total: {result['total_time']}")
        print(f"  Tiempo promedio: {result['avg_response_time']}")
        print()
        
        if result['vulnerability_found']:
            print(f"  🚨 VULNERABILIDAD: {result['severity'].upper()}")
            print(f"     No hay rate limiting en registro")
        else:
            print(f"  ✅ PROTEGIDO: Tiene rate limiting o validación")
        
        print(f"{'='*60}\n")
    
    asyncio.run(main())
