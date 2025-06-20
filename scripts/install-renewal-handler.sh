#!/bin/bash
# Install renewal handler on workhorse server
# Run this once to set up the self-renewal system

echo "📦 Installing AI Rails Self-Renewal Handler"
echo "=========================================="

# This script should be run on your Mac, it will install remotely
WORKHORSE_IP="10.0.0.2"

# Create the renewal handler script on workhorse
ssh workhorse@$WORKHORSE_IP 'cat > /home/workhorse/ai-rails-renewal-handler.sh << '\''EOF'\''
#!/bin/bash
# AI Rails Key Renewal Handler
# This processes self-renewal requests

# Function to process renewal
process_renewal() {
    local auth_line="$1"
    local friend_name="$2"
    local renewal_token="$3"
    local new_days="$4"
    
    # Validate renewal token matches
    if grep -q "RENEWABLE:${friend_name}:${renewal_token}" ~/.ssh/authorized_keys; then
        # Update expiration date
        new_date=$(date -d "+${new_days} days" +%Y-%m-%d)
        sed -i "s/RENEWABLE:${friend_name}:${renewal_token} - Expires .*/RENEWABLE:${friend_name}:${renewal_token} - Expires ${new_date}/" ~/.ssh/authorized_keys
        
        # Log the renewal
        echo "$(date -u +%Y-%m-%dT%H:%M:%SZ): Renewed access for ${friend_name} until ${new_date}" >> ~/.ai-rails-renewals.log
        
        # Track renewal count
        renewal_count=$(grep -c "${friend_name}" ~/.ai-rails-renewals.log)
        
        # Check if max renewals reached (configured per user)
        max_renewals=$(grep "MAX_RENEWALS:${friend_name}:" ~/.ai-rails-renewal-limits 2>/dev/null | cut -d: -f3)
        if [ -n "$max_renewals" ] && [ "$renewal_count" -ge "$max_renewals" ]; then
            echo "MAX_RENEWALS_REACHED"
            # Could auto-revoke here, but better to just stop allowing renewals
        else
            echo "RENEWED"
        fi
    else
        echo "INVALID_TOKEN"
    fi
}

# Add to crontab for daily cleanup of expired keys
setup_daily_cleanup() {
    # Remove expired keys daily at 3 AM
    (crontab -l 2>/dev/null; echo "0 3 * * * /home/workhorse/cleanup-expired-keys.sh") | crontab -
}

# Create cleanup script
cat > /home/workhorse/cleanup-expired-keys.sh << '\''CLEANUP'\''
#!/bin/bash
# Clean up expired renewable keys

today=$(date +%Y-%m-%d)
temp_file=$(mktemp)

while IFS= read -r line; do
    if [[ $line =~ RENEWABLE:.*Expires[[:space:]]([0-9]{4}-[0-9]{2}-[0-9]{2}) ]]; then
        expire_date="${BASH_REMATCH[1]}"
        if [[ "$expire_date" < "$today" ]]; then
            # Skip this line and the next (the key itself)
            read -r
            echo "$(date): Removed expired key with expiration $expire_date" >> ~/.ai-rails-renewals.log
            continue
        fi
    fi
    echo "$line" >> "$temp_file"
done < ~/.ssh/authorized_keys

mv "$temp_file" ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
CLEANUP

chmod +x /home/workhorse/cleanup-expired-keys.sh

echo "Renewal handler installed successfully"
EOF'\''

chmod +x /home/workhorse/ai-rails-renewal-handler.sh
'

# Set up the cron job for daily cleanup
ssh workhorse@$WORKHORSE_IP '
    chmod +x /home/workhorse/cleanup-expired-keys.sh
    (crontab -l 2>/dev/null | grep -v cleanup-expired-keys; echo "0 3 * * * /home/workhorse/cleanup-expired-keys.sh") | crontab -
'

echo "✅ Installation complete!"
echo ""
echo "📋 What was installed:"
echo "- Renewal handler script on workhorse"
echo "- Daily cleanup cron job (3 AM)"
echo "- Automatic expired key removal"
echo ""
echo "🔄 Your friends can now self-renew their access!"