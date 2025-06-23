# Building AI Rails UI - Simple Guide

## Quick Start

```bash
# 1. Go to UI project
cd ../ai-rails-ui

# 2. Start Claude in that directory
claude

# 3. Tell Claude:
"Please read requirements.md and create a comprehensive implementation 
plan for the AI Rails web UI. Save the plan as plan.md"

# 4. After Claude creates the plan, run:
../ai-rails/airails-simple

# 5. Choose option 2 (CODE)
```

That's it! AI Rails will now implement the UI based on Claude's plan.

## What Happens

1. **Coding Agent** reads the plan and starts implementing
2. **You approve** any tool requests (MCP queries, file operations)
3. **Reviewer Agent** checks the code
4. **Overseer Agent** monitors for safety
5. **You get** a working AI Rails UI!

## The Requirements

The full requirements are already in `../ai-rails-ui/requirements.md` and include:
- Modern web dashboard
- Project management
- Real-time agent interaction
- Tool request approval system
- MCP management console
- Safety monitoring
- FastAPI + React/TypeScript + WebSockets

## Why This Works

This is the ultimate test of AI Rails:
- It's building its own UI
- Tests all agents working together
- Validates human-in-the-loop controls
- Creates something genuinely useful
- Proves the system works end-to-end