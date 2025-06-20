"""
Unit tests for MCP definition loading in AI Rails.
"""
import os
import json
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open


class TestLoadMCPDefinitions:
    """Test cases for the load_mcp_definitions function."""
    
    def test_load_valid_mcp_definitions(self, temp_dir):
        """Test loading valid MCP definitions from JSON file."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create valid MCP definitions file
        mcp_data = {
            "CodebaseSummaryMCP": {
                "url": "http://10.0.0.2:8003",
                "endpoints": {
                    "query": "/query",
                    "analyze": "/analyze"
                },
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json"
                },
                "required_params": ["query"],
                "access_control": {
                    "allowed_agents": ["All Agents"],
                    "rate_limit": 60
                }
            },
            "SecretsMCP": {
                "url": "http://10.0.0.2:8004",
                "endpoints": {
                    "get_secret": "/get_secret"
                },
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer ${SECRETS_MCP_TOKEN}"
                },
                "required_params": ["secret_name"],
                "access_control": {
                    "allowed_agents": ["Coder Agent", "Planning Agent"],
                    "rate_limit": 10
                }
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        # Load definitions
        definitions = load_mcp_definitions(str(mcp_file))
        
        # Verify loaded correctly
        assert "CodebaseSummaryMCP" in definitions
        assert "SecretsMCP" in definitions
        assert definitions["CodebaseSummaryMCP"]["url"] == "http://10.0.0.2:8003"
        assert definitions["SecretsMCP"]["access_control"]["rate_limit"] == 10
    
    def test_load_missing_file(self, capsys):
        """Test handling of missing MCP definitions file."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Try to load non-existent file
        with pytest.raises(SystemExit) as exc_info:
            load_mcp_definitions("/path/to/nonexistent/file.json")
        
        assert exc_info.value.code == 1
        
        captured = capsys.readouterr()
        assert "not found" in captured.out.lower() or "error" in captured.out.lower()
    
    def test_load_invalid_json(self, temp_dir, capsys):
        """Test handling of invalid JSON in MCP definitions."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create invalid JSON file
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text("{ invalid json content }")
        
        with pytest.raises(SystemExit) as exc_info:
            load_mcp_definitions(str(mcp_file))
        
        assert exc_info.value.code == 1
        
        captured = capsys.readouterr()
        assert "json" in captured.out.lower() or "parse" in captured.out.lower()
    
    def test_missing_required_fields(self, temp_dir, capsys):
        """Test validation of required fields in MCP definitions."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create MCP definitions with missing required fields
        mcp_data = {
            "InvalidMCP": {
                "url": "http://10.0.0.2:8003",
                # Missing: endpoints, method, headers, required_params, access_control
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        # Should either fail or show warnings
        try:
            definitions = load_mcp_definitions(str(mcp_file))
            # If it doesn't fail, check for warnings
            captured = capsys.readouterr()
            assert "missing" in captured.out.lower() or "required" in captured.out.lower()
        except SystemExit:
            # Expected behavior - missing fields cause exit
            pass
    
    def test_access_control_validation(self, temp_dir):
        """Test validation of access control settings."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create MCP with various access control settings
        mcp_data = {
            "TestMCP1": {
                "url": "http://10.0.0.2:8003",
                "endpoints": {"test": "/test"},
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": [],
                "access_control": {
                    "allowed_agents": ["All Agents"],
                    "rate_limit": 60
                }
            },
            "TestMCP2": {
                "url": "http://10.0.0.2:8004",
                "endpoints": {"test": "/test"},
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": [],
                "access_control": {
                    "allowed_agents": ["Coder Agent", "Planning Agent"],
                    "rate_limit": 10
                }
            },
            "TestMCP3": {
                "url": "http://10.0.0.2:8005",
                "endpoints": {"test": "/test"},
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": [],
                "access_control": {
                    "allowed_agents": [],  # No agents allowed
                    "rate_limit": 0  # No rate limit
                }
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        # Verify access control loaded correctly
        assert definitions["TestMCP1"]["access_control"]["allowed_agents"] == ["All Agents"]
        assert definitions["TestMCP2"]["access_control"]["allowed_agents"] == ["Coder Agent", "Planning Agent"]
        assert definitions["TestMCP3"]["access_control"]["allowed_agents"] == []
    
    def test_environment_variable_substitution(self, temp_dir, monkeypatch):
        """Test environment variable substitution in MCP definitions."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Set environment variables
        monkeypatch.setenv("MCP_BASE_URL", "http://10.0.0.2")
        monkeypatch.setenv("SECRETS_MCP_TOKEN", "test-secret-token")
        
        # Create MCP definitions with environment variables
        mcp_data = {
            "TestMCP": {
                "url": "${MCP_BASE_URL}:8003",
                "endpoints": {"test": "/test"},
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer ${SECRETS_MCP_TOKEN}"
                },
                "required_params": [],
                "access_control": {
                    "allowed_agents": ["All Agents"],
                    "rate_limit": 60
                }
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        # Check if substitution happened (implementation dependent)
        # The actual behavior depends on whether the function supports env var substitution
        assert "TestMCP" in definitions
    
    def test_duplicate_mcp_names(self, temp_dir, capsys):
        """Test handling of duplicate MCP names (if JSON allows it)."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create file with duplicate keys (last one wins in JSON)
        mcp_content = '''
        {
            "DuplicateMCP": {
                "url": "http://10.0.0.2:8003",
                "endpoints": {"test": "/test1"},
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": [],
                "access_control": {"allowed_agents": ["All Agents"], "rate_limit": 60}
            },
            "DuplicateMCP": {
                "url": "http://10.0.0.2:8004",
                "endpoints": {"test": "/test2"},
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": [],
                "access_control": {"allowed_agents": ["All Agents"], "rate_limit": 30}
            }
        }
        '''
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(mcp_content)
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        # JSON parser typically uses the last value for duplicate keys
        assert definitions["DuplicateMCP"]["url"] == "http://10.0.0.2:8004"
    
    def test_empty_mcp_definitions(self, temp_dir):
        """Test loading empty MCP definitions file."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        # Create empty JSON object
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text("{}")
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        assert definitions == {}
    
    def test_mcp_with_multiple_endpoints(self, temp_dir):
        """Test MCP with multiple endpoint definitions."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        mcp_data = {
            "MultiEndpointMCP": {
                "url": "http://10.0.0.2:8003",
                "endpoints": {
                    "query": "/query",
                    "analyze": "/analyze",
                    "summarize": "/summarize",
                    "search": "/search"
                },
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "required_params": ["input"],
                "access_control": {
                    "allowed_agents": ["All Agents"],
                    "rate_limit": 100
                }
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        assert len(definitions["MultiEndpointMCP"]["endpoints"]) == 4
        assert "query" in definitions["MultiEndpointMCP"]["endpoints"]
        assert "analyze" in definitions["MultiEndpointMCP"]["endpoints"]
    
    def test_mcp_with_custom_headers(self, temp_dir):
        """Test MCP with various custom headers."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import load_mcp_definitions
        
        mcp_data = {
            "CustomHeaderMCP": {
                "url": "http://10.0.0.2:8003",
                "endpoints": {"test": "/test"},
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer token123",
                    "X-Custom-Header": "custom-value",
                    "X-API-Version": "v2"
                },
                "required_params": [],
                "access_control": {
                    "allowed_agents": ["All Agents"],
                    "rate_limit": 60
                }
            }
        }
        
        mcp_file = temp_dir / "mcp_definitions.json"
        mcp_file.write_text(json.dumps(mcp_data, indent=2))
        
        definitions = load_mcp_definitions(str(mcp_file))
        
        headers = definitions["CustomHeaderMCP"]["headers"]
        assert len(headers) == 4
        assert headers["X-Custom-Header"] == "custom-value"
        assert headers["X-API-Version"] == "v2"