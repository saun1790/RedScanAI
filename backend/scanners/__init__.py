"""
OWASP Security Auditor - Scanners Module
Collection of specialized security scanners
"""

import subprocess
import os
from typing import Tuple, Optional


def safe_subprocess_run(cmd: list, timeout: int = 60, cwd: str = None) -> Tuple[int, str, str]:
    """
    Run a subprocess command safely, avoiding "Bad file descriptor" errors in Celery workers.
    
    The issue occurs because Celery workers don't have proper stdin/stdout file descriptors
    when using subprocess.run with capture_output=True.
    
    Args:
        cmd: Command to run as a list
        timeout: Timeout in seconds (default 60)
        cwd: Working directory (optional)
    
    Returns:
        Tuple of (return_code, stdout, stderr)
    """
    try:
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,  # Prevents stdin issues
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd,
            env={**os.environ, 'PYTHONUNBUFFERED': '1'}
        )
        
        stdout, stderr = process.communicate(timeout=timeout)
        return process.returncode, stdout or '', stderr or ''
        
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    except Exception as e:
        return -1, '', str(e)


from .advanced_sqlmap import AdvancedSQLMap
from .advanced_tech_detector import TechDetector
from .generic_web_scanner import GenericWebScanner
from .laravel_scanner import LaravelScanner
from .nodejs_scanner import NodeJSScanner
from .nuclei_scanner import NucleiScanner
from .openvas_scanner import OpenVASScanner
from .waf_evasion import WAFEvasion
from .wordpress_scanner import WordPressScanner
from .zap_scanner import ZAPScanner
from .source_map_analyzer import SourceMapAnalyzer, analyze_source_maps_sync
from .exposed_config_analyzer import ExposedConfigAnalyzer, analyze_exposed_configs_sync

__all__ = [
    'AdvancedSQLMap',
    'TechDetector',
    'GenericWebScanner',
    'LaravelScanner',
    'NodeJSScanner',
    'NucleiScanner',
    'OpenVASScanner',
    'WAFEvasion',
    'WordPressScanner',
    'ZAPScanner',
    'SourceMapAnalyzer',
    'analyze_source_maps_sync',
    'ExposedConfigAnalyzer',
    'analyze_exposed_configs_sync',
    'safe_subprocess_run',
]

