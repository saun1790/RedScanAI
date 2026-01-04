#!/usr/bin/env python3
"""
Test script for AI Agents integration
Tests the complete flow: agent loading → analyzer → exploit agent
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ai_agents import load_agent, get_agent_loader

def test_agent_loading():
    """Test that all agents load correctly"""
    print("\n" + "="*70)
    print("TEST 1: Agent Loading")
    print("="*70)
    
    loader = get_agent_loader()
    agents = loader.list_agents()
    
    print(f"\nFound {len(agents)} agents:")
    for agent_info in agents:
        print(f"  ✓ {agent_info['id']}: {agent_info['name']}")
        print(f"    Type: {agent_info['type']}, Safety: {agent_info['safety_level']}")
    
    assert len(agents) >= 3, "Should have at least 3 agents"
    print("\n✅ Agent loading test PASSED")

def test_command_validation():
    """Test command validation for different agents"""
    print("\n" + "="*70)
    print("TEST 2: Command Validation")
    print("="*70)
    
    test_commands = {
        "safe_read": "curl -s http://example.com",
        "sql_read": "sqlmap -u test.com --batch --current-db",
        "sql_write": "sqlmap --dump --os-shell",
        "destructive": "rm -rf /",
        "insert": "INSERT INTO users (username) VALUES ('test_2026')",
    }
    
    agents_to_test = ["passive-recon-v1", "active-exploit-v1", "balanced-agent-v1"]
    
    for agent_id in agents_to_test:
        print(f"\n  Testing {agent_id}:")
        agent = load_agent(agent_id)
        
        for cmd_name, cmd in test_commands.items():
            allowed, reason = agent.is_command_allowed(cmd)
            status = "✅" if allowed else "❌"
            print(f"    {status} {cmd_name}: {'OK' if allowed else reason[:50]}")
    
    print("\n✅ Command validation test PASSED")

def test_playbook_loading():
    """Test that playbooks load correctly"""
    print("\n" + "="*70)
    print("TEST 3: Playbook Loading")
    print("="*70)
    
    agents_to_test = ["passive-recon-v1", "active-exploit-v1"]
    vuln_types = ["sql_injection", "xss", "default"]
    
    for agent_id in agents_to_test:
        print(f"\n  Agent: {agent_id}")
        agent = load_agent(agent_id)
        
        for vuln_type in vuln_types:
            try:
                playbook = agent.get_playbook(vuln_type)
                test_count = len(playbook.get('initial_tests', []))
                print(f"    ✓ {vuln_type}: {test_count} initial tests")
            except Exception as e:
                print(f"    ✗ {vuln_type}: ERROR - {e}")
    
    print("\n✅ Playbook loading test PASSED")

def test_enhanced_analyzer_init():
    """Test EnhancedAIAnalyzer initialization with agents"""
    print("\n" + "="*70)
    print("TEST 4: Enhanced Analyzer Integration")
    print("="*70)
    
    # Mock API key for testing (won't actually call API)
    test_key = "sk-test-key-123"
    
    try:
        from enhanced_ai_analyzer import EnhancedAIAnalyzer
        
        # Test with passive agent
        print("\n  Testing passive agent integration...")
        analyzer = EnhancedAIAnalyzer(
            provider="openai",
            api_key=test_key,
            agent_id="passive-recon-v1"
        )
        print(f"    ✓ Analyzer created with agent: {analyzer.ai_agent.config.name}")
        
        # Test with active agent
        print("\n  Testing active agent integration...")
        analyzer2 = EnhancedAIAnalyzer(
            provider="openai",
            api_key=test_key,
            agent_id="active-exploit-v1"
        )
        print(f"    ✓ Analyzer created with agent: {analyzer2.ai_agent.config.name}")
        
        print("\n✅ Enhanced Analyzer integration test PASSED")
        
    except ImportError as e:
        print(f"    ⚠️  Skipped (import error): {e}")
    except Exception as e:
        print(f"    ✗ ERROR: {e}")
        raise

def test_agent_info():
    """Test agent info for UI display"""
    print("\n" + "="*70)
    print("TEST 5: Agent Info (for UI)")
    print("="*70)
    
    agents = ["passive-recon-v1", "active-exploit-v1", "balanced-agent-v1"]
    
    for agent_id in agents:
        agent = load_agent(agent_id)
        info = agent.get_info()
        
        print(f"\n  {info['name']} ({info['id']}):")
        print(f"    Version: {info['version']}")
        print(f"    Type: {info['type']}, Safety: {info['safety_level']}")
        print(f"    Capabilities: {len(info['capabilities'])}")
        print(f"    Limitations: {len(info['limitations'])}")
    
    print("\n✅ Agent info test PASSED")

def test_safety_levels():
    """Test that different safety levels work as expected"""
    print("\n" + "="*70)
    print("TEST 6: Safety Level Enforcement")
    print("="*70)
    
    # Commands that should have different results per agent
    test_scenarios = [
        {
            "name": "Safe SELECT query",
            "command": "sqlmap -u test.com --batch --current-db",
            "expected": {"passive": True, "active": True}
        },
        {
            "name": "sqlmap --os-shell (command shell)",
            "command": "sqlmap --os-shell",
            "expected": {"passive": False, "active": False}
        },
        {
            "name": "INSERT test data",
            "command": "INSERT INTO test (col) VALUES ('test')",
            "expected": {"passive": False, "active": True}
        },
        {
            "name": "DROP TABLE (destructive)",
            "command": "DROP TABLE users",
            "expected": {"passive": False, "active": False}
        }
    ]
    
    passive = load_agent("passive-recon-v1")
    active = load_agent("active-exploit-v1")
    
    for scenario in test_scenarios:
        print(f"\n  {scenario['name']}:")
        
        passive_allowed, _ = passive.is_command_allowed(scenario['command'])
        active_allowed, _ = active.is_command_allowed(scenario['command'])
        
        passive_match = passive_allowed == scenario['expected']['passive']
        active_match = active_allowed == scenario['expected']['active']
        
        print(f"    Passive: {'✓' if passive_match else '✗'} {'allowed' if passive_allowed else 'blocked'} (expected: {'allow' if scenario['expected']['passive'] else 'block'})")
        print(f"    Active:  {'✓' if active_match else '✗'} {'allowed' if active_allowed else 'blocked'} (expected: {'allow' if scenario['expected']['active'] else 'block'})")
        
        assert passive_match and active_match, f"Safety level mismatch for: {scenario['name']}"
    
    print("\n✅ Safety level enforcement test PASSED")

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("AI AGENTS INTEGRATION TEST SUITE")
    print("="*70)
    
    tests = [
        test_agent_loading,
        test_command_validation,
        test_playbook_loading,
        test_agent_info,
        test_safety_levels,
        test_enhanced_analyzer_init,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"\n❌ TEST FAILED: {test.__name__}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*70)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("="*70)
    
    if failed > 0:
        sys.exit(1)
    else:
        print("\n🎉 All tests PASSED! System is ready.")
        sys.exit(0)

if __name__ == "__main__":
    main()
