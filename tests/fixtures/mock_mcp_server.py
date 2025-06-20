"""
Mock MCP Server implementation for testing AI Rails MCP interactions.
"""
import json
import time
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum
from http.server import BaseHTTPRequestHandler
from unittest.mock import MagicMock


class MCPResponseType(Enum):
    """Types of MCP responses."""
    SUCCESS = "success"
    ERROR = "error"
    AUTH_FAILURE = "auth_failure"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    MALFORMED = "malformed"


class MockMCPServer:
    """
    Simulates MCP HTTP endpoints for testing.
    
    Features:
    - HTTP endpoint simulation
    - Configurable responses per MCP type
    - Error injection capabilities
    - Authentication simulation
    - Rate limiting simulation
    """
    
    def __init__(self):
        """Initialize MockMCPServer with default configurations."""
        self.endpoints: Dict[str, Dict[str, Any]] = {}
        self.call_history: List[Dict[str, Any]] = []
        self.response_overrides: Dict[str, Any] = {}
        self.auth_tokens: Dict[str, str] = {
            "default": "test-token",
            "secrets": "secrets-test-token"
        }
        self.rate_limit_counts: Dict[str, int] = {}
        self.rate_limits: Dict[str, int] = {
            "CodebaseSummaryMCP": 60,
            "SecretsMCP": 10
        }
        
        # Initialize default MCP endpoints
        self._setup_default_endpoints()
    
    def _setup_default_endpoints(self):
        """Set up default MCP endpoint configurations."""
        # CodebaseSummaryMCP
        self.endpoints["CodebaseSummaryMCP"] = {
            "url": "http://10.0.0.2:8003",
            "endpoints": {
                "/query": self._handle_codebase_query,
                "/analyze": self._handle_codebase_analyze
            },
            "requires_auth": False
        }
        
        # SecretsMCP
        self.endpoints["SecretsMCP"] = {
            "url": "http://10.0.0.2:8004",
            "endpoints": {
                "/get_secret": self._handle_get_secret
            },
            "requires_auth": True
        }
        
        # N8NMCP
        self.endpoints["N8NMCP"] = {
            "url": "http://10.0.0.2:8005",
            "endpoints": {
                "/webhook": self._handle_webhook
            },
            "requires_auth": False
        }
    
    def configure_response(self, mcp_name: str, endpoint: str, response: Dict[str, Any]):
        """Configure a specific response for an MCP endpoint."""
        key = f"{mcp_name}:{endpoint}"
        self.response_overrides[key] = response
    
    def handle_request(self, 
                      mcp_name: str, 
                      endpoint: str, 
                      method: str = "POST",
                      headers: Optional[Dict[str, str]] = None,
                      data: Optional[Dict[str, Any]] = None,
                      response_type: MCPResponseType = MCPResponseType.SUCCESS) -> Tuple[int, Dict[str, Any]]:
        """
        Handle an MCP request and return appropriate response.
        
        Args:
            mcp_name: Name of the MCP service
            endpoint: Endpoint path
            method: HTTP method
            headers: Request headers
            data: Request data
            response_type: Type of response to simulate
            
        Returns:
            Tuple of (status_code, response_data)
        """
        # Record the request
        self.call_history.append({
            "mcp_name": mcp_name,
            "endpoint": endpoint,
            "method": method,
            "headers": headers,
            "data": data,
            "timestamp": time.time()
        })
        
        # Check for overrides
        override_key = f"{mcp_name}:{endpoint}"
        if override_key in self.response_overrides:
            return 200, self.response_overrides[override_key]
        
        # Check authentication if required
        if self._requires_auth(mcp_name) and not self._validate_auth(headers, mcp_name):
            return 401, {"status": "error", "message": "Authentication failed"}
        
        # Check rate limiting
        if self._is_rate_limited(mcp_name):
            return 429, {"status": "error", "message": "Rate limit exceeded"}
        
        # Handle different response types
        if response_type == MCPResponseType.TIMEOUT:
            time.sleep(30)  # Simulate timeout
            return 504, {"status": "error", "message": "Gateway timeout"}
        
        if response_type == MCPResponseType.ERROR:
            return 500, {"status": "error", "message": "Internal server error"}
        
        if response_type == MCPResponseType.MALFORMED:
            return 200, "Invalid JSON response"  # Return non-dict to simulate malformed response
        
        # Get the appropriate handler
        if mcp_name in self.endpoints:
            endpoint_handlers = self.endpoints[mcp_name].get("endpoints", {})
            if endpoint in endpoint_handlers:
                handler = endpoint_handlers[endpoint]
                return handler(data)
        
        # Default 404 response
        return 404, {"status": "error", "message": f"Endpoint {endpoint} not found"}
    
    def _requires_auth(self, mcp_name: str) -> bool:
        """Check if an MCP requires authentication."""
        return self.endpoints.get(mcp_name, {}).get("requires_auth", False)
    
    def _validate_auth(self, headers: Optional[Dict[str, str]], mcp_name: str) -> bool:
        """Validate authentication headers."""
        if not headers:
            return False
        
        auth_header = headers.get("Authorization", "")
        expected_token = self.auth_tokens.get(mcp_name.lower().replace("mcp", ""), self.auth_tokens["default"])
        expected_header = f"Bearer {expected_token}"
        
        return auth_header == expected_header
    
    def _is_rate_limited(self, mcp_name: str) -> bool:
        """Check if MCP is rate limited."""
        current_count = self.rate_limit_counts.get(mcp_name, 0)
        limit = self.rate_limits.get(mcp_name, 100)
        
        self.rate_limit_counts[mcp_name] = current_count + 1
        
        return current_count >= limit
    
    def _handle_codebase_query(self, data: Optional[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
        """Handle CodebaseSummaryMCP query endpoint."""
        if not data or "query" not in data:
            return 400, {"status": "error", "message": "Missing required parameter: query"}
        
        query = data["query"]
        
        # Simulate different responses based on query
        if "structure" in query.lower():
            response = {
                "status": "success",
                "data": """Project Structure:
├── src/
│   ├── main.py
│   ├── utils.py
│   └── models/
│       ├── __init__.py
│       └── user.py
├── tests/
│   ├── test_main.py
│   └── test_utils.py
├── docs/
│   └── README.md
└── requirements.txt"""
            }
        elif "dependencies" in query.lower():
            response = {
                "status": "success",
                "data": """Dependencies:
- fastapi==0.68.0
- pytest==7.4.0
- requests==2.31.0
- pydantic==1.10.0"""
            }
        else:
            response = {
                "status": "success",
                "data": f"Query result for: {query}"
            }
        
        return 200, response
    
    def _handle_codebase_analyze(self, data: Optional[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
        """Handle CodebaseSummaryMCP analyze endpoint."""
        return 200, {
            "status": "success",
            "analysis": {
                "total_files": 42,
                "total_lines": 1337,
                "languages": {"Python": 85, "JavaScript": 10, "Other": 5}
            }
        }
    
    def _handle_get_secret(self, data: Optional[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
        """Handle SecretsMCP get_secret endpoint."""
        if not data or "secret_name" not in data:
            return 400, {"status": "error", "message": "Missing required parameter: secret_name"}
        
        secret_name = data["secret_name"]
        
        # Simulate secret responses
        secrets = {
            "DATABASE_URL": "postgresql://user:pass@localhost/db",
            "API_KEY": "test-api-key-12345",
            "JWT_SECRET": "super-secret-jwt-key"
        }
        
        if secret_name in secrets:
            return 200, {
                "status": "success",
                "value": secrets[secret_name],
                "source": "test"
            }
        else:
            return 404, {
                "status": "error",
                "message": f"Secret '{secret_name}' not found"
            }
    
    def _handle_webhook(self, data: Optional[Dict[str, Any]]) -> Tuple[int, Dict[str, Any]]:
        """Handle N8NMCP webhook endpoint."""
        return 200, {
            "status": "success",
            "workflow_id": "test-workflow-123",
            "message": "Webhook triggered successfully"
        }
    
    def reset(self):
        """Reset the mock server to initial state."""
        self.call_history.clear()
        self.response_overrides.clear()
        self.rate_limit_counts.clear()
    
    def get_call_history(self, mcp_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get call history, optionally filtered by MCP name."""
        if mcp_name:
            return [call for call in self.call_history if call["mcp_name"] == mcp_name]
        return self.call_history.copy()
    
    def set_auth_token(self, mcp_name: str, token: str):
        """Set authentication token for a specific MCP."""
        self.auth_tokens[mcp_name.lower().replace("mcp", "")] = token
    
    def reset_rate_limits(self):
        """Reset rate limit counters."""
        self.rate_limit_counts.clear()


# Helper function to create a mock responses object
def create_mock_mcp_responses(mock_server: MockMCPServer):
    """
    Create a responses mock that uses the MockMCPServer.
    
    This is used with the `responses` library for HTTP mocking.
    """
    import responses
    
    def request_callback(request):
        """Callback to handle requests through MockMCPServer."""
        # Parse the URL to determine MCP and endpoint
        url_parts = request.url.split("/")
        
        # Determine MCP based on port or path
        if ":8003" in request.url:
            mcp_name = "CodebaseSummaryMCP"
        elif ":8004" in request.url:
            mcp_name = "SecretsMCP"
        elif ":8005" in request.url:
            mcp_name = "N8NMCP"
        else:
            mcp_name = "UnknownMCP"
        
        # Get endpoint (last part of URL)
        endpoint = f"/{url_parts[-1]}" if url_parts else "/"
        
        # Parse request data
        try:
            data = json.loads(request.body) if request.body else None
        except:
            data = None
        
        # Get response from mock server
        status_code, response_data = mock_server.handle_request(
            mcp_name=mcp_name,
            endpoint=endpoint,
            method=request.method,
            headers=dict(request.headers),
            data=data
        )
        
        # Return response
        if isinstance(response_data, dict):
            return (status_code, {}, json.dumps(response_data))
        else:
            return (status_code, {}, str(response_data))
    
    return request_callback


# Pre-configured mock instances
def create_working_mcp_mock() -> MockMCPServer:
    """Create a mock MCP server that returns successful responses."""
    return MockMCPServer()


def create_failing_mcp_mock() -> MockMCPServer:
    """Create a mock MCP server that simulates failures."""
    mock = MockMCPServer()
    mock.configure_response("CodebaseSummaryMCP", "/query", 
                          {"status": "error", "message": "Service unavailable"})
    mock.configure_response("SecretsMCP", "/get_secret",
                          {"status": "error", "message": "Database connection failed"})
    return mock