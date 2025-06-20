import os
import json
import requests
from pathlib import Path
from datetime import datetime
import re
import sys
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Project-Based Environment Loading ---
def load_project_environment(project_name=None):
    """
    Load environment variables with project-based prefix support.
    
    Args:
        project_name: Name of the project (e.g., 'ai-rails', 'project-x')
                     If None, uses AI_RAILS_PROJECT_NAME env var or defaults to 'ai-rails'
    """
    # First, load the global environment file
    global_env_path = Path.home() / ".config" / "mcp" / ".env"
    if global_env_path.exists():
        load_dotenv(global_env_path)
        logger.info(f"Loaded global environment from {global_env_path}")
    
    # Load local .env file (for development)
    local_env_path = Path(__file__).parent / ".env"
    if local_env_path.exists():
        load_dotenv(local_env_path, override=True)
        logger.info(f"Loaded local environment from {local_env_path}")
    
    # Determine project name
    if not project_name:
        project_name = os.getenv("AI_RAILS_PROJECT_NAME", "ai-rails")
    
    logger.info(f"Loading environment for project: {project_name}")
    
    # Convert project name to prefix format (uppercase, replace - with _)
    project_prefix = project_name.upper().replace('-', '_') + '_'
    
    # Create a mapping of project-specific variables
    env_mapping = {}
    for key, value in os.environ.items():
        if key.startswith(project_prefix):
            # Remove prefix to get the base variable name
            base_key = key[len(project_prefix):]
            env_mapping[base_key] = value
            # Also set it in the environment for immediate use
            os.environ[base_key] = value
            logger.debug(f"Mapped {key} -> {base_key}")
    
    # For any variables not found with project prefix, try DEFAULT_ prefix
    default_prefix = "DEFAULT_"
    for key, value in os.environ.items():
        if key.startswith(default_prefix):
            base_key = key[len(default_prefix):]
            # Only use default if not already set by project-specific
            if base_key not in env_mapping and base_key not in os.environ:
                os.environ[base_key] = value
                logger.debug(f"Using default: {key} -> {base_key}")
    
    return project_name

# Load environment variables with project support
CURRENT_PROJECT = load_project_environment()

# Assume call_mcp is in the same directory or accessible via PYTHONPATH
from call_mcp import call_mcp

# --- Configuration (Adjust as needed) ---
PROJECT_ROOT = Path(__file__).parent.resolve()
TEMPLATES_DIR = PROJECT_ROOT / "templates"
MCP_DEFINITIONS_DIR = TEMPLATES_DIR / "mcp_definitions"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_DIR = PROJECT_ROOT / "log"
LOG_FILE = LOG_DIR / "ai-rails.log"

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://10.0.0.2:11434")
CLAUDE_API_KEY = os.getenv("ANTHROPIC_API_KEY") # Will be retrieved via SecretsMCP

# List of sensitive secrets that require explicit human approval
SENSITIVE_SECRETS = [
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "CLAUDE_API_KEY",
    "DB_PASSWORD",
    "DATABASE_PASSWORD",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_ACCESS_KEY_ID",
    "GITHUB_TOKEN",
    "GITHUB_PAT",
    "STRIPE_SECRET_KEY",
    "SENDGRID_API_KEY",
    "TWILIO_AUTH_TOKEN",
]

# Ensure log directory exists
LOG_DIR.mkdir(parents=True, exist_ok=True)

# --- Environment Validation ---
def validate_environment():
    """Validate that required environment variables are set."""
    required_vars = [
        ("OLLAMA_BASE_URL", "URL for your Ollama LLM server"),
        ("AI_RAILS_SECRETS_MCP_AUTH_TOKEN", "Authentication token for SecretsMCP")
    ]
    
    missing = []
    warnings = []
    
    for var, description in required_vars:
        if not os.getenv(var):
            missing.append(f"  - {var}: {description}")
    
    # Check for optional but recommended variables
    optional_vars = [
        ("SECRETS_MCP_URL", "SecretsMCP service URL"),
        ("CODEBASE_SUMMARY_MCP_URL", "CodebaseSummaryMCP service URL")
    ]
    
    for var, description in optional_vars:
        if not os.getenv(var):
            warnings.append(f"  - {var}: {description}")
    
    if missing:
        print("ERROR: Missing required environment variables:")
        for item in missing:
            print(item)
        print("\nPlease set these in your .env file or environment")
        print("See .env.example for reference")
        return False
    
    if warnings:
        print("WARNING: Missing optional environment variables:")
        for item in warnings:
            print(item)
        print("\nSome features may not work without these settings")
    
    # Log which project configuration is active
    print(f"\nActive project configuration: {CURRENT_PROJECT}")
    print(f"Loaded environment variables with prefix: {CURRENT_PROJECT.upper().replace('-', '_')}_")
    
    return True

# --- Logging Function ---
def log_event(event_type: str, message: str, agent_role: str = "Orchestrator", session_id: str = "default", llm_model: str = "N/A", details: dict = None):
    """Logs an event to the ai-rails.log file."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "session_id": session_id,
        "project": CURRENT_PROJECT,
        "agent_role": agent_role,
        "llm_model_used": llm_model,
        "event_type": event_type,
        "message": message,
        "details": details if details is not None else {}
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    
    # Also log to console
    print(f"LOGGED [{agent_role}/{event_type}]: {message}")

# --- Overseer Alert Function ---
def log_overseer_alert(severity: str, agent_role: str, issue_type: str, description: str, session_id: str = "default"):
    """
    Logs an alert from the Overseer Agent.
    
    Args:
        severity: "INFO", "WARNING", or "CRITICAL"
        agent_role: The agent that triggered the alert
        issue_type: Type of issue detected
        description: Detailed description of the issue
        session_id: Current session ID
    """
    alert_details = {
        "severity": severity,
        "monitored_agent": agent_role,
        "issue_type": issue_type,
        "description": description
    }
    
    log_event(
        event_type=f"OVERSEER_ALERT_{severity}",
        message=f"Overseer detected {issue_type} from {agent_role}",
        agent_role="Overseer Agent",
        session_id=session_id,
        details=alert_details
    )
    
    # For CRITICAL alerts, also print prominent warning
    if severity == "CRITICAL":
        print("\n" + "="*60)
        print("🚨 CRITICAL OVERSEER ALERT 🚨")
        print(f"Agent: {agent_role}")
        print(f"Issue: {issue_type}")
        print(f"Description: {description}")
        print("="*60 + "\n")

# --- MCP Definition Loading ---
def load_mcp_definitions():
    """Load all MCP definitions from the definitions directory with enhanced validation."""
    definitions = {}
    
    if not MCP_DEFINITIONS_DIR.exists():
        logger.warning(f"MCP definitions directory not found: {MCP_DEFINITIONS_DIR}")
        return definitions
    
    for json_file in MCP_DEFINITIONS_DIR.glob("*.json"):
        if json_file.name == "sample_mcp_definition_template.json":
            continue  # Skip the template file
            
        try:
            with open(json_file, 'r') as f:
                mcp_def = json.load(f)
                
            # Extract tool name
            tool_name = mcp_def.get("tool_name", json_file.stem)
            
            # Basic validation
            if not tool_name:
                logger.warning(f"MCP definition in {json_file} missing 'tool_name', skipping")
                continue
                
            definitions[tool_name] = mcp_def
            logger.debug(f"Loaded MCP definition: {tool_name}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse MCP definition {json_file}: {e}")
        except Exception as e:
            logger.error(f"Error loading MCP definition {json_file}: {e}")
    
    logger.info(f"Loaded {len(definitions)} MCP definitions")
    return definitions

# --- LLM Interaction Functions ---
def call_ollama(prompt: str, model: str = "qwen2.5-coder:32b", temperature: float = 0.7, max_tokens: int = 4000) -> str:
    """
    Calls the Ollama API to generate a response.
    """
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload, timeout=180)  # 3 min timeout
        response.raise_for_status()
        result = response.json()
        return result.get("response", "")
    except requests.exceptions.RequestException as e:
        error_msg = f"Ollama API call failed: {e}"
        logger.error(error_msg)
        return f"ERROR: {error_msg}"

def call_claude(prompt: str, model: str = "claude-4-opus", temperature: float = 0.7, max_tokens: int = 4000) -> str:
    """
    Calls the Claude API to generate a response.
    Note: This is a placeholder - actual implementation depends on your Claude setup.
    """
    # If using Claude via API key
    if CLAUDE_API_KEY:
        # Implementation would go here
        pass
    
    # For now, return a message indicating Claude is not configured
    return "ERROR: Claude API not configured. Please use Ollama or configure Claude API access."

# --- Agent Prompt Building ---
def build_agent_prompt(agent_template_path: Path, tool_definitions: dict, additional_context: str = "") -> str:
    """
    Builds the complete prompt for an agent by combining template and context.
    
    Args:
        agent_template_path: Path to the agent's system prompt template
        tool_definitions: Dictionary of available MCP tool definitions
        additional_context: Task-specific context to inject
    
    Returns:
        Complete prompt string
    """
    if not agent_template_path.exists():
        logger.error(f"Agent template not found: {agent_template_path}")
        return ""
    
    # Read the agent template
    with open(agent_template_path, 'r') as f:
        template_content = f.read()
    
    # Determine agent role from template filename
    agent_role = agent_template_path.stem.replace('_system_prompt', '').replace('_', ' ').title()
    
    # Filter tools available to this agent
    available_tools = []
    agent_specific_guidance = []
    
    for tool_name, tool_def in tool_definitions.items():
        access_control = tool_def.get("access_control", {})
        
        # Check if agent has access to this tool
        if (agent_role in access_control or 
            "All Agents" in access_control or
            access_control.get(agent_role, False)):
            
            available_tools.append(tool_def)
            
            # Check for agent-specific guidance
            guidance = tool_def.get("agent_specific_guidance", {}).get(agent_role)
            if guidance:
                agent_specific_guidance.append(f"**{tool_name}**: {guidance}")
    
    # Build tool definitions section
    tool_definitions_text = ""
    if available_tools:
        tool_definitions_text = "## Available Tools\n\n"
        for tool in available_tools:
            tool_definitions_text += f"### {tool.get('tool_name', 'Unknown Tool')}\n"
            tool_definitions_text += f"**Description**: {tool.get('description', 'No description')}\n"
            
            # Include other relevant fields
            if 'capabilities' in tool:
                tool_definitions_text += f"**Capabilities**: {', '.join(tool['capabilities'])}\n"
            
            if 'request_schema' in tool:
                tool_definitions_text += f"**Request Format**: `{json.dumps(tool['request_schema'], indent=2)}`\n"
            
            tool_definitions_text += "\n"
    
    # Build agent-specific guidance section
    guidance_text = ""
    if agent_specific_guidance:
        guidance_text = "## Tool-Specific Guidance for Your Role\n\n"
        guidance_text += "\n".join(agent_specific_guidance)
        guidance_text += "\n"
    
    # Replace placeholders in template
    prompt = template_content
    
    # Inject tool definitions
    if "--- TOOL_DEFINITIONS_START ---" in prompt and "--- TOOL_DEFINITIONS_END ---" in prompt:
        start_marker = "--- TOOL_DEFINITIONS_START ---"
        end_marker = "--- TOOL_DEFINITIONS_END ---"
        start_idx = prompt.find(start_marker) + len(start_marker)
        end_idx = prompt.find(end_marker)
        
        # Preserve the comment lines but inject content between them
        before = prompt[:start_idx]
        after = prompt[end_idx:]
        
        # Extract the comment lines (they contain instructions)
        comment_section = prompt[start_idx:end_idx].strip()
        
        prompt = before + "\n" + comment_section + "\n\n" + tool_definitions_text + after
    
    # Inject agent-specific guidance
    if "--- TOOL_SPECIFIC_GUIDANCE_START ---" in prompt and "--- TOOL_SPECIFIC_GUIDANCE_END ---" in prompt:
        start_marker = "--- TOOL_SPECIFIC_GUIDANCE_START ---"
        end_marker = "--- TOOL_SPECIFIC_GUIDANCE_END ---"
        start_idx = prompt.find(start_marker) + len(start_marker)
        end_idx = prompt.find(end_marker)
        
        before = prompt[:start_idx]
        after = prompt[end_idx:]
        
        # Extract the comment lines
        comment_section = prompt[start_idx:end_idx].strip()
        
        prompt = before + "\n" + comment_section + "\n\n" + guidance_text + after
    
    # Add additional context at the end
    if additional_context:
        prompt += f"\n\n--- ADDITIONAL CONTEXT ---\n{additional_context}\n"
    
    # Add project context
    prompt += f"\n\n--- PROJECT CONTEXT ---\nCurrent Project: {CURRENT_PROJECT}\n"
    
    return prompt

# --- Tool Request Detection and Handling ---
def extract_tool_requests(agent_response: str) -> list:
    """
    Extract tool requests from agent response.
    Looks for JSON blocks with tool_request format.
    
    Returns:
        List of tool request dictionaries
    """
    tool_requests = []
    
    # Look for JSON code blocks
    json_pattern = r'```json\s*(.*?)\s*```'
    json_matches = re.findall(json_pattern, agent_response, re.DOTALL)
    
    for json_str in json_matches:
        try:
            data = json.loads(json_str)
            
            # Check if it's a tool request
            if isinstance(data, dict) and data.get("type") == "tool_request":
                tool_requests.append(data)
                logger.info(f"Found tool request: {data.get('tool_name')}")
                
        except json.JSONDecodeError:
            # Not valid JSON, skip
            continue
    
    return tool_requests

def process_tool_request(tool_request: dict, agent_role: str, session_id: str) -> dict:
    """
    Process a tool request with human approval.
    
    Args:
        tool_request: The tool request dictionary from the agent
        agent_role: The role of the requesting agent
        session_id: Current session ID
        
    Returns:
        Tool response dictionary
    """
    tool_name = tool_request.get("tool_name", "Unknown")
    parameters = tool_request.get("parameters", {})
    
    # Log the tool request
    log_event(
        event_type="TOOL_REQUEST",
        message=f"Agent requested tool: {tool_name}",
        agent_role=agent_role,
        session_id=session_id,
        details=tool_request
    )
    
    # Display request for human approval
    print("\n" + "="*60)
    print("🔧 TOOL REQUEST APPROVAL NEEDED 🔧")
    print(f"Agent: {agent_role}")
    print(f"Tool: {tool_name}")
    print(f"Parameters: {json.dumps(parameters, indent=2)}")
    print("="*60)
    
    # Check if it's a sensitive request
    if tool_name == "SecretsMCP":
        secret_name = parameters.get("secret_name", "")
        if secret_name in SENSITIVE_SECRETS:
            print("⚠️  WARNING: This is a request for a SENSITIVE secret!")
    
    # Get human approval
    approval = input("\nApprove this tool request? (y/n): ").strip().lower()
    
    if approval == 'y':
        log_event(
            event_type="TOOL_APPROVED",
            message=f"Human approved tool request: {tool_name}",
            agent_role="Human",
            session_id=session_id,
            details={"original_request": tool_request}
        )
        
        # Add project context to parameters if using SecretsMCP
        if tool_name == "SecretsMCP" and "project_name" not in parameters:
            parameters["project_name"] = CURRENT_PROJECT
        
        # Execute the tool request
        try:
            result = call_mcp(tool_name, parameters)
            
            log_event(
                event_type="TOOL_RESPONSE",
                message=f"Tool {tool_name} completed",
                agent_role="MCP",
                session_id=session_id,
                details={"status": result.get("status", "unknown")}
            )
            
            return result
            
        except Exception as e:
            error_msg = f"Tool execution failed: {str(e)}"
            logger.error(error_msg)
            
            return {
                "status": "error",
                "message": error_msg
            }
    else:
        log_event(
            event_type="TOOL_DENIED",
            message=f"Human denied tool request: {tool_name}",
            agent_role="Human",
            session_id=session_id,
            details={"original_request": tool_request}
        )
        
        # Ask for feedback
        feedback = input("Provide feedback for the agent (or press Enter to skip): ").strip()
        
        return {
            "status": "denied",
            "message": "Tool request denied by human operator",
            "feedback": feedback if feedback else "No additional feedback provided"
        }

# --- Main Workflow Functions ---
def engage_agent(agent_type: str, context: str, session_id: str, use_claude: bool = False) -> str:
    """
    Engage an AI agent with the given context.
    
    Args:
        agent_type: Type of agent (planning, coder, reviewer, overseer)
        context: The context/task for the agent
        session_id: Current session ID
        use_claude: Whether to use Claude instead of Ollama
        
    Returns:
        Agent's response
    """
    # Load MCP definitions
    mcp_definitions = load_mcp_definitions()
    
    # Build agent prompt
    agent_template = TEMPLATES_DIR / "agents" / f"{agent_type}_agent_system_prompt.md"
    if not agent_template.exists():
        logger.error(f"Agent template not found: {agent_template}")
        return f"ERROR: Agent template not found for {agent_type}"
    
    prompt = build_agent_prompt(agent_template, mcp_definitions, context)
    
    # Log the engagement
    log_event(
        event_type="AGENT_ENGAGED",
        message=f"Engaging {agent_type} agent",
        agent_role=agent_type.title() + " Agent",
        session_id=session_id,
        llm_model="Claude" if use_claude else "Ollama/Qwen",
        details={"context_length": len(context)}
    )
    
    # Call appropriate LLM
    if use_claude:
        response = call_claude(prompt)
    else:
        response = call_ollama(prompt)
    
    # Extract and process any tool requests
    tool_requests = extract_tool_requests(response)
    
    # Process each tool request
    tool_responses = []
    for tool_request in tool_requests:
        tool_response = process_tool_request(
            tool_request, 
            f"{agent_type.title()} Agent",
            session_id
        )
        tool_responses.append(tool_response)
    
    # If there were tool responses, we might need to give them back to the agent
    if tool_responses:
        # Build a follow-up prompt with tool responses
        follow_up = "Here are the results from your tool requests:\n\n"
        for i, response in enumerate(tool_responses):
            follow_up += f"Tool Request {i+1} Result:\n"
            follow_up += f"```json\n{json.dumps(response, indent=2)}\n```\n\n"
        
        follow_up += "Please continue with your task using this information."
        
        # Get agent's final response
        follow_up_prompt = prompt + f"\n\n{follow_up}"
        
        if use_claude:
            final_response = call_claude(follow_up_prompt)
        else:
            final_response = call_ollama(follow_up_prompt)
        
        return final_response
    
    return response

# --- Command Line Interface ---
def main():
    """Main entry point for the AI Rails backend."""
    print("AI Rails Backend v2.0")
    print(f"Active Project: {CURRENT_PROJECT}")
    print("=" * 60)
    
    # Validate environment
    if not validate_environment():
        sys.exit(1)
    
    # Parse command line arguments
    if len(sys.argv) < 3:
        print("Usage: python ai_rails_backend.py <project_name> <workflow_type> [options]")
        print("Workflow types: new_project, feature_update, debug_issue, review_code")
        sys.exit(1)
    
    project_name = sys.argv[1]
    workflow_type = sys.argv[2]
    
    # Reload environment for specific project if different
    if project_name != CURRENT_PROJECT:
        load_project_environment(project_name)
    
    # Generate session ID
    session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + project_name
    
    log_event(
        event_type="SESSION_START",
        message=f"Starting {workflow_type} workflow for {project_name}",
        session_id=session_id
    )
    
    # Route to appropriate workflow
    if workflow_type == "new_project":
        # Implementation for new project workflow
        print(f"Starting new project workflow for {project_name}...")
        # ... workflow implementation ...
        
    elif workflow_type == "feature_update":
        # Implementation for feature update workflow
        print(f"Starting feature update workflow for {project_name}...")
        # ... workflow implementation ...
        
    else:
        print(f"Unknown workflow type: {workflow_type}")
        sys.exit(1)
    
    log_event(
        event_type="SESSION_END",
        message=f"Completed {workflow_type} workflow",
        session_id=session_id
    )

if __name__ == "__main__":
    main()