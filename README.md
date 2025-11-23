# Architecture Overview:
LLM-based security tool for analyzing IP addresses for potential threats using AI Agents and external tools. It uses LLM agent (GPT-4o-mini through LangChain) to query external threat intelligence APIs (VirusTotal and AbuseIPDB). The agent collects data from external APIs, summarizes it, and then returns structured risk assessments with actionable recommendations. Key features include in-memory caching for performance, rate limiting to prevent runaway costs, tool call limiting to avoid infinite loops, graceful error handling when APIs fail, and testing with mocked responses. The system is production-ready and follows some best practices: Pydantic-based input validation and structured outputs, retry mechanisms, LangSmith observability integration, a clean separation of concerns: frontend, API, LLM service, tool layers.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                    (Streamlit Frontend)                         │
│                      Port: 8501                                 │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP POST
                             │ /api/analyze-ip
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FASTAPI BACKEND                            │
│                      Port: 8084                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  main.py                                                 │   │
│  │  • Input Validation (Pydantic IPvAnyAddress)             │   │
│  │  • In-Memory Caching Layer                               │   │
│  │  • Request Routing                                       │   │
│  └────────────────────┬─────────────────────────────────────┘   │
└─────────────────────────┼────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LLM SERVICE LAYER                            │
│                   (llm_service.py)                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  LangChain Agent (gpt-4o-mini)                           │   │
│  │  • System Prompt (Security Analyst)                      │   │
│  │  • Structured Output (Pydantic IPAnalysisResult)         │   │
│  │  • Rate Limiting (5 req/sec)                             │   │
│  │  • Tool Call Limiting (10 per run, 20 per thread)        │   │
│  │  • Retry Mechanism (3 attempts)                          │   │
│  │  • LangSmith Integration (Observability)                 │   │
│  └────────────────────┬─────────────────────────────────────┘   │
└─────────────────────────┼────────────────────────────────────────┘
                          │
                          │ Tool Calls
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TOOL LAYER                                   │
│                  (ip_analyzer.py)                               │
│  ┌─────────────────────────┐  ┌─────────────────────────────┐   │
│  │ analyze_ip_virustotal   │  │ analyze_ip_abuseipdb        │   │
│  │ • @tool decorator       │  │ • @tool decorator           │   │
│  │ • Error handling        │  │ • Error handling            │   │
│  │ • Returns raw JSON      │  │ • Returns raw JSON          │   │
│  └────────┬────────────────┘  └────────┬────────────────────┘   │
└───────────┼────────────────┼─────────────────────────────────────
                             │
                             │ Summarization
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Return JSON                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

# Why LLM?
Primarily because building LLM-based systems is both fun and practical. 
I wanted to understand how the agent behaves in real production challenges, like rate limiting, tool call limits, etc. 
I considered building an ensemble of traditional ML based models, but LLM offer major advantages: they are very  good in tool using and summarization, and it's easy to build a system with LLMs.

# Model Selection and Performance
I began with gpt-4o-mini because it's cheap and fast but it ofthen triggered unnecessary tool calls. 
I switched to gpt-4o and saw that it's comparably expensive.
I switched to gpt-5-mini, it gave me nice results, nice summarizations, good tool calls. The problem is that the execution time was too long. So I switched back to gpt-4o-mini. Then, I added ToolCallLimitMiddleware to limit the number of calls to tools. It solved a lot of problems!

## If I had more time:
If I had more time (and also Anthropic API KEY..), I would run proper evaluations to find the best model for this use case. After I added the tests, it's much easier. I just need to add the non-deterministic tests and a runtime test. Then, comparing multiple models would be easy.

# Prompt engineering strategy:
I started with minimal prompt, simple and lean. After confirming that it's working, I added the Pydantic schema to force the agent to return the structured output. I asked CHATGPT to help me with improving the system and user prompts. After some iterations, I found out that the values inside risk_level did not fit the schema. I understood that the prompts used different terms, so made some changes to the prompts to make them more consistent.

# Handling AI Errors and Edge Cases:
## Retry mechanism
At the begginning I didn't use any retry mechanism, but in the first test I did with raising Exceptions from the tools calling (just raised an Exception instead of returning a response), I found out in LangSmith that the agent is calling the tool endless times. Please see attached printscreen (Not ending tool calling.PNG). That's why it's super important to conenct the model to LangSmith. Then, I tried to add the retry mechanism, but for some reason it did not resolve the issue. The issue was solved only when I switched to a bit smarted model (from gpt-4o-mini to gpt-4o) and also added an explanation in the system prompt.

## Rate limiting
I added two different rate limiting mechanisms:
1. ToolCallLimitMiddleware - limits the number of calls to tools. This is using a middleware (langChain) to limit the number of calls to tools.
2. InMemoryRateLimiter - limits the number of requests per second. This is to make sure I don't have endless calls to the model (right now it's 5 per second).

## Error handling
I also added an explicit error handling to the tools calling "You may still proceed with the assessment using other data".
    ```
except Exception as e:
    return (
        "TOOL_ERROR_VIRUSTOTAL: "
        f"{str(e)}. You may still proceed with the assessment using other data."
    )
        ```


# Design Decisions:
## Key Architectural Decisions:
1. LangChain agent with tool based LLM - it's easy and free, they have very good support and documentaion.
2. Structure output with Pydantic - it's very easy.
3. Pre LLM caching - avoid redundant calls to the LLM.
4. I separated frontened, main backend, llm-service and external API calls. It makes it easier to test different components and maintain the code.
5. One difficult decision I made - building an agent with tools VS a graph with nodes and edges. I chose the agent with tools, because it's easier to build and maintain. And it quick to get started. However, I think that in the future it would be better to use a graph. Graph is better for splitting different tasks and for more complex logic. Please see attached graph visualization - this is what I would do in the future, with two nodes: one for data enrichment and one for summarization.
6. Choosing the right model - I prioritized cost and speed, as all models gave more or less the same results.

## Prioritization:
I put a lot of effort around making it production ready. I added rate limiting, real LLM tests, retry mechanism, error handling, caching, LangSmith observability. I put less effort around adding more external tools, because it's more straightforward to add them.

## Output
Based on the requirments of the output, I used pydantic which is super easy to configure. It forced the agent to return the structured output. I also used pydantic for checking the IP input.


# Tests
1. Input Validation - I started with simple unit tests focused on validating the IP input. They are straightforward and verify the input (test_backend.py)
2. LLM Agent Evaluation - Then, I started testing the LLM Agent. This is a super critical part of the system. I needed to make sure that the agent produces a correct verdict and explanation based on the output of the external tools.
I started this with 3 initial tests where I mocked external tools responses - VirusTotal, AbuseIPDB. Mocking made it easy to test the determenistic fields, like risk_level or fraud_score. This tests are important so I will be able to verify the agent's behavior in the future.
## If I had more time, I would add the following more tests:
1. Error Handling Tests: mock external tool failures.
The expected behavior: the agent should still produce a verdict and explanation, but with lower confidence and an indication that one tool failed.
2. Testing Non-Deterministic Outputs: for fields such as risk_analysis or recommendations that vary between runs, I would introduce an LLM-as-a-Judge test.
The idea: use a separate, consistent LLM to compare the agent's output against an expected response, enabling meaningful assertions even when the output is not exactly deterministic.
## Run Tests
```python3 -m pytest test* -v```

# Caching:
I impelemented a simple caching mechnism BEFORE calling the LLM agent. The reason to do it before was to avoid calling the tools multiple times when the IP already exists. In a real application, I would add some TTL mechanism to the cache, because IPs can change their status over time. Also, a persistent DB is needed... 


# Future Improvements:
1. Switch to Graph architecture instead of Agent. This task can be easily spltted into 2 phases: Data collection, Analysis. I would create a graph with 2 nodes: Data collection, Analysis. My agent already does a very nice work, and it takes some time to manage the graph, mainly with maintaining the State, so I didn't implement it. Please see attached graph visualization with what I would implement.
2. As written in Tests - adding non-deterministic tests for the free text areas (with LLM-AS-a-Judge) and Error Handling Tests.
3. As written in Model Selection - add models comparison, based on the tests results.
4. As written in Caching - improve the caching mechanism by adding TTL and persistent storage.


# UI:
I used Streamlit to create a simple UI for the application. It's easy to use and great for POCs.


## Setup Instructions:
1. Install dependencies: ```pip3 install -r requirements.txt
chmod +x run.sh
```
2. Run the application: 
```
./run.sh 
```
If this doesn't work, run each service separately:
1. ```python3 -m streamlit run frontend/app.py```
2. ```python3 -m uvicorn backend.main:app --reload --port 8085```


## Run Tests
```python3 -m pytest test* -v```
