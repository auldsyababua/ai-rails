# Self-Renewing Access Keys - How It Works

## Overview

The self-renewing key system allows trusted friends to extend their own access without bothering you, while still maintaining security through automatic expiration.

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                     INITIAL SETUP (You do once)                     │
├─────────────────────────────────────────────────────────────────────┤
│  1. Generate self-renewing key:                                     │
│     ./self-renewing-access.sh generate john 7 12                   │
│                                         ↓                           │
│  2. System creates:                                                 │
│     - SSH key pair                                                  │
│     - Unique renewal token                                          │
│     - Renewal script for John                                       │
│     - Metadata tracking renewals                                    │
│                                         ↓                           │
│  3. You send John:                                                  │
│     - Private SSH key                                               │
│     - His personal renewal script                                   │
│     - Auth token for MCP access                                     │
└─────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    JOHN'S EXPERIENCE (Week 1)                       │
├─────────────────────────────────────────────────────────────────────┤
│  Day 1: Sets up access, works on project ✅                        │
│  Day 3: Continues development ✅                                    │
│  Day 6: Sees expiration reminder                                   │
│         Runs: ./renew-my-access.sh                                  │
│         Result: "✅ Extended for 7 more days!"                      │
└─────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    JOHN'S EXPERIENCE (Week 2-12)                    │
├─────────────────────────────────────────────────────────────────────┤
│  Every week: If still using it, runs renewal script                │
│  System tracks: 11 renewals remaining... 10... 9...                │
│                                                                     │
│  If John stops using it: Key expires automatically after 7 days    │
│  If John hits max renewals: Must request new key from you          │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                      BEHIND THE SCENES                              │
├─────────────────────────────────────────────────────────────────────┤
│  Workhorse Server:                                                  │
│  - Validates renewal token on each request                          │
│  - Updates expiration date in authorized_keys                       │
│  - Logs all renewals for audit trail                               │
│  - Daily cron job removes expired keys at 3 AM                     │
│                                                                     │
│  Your Mac:                                                          │
│  - Tracks renewal metadata                                          │
│  - Can check status: ./self-renewing-access.sh status john         │
│  - Can revoke anytime: ./self-renewing-access.sh revoke <key>      │
└─────────────────────────────────────────────────────────────────────┘
```

## Example Commands

### For You (Colin):

```bash
# Generate a standard weekly key (7 days, 12 renewals = 3 months max)
./self-renewing-access.sh generate john

# Generate a monthly key (30 days, 6 renewals = 6 months max)
./self-renewing-access.sh generate sarah 30 6

# Check John's renewal history
./self-renewing-access.sh status john
# Output:
# Key: ai-rails-john-20250620_141523
# Created: 2025-06-20T14:15:23Z
# Expires: 2025-06-27T14:15:23Z
# Renewals remaining: 10
# Recent renewals:
#   2025-06-26: Renewed until 2025-07-03
#   2025-07-02: Renewed until 2025-07-09

# Emergency revoke
./self-renewing-access.sh revoke ai-rails-john-20250620_141523
```

### For Your Friend (John):

```bash
# Initial setup (one time)
chmod 600 ~/.ssh/ai-rails-access
chmod +x renew-my-access.sh

# Check if access is working
ssh -i ~/.ssh/ai-rails-access workhorse@100.115.174.127 echo "Connected!"

# Renew before expiration
./renew-my-access.sh
# ✅ Access renewed successfully!
# 📅 New expiration: 2025-07-03
# 💡 You have 10 renewals remaining
```

## Security Features

1. **Unique Renewal Tokens**: Each key has a cryptographically random token
2. **Server-Side Validation**: Renewals are validated on the server, not client
3. **Audit Logging**: Every renewal is logged with timestamp
4. **Maximum Renewal Limit**: Prevents indefinite access
5. **Automatic Cleanup**: Expired keys removed daily
6. **Manual Override**: You can revoke any key instantly

## Benefits Over Traditional Keys

| Traditional Time-Limited | Self-Renewing |
|-------------------------|---------------|
| Expires after X days | Expires after X days of inactivity |
| Friend needs new key each time | Friend renews themselves |
| You must track expiration | System tracks everything |
| Keys often outlive their need | Keys expire when unused |
| Manual cleanup required | Automatic cleanup |

## Common Scenarios

### Scenario 1: Active Development
- John works on project for 3 weeks
- Renews each week with one command
- You don't need to do anything

### Scenario 2: Project Pauses
- John finishes work, forgets about key
- After 7 days, key expires automatically
- No security risk from forgotten keys

### Scenario 3: Long-Term Collaboration
- Sarah needs access for 6 months
- You set up 30-day renewal periods
- She renews monthly when active
- After 6 renewals, she asks for extension

## Troubleshooting

**Friend's renewal fails:**
```bash
# Check server-side logs
ssh workhorse@10.0.0.2 "grep john ~/.ai-rails-renewals.log"

# Verify key hasn't hit max renewals
./self-renewing-access.sh status john

# If needed, generate fresh key
./self-renewing-access.sh generate john
```

**Forgot who has access:**
```bash
# List all active renewable keys
./self-renewing-access.sh list

# Check server for all keys
ssh workhorse@10.0.0.2 "grep RENEWABLE ~/.ssh/authorized_keys"
```

**Want to change renewal period:**
Can't change existing keys, but for new keys:
```bash
# 14-day periods instead of 7
./self-renewing-access.sh generate alex 14 12
```