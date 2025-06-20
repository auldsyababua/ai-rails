#!/bin/bash
# AI Rails Friend Setup Script
# This script helps your friend connect to your MCP services securely

set -e

echo "🚀 AI Rails Remote Access Setup"
echo "================================"

# Check if SSH key exists
if [ ! -f ~/.ssh/id_rsa ] && [ ! -f ~/.ssh/id_ed25519 ]; then
    echo "⚠️  No SSH key found. Generating one..."
    ssh-keygen -t ed25519 -C "ai-rails-access-$(whoami)@$(hostname)"
    echo "✅ SSH key generated"
    echo ""
    echo "📋 Please send this public key to Colin:"
    echo "----------------------------------------"
    cat ~/.ssh/id_ed25519.pub
    echo "----------------------------------------"
    echo ""
    read -p "Press Enter when Colin has added your key to the workhorse server..."
fi

# Test SSH connection
echo "🔐 Testing SSH connection..."
if ssh -o ConnectTimeout=10 -o BatchMode=yes workhorse@100.115.174.127 echo "SSH connection successful" 2>/dev/null; then
    echo "✅ SSH connection works"
else
    echo "❌ SSH connection failed"
    echo "Please ensure:"
    echo "1. Your SSH public key is added to workhorse server"
    echo "2. Tailscale is running (if using Tailscale)"
    echo "3. You have network connectivity"
    exit 1
fi

# Start SSH tunnels
echo "🌐 Starting SSH tunnels..."
ssh -f -N -L 8003:10.0.0.2:8003 -L 8005:10.0.0.2:8005 -L 11434:10.0.0.2:11434 workhorse@100.115.174.127

# Wait a moment for tunnels to establish
sleep 2

# Create environment file
echo "📝 Creating environment configuration..."
cat > .env << 'EOF'
# AI Rails Remote Access Configuration
# Connected to Colin's MCP services via SSH tunnel

OLLAMA_BASE_URL=http://localhost:11434
CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
SECRETS_MCP_URL=http://localhost:8005
SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326

# Project-specific variables
AI_RAILS_OLLAMA_BASE_URL=http://localhost:11434
AI_RAILS_CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
AI_RAILS_SECRETS_MCP_URL=http://localhost:8005
AI_RAILS_SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
EOF

echo "✅ Environment file created"

# Test connectivity
echo "🧪 Testing MCP service connectivity..."

# Test CodebaseSummaryMCP
if curl -s http://localhost:8003/health > /dev/null; then
    echo "✅ CodebaseSummaryMCP accessible"
else
    echo "❌ CodebaseSummaryMCP not accessible"
fi

# Test SecretsMCP
if curl -s http://localhost:8005/health > /dev/null; then
    echo "✅ SecretsMCP accessible"
else
    echo "❌ SecretsMCP not accessible"
fi

# Test Ollama
if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅ Ollama accessible"
else
    echo "❌ Ollama not accessible"
fi

echo ""
echo "🎉 Setup Complete!"
echo "=================="
echo ""
echo "Your AI Rails environment is now configured to use Colin's MCP services."
echo ""
echo "💡 Usage Tips:"
echo "- SSH tunnels are running in the background"
echo "- Services are available at localhost ports 8003, 8005, and 11434"
echo "- To check tunnel status: ps aux | grep ssh"
echo "- To stop tunnels: pkill -f 'ssh.*100.115.174.127'"
echo ""
echo "🚀 You can now run AI Rails commands normally!"
echo "Example: python ai_rails_backend.py your-project feature_update"

# Create a helper script to restart tunnels
cat > restart-tunnels.sh << 'EOF'
#!/bin/bash
# Restart SSH tunnels to Colin's MCP services

echo "Stopping existing tunnels..."
pkill -f 'ssh.*100.115.174.127' || true

echo "Starting new tunnels..."
ssh -f -N -L 8003:10.0.0.2:8003 -L 8005:10.0.0.2:8005 -L 11434:10.0.0.2:11434 workhorse@100.115.174.127

echo "Tunnels restarted!"
EOF

chmod +x restart-tunnels.sh
echo "📜 Created restart-tunnels.sh for easy tunnel management"