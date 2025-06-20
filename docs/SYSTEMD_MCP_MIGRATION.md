# Migrating MCP Services to Systemd

This guide covers migrating AI Rails MCP services from Docker to systemd on the AI Workhorse server.

## Prerequisites

- Root access on AI Workhorse server
- Python 3.9+ installed
- Basic understanding of systemd

## Migration Steps

### 1. Connect to AI Workhorse

```bash
# From Mac Mini
ssh workhorse@10.0.0.2
```

### 2. Copy Setup Files

```bash
# Copy the systemd setup files from this repo
git clone https://github.com/yourusername/ai-rails.git /tmp/ai-rails
cd /tmp/ai-rails
```

### 3. Activate Global Environment File

```bash
# Backup existing env file if any
mv ~/.config/mcp/.env ~/.config/mcp/.env.backup 2>/dev/null || true

# The new global env file should already be at ~/.config/mcp/.env.new
# (created by the other Claude instance)
mv ~/.config/mcp/.env.new ~/.config/mcp/.env
```

### 4. Run Setup Script

```bash
# Make script executable
chmod +x systemd/setup-mcp-services.sh

# Run as root
sudo systemd/setup-mcp-services.sh
```

The script will:
- Create the mcp-service user
- Set up directory structure in `/opt/mcp-services/`
- Create Python virtual environments
- Install the systemd service template
- Create sample MCP server implementations
- Set up environment files

### 5. Configure Services

Edit the service-specific environment files:

```bash
# For secrets MCP (contains sensitive data)
sudo nano /opt/mcp-services/secrets-mcp/.env

# Add your actual API key
SECRETS_MCP_API_KEY=your-secure-api-key-here
```

### 6. Start Services

```bash
# Start individual services
sudo systemctl start mcp-service@codebase-mcp
sudo systemctl start mcp-service@secrets-mcp

# Or start all at once
sudo systemctl start mcp-service@{codebase-mcp,secrets-mcp}
```

### 7. Verify Services

```bash
# Check status
sudo systemctl status mcp-service@*

# View logs
sudo journalctl -u mcp-service@codebase-mcp -f

# Test health endpoints
curl http://10.0.0.2:8003/health
curl http://10.0.0.2:8004/health
```

## Service Management

### Starting/Stopping Services

```bash
# Start a service
sudo systemctl start mcp-service@codebase-mcp

# Stop a service
sudo systemctl stop mcp-service@codebase-mcp

# Restart a service
sudo systemctl restart mcp-service@codebase-mcp

# Reload systemd configuration
sudo systemctl daemon-reload
```

### Viewing Logs

```bash
# Follow logs in real-time
sudo journalctl -u mcp-service@codebase-mcp -f

# View last 100 lines
sudo journalctl -u mcp-service@codebase-mcp -n 100

# View logs from last hour
sudo journalctl -u mcp-service@codebase-mcp --since "1 hour ago"
```

### Debugging Issues

```bash
# Check service status details
sudo systemctl status mcp-service@codebase-mcp -l

# Check for configuration errors
sudo systemd-analyze verify mcp-service@codebase-mcp.service

# Test service manually
sudo -u mcp-service /opt/mcp-services/codebase-mcp/venv/bin/python /opt/mcp-services/codebase-mcp/server.py
```

## Environment Variables

The services load environment variables from two sources:

1. **Service-specific**: `/opt/mcp-services/<service-name>/.env`
2. **Global**: `/home/workhorse/.config/mcp/.env`

Variables are loaded in order, with service-specific overriding global.

### Project-Based Variables

The global env file uses project prefixes:

```bash
# For ai-rails project
AI_RAILS_OLLAMA_BASE_URL=http://10.0.0.2:11434
AI_RAILS_CLAUDE_API_KEY=sk-ant-...

# For another project
OTHER_PROJECT_OPENAI_API_KEY=sk-...
```

Services automatically handle these prefixes when given a project context.

## Security Considerations

### File Permissions

```bash
# Check permissions
ls -la /opt/mcp-services/

# Secrets MCP should have restricted .env
ls -la /opt/mcp-services/secrets-mcp/.env
# Should show: -rw------- 1 mcp-service mcp-service
```

### Network Security

Services only bind to internal interfaces:
- `10.0.0.2` (Direct link to Mac Mini)
- `127.0.0.1` (Localhost)

External access is blocked by systemd's `IPAddressAllow` directive.

### Resource Limits

Each service is limited to:
- 1GB RAM maximum
- 50% of one CPU core
- 100 concurrent tasks

## Troubleshooting

### Service Won't Start

1. Check logs: `sudo journalctl -u mcp-service@<name> -n 50`
2. Verify Python path: `sudo -u mcp-service which python3`
3. Check permissions: `ls -la /opt/mcp-services/<name>/`
4. Test manually: Run server.py directly as mcp-service user

### Connection Refused

1. Verify service is running: `sudo systemctl status mcp-service@<name>`
2. Check listening ports: `sudo netstat -tlnp | grep python`
3. Test from Workhorse: `curl http://10.0.0.2:8003/health`
4. Check firewall: `sudo iptables -L -n`

### Environment Variables Not Loading

1. Check file exists: `ls -la ~/.config/mcp/.env`
2. Verify format: No spaces around `=` signs
3. Check systemd environment: `sudo systemctl show mcp-service@<name> | grep Environment`
4. Test loading manually in Python

## Rollback Plan

If you need to rollback to Docker:

```bash
# Stop systemd services
sudo systemctl stop mcp-service@*
sudo systemctl disable mcp-service@*

# Start Docker services
cd ~/ai-rails
docker-compose -f docker/mcp-services.yml up -d
```

## Next Steps

After migration:

1. Update AI Rails backend to use new service endpoints
2. Run integration tests
3. Monitor service performance
4. Set up log rotation if needed
5. Configure backups for `/opt/mcp-services/`
6. Set up remote access for collaborators:
   - Install renewal handler: `./scripts/install-renewal-handler.sh`
   - Generate self-renewing keys: `./scripts/self-renewing-access.sh generate friend 7 12`
   - See `/docs/REMOTE_ACCESS.md` for full details