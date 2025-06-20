#!/bin/bash
# AI Rails MCP Services Setup Script for Systemd
# This script sets up MCP services on the AI Workhorse server

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
MCP_BASE_DIR="/opt/mcp-services"
MCP_USER="mcp-service"
MCP_GROUP="mcp-service"
SYSTEMD_DIR="/etc/systemd/system"
PYTHON_VERSION="3.9"

# Function to print colored output
print_status() {
    echo -e "${GREEN}[+]${NC} $1"
}

print_error() {
    echo -e "${RED}[!]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[*]${NC} $1"
}

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   print_error "This script must be run as root"
   exit 1
fi

# Function to create MCP user if it doesn't exist
setup_mcp_user() {
    print_status "Setting up MCP service user..."
    
    if ! id "$MCP_USER" &>/dev/null; then
        useradd -r -m -d "$MCP_BASE_DIR" -s /bin/bash "$MCP_USER"
        print_status "Created user: $MCP_USER"
    else
        print_warning "User $MCP_USER already exists"
    fi
}

# Function to setup directory structure
setup_directories() {
    print_status "Setting up directory structure..."
    
    # Create base directory
    mkdir -p "$MCP_BASE_DIR"
    chown "$MCP_USER:$MCP_GROUP" "$MCP_BASE_DIR"
    chmod 755 "$MCP_BASE_DIR"
    
    # Create directories for each service
    local services=("codebase-mcp" "secrets-mcp" "context7-mcp" "brave-search-mcp")
    
    for service in "${services[@]}"; do
        local service_dir="$MCP_BASE_DIR/$service"
        mkdir -p "$service_dir"/{cache,logs}
        chown -R "$MCP_USER:$MCP_GROUP" "$service_dir"
        chmod -R 755 "$service_dir"
        print_status "Created directory for $service"
    done
}

# Function to setup Python virtual environments
setup_venvs() {
    print_status "Setting up Python virtual environments..."
    
    local services=("codebase-mcp" "secrets-mcp" "context7-mcp" "brave-search-mcp")
    
    for service in "${services[@]}"; do
        local service_dir="$MCP_BASE_DIR/$service"
        
        if [[ ! -d "$service_dir/venv" ]]; then
            print_status "Creating venv for $service..."
            sudo -u "$MCP_USER" python$PYTHON_VERSION -m venv "$service_dir/venv"
            
            # Upgrade pip
            sudo -u "$MCP_USER" "$service_dir/venv/bin/python" -m pip install --upgrade pip
        else
            print_warning "Venv already exists for $service"
        fi
    done
}

# Function to copy systemd service template
install_systemd_template() {
    print_status "Installing systemd service template..."
    
    local template_file="mcp-service@.service"
    local template_path="$(dirname "$0")/templates/$template_file"
    
    if [[ -f "$template_path" ]]; then
        cp "$template_path" "$SYSTEMD_DIR/"
        chmod 644 "$SYSTEMD_DIR/$template_file"
        print_status "Installed systemd template"
    else
        print_error "Template file not found: $template_path"
        exit 1
    fi
}

# Function to create sample service files
create_sample_services() {
    print_status "Creating sample service files..."
    
    # CodebaseSummaryMCP
    cat > "$MCP_BASE_DIR/codebase-mcp/server.py" << 'EOF'
#!/usr/bin/env python3
"""
Codebase Summary MCP Service
Provides code analysis and summary capabilities
"""
import os
import sys
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Codebase Summary MCP")

# CORS configuration - only allow from AI Rails orchestrator
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://10.0.0.1:*", "http://192.168.1.209:*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    path: str = "."
    max_depth: int = 3

class QueryResponse(BaseModel):
    status: str
    query: str
    path: str
    summary: str
    files_analyzed: int
    relevant_files: list

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "codebase-summary-mcp"}

@app.post("/query")
async def query_codebase(request: QueryRequest):
    """Query the codebase for information"""
    try:
        # TODO: Implement actual codebase analysis logic
        # For now, return mock response
        return QueryResponse(
            status="success",
            query=request.query,
            path=request.path,
            summary=f"Analysis of {request.path} for query: {request.query}",
            files_analyzed=42,
            relevant_files=["src/main.py", "src/utils.py", "tests/test_main.py"]
        )
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    host = os.getenv("HOST", "10.0.0.2")
    port = int(os.getenv("PORT", "8003"))
    
    logger.info(f"Starting Codebase Summary MCP on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
EOF

    # Create requirements.txt for codebase-mcp
    cat > "$MCP_BASE_DIR/codebase-mcp/requirements.txt" << 'EOF'
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
python-dotenv==1.0.0
aiofiles==23.2.1
EOF

    # SecretsMCP
    cat > "$MCP_BASE_DIR/secrets-mcp/server.py" << 'EOF'
#!/usr/bin/env python3
"""
Secrets MCP Service
Secure secrets management for AI Rails
"""
import os
import sys
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
import uvicorn
import logging
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Secrets MCP")

# API Key authentication
API_KEY_HEADER = APIKeyHeader(name="X-API-Key")
VALID_API_KEY = os.getenv("SECRETS_MCP_API_KEY", "change-me-in-production")

async def verify_api_key(api_key: str = Depends(API_KEY_HEADER)):
    """Verify API key for authentication"""
    if api_key != VALID_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key

class SecretRequest(BaseModel):
    secret_name: str
    project_name: Optional[str] = None

class SecretResponse(BaseModel):
    secret_name: str
    value: str
    status: str
    project: Optional[str] = None

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "secrets-mcp"}

@app.post("/get_secret", dependencies=[Depends(verify_api_key)])
async def get_secret(request: SecretRequest):
    """Retrieve a secret value"""
    try:
        # Determine which project's secrets to use
        project_prefix = ""
        if request.project_name:
            project_prefix = f"{request.project_name.upper().replace('-', '_')}_"
        
        # Try project-specific first, then fall back to default
        env_key = f"{project_prefix}{request.secret_name}"
        value = os.getenv(env_key)
        
        if not value and project_prefix:
            # Try without prefix as fallback
            value = os.getenv(request.secret_name)
        
        if not value:
            # Try with DEFAULT_ prefix
            value = os.getenv(f"DEFAULT_{request.secret_name}")
        
        if value:
            logger.info(f"Secret retrieved: {request.secret_name} (project: {request.project_name})")
            return SecretResponse(
                secret_name=request.secret_name,
                value=value,
                status="success",
                project=request.project_name
            )
        else:
            logger.warning(f"Secret not found: {request.secret_name}")
            raise HTTPException(status_code=404, detail=f"Secret '{request.secret_name}' not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving secret: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    host = os.getenv("HOST", "10.0.0.2")
    port = int(os.getenv("PORT", "8004"))
    
    logger.info(f"Starting Secrets MCP on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
EOF

    # Create requirements.txt for secrets-mcp
    cat > "$MCP_BASE_DIR/secrets-mcp/requirements.txt" << 'EOF'
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
python-dotenv==1.0.0
cryptography==41.0.7
EOF

    # Set proper permissions
    chown -R "$MCP_USER:$MCP_GROUP" "$MCP_BASE_DIR"
    chmod +x "$MCP_BASE_DIR"/*/server.py
}

# Function to create environment files
create_env_files() {
    print_status "Creating environment files..."
    
    # Create .env for secrets-mcp (most sensitive)
    cat > "$MCP_BASE_DIR/secrets-mcp/.env" << 'EOF'
# Secrets MCP Configuration
SECRETS_MCP_API_KEY=change-this-to-secure-key
LOG_LEVEL=INFO
EOF
    chmod 600 "$MCP_BASE_DIR/secrets-mcp/.env"
    chown "$MCP_USER:$MCP_GROUP" "$MCP_BASE_DIR/secrets-mcp/.env"
    
    # Create .env for codebase-mcp
    cat > "$MCP_BASE_DIR/codebase-mcp/.env" << 'EOF'
# Codebase MCP Configuration
PORT=8003
CACHE_TTL=300
MAX_FILE_SIZE=10485760
EOF
    chmod 644 "$MCP_BASE_DIR/codebase-mcp/.env"
    chown "$MCP_USER:$MCP_GROUP" "$MCP_BASE_DIR/codebase-mcp/.env"
}

# Function to enable and start services
enable_services() {
    print_status "Enabling systemd services..."
    
    systemctl daemon-reload
    
    local services=("codebase-mcp" "secrets-mcp")
    
    for service in "${services[@]}"; do
        print_status "Enabling mcp-service@$service..."
        systemctl enable "mcp-service@$service"
    done
}

# Function to start services
start_services() {
    print_status "Starting MCP services..."
    
    local services=("codebase-mcp" "secrets-mcp")
    
    for service in "${services[@]}"; do
        print_status "Starting mcp-service@$service..."
        systemctl start "mcp-service@$service"
        
        # Check if service started successfully
        if systemctl is-active --quiet "mcp-service@$service"; then
            print_status "$service started successfully"
        else
            print_error "$service failed to start"
            journalctl -u "mcp-service@$service" --no-pager -n 20
        fi
    done
}

# Function to show service status
show_status() {
    print_status "MCP Service Status:"
    echo ""
    
    local services=("codebase-mcp" "secrets-mcp")
    
    for service in "${services[@]}"; do
        echo "=== mcp-service@$service ==="
        systemctl status "mcp-service@$service" --no-pager || true
        echo ""
    done
}

# Main execution
main() {
    print_status "AI Rails MCP Services Setup"
    print_status "=========================="
    
    # Run setup steps
    setup_mcp_user
    setup_directories
    setup_venvs
    install_systemd_template
    create_sample_services
    create_env_files
    enable_services
    
    print_status "Setup complete!"
    print_warning "Please update the .env files with your actual configuration"
    print_warning "Global environment file should be at: /home/workhorse/.config/mcp/.env"
    
    echo ""
    read -p "Do you want to start the services now? (y/n) " -n 1 -r
    echo ""
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        start_services
        show_status
    else
        print_status "You can start services manually with:"
        echo "  systemctl start mcp-service@codebase-mcp"
        echo "  systemctl start mcp-service@secrets-mcp"
    fi
    
    print_status "Useful commands:"
    echo "  journalctl -u mcp-service@codebase-mcp -f    # View logs"
    echo "  systemctl restart mcp-service@secrets-mcp     # Restart service"
    echo "  systemctl status mcp-service@*                # Check all MCP services"
}

# Run main function
main "$@"