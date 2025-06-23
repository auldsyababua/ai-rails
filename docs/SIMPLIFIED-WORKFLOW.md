# Simplified AI Rails Workflow

## Overview

The simplified workflow removes all the complex directory management and project type selection. Instead, it follows a simple pattern:

1. **You** create your project directory
2. **You** navigate to it  
3. **You** run AI Rails
4. **AI Rails** asks: Plan or Code?

## Why Simplify?

The original workflow had three options that were confusing:
- **New Project** - Created directories and prompts for planning from scratch
- **Feature Update** - Created directories and prompts for adding to existing code
- **Execution** - Ran coding agents on existing plans

But in practice:
- Users know better where their projects should live
- The difference between "new project" and "feature update" is just the prompt
- Directory creation was overly complex

## New Simple Workflow

### Step 1: Create Your Project

```bash
mkdir ~/projects/my-awesome-app
cd ~/projects/my-awesome-app
```

### Step 2: Run AI Rails

```bash
~/path/to/ai-rails/airails-simple
```

### Step 3: Choose Your Phase

- **Option 1: PLAN** - Opens Claude to create a project plan
- **Option 2: CODE** - Executes an existing plan with AI agents

## Example: Building AI Rails UI

```bash
# 1. Go to the UI project
cd ~/projects/ai-rails-ui

# 2. Run AI Rails
~/projects/ai-rails/airails-simple

# 3. Choose 1 for Planning
# 4. In new terminal, run Claude and describe your project
# 5. Save plan as plan.md
# 6. Run airails-simple again, choose 2 for Coding
```

## What Each Phase Does

### Planning Phase
- Gives you instructions to use Claude
- Claude creates a comprehensive plan
- You save it as `plan.md`

### Coding Phase  
- Finds your plan file
- Runs the Coding Agent to implement it
- Handles tool requests with human approval
- Runs the Reviewer Agent
- Overseer monitors for safety

## Benefits

- **Simpler**: No complex menus or directory logic
- **Flexible**: Use any directory structure you want
- **Clear**: Just two options - plan or code
- **Control**: You manage your files, AI Rails does the AI work

## File Naming

The script looks for plan files in this order:
1. `plan.md`
2. `initial_plan.md` 
3. `initial_feature_plan.md`
4. Any `.md` file with "plan", "spec", or "requirements" in the name

Just name your plan `plan.md` for simplicity!