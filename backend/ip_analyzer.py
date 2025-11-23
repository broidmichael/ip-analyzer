import requests
import os
from dotenv import load_dotenv

load_dotenv()

def get_virustotal_ip_info(ip_address: str) -> dict:
    print("Analyzing IP with VirusTotal...")
    url = f"https://www.virustotal.com/api/v3/ip_addresses/{ip_address}"    
    headers = {
        "accept": "application/json",
        "x-apikey": os.getenv("VIRUSTOTAL_API_KEY")
    }
    
    response = requests.get(url, headers=headers)
    # print(response.json())
    response.raise_for_status() # Handle errors
    return response.json()


def get_abuseipdb_info(ip_address: str, max_age_days: int = 90) -> dict:
    print("Analyzing IP with AbuseIPDB...")
    url = f"https://api.abuseipdb.com/api/v2/check"
    params = {
        "ipAddress": ip_address,
        "maxAgeInDays": max_age_days
    }
    headers = {
        "Accept": "application/json",
        "Key": os.getenv("ABUSEIPDB_API_KEY")
    }

    response = requests.get(url, headers=headers, params=params)
    # print(response.json())
    response.raise_for_status()
    return response.json()


