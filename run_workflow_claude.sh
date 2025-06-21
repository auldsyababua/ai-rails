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
    
    # Create a temporary shell script that will run in the new terminal
    local temp_script="/tmp/ai_rails_claude_$$_$(date +%s).sh"
    
    cat > "$temp_script" << 'SCRIPT_END'
#!/bin/bash
echo "Starting Claude Code for AI Rails Planning..."
echo ""
echo "This terminal will run Claude with your planning prompt."
echo "Claude will help you create the plan for your AI Rails project."
echo ""
SCRIPT_END

    # Add the actual claude command
    echo "cat << 'EOF' | claude" >> "$temp_script"
    cat "$prompt_file" >> "$temp_script"
    echo "" >> "$temp_script"
    echo "EOF" >> "$temp_script"
    
    # Add completion message
    echo "" >> "$temp_script"
    echo "echo ''" >> "$temp_script"
    echo "echo '✅ Claude session complete!'" >> "$temp_script"
    echo "echo 'Return to the original terminal and press Enter to continue.'" >> "$temp_script"
    echo "echo ''" >> "$temp_script"
    
    chmod +x "$temp_script"
    
    # Try to open new terminal with the script
    if osascript -e "tell app \"Terminal\" to do script \"$temp_script\"" 2>/dev/null; then
        echo ""
        echo "🚀 Opening new terminal with Claude Code..."
        echo ""
        echo "📋 Claude has been given:"
        echo "   - Your project/feature description"
        echo "   - The $agent_type prompt template"
        echo "   - Instructions to save the plan to: $output_dir"
        echo ""
        echo "⏳ Once Claude completes the planning session in the new terminal,"
        echo "   press Enter here to continue with the AI Rails workflow."
        echo ""
        read -p "Press Enter when Claude has finished creating the plan..."
    else
        # Fallback: Display the prompt for manual copy/paste
        echo ""
        echo "⚠️  Could not automatically open Terminal with Claude."
        echo ""
        echo "📋 MANUAL INSTRUCTIONS:"
        echo "1. Open a new terminal window"
        echo "2. Type: claude"
        echo "3. Copy and paste the following prompt:"
        echo ""
        echo "════════════════════════════════════════════════════════════════════"
        cat "$prompt_file"
        echo ""
        echo "════════════════════════════════════════════════════════════════════"
        echo ""
        echo "4. After Claude generates the plan, save it to:"
        echo "   $output_dir"
        echo ""
        echo "5. Press Enter here when done to continue with AI Rails workflow."
        echo ""
        read -p "Press Enter when you have completed the planning with Claude..."
    fi
    
    # Clean up temp script
    rm -f "$temp_script"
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
        open_claude_with_prompt "$PROMPT_FILE" "$NEW_PROJECT_PATH" "Planning Agent"
        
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
        open_claude_with_prompt "$PROMPT_FILE" "$FEATURE_PATH" "Planning Agent"
        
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