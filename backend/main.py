# main.py
from fastapi import FastAPI
from pydantic import BaseModel, IPvAnyAddress
from .llm_service import analyze_ip_with_llm

cache = {}

app = FastAPI()

class IPRequest(BaseModel):
    ip: IPvAnyAddress

@app.post("/api/analyze-ip")
async def analyze_ip(request: IPRequest):
    ip_str = str(request.ip)
    print(f"Analyzing IP: {ip_str}")
    
    if ip_str in cache:
        print("Using cached result...")
        return cache[ip_str]
    
    print("Calling LLM service...")
    llm_response = analyze_ip_with_llm(ip_str)  
    print("Finished LLM call...")
    
    cache[ip_str] = llm_response
    return llm_response
