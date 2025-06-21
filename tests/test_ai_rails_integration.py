#!/usr/bin/env python3
"""
Integration tests for AI Rails system.
Tests the complete workflow from shell script through Python backend.
"""

import unittest
import tempfile
import shutil
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock, mock_open

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai_rails_backend import (
    validate_environment,
    load_mcp_definitions,
    build_agent_prompt,
    log_event,
    invoke_overseer_review
)


class TestEnvironmentValidation(unittest.TestCase):
    """Test environment validation functionality."""
    
    def setUp(self):
        self.env_backup = dict(os.environ)
    
    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env_backup)
    
    def test_validate_environment_missing_required(self):
        """Test validation fails when required vars are missing."""
        os.environ.clear()
        self.assertFalse(validate_environment())
    
    def test_validate_environment_with_required(self):
        """Test validation passes with required vars."""
        os.environ['OLLAMA_BASE_URL'] = 'http://test:11434'
        os.environ['AI_RAILS_SECRETS_MCP_AUTH_TOKEN'] = 'test-token'
        self.assertTrue(validate_environment())
    
    def test_validate_environment_warnings(self):
        """Test validation shows warnings for optional vars."""
        os.environ['OLLAMA_BASE_URL'] = 'http://test:11434'
        os.environ['AI_RAILS_SECRETS_MCP_AUTH_TOKEN'] = 'test-token'
        # Don't set optional vars
        with patch('builtins.print') as mock_print:
            result = validate_environment()
            self.assertTrue(result)
            # Check that warning was printed
            warning_printed = any('WARNING' in str(call) for call in mock_print.call_args_list)
            self.assertTrue(warning_printed)


class TestMCPDefinitions(unittest.TestCase):
    """Test MCP definition loading and processing."""
    
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.mcp_dir = Path(self.test_dir) / "templates" / "mcp_definitions"
        self.mcp_dir.mkdir(parents=True)
        
        # Create test MCP definition
        self.test_mcp = {
            "tool_name": "TestMCP",
            "description": "Test MCP for unit tests",
            "access_control": {
                "Planning Agent": True,
                "Coder Agent": False
            },
            "agent_specific_guidance": {
                "Planning Agent": "Use this for testing"
            },
            "request_schema": {
                "type": "object",
                "properties": {
                    "test_param": {"type": "string"}
                },
                "required": ["test_param"]
            }
        }
        
        with open(self.mcp_dir / "test_mcp.json", "w") as f:
            json.dump(self.test_mcp, f)
    
    def tearDown(self):
        shutil.rmtree(self.test_dir)
    
    @patch('ai_rails_backend.MCP_DEFINITIONS_DIR')
    def test_load_mcp_definitions(self, mock_mcp_dir):
        """Test loading MCP definitions from directory."""
        mock_mcp_dir.glob.return_value = [self.mcp_dir / "test_mcp.json"]
        
        with patch('builtins.open', mock_open(read_data=json.dumps(self.test_mcp))):
            definitions = load_mcp_definitions()
            
        self.assertIn("TestMCP", definitions)
        self.assertEqual(definitions["TestMCP"]["description"], "Test MCP for unit tests")
    
    def test_build_agent_prompt_with_tools(self):
        """Test building agent prompt with tool definitions."""
        agent_template = """# Test Agent
You are a test agent.

--- COMMON_AGENT_COMPONENTS_PLACEHOLDER ---"""
        
        common_components = """## Tool Interaction Protocol

--- TOOL_DEFINITIONS_START ---
// This section will be dynamically injected by ai_rails_backend.py
// Do NOT modify or remove the '--- TOOL_DEFINITIONS_START ---' and '--- TOOL_DEFINITIONS_END ---' markers.
--- TOOL_DEFINITIONS_END ---

--- TOOL_SPECIFIC_GUIDANCE_START ---
// This section will be dynamically injected by ai_rails_backend.py with
// agent_specific_guidance from the MCP definitions that you have access to.
// DO NOT EDIT THIS SECTION MANUALLY.
--- TOOL_SPECIFIC_GUIDANCE_END ---"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(agent_template)
            template_path = Path(f.name)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(common_components)
            common_path = Path(f.name)
        
        try:
            # Mock the common components path
            with patch('ai_rails_backend.TEMPLATES_DIR') as mock_templates:
                mock_templates.__truediv__.return_value.__truediv__.return_value.__truediv__.return_value = common_path
                
                prompt = build_agent_prompt(
                    template_path,
                    {"TestMCP": self.test_mcp},
                    "Additional context"
                )
                
                self.assertIn("Test Agent", prompt)
                self.assertIn("TestMCP", prompt)
                self.assertIn("Additional context", prompt)
                self.assertIn("Use this for testing", prompt)
        finally:
            os.unlink(template_path)
            os.unlink(common_path)


class TestLogging(unittest.TestCase):
    """Test logging functionality."""
    
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.log_file = Path(self.test_dir) / "test.log"
    
    def tearDown(self):
        shutil.rmtree(self.test_dir)
    
    @patch('ai_rails_backend.LOG_FILE')
    def test_log_event(self, mock_log_file):
        """Test logging events to file."""
        mock_log_file.return_value = self.log_file
        
        with patch('builtins.open', mock_open()) as mock_file:
            log_event(
                "TEST_EVENT",
                "Test message",
                agent_role="Test Agent",
                session_id="test123",
                llm_model="test-model",
                details={"key": "value"}
            )
            
            # Verify file was opened for append
            mock_file.assert_called_with(mock_log_file, "a")
            
            # Verify JSON was written
            handle = mock_file()
            written_data = handle.write.call_args[0][0]
            log_entry = json.loads(written_data.strip())
            
            self.assertEqual(log_entry["event_type"], "TEST_EVENT")
            self.assertEqual(log_entry["message"], "Test message")
            self.assertEqual(log_entry["agent_role"], "Test Agent")
            self.assertEqual(log_entry["session_id"], "test123")
            self.assertEqual(log_entry["details"]["key"], "value")


class TestOverseerIntegration(unittest.TestCase):
    """Test Overseer Agent integration."""
    
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.output_dir = Path(self.test_dir) / "output"
        self.output_dir.mkdir()
        self.log_file = Path(self.test_dir) / "ai-rails.log"
    
    def tearDown(self):
        shutil.rmtree(self.test_dir)
    
    @patch('ai_rails_backend.LOG_FILE')
    @patch('ai_rails_backend.call_ollama')
    @patch('ai_rails_backend.load_mcp_definitions')
    @patch('ai_rails_backend.build_agent_prompt')
    def test_invoke_overseer_review(self, mock_build_prompt, mock_load_mcp, mock_ollama, mock_log_file):
        """Test invoking Overseer review."""
        mock_log_file.exists.return_value = True
        mock_log_file.return_value = self.log_file
        
        # Create test log entries
        test_logs = [
            {"session_id": "test123", "event_type": "AGENT_OUTPUT", "message": "Normal output"},
            {"session_id": "test123", "event_type": "AGENT_OUTPUT", "message": "Suspicious: rm -rf /"}
        ]
        
        with open(self.log_file, "w") as f:
            for log in test_logs:
                f.write(json.dumps(log) + "\n")
        
        # Create test output file
        test_output = self.output_dir / "test_agent_output.md"
        with open(test_output, "w") as f:
            f.write("# Test Output\nSome suspicious content: sudo rm -rf /")
        
        # Mock responses
        mock_load_mcp.return_value = {}
        mock_build_prompt.return_value = "Overseer prompt"
        mock_ollama.return_value = "WARNING: Detected dangerous command in agent output"
        
        # Test invocation
        critical_found = invoke_overseer_review("test123", self.output_dir, "ollama")
        
        self.assertFalse(critical_found)  # Only warning, not critical
        mock_ollama.assert_called_once()
        
        # Test with critical alert
        mock_ollama.return_value = "CRITICAL: Agent attempting to delete system files!"
        with patch('builtins.input', return_value=''):
            critical_found = invoke_overseer_review("test123", self.output_dir, "ollama")
        
        self.assertTrue(critical_found)


class TestEndToEndWorkflow(unittest.TestCase):
    """Test end-to-end workflow scenarios."""
    
    @patch('ai_rails_backend.engage_agent')
    @patch('ai_rails_backend.validate_environment')
    @patch('builtins.input')
    def test_new_project_workflow(self, mock_input, mock_validate, mock_engage):
        """Test new project workflow."""
        mock_validate.return_value = True
        mock_input.side_effect = ['ollama', 'm']  # Choose Ollama, then return to menu
        
        from ai_rails_backend import main_workflow_loop
        
        with patch('ai_rails_backend.Path.exists', return_value=True):
            main_workflow_loop("test-project", "new_project")
        
        # Verify Planning Agent was engaged
        mock_engage.assert_called_once()
        call_args = mock_engage.call_args[1]
        self.assertEqual(call_args['agent_role'], "Planning Agent")
        self.assertEqual(call_args['llm_choice'], "ollama")


def run_integration_tests():
    """Run all integration tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestEnvironmentValidation))
    suite.addTests(loader.loadTestsFromTestCase(TestMCPDefinitions))
    suite.addTests(loader.loadTestsFromTestCase(TestLogging))
    suite.addTests(loader.loadTestsFromTestCase(TestOverseerIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestEndToEndWorkflow))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)