"""
AI Active Analyzer - Intelligent Decision Making for Active Security Testing
Uses AI to decide which tests to run and analyze complex results
"""

import json
import asyncio
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
import aiohttp

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIActiveAnalyzer:
    """
    Uses AI to make intelligent decisions about security testing
    and analyze complex results that require contextual understanding
    """
    
    # Base system prompt (can be enhanced with tech-specific context)
    BASE_SYSTEM_PROMPT = """Eres un pentester experto analizando aplicaciones web.
Tu rol es:
1. Decidir qué tests de seguridad ejecutar basado en el contexto
2. Analizar resultados de tests automatizados
3. Identificar patrones de vulnerabilidad
4. Generar recomendaciones específicas

NO generes código. Solo proporciona:
- Decisiones claras sobre qué probar
- Análisis de resultados
- Clasificación de severidad
- Recomendaciones de remediación

Responde SIEMPRE en formato JSON válido."""

    def __init__(self, provider: str = 'openai', model: str = 'gpt-4o-mini', 
                 api_key: str = None, tech_stack: str = 'general'):
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.tech_stack = tech_stack
        self.session: Optional[aiohttp.ClientSession] = None
        self.system_prompt = self._build_system_prompt()
        
    def _build_system_prompt(self) -> str:
        """Build system prompt with tech-specific context if available"""
        try:
            from ai.prompt_manager import PromptManager
            pm = PromptManager(self.tech_stack)
            base_prompt = pm.get_base_prompt()
            
            # Combine base prompt with our active testing context
            return f"""{base_prompt}

--- ACTIVE TESTING CONTEXT ---
{self.BASE_SYSTEM_PROMPT}

Tecnología detectada: {self.tech_stack}
Enfócate en vulnerabilidades comunes de esta tecnología."""
        except Exception as e:
            logger.debug(f"Could not load tech-specific prompt: {e}")
            return self.BASE_SYSTEM_PROMPT
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()
    
    async def decide_tests(self, form_data: Dict, technologies: List[str] = None) -> Dict:
        """
        Ask AI to decide which tests to run based on form context
        """
        prompt = f"""Analiza este formulario web y decide qué tests de seguridad ejecutar:

**Formulario detectado:**
- Tipo: {form_data.get('form_type', 'unknown')}
- URL: {form_data.get('action', 'unknown')}
- Método: {form_data.get('method', 'POST')}
- Campos: {json.dumps([f.get('name') for f in form_data.get('fields', [])], ensure_ascii=False)}
- Tiene CSRF: {form_data.get('has_csrf', False)}
- Tiene CAPTCHA: {form_data.get('has_captcha', False)}

**Tecnologías detectadas:** {technologies or ['No detectadas']}

Responde en JSON con esta estructura:
{{
    "tests_to_run": [
        {{
            "test_name": "nombre_del_test",
            "priority": "high/medium/low",
            "reason": "por qué ejecutar este test",
            "parameters": {{}}
        }}
    ],
    "skip_tests": [
        {{
            "test_name": "nombre",
            "reason": "por qué saltarlo"
        }}
    ],
    "special_considerations": ["lista de cosas a tener en cuenta"]
}}

Tests disponibles:
- rate_limit: Prueba límites de peticiones
- user_enumeration: Detecta si revela usuarios existentes
- account_lockout: Prueba bloqueo de cuenta
- password_policy: Prueba política de contraseñas
- csrf_validation: Valida protección CSRF
- mass_registration: Prueba registro masivo
- sql_injection: Prueba inyección SQL
- xss: Prueba Cross-Site Scripting"""

        return await self._query_ai(prompt)
    
    async def analyze_results(self, test_results: List[Dict], context: Dict) -> Dict:
        """
        Ask AI to analyze test results and provide insights
        """
        # Prepare summary of results
        vuln_summary = []
        for result in test_results:
            if result.get('vulnerable'):
                vuln_summary.append({
                    'test': result.get('test_name'),
                    'severity': result.get('severity'),
                    'title': result.get('title'),
                    'evidence': result.get('evidence', {})
                })
        
        prompt = f"""Analiza estos resultados de tests de seguridad activos:

**Contexto:**
- URL objetivo: {context.get('url', 'unknown')}
- Tipo de formulario: {context.get('form_type', 'unknown')}
- Tecnologías: {context.get('technologies', [])}

**Vulnerabilidades encontradas ({len(vuln_summary)}):**
{json.dumps(vuln_summary, indent=2, ensure_ascii=False)}

**Todos los tests ejecutados ({len(test_results)}):**
{json.dumps([{'test': r.get('test_name'), 'vulnerable': r.get('vulnerable')} for r in test_results], ensure_ascii=False)}

Proporciona un análisis en JSON:
{{
    "risk_level": "critical/high/medium/low",
    "executive_summary": "Resumen ejecutivo de 2-3 oraciones",
    "attack_scenarios": [
        {{
            "scenario": "Descripción del escenario de ataque",
            "likelihood": "high/medium/low",
            "impact": "descripción del impacto"
        }}
    ],
    "prioritized_fixes": [
        {{
            "priority": 1,
            "vulnerability": "nombre",
            "fix": "cómo solucionarlo",
            "effort": "low/medium/high"
        }}
    ],
    "additional_tests_recommended": ["tests que deberían hacerse manualmente"],
    "positive_findings": ["aspectos positivos de seguridad encontrados"]
}}"""

        return await self._query_ai(prompt)
    
    async def generate_exploit_poc(self, vulnerability: Dict) -> Dict:
        """
        Ask AI to generate a proof-of-concept for a vulnerability
        """
        prompt = f"""Genera un Proof of Concept (PoC) para esta vulnerabilidad:

**Vulnerabilidad:**
- Tipo: {vulnerability.get('test_name')}
- Título: {vulnerability.get('title')}
- Severidad: {vulnerability.get('severity')}
- Evidencia: {json.dumps(vulnerability.get('evidence', {}), ensure_ascii=False)}

Responde en JSON:
{{
    "poc_description": "Descripción del PoC",
    "steps_to_reproduce": [
        "Paso 1",
        "Paso 2"
    ],
    "curl_command": "comando curl si aplica",
    "expected_result": "qué debería pasar",
    "mitigation": "cómo prevenir esto"
}}

IMPORTANTE: No generes nada que pueda causar daño real. Solo PoC educativo."""

        return await self._query_ai(prompt)
    
    async def suggest_payloads(self, form_data: Dict, test_type: str) -> Dict:
        """
        Ask AI to suggest specific payloads for testing
        """
        prompt = f"""Sugiere payloads de prueba para este formulario:

**Formulario:**
- Campos: {json.dumps([{'name': f.get('name'), 'type': f.get('type')} for f in form_data.get('fields', [])], ensure_ascii=False)}
- Tipo de test: {test_type}

Responde en JSON:
{{
    "payloads": [
        {{
            "field": "nombre_campo",
            "payload": "valor_a_probar",
            "purpose": "qué detectaría esto"
        }}
    ],
    "encoding_variations": ["variaciones de encoding a probar"],
    "bypass_techniques": ["técnicas para evadir filtros"]
}}

Solo payloads de detección, no destructivos."""

        return await self._query_ai(prompt)
    
    async def _query_ai(self, prompt: str) -> Dict:
        """Query the AI provider"""
        try:
            if self.provider == 'openai':
                return await self._query_openai(prompt)
            elif self.provider == 'anthropic':
                return await self._query_anthropic(prompt)
            elif self.provider == 'gemini':
                return await self._query_gemini(prompt)
            else:
                return {'error': f'Unknown provider: {self.provider}'}
        except Exception as e:
            logger.error(f"AI query error: {e}")
            return {'error': str(e)}
    
    async def _query_openai(self, prompt: str) -> Dict:
        """Query OpenAI API"""
        if not self.api_key:
            return {'error': 'OpenAI API key not provided'}
        
        try:
            async with self.session.post(
                'https://api.openai.com/v1/chat/completions',
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json'
                },
                json={
                    'model': self.model,
                    'messages': [
                        {'role': 'system', 'content': self.system_prompt},
                        {'role': 'user', 'content': prompt}
                    ],
                    'temperature': 0.3,
                    'response_format': {'type': 'json_object'}
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data['choices'][0]['message']['content']
                    return json.loads(content)
                else:
                    error = await response.text()
                    return {'error': f'OpenAI API error: {error}'}
        except json.JSONDecodeError as e:
            return {'error': f'Invalid JSON response: {e}'}
        except Exception as e:
            return {'error': str(e)}
    
    async def _query_anthropic(self, prompt: str) -> Dict:
        """Query Anthropic API"""
        if not self.api_key:
            return {'error': 'Anthropic API key not provided'}
        
        try:
            async with self.session.post(
                'https://api.anthropic.com/v1/messages',
                headers={
                    'x-api-key': self.api_key,
                    'Content-Type': 'application/json',
                    'anthropic-version': '2023-06-01'
                },
                json={
                    'model': self.model,
                    'max_tokens': 2000,
                    'system': self.system_prompt,
                    'messages': [
                        {'role': 'user', 'content': prompt}
                    ]
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data['content'][0]['text']
                    # Extract JSON from response
                    return self._extract_json(content)
                else:
                    error = await response.text()
                    return {'error': f'Anthropic API error: {error}'}
        except Exception as e:
            return {'error': str(e)}
    
    async def _query_gemini(self, prompt: str) -> Dict:
        """Query Google Gemini API"""
        if not self.api_key:
            return {'error': 'Gemini API key not provided'}
        
        try:
            async with self.session.post(
                f'https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent',
                params={'key': self.api_key},
                headers={'Content-Type': 'application/json'},
                json={
                    'contents': [
                        {'parts': [{'text': f"{self.system_prompt}\n\n{prompt}"}]}
                    ],
                    'generationConfig': {
                        'temperature': 0.3,
                        'responseMimeType': 'application/json'
                    }
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data['candidates'][0]['content']['parts'][0]['text']
                    return json.loads(content)
                else:
                    error = await response.text()
                    return {'error': f'Gemini API error: {error}'}
        except json.JSONDecodeError as e:
            return {'error': f'Invalid JSON response: {e}'}
        except Exception as e:
            return {'error': str(e)}
    
    def _extract_json(self, text: str) -> Dict:
        """Extract JSON from text that might have markdown"""
        import re
        
        # Try direct parse
        try:
            return json.loads(text)
        except:
            pass
        
        # Try to find JSON in markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass
        
        # Try to find any JSON object
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except:
                pass
        
        return {'error': 'Could not parse JSON from response', 'raw': text[:500]}


class ActiveIntelligenceScanner:
    """
    Orchestrates the full active intelligence scanning process:
    1. Detect forms
    2. Ask AI what to test
    3. Run tests
    4. Ask AI to analyze results
    """
    
    def __init__(self, url: str, ai_provider: str = 'openai', 
                 ai_model: str = 'gpt-4o-mini', api_key: str = None):
        self.url = url
        self.ai_provider = ai_provider
        self.ai_model = ai_model
        self.api_key = api_key
        self.results = {
            'forms_detected': [],
            'security_headers': {},
            'tests_run': [],
            'ai_decisions': [],
            'ai_analysis': None,
            'vulnerabilities': []
        }
    
    async def run_full_scan(self, technologies: List[str] = None) -> Dict:
        """Run the complete active intelligence scan"""
        from .form_detector import FormDetector
        from .auth_tester import AuthTester, FormConfig
        from .security_headers_scanner import SecurityHeadersScanner
        
        logger.info(f"Starting Active Intelligence Scan on {self.url}")
        
        # Step 0: Scan security headers
        logger.info("Step 0: Scanning security headers...")
        try:
            async with SecurityHeadersScanner() as headers_scanner:
                headers_results = await headers_scanner.scan(self.url)
                self.results['security_headers'] = headers_results
                
                # Add header vulnerabilities
                for finding in headers_results.get('findings', []):
                    if finding.get('severity') in ['critical', 'high', 'medium']:
                        self.results['vulnerabilities'].append({
                            'test_name': 'security_headers',
                            'vulnerable': True,
                            'severity': finding.get('severity'),
                            'title': f"Security Header Issue: {finding.get('header')}",
                            'description': finding.get('description'),
                            'evidence': {'header': finding.get('header'), 'value': finding.get('current_value')},
                            'recommendation': finding.get('recommendation')
                        })
                
                logger.info(f"Security headers: {headers_results.get('total_findings', 0)} findings")
        except Exception as e:
            logger.error(f"Security headers scan failed: {e}")
        
        # Step 1: Detect forms
        logger.info("Step 1: Detecting forms...")
        async with FormDetector(self.url) as detector:
            forms = await detector.detect_all()
            self.results['forms_detected'] = [f.to_dict() for f in forms]
            form_summary = detector.get_summary()
        
        logger.info(f"Found {len(forms)} forms, {len(form_summary.get('testable_forms', []))} testable")
        
        if not forms:
            return {
                'status': 'completed',
                'message': 'No forms detected',
                'results': self.results
            }
        
        # Step 2: Ask AI what to test (if AI enabled)
        testable_forms = [f for f in forms if not f.has_captcha and f.form_type in ['login', 'register', 'password_reset']]
        
        # Determine tech stack for context-aware prompts
        tech_stack = 'general'
        if technologies:
            for tech in technologies:
                tech_lower = tech.lower()
                if 'laravel' in tech_lower or 'php' in tech_lower:
                    tech_stack = 'laravel'
                    break
                elif 'django' in tech_lower:
                    tech_stack = 'django'
                    break
                elif 'flask' in tech_lower:
                    tech_stack = 'flask'
                    break
                elif 'express' in tech_lower or 'node' in tech_lower:
                    tech_stack = 'express'
                    break
                elif 'spring' in tech_lower:
                    tech_stack = 'springboot'
                    break
                elif 'wordpress' in tech_lower:
                    tech_stack = 'wordpress'
                    break
        
        if self.api_key and testable_forms:
            logger.info(f"Step 2: Consulting AI for test decisions (tech: {tech_stack})...")
            async with AIActiveAnalyzer(self.ai_provider, self.ai_model, self.api_key, tech_stack) as ai:
                for form in testable_forms[:3]:  # Limit to first 3 forms
                    decision = await ai.decide_tests(form.to_dict(), technologies)
                    self.results['ai_decisions'].append({
                        'form': form.action,
                        'decision': decision
                    })
        
        # Step 3: Run security tests
        logger.info("Step 3: Running security tests...")
        async with AuthTester(self.url) as tester:
            for form in testable_forms:
                form_config = FormConfig(
                    action=form.action,
                    method=form.method,
                    fields=[{'name': f.name, 'type': f.type, 'value': f.value} for f in form.fields],
                    form_type=form.form_type,
                    has_csrf=form.has_csrf,
                    csrf_field=form.csrf_field
                )
                
                results = await tester.test_form(form_config)
                self.results['tests_run'].extend([r.to_dict() for r in results])
                
                # Add vulnerable findings
                for r in results:
                    if r.vulnerable:
                        self.results['vulnerabilities'].append(r.to_dict())
            
            test_summary = tester.get_summary()
        
        # Step 4: Ask AI to analyze results (if AI enabled)
        if self.api_key and self.results['tests_run']:
            logger.info(f"Step 4: AI analyzing results (tech: {tech_stack})...")
            async with AIActiveAnalyzer(self.ai_provider, self.ai_model, self.api_key, tech_stack) as ai:
                analysis = await ai.analyze_results(
                    self.results['tests_run'],
                    {
                        'url': self.url,
                        'form_type': testable_forms[0].form_type if testable_forms else 'unknown',
                        'technologies': technologies or []
                    }
                )
                self.results['ai_analysis'] = analysis
        
        logger.info("Active Intelligence Scan completed")
        
        # Calculate total header issues
        header_issues = self.results.get('security_headers', {}).get('total_findings', 0)
        
        return {
            'status': 'completed',
            'summary': {
                'forms_detected': len(forms),
                'forms_tested': len(testable_forms),
                'tests_run': len(self.results['tests_run']),
                'vulnerabilities_found': len(self.results['vulnerabilities']),
                'security_header_issues': header_issues,
                'by_severity': test_summary.get('by_severity', {})
            },
            'results': self.results
        }


async def run_active_scan(url: str, ai_provider: str = None, 
                          ai_model: str = None, api_key: str = None,
                          technologies: List[str] = None) -> Dict:
    """Main entry point for active intelligence scanning"""
    scanner = ActiveIntelligenceScanner(
        url=url,
        ai_provider=ai_provider or 'openai',
        ai_model=ai_model or 'gpt-4o-mini',
        api_key=api_key
    )
    return await scanner.run_full_scan(technologies)


def run_active_scan_sync(url: str, ai_provider: str = None,
                         ai_model: str = None, api_key: str = None,
                         technologies: List[str] = None) -> Dict:
    """Synchronous wrapper for Celery tasks"""
    return asyncio.run(run_active_scan(url, ai_provider, ai_model, api_key, technologies))


if __name__ == '__main__':
    import sys
    import os
    
    test_url = sys.argv[1] if len(sys.argv) > 1 else 'https://testproveedores.cajamag.com.co'
    api_key = os.environ.get('OPENAI_API_KEY')
    
    result = asyncio.run(run_active_scan(
        test_url, 
        ai_provider='openai' if api_key else None,
        api_key=api_key
    ))
    print(json.dumps(result, indent=2, ensure_ascii=False))
