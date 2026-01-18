import os
import json
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from tavily import TavilyClient
from utils import get_llm

# Data models for structured output
class Claim(BaseModel):
    claim_text: str = Field(description="The factual claim extracted from the text")
    claim_type: str = Field(description="statistical / financial / date / technical")
    entity: str = Field(description="company, country, product, etc.")
    claimed_value: str = Field(description="The specific value or fact being claimed")
    claimed_timeframe: Optional[str] = Field(description="year/date if present in the claim")

class ClaimsList(BaseModel):
    claims: List[Claim]

class VerificationResult(BaseModel):
    claim_text: str
    status: str # Verified / Inaccurate / False / Error
    correct_value: Optional[str] = None
    source_links: List[str]
    explanation: str
    is_system_error: bool = False

def extract_claims(text: str) -> List[Claim]:
    """Extracts factual claims from text using LLM."""
    llm = get_llm()
    parser = PydanticOutputParser(pydantic_object=ClaimsList)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert fact-checker. Extract explicit factual claims from the text. "
                  "Focus on statistics, financial figures, dates, and technical specifications. "
                  "Ignore opinions or summaries. "
                  "Return the output as structured JSON matching the schema.\n\n{format_instructions}"),
        ("human", "{text}")
    ])
    
    chain = prompt | llm | parser
    output = chain.invoke({
        "text": text,
        "format_instructions": parser.get_format_instructions()
    })
    return output.claims

def search_claim(claim: Claim) -> dict:
    """Searches for evidence of a claim using Tavily."""
    tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    
    query = f"verify claim: {claim.entity} {claim.claimed_value} {claim.claimed_timeframe if claim.claimed_timeframe else ''}"
    search_result = tavily.search(query=query, search_depth="advanced", max_results=5)
    
    return search_result

def verify_and_classify(claim: Claim, search_data: dict) -> VerificationResult:
    """Classifies a claim based on search results using strict deterministic logic rules."""
    llm = get_llm()
    
    # Context from search results
    context = "\n".join([f"- {r['content']} (Source: {r['url']})" for r in search_data.get('results', [])])
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a world-class investigative fact-checker. Your reputation depends on ACCURACY and logical RIGOR.\n\n"
                  "RULES FOR CLASSIFICATION:\n"
                  "1. SCOPE ALIGNMENT (CRITICAL):\n"
                  "   - You MUST ensure the evidence matches the claim's scope exactly.\n"
                  "   - If the claim is about TOTALS (e.g., US ETF Inflows), do NOT use subgroup data (e.g., Bitcoin ETFs or Article 9 funds).\n"
                  "   - If the claim is about HEADLINE metrics (e.g., US Unemployment), do NOT use demographic subgroups (e.g., Black unemployment).\n"
                  "   - If the claim uses absolute terms like 'PRIMARY' or 'ONLY' and evidence says otherwise → FALSE.\n\n"
                  "2. DATA TYPOLOGY & RELEVANCE:\n"
                  "   - Forecasts/Opinions ≠ Facts. If a claim is a fact but evidence is only forecasts → UNVERIFIABLE.\n"
                  "   - Market terminology: 'Resistance' is a level that must be BROKEN (price goes above). If price stayed below → Claim is TRUE. If price went above → Claim is FALSE.\n\n"
                  "3. NO RATIONALIZATION:\n"
                  "   - DO NOT twist the meaning of the claim to make it pass.\n"
                  "   - 'Intentional termination' ≠ 'Catastrophic failure'. If the claim says 'failure' but it was a success/test, label it FALSE or INACCURATE.\n\n"
                  "4. NUMERICAL TOLERANCE:\n"
                  "   - Within 3% → VERIFIED.\n"
                  "   - 3% to 10% → INACCURATE.\n"
                  "   - > 10% → FALSE.\n\n"
                  "5. STATUS LABELS:\n"
                  "   - VERIFIED: Evidence matches claim 100% in scope and value.\n"
                  "   - INACCURATE: Same scope, but value is outdated or slightly off (3-10%).\n"
                  "   - FALSE: Fundamental contradictions, wrong scope used as truth, or myths.\n"
                  "   - UNVERIFIABLE: Insufficient evidence, or only speculative/opinionated data found.\n\n"
                  "IMPORTANT: If the evidence contradicts the claim in any way (including the explanation), DO NOT label it VERIFIED.\n"
                  "Your output MUST be structured JSON."),
        ("human", "CURRENT DATE: {current_date}\n\n"
                  "USER'S CLAIM:\n"
                  "Text: {text}\n"
                  "Entity: {entity}\n"
                  "Value: {value}\n"
                  "Timeframe: {timeframe}\n\n"
                  "SEARCH EVIDENCE:\n"
                  "{context}\n\n"
                  "Return JSON with: status, correct_value, source_links, explanation.")
    ])
    
    # Inject current date for outdated data detection
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    chain = prompt | llm
    
    try:
        response = chain.invoke({
            "current_date": current_date,
            "entity": claim.entity,
            "value": claim.claimed_value,
            "timeframe": claim.claimed_timeframe,
            "text": claim.claim_text,
            "context": context
        })
        
        raw_content = response.content.strip()
        
        # Extract JSON from potential markdown blocks
        if "```json" in raw_content:
            raw_content = raw_content.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_content:
             raw_content = raw_content.split("```")[1].split("```")[0].strip()
        
        data = json.loads(raw_content)
        
        # Normalize status
        status = data.get('status', 'Unverifiable').capitalize()
        
        # Force correct_value to string to avoid schema validation errors
        correct_v = data.get('correct_value')
        if correct_v is not None:
            correct_v = str(correct_v)
            
        return VerificationResult(
            claim_text=claim.claim_text,
            status=status,
            correct_value=correct_v,
            source_links=data.get('source_links', []),
            explanation=data.get('explanation', 'No explanation.')
        )
    except Exception as e:
        return VerificationResult(
            claim_text=claim.claim_text,
            status="Error",
            explanation=f"System Processing Issue: {str(e)}",
            source_links=[],
            is_system_error=True
        )
