from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import ToolContext, built_in_code_execution

# --- Constants ---
APP_NAME = "bug_fixer_loop"
USER_ID = "dev_user_01"
SESSION_ID_BASE = "bug_fixer_session"
GEMINI_MODEL = "gemini-2.0-flash"

# --- State Keys ---
STATE_CURRENT_CODE = "current_code"
STATE_TEST_CODE = "generated_test"
STATE_VALIDATION = "validation_result"
COMPLETION_PHRASE = "Code passes the test."

# --- Tool: exit_loop ---
def exit_loop(tool_context: ToolContext):
    print(f"[Tool Call] exit_loop triggered by {tool_context.agent_name}")
    tool_context.actions.escalate = True
    return {}

# --- STEP 1: Bug Fixer ---
bug_fixer = LlmAgent(
    name="BugFixer",
    model=GEMINI_MODEL,
    instruction="""
You are a Python bug fixer. You receive buggy Python code.
Return the corrected version of the full code. Do not include explanation or comments.
""",
    output_key=STATE_CURRENT_CODE
)

# --- STEP 2: Test Generator ---
test_generator = LlmAgent(
    name="TestGenerator",
    model=GEMINI_MODEL,
    include_contents="none",
    instruction="""
You are a Python test writer. Given a Python function, write a single-line test assertion to verify its correctness.
Only output the assert line and nothing else.
Code:
```
{{current_code}}
```
""",
    output_key=STATE_TEST_CODE
)

# --- STEP 3: Code Validator ---
validator_agent = LlmAgent(
    name="ValidatorAgent",
    model=GEMINI_MODEL,
    tools=[built_in_code_execution],
    include_contents="none",
    instruction=f"""
You are a validation agent. You will receive Python code and a test.

Combine and run them using the 'built_in_code_execution' tool.

If the test passes and code runs successfully, respond *exactly* with:
\"{COMPLETION_PHRASE}\"

If there is an error or test failure, output the full error.
Code:
```
{{current_code}}
```
Test:
```
{{generated_test}}
```
""",
    output_key=STATE_VALIDATION
)

# --- STEP 4: Refine or Exit ---
refine_or_exit = LlmAgent(
    name="RefineOrExitAgent",
    model=GEMINI_MODEL,
    tools=[exit_loop],
    include_contents="none",
    instruction=f"""
You are a loop control agent in a bug fixing system.

If the validation result is *exactly*:
\"{COMPLETION_PHRASE}\"
then call the 'exit_loop' tool and produce no output.

If validation failed, revise the code based on the validation result.
Output a new full corrected version of the code.

Validation Result:
```
{{validation_result}}
```
Code:
```
{{current_code}}
```
""",
    output_key=STATE_CURRENT_CODE
)

# --- Root Loop Agent ---
root_agent = LoopAgent(
    name="BugFixLoopOnly",
    sub_agents=[
        bug_fixer,
        test_generator,
        validator_agent,
        refine_or_exit
    ],
    max_iterations=5,
    description="Fixes, tests, and refines buggy Python code until the test passes."
)
