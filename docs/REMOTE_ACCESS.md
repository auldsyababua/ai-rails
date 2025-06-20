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

## 2. Secure Friend Access via Time-Limited Keys

For trusted friends to access the MCP services, use the secure key management system:

### Generating Time-Limited Access Keys

**For the repository owner (Colin):**
```bash
# Generate a 7-day access key for a friend
./scripts/generate-access-key.sh generate john 7

# List all active keys
./scripts/generate-access-key.sh list

# Revoke a key immediately
./scripts/generate-access-key.sh revoke ai-rails-john-20250620_131234

# Clean up all expired keys
./scripts/generate-access-key.sh cleanup-expired
```

**For your friend:**
1. Colin will send you:
   - A private SSH key (valid for limited time)
   - An authentication token
   - The setup template script

2. Set environment variables with the provided values:
   ```bash
   export AI_RAILS_SSH_KEY='<private-key-from-colin>'
   export AI_RAILS_AUTH_TOKEN='<auth-token-from-colin>'
   ```

3. Run the setup template:
   ```bash
   ./friend-setup-template.sh
   ```

### Option B: Tailscale Shared Access

1. **Add friend to your Tailscale network:**
   - Go to Tailscale admin console
   - Invite friend's email
   - Friend installs Tailscale and joins network

2. **Friend uses Tailscale IPs directly:**
   ```bash
   # Friend's .env file (auth token provided separately)
   OLLAMA_BASE_URL=http://100.115.174.127:11434
   CODEBASE_SUMMARY_MCP_URL=http://100.115.174.127:8003
   SECRETS_MCP_URL=http://100.115.174.127:8005
   SECRETS_MCP_AUTH_TOKEN=<provided-by-colin>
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
# Friend's .env file (auth token provided separately)
OLLAMA_BASE_URL=https://yourname-ollama.ngrok.io
CODEBASE_SUMMARY_MCP_URL=https://yourname-codebase.ngrok.io
SECRETS_MCP_URL=https://yourname-secrets.ngrok.io
SECRETS_MCP_AUTH_TOKEN=<provided-by-colin>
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

## 4. Key Management Best Practices

### For Repository Owner
- Generate keys with appropriate expiration times
- Keep track of issued keys using the management script
- Regularly run cleanup to remove expired keys
- Consider rotating the MCP auth token periodically
- Monitor access logs for unusual activity

### For Friends/Collaborators  
- Keep your private key secure
- Never share your access credentials
- Report any issues to the repository owner
- Be aware of your key expiration date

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