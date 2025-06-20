#!/bin/bash
# AI Rails Friend Setup Template
# This is a template - actual values will be provided separately by Colin

set -e

echo "🚀 AI Rails Remote Access Setup"
echo "================================"

# Configuration (will be provided by Colin)
AI_RAILS_SSH_KEY="${AI_RAILS_SSH_KEY:-}"
AI_RAILS_HOST="${AI_RAILS_HOST:-100.115.174.127}"
AI_RAILS_USER="${AI_RAILS_USER:-workhorse}"
AI_RAILS_AUTH_TOKEN="${AI_RAILS_AUTH_TOKEN:-}"

# Check if required variables are set
if [ -z "$AI_RAILS_SSH_KEY" ] || [ -z "$AI_RAILS_AUTH_TOKEN" ]; then
    echo "❌ Missing required configuration"
    echo ""
    echo "Please set the following environment variables:"
    echo "  export AI_RAILS_SSH_KEY='<private-key-from-colin>'"
    echo "  export AI_RAILS_AUTH_TOKEN='<auth-token-from-colin>'"
    echo ""
    echo "Then run this script again."
    exit 1
fi

# Create SSH key file
echo "🔐 Setting up SSH access..."
mkdir -p ~/.ssh
echo "$AI_RAILS_SSH_KEY" > ~/.ssh/ai-rails-access
chmod 600 ~/.ssh/ai-rails-access

# Test SSH connection
echo "🔐 Testing SSH connection..."
if ssh -o ConnectTimeout=10 -o BatchMode=yes -i ~/.ssh/ai-rails-access "${AI_RAILS_USER}@${AI_RAILS_HOST}" echo "SSH connection successful" 2>/dev/null; then
    echo "✅ SSH connection works"
else
    echo "❌ SSH connection failed"
    echo "Please contact Colin for assistance"
    exit 1
fi

# Start SSH tunnels
echo "🌐 Starting SSH tunnels..."
ssh -f -N -i ~/.ssh/ai-rails-access \
    -L 8003:10.0.0.2:8003 \
    -L 8005:10.0.0.2:8005 \
    -L 11434:10.0.0.2:11434 \
    "${AI_RAILS_USER}@${AI_RAILS_HOST}"

# Wait for tunnels
sleep 2

# Create environment file
echo "📝 Creating environment configuration..."
cat > .env << EOF
# AI Rails Remote Access Configuration
# Connected to Colin's MCP services via SSH tunnel

OLLAMA_BASE_URL=http://localhost:11434
CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
SECRETS_MCP_URL=http://localhost:8005
SECRETS_MCP_AUTH_TOKEN=${AI_RAILS_AUTH_TOKEN}

# Project-specific variables
AI_RAILS_OLLAMA_BASE_URL=http://localhost:11434
AI_RAILS_CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
AI_RAILS_SECRETS_MCP_URL=http://localhost:8005
AI_RAILS_SECRETS_MCP_AUTH_TOKEN=${AI_RAILS_AUTH_TOKEN}
EOF

echo "✅ Environment file created"

# Test connectivity
echo "🧪 Testing MCP service connectivity..."

if curl -s http://localhost:8003/health > /dev/null 2>&1; then
    echo "✅ CodebaseSummaryMCP accessible"
else
    echo "❌ CodebaseSummaryMCP not accessible"
fi

if curl -s http://localhost:8005/health > /dev/null 2>&1; then
    echo "✅ SecretsMCP accessible"
else
    echo "❌ SecretsMCP not accessible"
fi

echo ""
echo "🎉 Setup Complete!"
echo "=================="
echo ""
echo "💡 Important Notes:"
echo "- Your access expires on: ${AI_RAILS_EXPIRES:-Check with Colin}"
echo "- SSH tunnels are running in background"
echo "- To stop tunnels: pkill -f 'ssh.*ai-rails-access'"
echo ""
echo "🚀 You can now use AI Rails!"

# Create helper script
cat > restart-tunnels.sh << 'EOF'
#!/bin/bash
echo "Restarting SSH tunnels..."
pkill -f 'ssh.*ai-rails-access' || true
ssh -f -N -i ~/.ssh/ai-rails-access \
    -L 8003:10.0.0.2:8003 \
    -L 8005:10.0.0.2:8005 \
    -L 11434:10.0.0.2:11434 \
    ${AI_RAILS_USER:-workhorse}@${AI_RAILS_HOST:-100.115.174.127}
echo "Tunnels restarted!"
EOF
chmod +x restart-tunnels.sh