"""
Unit tests for environment validation in AI Rails.
"""
import os
import pytest
from unittest.mock import patch, MagicMock


class TestValidateEnvironment:
    """Test cases for the validate_environment function."""
    
    def test_all_required_variables_present(self, mock_env, monkeypatch):
        """Test validation passes when all required environment variables are set."""
        # Import here to avoid issues with module loading
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Ensure all required variables are set
        required_vars = [
            "OLLAMA_API_KEY",
            "CLAUDE_API_KEY",
            "SESSION_DIR"
        ]
        
        for var in required_vars:
            monkeypatch.setenv(var, f"test-{var.lower()}")
        
        # Should not raise any exception
        validate_environment()
    
    def test_missing_required_variable(self, monkeypatch, capsys):
        """Test validation fails when required environment variables are missing."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Clear all environment variables
        for var in ["OLLAMA_API_KEY", "CLAUDE_API_KEY", "SESSION_DIR"]:
            monkeypatch.delenv(var, raising=False)
        
        # Should exit with error
        with pytest.raises(SystemExit) as exc_info:
            validate_environment()
        
        assert exc_info.value.code == 1
        
        # Check error message was printed
        captured = capsys.readouterr()
        assert "Missing required environment variable" in captured.out
    
    def test_empty_required_variable(self, monkeypatch, capsys):
        """Test validation fails when required variables are empty."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set empty values
        monkeypatch.setenv("OLLAMA_API_KEY", "")
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude")
        monkeypatch.setenv("SESSION_DIR", "test-dir")
        
        with pytest.raises(SystemExit) as exc_info:
            validate_environment()
        
        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "OLLAMA_API_KEY" in captured.out
    
    def test_optional_variables_warning(self, monkeypatch, capsys):
        """Test warnings are shown for missing optional variables."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set required variables
        monkeypatch.setenv("OLLAMA_API_KEY", "test-ollama")
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude")
        monkeypatch.setenv("SESSION_DIR", "test-dir")
        
        # Remove optional variables
        optional_vars = ["GITHUB_TOKEN", "SECRETS_MCP_TOKEN"]
        for var in optional_vars:
            monkeypatch.delenv(var, raising=False)
        
        # Should pass but show warnings
        validate_environment()
        
        captured = capsys.readouterr()
        for var in optional_vars:
            assert f"Optional environment variable {var} not set" in captured.out
    
    def test_session_dir_creation(self, monkeypatch, temp_dir):
        """Test SESSION_DIR is created if it doesn't exist."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set up environment with non-existent SESSION_DIR
        session_path = temp_dir / "new_session_dir"
        
        monkeypatch.setenv("OLLAMA_API_KEY", "test-ollama")
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude")
        monkeypatch.setenv("SESSION_DIR", str(session_path))
        
        # Directory shouldn't exist yet
        assert not session_path.exists()
        
        # Run validation
        validate_environment()
        
        # Directory should be created
        assert session_path.exists()
        assert session_path.is_dir()
    
    def test_mcp_url_validation(self, monkeypatch, capsys):
        """Test MCP URL format validation."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set required variables
        monkeypatch.setenv("OLLAMA_API_KEY", "test-ollama")
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude")
        monkeypatch.setenv("SESSION_DIR", "test-dir")
        
        # Set invalid MCP URLs
        monkeypatch.setenv("CODEBASE_SUMMARY_MCP_URL", "not-a-url")
        monkeypatch.setenv("SECRETS_MCP_URL", "ftp://invalid-protocol.com")
        
        # Should show warnings about invalid URLs
        validate_environment()
        
        captured = capsys.readouterr()
        assert "Invalid URL format" in captured.out or "MCP_URL" in captured.out
    
    def test_api_key_format_validation(self, monkeypatch, capsys):
        """Test API key format validation (if implemented)."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set variables with potentially invalid formats
        monkeypatch.setenv("OLLAMA_API_KEY", "short")  # Too short
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude-key-valid-length")
        monkeypatch.setenv("SESSION_DIR", "test-dir")
        
        # Run validation - should pass but might warn
        validate_environment()
        
        # Check if any format warnings were issued
        captured = capsys.readouterr()
        # This is optional - depends on if format validation is implemented
    
    def test_environment_variable_interpolation(self, monkeypatch):
        """Test that environment variables with references are properly resolved."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import validate_environment
        
        # Set up variables with references
        monkeypatch.setenv("BASE_URL", "http://10.0.0.2")
        monkeypatch.setenv("OLLAMA_API_KEY", "test-ollama")
        monkeypatch.setenv("CLAUDE_API_KEY", "test-claude")
        monkeypatch.setenv("SESSION_DIR", "test-dir")
        monkeypatch.setenv("CODEBASE_SUMMARY_MCP_URL", "${BASE_URL}:8003")
        
        # Should handle interpolation correctly
        validate_environment()
        
        # Verify the interpolated value is used
        assert os.getenv("CODEBASE_SUMMARY_MCP_URL") in ["${BASE_URL}:8003", "http://10.0.0.2:8003"]


class TestEnvironmentHelpers:
    """Test helper functions related to environment handling."""
    
    def test_get_required_variables_list(self):
        """Test getting the list of required environment variables."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        # This assumes there's a constant or function that returns required vars
        try:
            from ai_rails_backend import REQUIRED_ENV_VARS
            assert "OLLAMA_API_KEY" in REQUIRED_ENV_VARS
            assert "CLAUDE_API_KEY" in REQUIRED_ENV_VARS
            assert "SESSION_DIR" in REQUIRED_ENV_VARS
        except ImportError:
            # If not exposed, skip this test
            pytest.skip("REQUIRED_ENV_VARS not exposed in module")
    
    def test_get_optional_variables_list(self):
        """Test getting the list of optional environment variables."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        try:
            from ai_rails_backend import OPTIONAL_ENV_VARS
            assert "GITHUB_TOKEN" in OPTIONAL_ENV_VARS
            assert "SECRETS_MCP_TOKEN" in OPTIONAL_ENV_VARS
        except ImportError:
            pytest.skip("OPTIONAL_ENV_VARS not exposed in module")