from pydantic import BaseModel, Field


class IPAnalysisResult(BaseModel):
    """Structured output for IP risk analysis."""
    
    ip_address: str = Field(description="The validated input IP address")
    hostname: str | None = Field(
        default=None,
        description="The hostname of the IP, if available"
    )
    isp: str | None = Field(
        default=None,
        description="Internet service provider/carrier name"
    )
    country: str | None = Field(
        default=None,
        description="Geolocation result (country name)"
    )
    abuse_score: int = Field(
        description="AbuseIPDB score (0–100) indicating likelihood of malicious use"
    )
    recent_reports: int = Field(
        description="Number of abuse reports submitted in the recent period"
    )
    
    vpn_proxy_detected: bool = Field(
        description="True if the IP is flagged as VPN/proxy"
    )
    fraud_score: int = Field(
        description="Overall fraud/threat score from IPQualityScore"
    )
    
    risk_level: str = Field(
        description="Overall risk assessment (Low/Medium/High)"
    )
    risk_analysis: str = Field(
        description="Natural language explanation of the risk"
    )
    recommendations: str = Field(
        description="Actionable security recommendations"
    )
