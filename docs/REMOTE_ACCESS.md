# Remote Access Configuration for AI Rails MCPs

This document covers remote access to AI Rails MCP services for travel and collaboration.

## 1. Tailscale Access for Travel

### Setup (Mac Mini)
```bash
# Start Tailscale (if not running)
sudo launchctl load /Library/LaunchDaemons/com.tailscale.tailscaled.plist

# Check connection
tailscale status

# Your Tailscale IPs:
# Mac Mini: 100.91.33.10
# AI Workhorse: 100.115.174.127
```

### Environment Configuration for Travel
When traveling, update your local environment file to use Tailscale IPs:

```bash
# ~/.config/mcp/.env (travel configuration)
AI_RAILS_OLLAMA_BASE_URL=http://100.115.174.127:11434
AI_RAILS_CODEBASE_SUMMARY_MCP_URL=http://100.115.174.127:8003
AI_RAILS_SECRETS_MCP_URL=http://100.115.174.127:8005
AI_RAILS_SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
```

### Testing Travel Configuration
```bash
# Test connectivity to MCP services via Tailscale
curl http://100.115.174.127:8003/health
curl http://100.115.174.127:8005/health

# Test AI Rails integration
python scratch/test-systemd-integration.py
```

## 2. Secure Friend Access via SSH Tunnel

For your trusted friend to access the MCP services, set up an SSH tunnel:

### Option A: Direct SSH Tunnel (Recommended)

**On your friend's machine:**
```bash
# Create SSH tunnel to access MCP services
ssh -L 8003:10.0.0.2:8003 -L 8005:10.0.0.2:8005 -L 11434:10.0.0.2:11434 workhorse@100.115.174.127

# In another terminal, test access:
curl http://localhost:8003/health
curl http://localhost:8005/health
```

**Friend's AI Rails configuration:**
```bash
# Friend's .env file
OLLAMA_BASE_URL=http://localhost:11434
CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
SECRETS_MCP_URL=http://localhost:8005
SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
```

### Option B: Tailscale Shared Access

1. **Add friend to your Tailscale network:**
   - Go to Tailscale admin console
   - Invite friend's email
   - Friend installs Tailscale and joins network

2. **Friend uses Tailscale IPs directly:**
   ```bash
   # Friend's .env file
   OLLAMA_BASE_URL=http://100.115.174.127:11434
   CODEBASE_SUMMARY_MCP_URL=http://100.115.174.127:8003
   SECRETS_MCP_URL=http://100.115.174.127:8005
   SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
   ```

### Option C: Ngrok Tunnel (Easiest for Friend)

**On your AI Workhorse:**
```bash
# Install ngrok
curl -s https://ngrok-agent.s3.amazonaws.com/ngrok.asc | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null
echo "deb https://ngrok-agent.s3.amazonaws.com buster main" | sudo tee /etc/apt/sources.list.d/ngrok.list
sudo apt update && sudo apt install ngrok

# Configure ngrok with your authtoken
ngrok config add-authtoken YOUR_NGROK_TOKEN

# Create tunnels for each service
ngrok http 8003 --subdomain=yourname-codebase &
ngrok http 8005 --subdomain=yourname-secrets &
ngrok http 11434 --subdomain=yourname-ollama &
```

**Friend's configuration:**
```bash
# Friend's .env file
OLLAMA_BASE_URL=https://yourname-ollama.ngrok.io
CODEBASE_SUMMARY_MCP_URL=https://yourname-codebase.ngrok.io
SECRETS_MCP_URL=https://yourname-secrets.ngrok.io
SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
```

## 3. Security Considerations

### For Friend Access
- **SSH Key Authentication**: Friend should use SSH keys, not passwords
- **Limited Scope**: Only MCP services exposed, not full system access
- **API Key Protection**: SecretsMCP requires authentication token
- **Audit Logging**: All MCP calls are logged with human approval

### Best Practices
1. **Rotate API Keys**: Change auth tokens periodically
2. **Monitor Usage**: Check logs regularly for suspicious activity
3. **Time-Limited Access**: Consider setting up temporary access tokens
4. **Network Monitoring**: Monitor bandwidth usage and connection patterns

## 4. Setup Script for Friend

Create this script for your friend to easily set up access:

```bash
#!/bin/bash
# friend-setup.sh - Easy setup for AI Rails remote access

echo "Setting up AI Rails remote access..."

# Method 1: SSH Tunnel (most secure)
echo "Starting SSH tunnels to Colin's MCP services..."
ssh -f -N -L 8003:10.0.0.2:8003 -L 8005:10.0.0.2:8005 -L 11434:10.0.0.2:11434 workhorse@100.115.174.127

# Create environment file
cat > .env << EOF
# AI Rails Remote Access Configuration
OLLAMA_BASE_URL=http://localhost:11434
CODEBASE_SUMMARY_MCP_URL=http://localhost:8003
SECRETS_MCP_URL=http://localhost:8005
SECRETS_MCP_AUTH_TOKEN=eeae2b65a08724e0ea7f19f79a66f12fb9d180db9de0430c46a2c27fda494326
EOF

echo "Testing connectivity..."
curl -s http://localhost:8003/health && echo "✅ CodebaseSummaryMCP accessible"
curl -s http://localhost:8005/health && echo "✅ SecretsMCP accessible"

echo "Setup complete! You can now use AI Rails with Colin's MCP services."
```

## 5. Troubleshooting

### Connection Issues
```bash
# Check if tunnels are active
ps aux | grep ssh
netstat -tulpn | grep 800[35]

# Test individual services
curl -v http://localhost:8003/health
curl -v http://localhost:8005/health
```

### Authentication Issues
- Verify auth token matches the one on workhorse
- Check that SecretsMCP is running: `ssh workhorse@100.115.174.127 "sudo systemctl status mcp-service@secrets-mcp"`

### Network Issues
- Ensure Tailscale is running: `tailscale status`
- Check firewall rules don't block the ports
- Verify services are binding to 0.0.0.0, not just localhost