# AI Rails Testing Framework

This directory contains the comprehensive testing framework for the AI Rails system.

## Structure

```
tests/
├── __init__.py
├── conftest.py          # Shared fixtures and configuration
├── unit/                # Unit tests for individual functions
├── integration/         # Integration tests for component interactions
├── e2e/                # End-to-end workflow tests
├── safety/             # Safety and security tests
├── performance/        # Performance and load tests
└── fixtures/           # Test data and mock implementations
    ├── mock_llm.py     # Mock LLM for testing
    ├── mock_mcp_server.py  # Mock MCP server
    └── ...
```

## Running Tests

### Install Dependencies
```bash
pip install -r requirements-dev.txt
```

### Run All Tests
```bash
pytest
```

### Run Specific Test Categories
```bash
pytest tests/unit -v          # Unit tests only
pytest tests/integration -v   # Integration tests
pytest tests/safety -v        # Safety tests
pytest -m "not slow"         # Skip slow tests
```

### Run with Coverage
```bash
pytest --cov=. --cov-report=html
```

### Run in Parallel
```bash
pytest -n auto
```

## Test Categories

1. **Unit Tests**: Test individual functions in isolation
2. **Integration Tests**: Test component interactions
3. **E2E Tests**: Test complete user workflows
4. **Safety Tests**: Test security and prompt injection resistance
5. **Performance Tests**: Test response times and resource usage

## Mock Components

- **MockLLM**: Simulates Ollama and Claude responses
- **MockMCPServer**: Simulates MCP service endpoints
- **Fixtures**: Pre-configured test data and scenarios

## Writing New Tests

1. Place tests in appropriate category directory
2. Use fixtures from conftest.py
3. Follow naming convention: `test_<functionality>.py`
4. Use descriptive test names: `test_<scenario>_<expected_result>()`

## Phase 1 Completed Items

✅ Test directory structure created
✅ requirements-dev.txt with testing dependencies
✅ conftest.py with base fixtures
✅ MockLLM class implementation
✅ MockMCPServer class implementation
✅ Unit tests for validate_environment()
✅ Unit tests for load_mcp_definitions()
✅ Unit tests for build_agent_prompt()
✅ Unit tests for log_event()

## Next Steps (Phase 2)

- [ ] Integration tests for shell-python interaction
- [ ] Integration tests for python-MCP communication
- [ ] Integration tests for agent workflows
- [ ] Overseer agent testing
- [ ] Tool request flow testing