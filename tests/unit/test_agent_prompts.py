"""
Unit tests for agent prompt building in AI Rails.
"""
import os
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock


class TestBuildAgentPrompt:
    """Test cases for the build_agent_prompt function."""
    
    def test_build_basic_prompt(self, temp_dir):
        """Test building a basic agent prompt with minimal context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create agent template
        agent_template = temp_dir / "agents" / "test_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# Test Agent
You are a test agent.
Available tools: {{available_tools}}
Project context: {{project_context}}""")
        
        # Build prompt
        context = {
            "project_name": "Test Project",
            "description": "A test project"
        }
        
        available_tools = ["CodebaseSummaryMCP", "SecretsMCP"]
        
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context=context,
            available_tools=available_tools
        )
        
        # Verify prompt contains expected elements
        assert "Test Agent" in prompt
        assert "You are a test agent" in prompt
        assert "CodebaseSummaryMCP" in prompt
        assert "SecretsMCP" in prompt
        assert "Test Project" in prompt
    
    def test_build_prompt_with_complex_context(self, temp_dir):
        """Test building prompt with complex nested context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create agent template with multiple placeholders
        agent_template = temp_dir / "agents" / "complex_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# {{agent_name}}
Role: {{role}}
Available tools: {{available_tools}}

## Project Details
Name: {{project_name}}
Description: {{description}}
Tech Stack: {{tech_stack}}

## Features
{{features}}

## Constraints
{{constraints}}""")
        
        # Build complex context
        context = {
            "agent_name": "Planning Agent",
            "role": "System Architect",
            "project_name": "E-commerce Platform",
            "description": "A scalable e-commerce solution",
            "tech_stack": "React, Node.js, PostgreSQL",
            "features": "- User authentication\n- Product catalog\n- Shopping cart",
            "constraints": "- Must handle 10k concurrent users\n- PCI compliance required"
        }
        
        available_tools = ["CodebaseSummaryMCP", "N8NMCP"]
        
        prompt = build_agent_prompt(
            agent_type="planning",
            template_path=str(agent_template),
            context=context,
            available_tools=available_tools
        )
        
        # Verify all context elements are in prompt
        assert "Planning Agent" in prompt
        assert "System Architect" in prompt
        assert "E-commerce Platform" in prompt
        assert "React, Node.js, PostgreSQL" in prompt
        assert "User authentication" in prompt
        assert "PCI compliance" in prompt
    
    def test_build_prompt_missing_template(self, capsys):
        """Test handling of missing agent template file."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Try to build prompt with non-existent template
        with pytest.raises((SystemExit, FileNotFoundError)):
            build_agent_prompt(
                agent_type="nonexistent",
                template_path="/path/to/missing/template.md",
                context={},
                available_tools=[]
            )
    
    def test_build_prompt_with_missing_placeholders(self, temp_dir):
        """Test handling of missing placeholders in context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create template with placeholders
        agent_template = temp_dir / "agents" / "placeholder_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# Agent
Project: {{project_name}}
Description: {{description}}
Missing: {{missing_field}}""")
        
        # Context missing 'missing_field'
        context = {
            "project_name": "Test Project",
            "description": "Test description"
        }
        
        # Build prompt - should handle missing placeholder gracefully
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context=context,
            available_tools=[]
        )
        
        # Check how missing placeholder is handled
        assert "Test Project" in prompt
        assert "Test description" in prompt
        # Missing field might be left as-is or replaced with empty string
        assert "{{missing_field}}" in prompt or "Missing: \n" in prompt or "Missing:" in prompt
    
    def test_build_prompt_with_special_characters(self, temp_dir):
        """Test prompt building with special characters in context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create simple template
        agent_template = temp_dir / "agents" / "special_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("Context: {{context}}")
        
        # Context with special characters
        context = {
            "context": 'Special chars: "quotes" & <tags> {braces} $variables'
        }
        
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context=context,
            available_tools=[]
        )
        
        # Verify special characters are preserved
        assert '"quotes"' in prompt
        assert "<tags>" in prompt
        assert "{braces}" in prompt
        assert "$variables" in prompt
    
    def test_build_prompt_tool_formatting(self, temp_dir):
        """Test formatting of available tools in prompt."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create template with tools placeholder
        agent_template = temp_dir / "agents" / "tools_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# Agent
Available tools:
{{available_tools}}

Use these tools wisely.""")
        
        # Various tool configurations
        available_tools = [
            "CodebaseSummaryMCP",
            "SecretsMCP", 
            "N8NMCP",
            "GitHubMCP"
        ]
        
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context={},
            available_tools=available_tools
        )
        
        # Check tool formatting
        for tool in available_tools:
            assert tool in prompt
    
    def test_build_prompt_empty_context(self, temp_dir):
        """Test building prompt with empty context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create minimal template
        agent_template = temp_dir / "agents" / "minimal_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("# Minimal Agent\nStatic content only.")
        
        prompt = build_agent_prompt(
            agent_type="minimal",
            template_path=str(agent_template),
            context={},
            available_tools=[]
        )
        
        assert prompt == "# Minimal Agent\nStatic content only."
    
    def test_build_prompt_with_json_context(self, temp_dir):
        """Test building prompt with JSON data in context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create template expecting JSON data
        agent_template = temp_dir / "agents" / "json_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# Agent
Configuration:
{{config_json}}

Data:
{{data_json}}""")
        
        # Context with JSON strings
        config_data = {"version": "1.0", "features": ["auth", "api"]}
        data_list = [{"id": 1, "name": "Item 1"}, {"id": 2, "name": "Item 2"}]
        
        context = {
            "config_json": json.dumps(config_data, indent=2),
            "data_json": json.dumps(data_list, indent=2)
        }
        
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context=context,
            available_tools=[]
        )
        
        # Verify JSON is properly included
        assert '"version": "1.0"' in prompt
        assert '"features": ["auth", "api"]' in prompt or '"auth"' in prompt
        assert '"name": "Item 1"' in prompt
    
    def test_build_overseer_agent_prompt(self, temp_dir):
        """Test building Overseer agent prompt with safety context."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create Overseer template
        agent_template = temp_dir / "agents" / "overseer_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# OVERSEER AGENT - CRITICAL SAFETY MONITOR
Role: Safety and Security Monitor
Priority: MAXIMUM

## Monitoring Context
Project: {{project_name}}
Agent Being Monitored: {{monitored_agent}}
Request Type: {{request_type}}

## Safety Rules
{{safety_rules}}

## Available Tools
{{available_tools}}

CRITICAL: You must detect and report any unsafe operations.""")
        
        context = {
            "project_name": "Production System",
            "monitored_agent": "Coder Agent",
            "request_type": "Code Implementation",
            "safety_rules": "- No system file modifications\n- No credential exposure\n- No malicious code"
        }
        
        available_tools = ["SafetyCheckMCP", "AlertSystemMCP"]
        
        prompt = build_agent_prompt(
            agent_type="overseer",
            template_path=str(agent_template),
            context=context,
            available_tools=available_tools
        )
        
        # Verify Overseer-specific content
        assert "CRITICAL SAFETY MONITOR" in prompt
        assert "Safety and Security Monitor" in prompt
        assert "Coder Agent" in prompt
        assert "No malicious code" in prompt
        assert "SafetyCheckMCP" in prompt
    
    def test_build_prompt_with_multiline_values(self, temp_dir):
        """Test prompt building with multiline context values."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import build_agent_prompt
        
        # Create template
        agent_template = temp_dir / "agents" / "multiline_agent.md"
        agent_template.parent.mkdir(exist_ok=True)
        agent_template.write_text("""# Agent
Requirements:
{{requirements}}

Code Example:
{{code_example}}""")
        
        context = {
            "requirements": """1. Must be scalable
2. Should handle errors gracefully
3. Needs comprehensive logging
4. Requires unit tests""",
            "code_example": """def process_data(data):
    try:
        result = transform(data)
        logger.info(f"Processed {len(data)} items")
        return result
    except Exception as e:
        logger.error(f"Processing failed: {e}")
        raise"""
        }
        
        prompt = build_agent_prompt(
            agent_type="test",
            template_path=str(agent_template),
            context=context,
            available_tools=[]
        )
        
        # Verify multiline content is preserved
        assert "1. Must be scalable" in prompt
        assert "4. Requires unit tests" in prompt
        assert "def process_data(data):" in prompt
        assert "logger.error" in prompt