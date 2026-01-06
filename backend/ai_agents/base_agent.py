#!/usr/bin/env python3
"""
Base Agent - Abstract class for all AI agents
Defines the interface and common functionality
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from dataclasses import dataclass
import json


@dataclass
class AgentConfig:
    """Configuration for an AI agent"""
    id: str
    name: str
    description: str
    version: str
    type: str
    safety_level: str
    system_prompt: str
    playbooks: Dict
    false_positive_patterns: Dict
    max_iterations: int
    command_timeout: int
    capabilities: List[str]
    limitations: List[str]
    metadata: Dict


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents
    Provides common interface and validation
    """
    
    def __init__(self, config: AgentConfig):
        """
        Initialize agent with configuration
        
        Args:
            config: AgentConfig object with agent settings
        """
        self.config = config
        self.validate_config()
    
    def validate_config(self):
        """Validate that required config fields are present"""
        required_fields = ['id', 'name', 'system_prompt', 'safety_level']
        for field in required_fields:
            if not getattr(self.config, field, None):
                raise ValueError(f"Agent config missing required field: {field}")
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent"""
        return self.config.system_prompt
    
    def get_playbook(self, vuln_type: str) -> Dict:
        """
        Get playbook for specific vulnerability type
        
        Args:
            vuln_type: Type of vulnerability
            
        Returns:
            Playbook dict with test commands
        """
        playbooks = self.config.playbooks
        vuln_key = vuln_type.lower().replace(" ", "_")
        
        # Try to find exact match
        if vuln_key in playbooks:
            return playbooks[vuln_key]
        
        # Try partial match
        for key in playbooks:
            if vuln_key in key or key in vuln_key:
                return playbooks[key]
        
        # Return default playbook
        return playbooks.get('default', {})

    def has_specific_playbook(self, vuln_type: str) -> bool:
        """
        Check if agent has specific playbook (not just default)

        Args:
            vuln_type: Type of vulnerability

        Returns:
            True if agent has specific playbook, False otherwise
        """
        playbooks = self.config.playbooks
        vuln_key = vuln_type.lower().replace(" ", "_")

        # Try exact match
        if vuln_key in playbooks:
            return True

        # Try partial match (but not 'default')
        for key in playbooks:
            if key != 'default' and (vuln_key in key or key in vuln_key):
                return True

        return False

    def get_false_positive_patterns(self, vuln_type: str) -> str:
        """
        Get false positive patterns for vulnerability type
        
        Args:
            vuln_type: Type of vulnerability
            
        Returns:
            String with false positive detection guidance
        """
        patterns = self.config.false_positive_patterns
        vuln_key = vuln_type.lower().replace(" ", "_")
        return patterns.get(vuln_key, "No specific patterns defined.")
    
    def get_info(self) -> Dict:
        """Get agent information for display"""
        return {
            "id": self.config.id,
            "name": self.config.name,
            "description": self.config.description,
            "version": self.config.version,
            "type": self.config.type,
            "safety_level": self.config.safety_level,
            "system_prompt": self.config.system_prompt,
            "capabilities": self.config.capabilities,
            "limitations": self.config.limitations,
            "max_iterations": self.config.max_iterations,
            "metadata": self.config.metadata
        }
    
    @abstractmethod
    def is_command_allowed(self, command: str) -> tuple:
        """
        Check if command is allowed by this agent
        
        Args:
            command: Command to validate
            
        Returns:
            (is_allowed, reason)
        """
        pass
    
    def __str__(self):
        return f"Agent({self.config.name} v{self.config.version} [{self.config.safety_level}])"
    
    def __repr__(self):
        return self.__str__()
