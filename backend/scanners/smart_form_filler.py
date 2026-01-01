#!/usr/bin/env python3
"""
Smart Form Filler - Genera datos de prueba inteligentes para cualquier formulario
Analiza campos y genera valores apropiados automáticamente
"""

import random
import string
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class SmartFormFiller:
    """Genera datos de prueba inteligentes basados en el análisis de campos"""
    
    # Patrones para identificar tipos de campos
    FIELD_PATTERNS = {
        'email': ['email', 'correo', 'e-mail', 'mail'],
        'password': ['password', 'pass', 'contraseña', 'clave', 'pwd'],
        'password_confirm': ['password_confirm', 'confirm_password', 'password_confirmation', 
                            'confirmar', 'repassword', 're_password', 'pass2'],
        'name': ['name', 'nombre', 'first_name', 'firstname', 'primer_nombre'],
        'lastname': ['lastname', 'last_name', 'apellido', 'apellidos', 'surname'],
        'fullname': ['fullname', 'full_name', 'nombre_completo'],
        'username': ['username', 'user', 'usuario', 'login', 'nick'],
        'phone': ['phone', 'telefono', 'celular', 'mobile', 'tel', 'movil'],
        'document': ['cedula', 'documento', 'dni', 'rut', 'nit', 'identification', 'id_number'],
        'document_type': ['tipo_documento', 'coddoc', 'document_type', 'tipo_doc', 'id_type'],
        'birthdate': ['fecha_nacimiento', 'birthdate', 'birth_date', 'nacimiento', 'dob', 'birthday'],
        'gender': ['sexo', 'genero', 'gender', 'sex'],
        'address': ['direccion', 'address', 'domicilio'],
        'city': ['ciudad', 'city', 'municipio'],
        'country': ['pais', 'country'],
        'zipcode': ['codigo_postal', 'zipcode', 'zip', 'postal'],
        'company': ['empresa', 'company', 'organization', 'organizacion'],
        'terms': ['terms', 'terminos', 'accept', 'acepto', 'agree', 'conditions'],
        'user_type': ['tipo', 'type', 'rol', 'role', 'perfil', 'profile', 'user_type'],
    }
    
    # Nombres de prueba
    FIRST_NAMES = ['Juan', 'Maria', 'Carlos', 'Ana', 'Pedro', 'Laura', 'Diego', 'Sofia', 
                   'Andres', 'Valentina', 'Miguel', 'Camila', 'Jose', 'Isabella']
    LAST_NAMES = ['Garcia', 'Rodriguez', 'Martinez', 'Lopez', 'Gonzalez', 'Hernandez',
                  'Perez', 'Sanchez', 'Ramirez', 'Torres', 'Flores', 'Rivera']
    
    def __init__(self, unique_suffix: str = None):
        """
        Args:
            unique_suffix: Sufijo único para evitar colisiones (ej: timestamp)
        """
        self.unique_suffix = unique_suffix or ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        self._generated_password = None
    
    def identify_field_type(self, field_name: str, field_type: str = 'text', 
                           options: List[Dict] = None) -> str:
        """
        Identifica el tipo semántico de un campo basado en su nombre
        
        Args:
            field_name: Nombre del campo (ej: 'email', 'cedula')
            field_type: Tipo HTML del campo (ej: 'text', 'email', 'select')
            options: Opciones disponibles si es un select
        
        Returns:
            Tipo identificado (ej: 'email', 'document', 'gender')
        """
        field_lower = field_name.lower()
        
        # Primero verificar tipo HTML
        if field_type == 'email':
            return 'email'
        if field_type == 'password':
            # Distinguir password de confirmación
            if any(p in field_lower for p in self.FIELD_PATTERNS['password_confirm']):
                return 'password_confirm'
            return 'password'
        if field_type == 'date':
            return 'birthdate'
        if field_type == 'hidden':
            return 'hidden'
        if field_type == 'checkbox':
            return 'terms'
        
        # Luego verificar por nombre
        for field_type_name, patterns in self.FIELD_PATTERNS.items():
            if any(p in field_lower for p in patterns):
                return field_type_name
        
        # Si es select, intentar identificar por opciones
        if options and len(options) > 0:
            option_values = [str(o.get('value', '')).upper() for o in options]
            option_texts = [str(o.get('text', '')).lower() for o in options]
            
            # Detectar tipo de documento
            if any(v in ['CC', 'TI', 'CE', 'PA', 'NIT'] for v in option_values):
                return 'document_type'
            
            # Detectar género
            if any(v in ['M', 'F', 'MALE', 'FEMALE'] for v in option_values):
                return 'gender'
            if any('masculino' in t or 'femenino' in t for t in option_texts):
                return 'gender'
        
        return 'unknown'
    
    def generate_value(self, field_type: str, options: List[Dict] = None, 
                      field_name: str = '') -> Any:
        """
        Genera un valor apropiado para el tipo de campo
        
        Args:
            field_type: Tipo identificado del campo
            options: Opciones disponibles si es select
            field_name: Nombre original del campo
        
        Returns:
            Valor generado apropiado
        """
        generators = {
            'email': self._gen_email,
            'password': self._gen_password,
            'password_confirm': self._gen_password_confirm,
            'name': self._gen_first_name,
            'lastname': self._gen_last_name,
            'fullname': self._gen_full_name,
            'username': self._gen_username,
            'phone': self._gen_phone,
            'document': self._gen_document,
            'document_type': lambda: self._gen_select(options, default='CC'),
            'birthdate': self._gen_birthdate,
            'gender': lambda: self._gen_select(options, default='M'),
            'address': self._gen_address,
            'city': lambda: 'Santa Marta',
            'country': lambda: 'Colombia',
            'zipcode': lambda: '470001',
            'company': lambda: f'Test Company {self.unique_suffix}',
            'terms': lambda: '1',
            'user_type': lambda: self._gen_select(options, default='C'),  # Cliente por defecto
            'hidden': lambda: None,  # No modificar campos hidden
            'unknown': lambda: self._gen_generic(field_name, options),
        }
        
        generator = generators.get(field_type, generators['unknown'])
        return generator()
    
    def _gen_email(self) -> str:
        return f'test_{self.unique_suffix}@mailinator.com'
    
    def _gen_password(self) -> str:
        if not self._generated_password:
            self._generated_password = f'SecureP@ss{random.randint(100, 999)}!'
        return self._generated_password
    
    def _gen_password_confirm(self) -> str:
        return self._gen_password()  # Mismo que password
    
    def _gen_first_name(self) -> str:
        return random.choice(self.FIRST_NAMES)
    
    def _gen_last_name(self) -> str:
        return random.choice(self.LAST_NAMES)
    
    def _gen_full_name(self) -> str:
        return f'{self._gen_first_name()} {self._gen_last_name()}'
    
    def _gen_username(self) -> str:
        return f'user_{self.unique_suffix}'
    
    def _gen_phone(self) -> str:
        return f'3{random.randint(10, 99)}{random.randint(1000000, 9999999)}'
    
    def _gen_document(self) -> str:
        # Generar número de cédula colombiana (10 dígitos)
        return ''.join(random.choices(string.digits, k=10))
    
    def _gen_birthdate(self) -> str:
        # Generar fecha entre 18 y 60 años atrás
        years_ago = random.randint(18, 60)
        birth = datetime.now() - timedelta(days=years_ago * 365)
        return birth.strftime('%Y-%m-%d')
    
    def _gen_address(self) -> str:
        return f'Calle {random.randint(1, 100)} # {random.randint(1, 50)}-{random.randint(1, 99)}'
    
    def _gen_select(self, options: List[Dict], default: str = None) -> str:
        """Selecciona un valor de las opciones disponibles"""
        if not options:
            return default or ''
        
        # Filtrar opciones vacías
        valid_options = [o for o in options if o.get('value')]
        
        if not valid_options:
            return default or ''
        
        # Si hay default y existe en opciones, usarlo
        if default:
            for opt in valid_options:
                if opt.get('value') == default:
                    return default
        
        # Si no, usar primera opción válida
        return valid_options[0].get('value', default or '')
    
    def _gen_generic(self, field_name: str, options: List[Dict] = None) -> str:
        """Genera valor genérico para campos desconocidos"""
        # Si tiene opciones (es un select), elegir la primera válida
        if options:
            valid = [o for o in options if o.get('value')]
            if valid:
                return valid[0].get('value', '')
        return f'test_{field_name}_{self.unique_suffix}'
    
    def fill_form(self, fields: List[Dict], csrf_token: str = None) -> Dict[str, Any]:
        """
        Genera todos los datos para un formulario completo
        
        Args:
            fields: Lista de campos del formulario
                    [{'name': 'email', 'type': 'email', 'options': [...]}]
            csrf_token: Token CSRF si se tiene
        
        Returns:
            Diccionario con todos los campos llenos
        """
        form_data = {}
        
        for field in fields:
            name = field.get('name', '')
            if not name:
                continue
            
            field_type = field.get('type', 'text')
            options = field.get('options', [])
            value = field.get('value', '')
            
            # Si es CSRF token, usar el proporcionado (PRIMERO, antes de hidden)
            if name.lower() in ['_token', 'csrf', 'csrf_token', '_csrf', 'csrfmiddlewaretoken']:
                if csrf_token:
                    form_data[name] = csrf_token
                elif value:
                    form_data[name] = value
                continue
            
            # Si es hidden y tiene valor, mantenerlo
            if field_type == 'hidden' and value:
                form_data[name] = value
                continue
            
            # Identificar y generar valor
            semantic_type = self.identify_field_type(name, field_type, options)
            generated = self.generate_value(semantic_type, options, name)
            
            if generated is not None:
                form_data[name] = generated
        
        return form_data
    
    def analyze_form(self, fields: List[Dict]) -> Dict[str, Any]:
        """
        Analiza un formulario y retorna información sobre los campos
        
        Args:
            fields: Lista de campos del formulario
        
        Returns:
            Análisis detallado del formulario
        """
        analysis = {
            'total_fields': len(fields),
            'field_types': {},
            'has_csrf': False,
            'has_password_confirm': False,
            'required_fields': [],
            'unknown_fields': []
        }
        
        for field in fields:
            name = field.get('name', '')
            field_type = field.get('type', 'text')
            options = field.get('options', [])
            required = field.get('required', False)
            
            semantic_type = self.identify_field_type(name, field_type, options)
            
            if semantic_type not in analysis['field_types']:
                analysis['field_types'][semantic_type] = []
            analysis['field_types'][semantic_type].append(name)
            
            if name.lower() in ['_token', 'csrf', 'csrf_token']:
                analysis['has_csrf'] = True
            
            if semantic_type == 'password_confirm':
                analysis['has_password_confirm'] = True
            
            if required:
                analysis['required_fields'].append(name)
            
            if semantic_type == 'unknown':
                analysis['unknown_fields'].append({
                    'name': name,
                    'type': field_type,
                    'options': options
                })
        
        return analysis


# Función de conveniencia para usar directamente
def generate_registration_data(fields: List[Dict], csrf_token: str = None) -> Dict[str, Any]:
    """
    Genera datos de registro para un formulario
    
    Args:
        fields: Lista de campos del formulario
        csrf_token: Token CSRF
    
    Returns:
        Datos listos para enviar al formulario
    """
    filler = SmartFormFiller()
    return filler.fill_form(fields, csrf_token)
