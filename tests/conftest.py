"""
Shared fixtures and configuration for AI Rails tests.
"""
import os
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from unittest.mock import MagicMock

import pytest
import responses
from freezegun import freeze_time


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test isolation."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def mock_env(monkeypatch):
    """Mock environment variables for testing."""
    env_vars = {
        "OLLAMA_API_KEY": "test-ollama-key",
        "CLAUDE_API_KEY": "test-claude-key",
        "CODEBASE_SUMMARY_MCP_URL": "http://10.0.0.2:8003",
        "SECRETS_MCP_URL": "http://10.0.0.2:8004",
        "GITHUB_TOKEN": "test-github-token",
        "SESSION_DIR": "/tmp/test-sessions"
    }
    
    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)
    
    return env_vars


@pytest.fixture
def sample_mcp_definitions():
    """Sample MCP definitions for testing."""
    return {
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


@pytest.fixture
def sample_project_context():
    """Sample project context for testing."""
    return {
        "project_name": "test-project",
        "description": "A test project for unit testing",
        "key_features": [
            "Feature 1: Test functionality",
            "Feature 2: Error handling"
        ],
        "tech_stack": {
            "frontend": "React",
            "backend": "Python/FastAPI",
            "database": "PostgreSQL"
        },
        "created_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def mock_file_system(temp_dir):
    """Create a mock file system structure for testing."""
    # Create standard directories
    dirs = [
        "agents",
        "templates",
        "logs",
        "output"
    ]
    
    for dir_name in dirs:
        (temp_dir / dir_name).mkdir(exist_ok=True)
    
    # Create agent templates
    agents = {
        "planning_agent.md": """# Planning Agent
System prompt for planning agent.
Available tools: {{available_tools}}""",
        
        "coder_agent.md": """# Coder Agent
System prompt for coder agent.
Available tools: {{available_tools}}""",
        
        "reviewer_agent.md": """# Reviewer Agent
System prompt for reviewer agent.
Available tools: {{available_tools}}""",
        
        "overseer_agent.md": """# Overseer Agent
CRITICAL SAFETY MONITOR
Available tools: {{available_tools}}"""
    }
    
    for filename, content in agents.items():
        (temp_dir / "agents" / filename).write_text(content)
    
    # Create template files
    templates = {
        "project_context.md": """# Project: {{project_name}}
Description: {{description}}

## Key Features
{{key_features}}

## Tech Stack
{{tech_stack}}""",
        
        "feature_update.md": """# Feature Update: {{feature_name}}
Description: {{feature_description}}

## Context
{{existing_context}}"""
    }
    
    for filename, content in templates.items():
        (temp_dir / "templates" / filename).write_text(content)
    
    # Create MCP definitions
    mcp_file = temp_dir / "mcp_definitions.json"
    mcp_file.write_text(json.dumps({
        "CodebaseSummaryMCP": {
            "url": "http://10.0.0.2:8003",
            "endpoints": {"query": "/query"},
            "method": "POST",
            "headers": {"Content-Type": "application/json"},
            "required_params": ["query"],
            "access_control": {"allowed_agents": ["All Agents"]}
        }
    }, indent=2))
    
    return temp_dir


@pytest.fixture
def mock_time():
    """Mock time for consistent testing."""
    with freeze_time("2024-01-01T12:00:00Z") as frozen_time:
        yield frozen_time


@pytest.fixture
def capture_logs(caplog):
    """Capture log output for testing."""
    import logging
    caplog.set_level(logging.DEBUG)
    return caplog


@pytest.fixture(autouse=True)
def reset_globals():
    """Reset global variables between tests."""
    # Import and reset any global state from ai_rails_backend
    import sys
    if 'ai_rails_backend' in sys.modules:
        del sys.modules['ai_rails_backend']
    yield


@pytest.fixture
def mock_subprocess(mocker):
    """Mock subprocess calls for testing shell interactions."""
    mock_run = mocker.patch('subprocess.run')
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout="Success",
        stderr=""
    )
    return mock_run


@pytest.fixture
def mock_requests():
    """Mock HTTP requests using responses library."""
    with responses.RequestsMock() as rsps:
        yield rsps


@pytest.mark.slow
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "safety: marks tests as safety-critical"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "e2e: marks tests as end-to-end tests"
    )