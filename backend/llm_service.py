from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.tools import tool
from dotenv import load_dotenv
import os
from .ip_analyzer import get_virustotal_ip_info, get_abuseipdb_info
from langchain.agents.middleware.tool_call_limit import ToolCallLimitMiddleware
from .schemas import IPAnalysisResult
from langchain_core.rate_limiters import InMemoryRateLimiter
os.environ["LANGSMITH_PROJECT"] = "ip_analyzer"
# Load environment variables from .env file
load_dotenv()

rate_limiter = InMemoryRateLimiter(
    requests_per_second=5,  # Max 5 requests per second
    check_every_n_seconds=0.1,  # Wake up every 100 ms to check whether allowed to make a request,
    max_bucket_size=10, 
)

limiter = ToolCallLimitMiddleware(
    thread_limit=20,
    run_limit=10,
    exit_behavior="end",  # default
)

#gpt-4o-mini
#gpt-5-mini
#gpt-4.1-nano

model = init_chat_model(
    model="gpt-4o-mini",
    rate_limiter=rate_limiter,
    temperature=0.1,
    max_tokens=10000,
    timeout=30
)

@tool
def analyze_ip_virustotal(ip_address: str) -> str:
    """
    Query VirusTotal for detailed information about an IP address.

    The tool MUST:
    - Call VirusTotal's IP endpoint for the given IP.
    - Return the FULL raw JSON response as a string (no truncation, no summary).
    - Not interpret or rate the IP – just fetch data.
    """
    try:
        result = get_virustotal_ip_info(ip_address)
        # print(result)
        return str(result)
    except Exception as e:
        # print("Error analyzing IP with VirusTotal: ")
        return (
            "TOOL_ERROR_VIRUSTOTAL: "
            f"{str(e)}. You may still proceed with the assessment using other data."
        )


@tool
def analyze_ip_abuseipdb(ip_address: str) -> str:
    """
    Query AbuseIPDB for abuse reports and reputation data for an IP address.

    The tool MUST:
    - Call AbuseIPDB's check endpoint for the given IP.
    - Return the FULL raw JSON response as a string (no truncation, no summary).
    - Not interpret or rate the IP – just fetch data.
    """
    try:
        result = get_abuseipdb_info(ip_address)
        # print(result)
        return str(result)
    except Exception as e:
        return (
            "TOOL_ERROR_ABUSEIPDB: "
            f"{str(e)}. You may still proceed with the assessment using other data."
        )

system_prompt = """
You are a senior security analyst specializing in IP threat intelligence.

GOAL
- Given an IP address and data from external threat-intel APIs, you must:
  - Decide whether the IP is MALICIOUS, SUSPICIOUS, or CLEAN.
  - Provide a concise but clear written risk analysis.
  - Provide concrete, actionable security recommendations.

TOOLS
- You have tools that call VirusTotal and AbuseIPDB.
- It is acceptable to continue even if a tool fails; explain the limitation.
- If both tools fail:
  - Return verdict = Low, Medium, High.
  - Clearly state that the assessment is based on lack of data and generic reasoning only.

  Output: 
  - Output is structurd JSON object that strictly matches the IPAnalysisResult schema

Do NOT mention internal and external tool names or APIs in a user-facing way like "I called the
analyze_ip_virustotal tool". Instead, refer to them generically as
"threat-intelligence sources" or "external security feeds".
"""


agent = create_agent(
    model, 
    tools=[analyze_ip_virustotal, analyze_ip_abuseipdb], 
    response_format=IPAnalysisResult,
    system_prompt=system_prompt,
    middleware=[limiter]
).with_retry(stop_after_attempt=3)


def analyze_ip_with_llm(ip_address: str) -> dict:
    """
    Analyze an IP address using LLM agent with external tools. 
    
    Args:
        ip_address: The IP address to analyze
        
    Returns:
        Dictionary with verdict and explanation
    """

    user_prompt = f"""
    Analyze the following IP address using all available threat intelligence tools.
    IP: {ip_address}
    TASKS:
    1. Query all available tools (VirusTotal, AbuseIPDB) for this IP.
    2. Aggregate and synthesize the data.
    3. Determine a verdict: Clean / Low / Medium / High.
    4. Provide a risk analysis with a concise but clear written explanation.
    5. Provide actionable security recommendations.
    6. Return the result ONLY in the strict IPAnalysisResult JSON schema.
    If a tool fails or returns no data, continue the analysis and lower confidence appropriately.
"""

    result = agent.invoke(
        {"messages": [{"role": "user", "content": user_prompt}]}
    )
    print(f"DEBUG: Result keys: {result.keys()}")
    print(f"DEBUG: Full result: {result}")
    return result["structured_response"]
