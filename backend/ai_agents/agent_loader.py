#!/usr/bin/env python3
"""
Agent Loader - Dynamic loader for AI agents
Loads agent configurations from JSON files and creates agent instances
"""

import json
import os
from typing import Dict, List, Optional
from pathlib import Path

from .base_agent import BaseAgent, AgentConfig
from .validators.command_validator import CommandValidator, SafetyLevel


class ConcreteAgent(BaseAgent):
    """
    Concrete implementation of BaseAgent
    Uses CommandValidator for command safety
    """
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        
        # Initialize command validator with agent's safety level
        safety_map = {
            "passive": SafetyLevel.PASSIVE,
            "active": SafetyLevel.ACTIVE,
            "unrestricted": SafetyLevel.UNRESTRICTED
        }
        self.validator = CommandValidator(
            safety_level=safety_map.get(config.safety_level, SafetyLevel.PASSIVE)
        )
    
    def is_command_allowed(self, command: str) -> tuple:
        """Check if command is allowed by validator"""
        return self.validator.validate(command)
    
    def get_validator_stats(self) -> Dict:
        """Get validator statistics"""
        return self.validator.get_stats()


class AgentLoader:
    """
    Loads and manages AI agents from JSON configuration files
    """
    
    def __init__(self, agents_dir: Optional[str] = None):
        """
        Initialize agent loader
        
        Args:
            agents_dir: Directory containing agent JSON files
        """
        if agents_dir is None:
            # Default to ai_agents/agents/ directory
            current_dir = Path(__file__).parent
            agents_dir = current_dir / "agents"
        
        self.agents_dir = Path(agents_dir)
        self.agents_cache: Dict[str, ConcreteAgent] = {}
        self._load_all_agents()
    
    def _load_all_agents(self):
        """Load all agent JSON files from agents directory"""
        if not self.agents_dir.exists():
            print(f"[AgentLoader] Warning: Agents directory not found: {self.agents_dir}")
            return
        
        # Clear cache before reloading to remove deleted agents
        self.agents_cache.clear()
        
        for json_file in self.agents_dir.glob("*.json"):
            try:
                agent = self._load_agent_from_file(json_file)
                self.agents_cache[agent.config.id] = agent
                print(f"[AgentLoader] ✅ Loaded: {agent.config.name} ({agent.config.id})")
            except Exception as e:
                print(f"[AgentLoader] ❌ Failed to load {json_file.name}: {e}")
    
    def _load_agent_from_file(self, filepath: Path) -> ConcreteAgent:
        """
        Load agent from JSON file
        
        Args:
            filepath: Path to agent JSON file
            
        Returns:
            ConcreteAgent instance
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Create AgentConfig from JSON data
        config = AgentConfig(
            id=data.get('id'),
            name=data.get('name'),
            description=data.get('description'),
            version=data.get('version'),
            type=data.get('type'),
            safety_level=data.get('safety_level'),
            system_prompt=data.get('system_prompt'),
            playbooks=data.get('playbooks', {}),
            false_positive_patterns=data.get('false_positive_patterns', {}),
            max_iterations=data.get('max_iterations', 5),
            command_timeout=data.get('command_timeout', 30),
            capabilities=data.get('capabilities', []),
            limitations=data.get('limitations', []),
            metadata=data.get('metadata', {})
        )
        
        return ConcreteAgent(config)
    
    def get_agent(self, agent_id: str) -> Optional[ConcreteAgent]:
        """
        Get agent by ID
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            ConcreteAgent or None if not found
        """
        return self.agents_cache.get(agent_id)
    
    def get_default_agent(self, prefer_type: str = "passive") -> Optional[ConcreteAgent]:
        """
        Get default agent - dynamically finds first available agent of preferred type

        Args:
            prefer_type: Preferred agent type (passive, active, etc.)

        Returns:
            Default ConcreteAgent or None if not found
        """
        # Try to find first agent of preferred type
        agents_of_type = self.get_agents_by_type(prefer_type)
        if agents_of_type:
            return agents_of_type[0]

        # If no agents of preferred type, return first available agent
        if self.agents_cache:
            return list(self.agents_cache.values())[0]

        # No agents available at all
        return None
    
    def list_agents(self) -> List[Dict]:
        """
        List all available agents with their info
        
        Returns:
            List of agent info dicts
        """
        return [agent.get_info() for agent in self.agents_cache.values()]
    
    def get_agents_by_type(self, agent_type: str) -> List[ConcreteAgent]:
        """
        Get all agents of a specific type
        
        Args:
            agent_type: Type of agent (passive, active, custom)
            
        Returns:
            List of matching agents
        """
        return [
            agent for agent in self.agents_cache.values()
            if agent.config.type == agent_type
        ]
    
    def reload_agents(self):
        """Reload all agents from disk"""
        self.agents_cache.clear()
        self._load_all_agents()
    
    def create_agent_from_dict(self, agent_data: Dict) -> ConcreteAgent:
        """
        Create agent from dictionary (for custom agents)
        
        Args:
            agent_data: Dictionary with agent configuration
            
        Returns:
            ConcreteAgent instance
        """
        config = AgentConfig(
            id=agent_data.get('id'),
            name=agent_data.get('name'),
            description=agent_data.get('description'),
            version=agent_data.get('version', '1.0.0'),
            type=agent_data.get('type', 'custom'),
            safety_level=agent_data.get('safety_level', 'passive'),
            system_prompt=agent_data.get('system_prompt'),
            playbooks=agent_data.get('playbooks', {}),
            false_positive_patterns=agent_data.get('false_positive_patterns', {}),
            max_iterations=agent_data.get('max_iterations', 5),
            command_timeout=agent_data.get('command_timeout', 30),
            capabilities=agent_data.get('capabilities', []),
            limitations=agent_data.get('limitations', []),
            metadata=agent_data.get('metadata', {})
        )
        
        agent = ConcreteAgent(config)
        
        # Cache it if it has an ID
        if config.id:
            self.agents_cache[config.id] = agent
        
        return agent


# Global agent loader instance
_global_loader: Optional[AgentLoader] = None


def get_agent_loader() -> AgentLoader:
    """
    Get global agent loader instance (singleton pattern)
    
    Returns:
        AgentLoader instance
    """
    global _global_loader
    if _global_loader is None:
        _global_loader = AgentLoader()
    return _global_loader


def load_agent(agent_id: Optional[str] = None) -> ConcreteAgent:
    """
    Load agent by ID or get default
    
    Args:
        agent_id: Agent identifier (None for default)
        
    Returns:
        ConcreteAgent instance
    """
    loader = get_agent_loader()
    
    if agent_id:
        agent = loader.get_agent(agent_id)
        if agent:
            return agent
        print(f"[AgentLoader] Warning: Agent '{agent_id}' not found, using default")
    
    return loader.get_default_agent()


# Test function
def test_loader():
    """Test the agent loader"""
    loader = AgentLoader()
    
    print("\n=== AVAILABLE AGENTS ===")
    for agent_info in loader.list_agents():
        print(f"  {agent_info['id']}: {agent_info['name']}")
        print(f"    Type: {agent_info['type']}, Safety: {agent_info['safety_level']}")
        print(f"    Capabilities: {len(agent_info['capabilities'])}")
        print()
    
    print("=== TESTING PASSIVE AGENT ===")
    passive = loader.get_agent("passive-recon-v1")
    if passive:
        print(f"Loaded: {passive}")
        print(f"System Prompt (preview): {passive.get_system_prompt()[:100]}...")
        
        # Test commands
        test_commands = [
            "curl -s http://example.com",
            "sqlmap --dump --os-shell",
            "rm -rf /",
        ]
        
        for cmd in test_commands:
            allowed, reason = passive.is_command_allowed(cmd)
            status = "✅" if allowed else "❌"
            print(f"{status} {cmd}: {reason}")
    
    print("\n=== TESTING ACTIVE AGENT ===")
    active = loader.get_agent("active-exploit-v1")
    if active:
        print(f"Loaded: {active}")
        
        test_commands = [
            "sqlmap -u test.com --batch --current-db",
            "sqlmap --sql-query='DROP TABLE users'",
            "rm -rf /",
        ]
        
        for cmd in test_commands:
            allowed, reason = active.is_command_allowed(cmd)
            status = "✅" if allowed else "❌"
            print(f"{status} {cmd}: {reason}")


if __name__ == "__main__":
    test_loader()
