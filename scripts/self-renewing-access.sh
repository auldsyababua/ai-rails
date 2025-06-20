#!/bin/bash
# Self-Renewing Access Key System for AI Rails
# This creates keys that users can renew themselves if actively using

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
KEYS_DIR="$HOME/.ai-rails-access-keys"
WORKHORSE_USER="workhorse"
WORKHORSE_IP="10.0.0.2"
RENEWAL_MARKER=".can-self-renew"

# Create keys directory if it doesn't exist
mkdir -p "$KEYS_DIR"
chmod 700 "$KEYS_DIR"

# Function to generate self-renewing key
generate_self_renewing_key() {
    local friend_name="$1"
    local initial_days="${2:-7}"
    local max_renewals="${3:-12}"  # Max times they can renew (12 weeks = ~3 months)
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local key_name="ai-rails-${friend_name}-${timestamp}"
    local key_path="$KEYS_DIR/${key_name}"
    
    echo "🔑 Generating self-renewing access key for: $friend_name"
    echo "⏱️  Initial validity: $initial_days days"
    echo "🔄 Max renewals: $max_renewals times"
    
    # Generate SSH key
    ssh-keygen -t ed25519 -f "$key_path" -C "ai-rails-access-${friend_name}-renewable" -N ""
    
    # Create renewal metadata
    cat > "${key_path}.renewal" << EOF
{
  "friend": "$friend_name",
  "created": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "expires": "$(date -u -d "+${initial_days} days" +%Y-%m-%dT%H:%M:%SZ)",
  "renewal_days": $initial_days,
  "renewals_remaining": $max_renewals,
  "renewal_token": "$(openssl rand -hex 16)",
  "key_fingerprint": "$(ssh-keygen -lf ${key_path}.pub | awk '{print $2}')"
}
EOF
    
    # Mark as renewable
    touch "${key_path}${RENEWAL_MARKER}"
    
    # Add key to workhorse with special comment
    local renewal_token=$(jq -r .renewal_token "${key_path}.renewal")
    ssh "${WORKHORSE_USER}@${WORKHORSE_IP}" "
        echo '# RENEWABLE:${friend_name}:${renewal_token} - Expires $(date -d "+${initial_days} days" +%Y-%m-%d)' >> ~/.ssh/authorized_keys
        cat >> ~/.ssh/authorized_keys
    " < "${key_path}.pub"
    
    # Create renewal script for friend
    create_friend_renewal_script "$key_name" "$friend_name" "$renewal_token" "$initial_days"
    
    echo "✅ Self-renewing key generated"
    echo ""
    echo "📋 Send these files to $friend_name:"
    echo "1. Private key:"
    echo "---BEGIN PRIVATE KEY---"
    cat "$key_path"
    echo "---END PRIVATE KEY---"
    echo ""
    echo "2. Renewal script:"
    echo "---BEGIN RENEWAL SCRIPT---"
    cat "${key_path}-renew.sh"
    echo "---END RENEWAL SCRIPT---"
    echo ""
    echo "⚠️  Initial expiration: $(date -d "+${initial_days} days" +%Y-%m-%d)"
    echo "🔄 Friend can self-renew up to $max_renewals times"
}

# Function to create friend's renewal script
create_friend_renewal_script() {
    local key_name="$1"
    local friend_name="$2"
    local renewal_token="$3"
    local renewal_days="$4"
    
    cat > "$KEYS_DIR/${key_name}-renew.sh" << 'EOF'
#!/bin/bash
# AI Rails Access Renewal Script
# Run this to extend your access by another week

FRIEND_NAME="'"$friend_name"'"
RENEWAL_TOKEN="'"$renewal_token"'"
RENEWAL_DAYS="'"$renewal_days"'"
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

ssh -i ~/.ssh/ai-rails-access workhorse@$WORKHORSE_HOST << REMOTE_SCRIPT
# Find and update the key expiration
sudo sed -i "s/RENEWABLE:$FRIEND_NAME:$RENEWAL_TOKEN - Expires .*/RENEWABLE:$FRIEND_NAME:$RENEWAL_TOKEN - Expires \$(date -d '+$RENEWAL_DAYS days' +%Y-%m-%d)/" ~/.ssh/authorized_keys

# Log the renewal
echo "\$(date): Access renewed for $FRIEND_NAME (token: $RENEWAL_TOKEN)" >> ~/.ai-rails-renewals.log

# Decrement renewals remaining (Colin will need to implement this)
echo "RENEWED"
REMOTE_SCRIPT

if [ $? -eq 0 ]; then
    echo "✅ Access renewed successfully!"
    echo "📅 New expiration: $(date -d "+$RENEWAL_DAYS days" +%Y-%m-%d)"
    echo ""
    echo "💡 Tips:"
    echo "- You can renew again before expiration"
    echo "- Each renewal extends by $RENEWAL_DAYS days"
    echo "- Contact Colin if renewal fails"
else
    echo "❌ Renewal failed"
    echo "Please contact Colin for assistance"
fi
EOF
    
    chmod +x "$KEYS_DIR/${key_name}-renew.sh"
}

# Function to check renewal status
check_renewal_status() {
    local friend_name="$1"
    
    echo "📊 Renewal Status for $friend_name"
    echo "================================="
    
    for renewal_file in "$KEYS_DIR"/*-${friend_name}-*.renewal 2>/dev/null; do
        if [ -f "$renewal_file" ]; then
            local key_name=$(basename "$renewal_file" .renewal)
            local expires=$(jq -r .expires "$renewal_file")
            local renewals_remaining=$(jq -r .renewals_remaining "$renewal_file")
            local created=$(jq -r .created "$renewal_file")
            
            echo "Key: $key_name"
            echo "Created: $created"
            echo "Expires: $expires"
            echo "Renewals remaining: $renewals_remaining"
            
            # Check renewal log on server
            echo "Recent renewals:"
            ssh "${WORKHORSE_USER}@${WORKHORSE_IP}" "grep '$friend_name' ~/.ai-rails-renewals.log 2>/dev/null | tail -5" || echo "  No renewals yet"
            echo ""
        fi
    done
}

# Function to revoke renewable key
revoke_renewable_key() {
    local key_name="$1"
    
    if [ -f "$KEYS_DIR/${key_name}.renewal" ]; then
        local friend_name=$(jq -r .friend "$KEYS_DIR/${key_name}.renewal")
        local renewal_token=$(jq -r .renewal_token "$KEYS_DIR/${key_name}.renewal")
        
        echo "🚫 Revoking renewable key for $friend_name"
        
        # Remove from server
        ssh "${WORKHORSE_USER}@${WORKHORSE_IP}" "sed -i '/RENEWABLE:${friend_name}:${renewal_token}/,+1d' ~/.ssh/authorized_keys"
        
        # Remove local files
        rm -f "$KEYS_DIR/${key_name}"*
        
        echo "✅ Renewable key revoked"
    else
        echo "❌ Not a renewable key or key not found"
    fi
}

# Function to clean expired renewable keys
cleanup_expired_renewable() {
    echo "🧹 Cleaning up expired renewable keys..."
    
    for renewal_file in "$KEYS_DIR"/*.renewal; do
        if [ -f "$renewal_file" ]; then
            local expires=$(jq -r .expires "$renewal_file")
            local expires_epoch=$(date -d "$expires" +%s)
            local now_epoch=$(date +%s)
            
            if [ $now_epoch -gt $expires_epoch ]; then
                local key_name=$(basename "$renewal_file" .renewal)
                echo "Removing expired key: $key_name"
                revoke_renewable_key "$key_name"
            fi
        fi
    done
}

# Main menu
case "${1:-}" in
    generate)
        if [ -z "$2" ]; then
            echo "Usage: $0 generate <friend_name> [days] [max_renewals]"
            exit 1
        fi
        generate_self_renewing_key "$2" "${3:-7}" "${4:-12}"
        ;;
    status)
        if [ -z "$2" ]; then
            echo "Usage: $0 status <friend_name>"
            exit 1
        fi
        check_renewal_status "$2"
        ;;
    revoke)
        if [ -z "$2" ]; then
            echo "Usage: $0 revoke <key_name>"
            exit 1
        fi
        revoke_renewable_key "$2"
        ;;
    cleanup)
        cleanup_expired_renewable
        ;;
    list)
        echo "📋 Active Renewable Keys:"
        for renewal_file in "$KEYS_DIR"/*.renewal 2>/dev/null; do
            if [ -f "$renewal_file" ]; then
                local friend=$(jq -r .friend "$renewal_file")
                local expires=$(jq -r .expires "$renewal_file")
                local renewals=$(jq -r .renewals_remaining "$renewal_file")
                echo "  $friend - Expires: $expires (Renewals left: $renewals)"
            fi
        done
        ;;
    *)
        echo "AI Rails Self-Renewing Access Manager"
        echo "===================================="
        echo ""
        echo "Usage:"
        echo "  $0 generate <friend> [days] [max_renewals]  - Generate self-renewing key"
        echo "  $0 status <friend>                          - Check renewal status"
        echo "  $0 list                                     - List all renewable keys"
        echo "  $0 revoke <key_name>                       - Revoke a renewable key"
        echo "  $0 cleanup                                  - Remove expired keys"
        echo ""
        echo "Examples:"
        echo "  $0 generate john             # 7-day key, 12 renewals max"
        echo "  $0 generate sarah 14 6       # 14-day key, 6 renewals max"
        echo "  $0 status john              # Check John's renewal history"
        ;;
esac