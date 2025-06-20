#!/bin/bash
# Example: What your friend's renewal script looks like
# This is what gets generated for them automatically

# === THIS IS AN EXAMPLE - DO NOT USE DIRECTLY ===

FRIEND_NAME="john"
RENEWAL_TOKEN="a1b2c3d4e5f67890"  # Unique token per key
RENEWAL_DAYS="7"
WORKHORSE_HOST="100.115.174.127"

echo "🔄 AI Rails Access Renewal"
echo "========================="

# Test current access
echo "Testing current access..."
if ssh -o ConnectTimeout=5 -o BatchMode=yes -i ~/.ssh/ai-rails-access workhorse@$WORKHORSE_HOST echo "Access OK" 2>/dev/null; then
    echo "✅ Current access is working"
else
    echo "❌ Current access has expired or is not working"
    echo "Please contact Colin for a new key"
    exit 1
fi

# Request renewal
echo "Requesting access renewal for $RENEWAL_DAYS more days..."

# The magic happens here - friend can extend their own access!
ssh -i ~/.ssh/ai-rails-access workhorse@$WORKHORSE_HOST << 'REMOTE_SCRIPT'
# Server-side script updates the expiration date
echo "Processing renewal request..."
# ... (server validates token and updates date) ...
echo "RENEWED"
REMOTE_SCRIPT

echo "✅ Access renewed successfully!"
echo "📅 New expiration: $(date -d "+$RENEWAL_DAYS days" +%Y-%m-%d)"
echo ""
echo "💡 You have 10 renewals remaining"
echo "🔄 Run this script again before expiration to extend access"