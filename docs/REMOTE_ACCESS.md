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

## 2. Secure Friend Access via Self-Renewing Keys

For trusted friends, use the self-renewing key system that allows them to extend their own access without constant management.

### Option A: Self-Renewing Keys (Recommended)

Perfect for ongoing collaborations - friends can renew their own access while maintaining security.

**Initial Setup (Repository Owner):**
```bash
# One-time installation of renewal handler on workhorse
./scripts/install-renewal-handler.sh

# Generate self-renewing key (7 days, 12 renewals max = 3 months)
./scripts/self-renewing-access.sh generate john 7 12

# Or custom periods (14 days, 6 renewals = 3 months)
./scripts/self-renewing-access.sh generate sarah 14 6
```

**Management Commands:**
```bash
# Check friend's renewal history
./scripts/self-renewing-access.sh status john

# List all renewable keys
./scripts/self-renewing-access.sh list

# Revoke if needed
./scripts/self-renewing-access.sh revoke ai-rails-john-20250620_131234
```

**For Your Friend:**
1. Colin sends you:
   - Private SSH key
   - Personal renewal script (`renew-my-access.sh`)
   - Authentication token

2. Initial setup:
   ```bash
   # Save SSH key
   chmod 600 ~/.ssh/ai-rails-access
   
   # Make renewal script executable
   chmod +x renew-my-access.sh
   
   # Set auth token
   export AI_RAILS_AUTH_TOKEN='<token-from-colin>'
   ```

3. Renew access before expiration:
   ```bash
   ./renew-my-access.sh
   # Output: ✅ Access renewed for 7 more days!
   ```

**Benefits:**
- No need to contact Colin for renewals
- Automatically expires if not used
- Limited renewal count prevents indefinite access
- Full audit trail of all renewals

### Option B: Traditional Time-Limited Keys

For one-time or short-term access without renewal capability.

**For the repository owner:**
```bash
# Generate fixed-duration key
./scripts/generate-access-key.sh generate visitor 3

# List and manage
./scripts/generate-access-key.sh list
./scripts/generate-access-key.sh revoke <key-name>
```

### Option C: Tailscale Shared Access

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

### Option D: Ngrok Tunnel (Easiest Setup)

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
- **SSH Key Authentication**: All access via SSH keys, no passwords
- **Self-Renewing Keys**: Friends can extend access themselves up to configured limit
- **Automatic Expiration**: Keys expire after inactivity period
- **Limited Scope**: Only MCP services exposed, not full system access
- **API Key Protection**: SecretsMCP requires authentication token
- **Audit Logging**: All MCP calls logged with human approval, all renewals tracked

### Best Practices
1. **Use Self-Renewing Keys**: For trusted collaborators, reduces management overhead
2. **Set Appropriate Limits**: Configure renewal periods and max counts based on trust level
3. **Monitor Renewals**: Check renewal logs regularly for patterns
4. **Rotate API Keys**: Change auth tokens periodically
5. **Review Active Keys**: Run `./self-renewing-access.sh list` weekly
6. **Automatic Cleanup**: Expired keys are removed daily at 3 AM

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

### Self-Renewing Key Issues
```bash
# Friend's renewal fails
./renew-my-access.sh
# Error: Access expired or not working

# Owner checks status
./self-renewing-access.sh status john

# Owner checks renewal logs on server
ssh workhorse@10.0.0.2 "grep john ~/.ai-rails-renewals.log"

# If max renewals reached, generate new key
./self-renewing-access.sh generate john 7 12
```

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
- For renewable keys, check token in renewal script matches server

### Network Issues
- Ensure Tailscale is running: `tailscale status`
- Check firewall rules don't block the ports
- Verify services are binding to 0.0.0.0, not just localhost

### Key Management Issues
```bash
# List all renewable keys
./self-renewing-access.sh list

# Check for expired keys on server
ssh workhorse@10.0.0.2 "grep RENEWABLE ~/.ssh/authorized_keys | grep -v '#'"

# Force cleanup of expired keys
ssh workhorse@10.0.0.2 "/home/workhorse/cleanup-expired-keys.sh"
```