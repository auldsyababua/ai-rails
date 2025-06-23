#!/bin/bash

# AI Rails Workflow Orchestrator with Claude Code Integration
# This script launches AI Rails with direct Claude Code integration for planning

PROJECT_ROOT=$(pwd)
TEMPLATES_DIR="$PROJECT_ROOT/templates"
OUTPUT_DIR="$PROJECT_ROOT/output"
PYTHON_BACKEND="$PROJECT_ROOT/ai_rails_backend.py"

echo "-----------------------------------------"
echo "           Welcome to AI Rails!          "
echo "-----------------------------------------"
echo "Launching the AI Rails Python backend..."
echo ""

# Check for Python and required libraries
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed. Please install Python 3 to run AI Rails."
    exit 1
fi

# Function to create and open Claude prompt
open_claude_with_prompt() {
    local prompt_file="$1"
    local output_dir="$2"
    local agent_type="$3"
    local project_name="$4"
    
    # Save prompt to a file for easy access
    local saved_prompt="$output_dir/ai_rails_prompt.md"
    cp "$prompt_file" "$saved_prompt"
    
    echo ""
    echo "════════════════════════════════════════════════════════════════════"
    echo "                    🚀 AI Rails Claude Integration                   "
    echo "════════════════════════════════════════════════════════════════════"
    echo ""
    echo "📋 INSTRUCTIONS:"
    echo ""
    echo "1. Open a new terminal window"
    echo ""
    echo "2. Navigate to the project directory:"
    echo "   cd $output_dir"
    echo ""
    echo "3. Run Claude Code:"
    echo "   claude"
    echo ""
    echo "4. When Claude starts, paste this summary:"
    echo ""
    echo "   ─────────────────────────────────────────────────────────────────"
    if [ "$agent_type" == "Planning Agent" ]; then
        echo "   Create a comprehensive project plan for: $project_name"
        echo "   $(grep -A1 "Description" "$prompt_file" | tail -1 | sed 's/- \*\*Description\*\*: //')"
        echo ""
        echo "   Please create a detailed plan following AI Rails Planning Agent"
        echo "   guidelines. Save the plan as: initial_plan.md"
    else
        echo "   Create a feature implementation plan for: $project_name"
        echo "   $(grep -A1 "Description" "$prompt_file" | tail -1 | sed 's/- \*\*Description\*\*: //')"
        echo ""
        echo "   Please create a detailed feature plan following AI Rails Planning"
        echo "   Agent guidelines. Save the plan as: initial_feature_plan.md"
    fi
    echo "   ─────────────────────────────────────────────────────────────────"
    echo ""
    echo "5. The full prompt has been saved to:"
    echo "   $saved_prompt"
    echo ""
    echo "6. After Claude completes the plan, ensure it's saved as:"
    if [[ "$output_dir" == *"feature_update"* ]]; then
        echo "   $output_dir/initial_feature_plan.md"
    else
        echo "   $output_dir/initial_plan.md"
    fi
    echo ""
    echo "════════════════════════════════════════════════════════════════════"
    echo ""
    read -p "Press Enter when you have completed the planning with Claude..."
}

# --- Main Menu ---
echo "What are you looking to do today?"
echo "1) Start a NEW Project (from scratch)"
echo "2) Add/Update a FEATURE to an existing project"
echo "3) Enter EXECUTION Phase (Code, Test, Document, n8n Flows)"
echo "Q) Quit AI Rails"
echo ""
read -p "Enter your choice (1, 2, 3, or Q): " choice

case "$choice" in
    1)
        # --- NEW PROJECT Workflow ---
        echo ""
        echo "--- Phase 1: New Project Kick-off ---"
        read -p "Please enter a short, hyphen-separated name for your new project (e.g., my-learning-app): " project_name
        if [ -z "$project_name" ]; then
            echo "Project name cannot be empty. Exiting."
            exit 1
        fi
        
        read -p "Please provide a brief description of your project idea: " project_description
        if [ -z "$project_description" ]; then
            echo "Project description cannot be empty. Exiting."
            exit 1
        fi

        NEW_PROJECT_PATH="$OUTPUT_DIR/new_project_plans/$project_name"
        mkdir -p "$NEW_PROJECT_PATH"
        
        # Create the full prompt for Claude
        PROMPT_FILE="$NEW_PROJECT_PATH/claude_prompt.txt"
        
        cat > "$PROMPT_FILE" << EOF
# AI Rails Planning Agent Task

You are the Planning Agent for AI Rails. Your task is to create a comprehensive project plan for a new project.

## Project Information
- **Project Name**: $project_name
- **Description**: $project_description

## Your Role
You are responsible for creating a detailed project plan that will guide the Coder Agent in implementation. 

## Instructions
1. Analyze the project requirements
2. Break down the project into clear, implementable components
3. Define the technical architecture
4. Specify implementation phases
5. List required dependencies and tools
6. Define success criteria

## Output Format
Please create a comprehensive project plan in Markdown format. Save this plan as:
$NEW_PROJECT_PATH/initial_plan.md

The plan should include:
- Project Overview
- Technical Architecture
- Component Breakdown
- Implementation Phases
- Dependencies
- Testing Strategy
- Success Criteria

## Template Content
$(cat "$TEMPLATES_DIR/agents/planning_agent_system_prompt.md" 2>/dev/null || echo "Planning agent template not found")

## Additional Context
This is a new project starting from scratch. Consider best practices, scalability, and maintainability in your planning.

Please create the comprehensive plan now.
EOF

        # Open Claude with the prompt
        open_claude_with_prompt "$PROMPT_FILE" "$NEW_PROJECT_PATH" "Planning Agent" "$project_name"
        
        # Launch the Python backend for next steps
        python3 "$PYTHON_BACKEND" "$project_name" "new_project"
        ;;
        
    2)
        # --- FEATURE/UPDATE Workflow ---
        echo ""
        echo "--- Phase 1: Feature/Update Kick-off ---"
        read -p "Please enter a short, hyphen-separated name for this feature/update (e.g., ai-rails-ui): " feature_name
        if [ -z "$feature_name" ]; then
            echo "Feature name cannot be empty. Exiting."
            exit 1
        fi
        
        read -p "Please provide a description of the feature/update you want to add: " feature_description
        if [ -z "$feature_description" ]; then
            echo "Feature description cannot be empty. Exiting."
            exit 1
        fi

        FEATURE_PATH="$OUTPUT_DIR/feature_update_plans/$feature_name"
        mkdir -p "$FEATURE_PATH"
        
        # Create the full prompt for Claude
        PROMPT_FILE="$FEATURE_PATH/claude_prompt.txt"
        
        cat > "$PROMPT_FILE" << EOF
# AI Rails Planning Agent Task - Feature Update

You are the Planning Agent for AI Rails. Your task is to create a comprehensive plan for adding a new feature to an existing project.

## Feature Information
- **Feature Name**: $feature_name
- **Description**: $feature_description
- **Project Root**: $PROJECT_ROOT

## Your Role
You are responsible for creating a detailed feature implementation plan that will guide the Coder Agent.

## Instructions
1. Analyze the feature requirements
2. Examine the existing codebase context
3. Plan the integration with existing code
4. Define implementation steps
5. Consider edge cases and error handling
6. Plan testing approach

## Output Format
Please create a comprehensive feature plan in Markdown format. Save this plan as:
$FEATURE_PATH/initial_feature_plan.md

The plan should include:
- Feature Overview
- Integration Points with Existing Code
- Implementation Steps
- Code Changes Required
- Testing Strategy
- Rollback Plan

## Template Content
$(cat "$TEMPLATES_DIR/agents/planning_agent_system_prompt.md" 2>/dev/null || echo "Planning agent template not found")

## Existing Codebase Context
You have access to the codebase at: $PROJECT_ROOT
Please examine relevant files to understand the current architecture before planning.

Please create the comprehensive feature plan now.
EOF

        # Open Claude with the prompt
        open_claude_with_prompt "$PROMPT_FILE" "$FEATURE_PATH" "Planning Agent" "$feature_name"
        
        # Launch the Python backend for next steps
        python3 "$PYTHON_BACKEND" "$feature_name" "feature_update"
        ;;
        
    3)
        # --- EXECUTION Phase ---
        echo ""
        echo "--- Phase 3: Execution ---"
        read -p "Please enter the full path to the directory containing your FINALIZED plan (e.g., $OUTPUT_DIR/new_project_plans/my-learning-app): " plan_dir_raw
        
        # Resolve to absolute path, handling ~
        PLAN_DIR=$(eval echo "$plan_dir_raw")

        if [ ! -d "$PLAN_DIR" ]; then
            echo "Error: Directory not found. Please provide a valid path. Exiting."
            exit 1
        fi

        # Find the latest plan.md or similar
        FINAL_PLAN_FILE=""
        if [ -f "$PLAN_DIR/final_plan.md" ]; then
            FINAL_PLAN_FILE="$PLAN_DIR/final_plan.md"
        elif [ -f "$PLAN_DIR/initial_plan.md" ]; then
            FINAL_PLAN_FILE="$PLAN_DIR/initial_plan.md"
        elif [ -f "$PLAN_DIR/initial_feature_plan.md" ]; then
            FINAL_PLAN_FILE="$PLAN_DIR/initial_feature_plan.md"
        else
            # Try to find any markdown file in the directory
            latest_plan=$(ls -t "$PLAN_DIR"/*.md 2>/dev/null | head -n 1)
            if [ -n "$latest_plan" ]; then
                FINAL_PLAN_FILE="$latest_plan"
            fi
        fi

        if [ -z "$FINAL_PLAN_FILE" ]; then
            echo "Error: No plan file found in '$PLAN_DIR'. Exiting."
            exit 1
        fi

        echo "Using plan file: $FINAL_PLAN_FILE"
        echo ""

        # Launch the Python backend for Execution Phase
        python3 "$PYTHON_BACKEND" "$(basename "$PLAN_DIR")" "execution" "$FINAL_PLAN_FILE"
        ;;
        
    q|Q)
        echo "Exiting AI Rails. Goodbye!"
        exit 0
        ;;
        
    *)
        echo "Invalid choice. Please enter 1, 2, 3, or Q."
        ;;
esac

echo "-----------------------------------------"
echo "AI Rails: Workflow initiated via Python backend."
echo "Follow prompts from the Python script in your terminal."
echo "-----------------------------------------"