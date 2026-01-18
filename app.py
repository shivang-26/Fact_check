import streamlit as st
import os
from dotenv import load_dotenv
from utils import extract_text_from_pdf
from checker import extract_claims, search_claim, verify_and_classify

# Page Config
st.set_page_config(
    page_title="FactCheck AI",
    page_icon="🔍",
    layout="wide"
)

# Load secrets/env
load_dotenv()

# Custom Styling
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        height: 3em;
        background-color: #007bff;
        color: white;
        font-weight: bold;
    }
    .status-verified {
        background-color: #d4edda;
        color: #155724;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .status-inaccurate {
        background-color: #fff3cd;
        color: #856404;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .status-unverifiable {
        background-color: #e2e3e5;
        color: #383d41;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .status-false {
        background-color: #f8d7da;
        color: #721c24;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .status-error {
        background-color: #343a40;
        color: white;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    .claim-card {
        border-left: 5px solid #007bff;
        padding: 15px;
        margin-bottom: 20px;
        background-color: white;
        color: #212529; /* Hardcoded dark text for the white background card */
        border-radius: 0 8px 8px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .claim-card p, .claim-card li {
        color: #212529 !important;
    }
    .claim-card a {
        color: #007bff !important;
        text-decoration: underline;
    }
    </style>
""", unsafe_allow_html=True)

# App Title & Header
st.title("🛡️ Fact-Checking Web App")
st.markdown("### Verify factual claims in your documents automatically using AI and Live Web Search.")

# Sidebar for settings
with st.sidebar:
    st.header("Settings")
    groq_key = st.text_input("Groq API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))
    tavily_key = st.text_input("Tavily API Key", type="password", value=os.getenv("TAVILY_API_KEY", ""))
    
    if groq_key:
        os.environ["GROQ_API_KEY"] = groq_key
    if tavily_key:
        os.environ["TAVILY_API_KEY"] = tavily_key
        
    st.markdown("---")
    st.info("Ensure both API keys are provided for the app to function.")

# File Upload
uploaded_file = st.file_uploader("Upload a PDF document", type="pdf")

if uploaded_file is not None:
    if st.button("🚀 Run Fact Check"):
        with st.spinner("📄 Extracting text from PDF..."):
            text = extract_text_from_pdf(uploaded_file)
            
        if text:
            st.success("Text extracted successfully!")
            
            with st.spinner("🤖 Identifying factual claims..."):
                try:
                    claims = extract_claims(text)
                except Exception as e:
                    st.error(f"Error extracting claims: {e}")
                    claims = []
            
            if claims:
                st.write(f"Found **{len(claims)}** verifiable claims.")
                
                results_container = st.container()
                
                for idx, claim in enumerate(claims):
                    with st.status(f"Verifying Claim {idx+1}: {claim.claim_text[:50]}...", expanded=False) as status:
                        st.write("Searching web for evidence...")
                        search_data = search_claim(claim)
                        
                        st.write("Analyzing evidence and classifying...")
                        result = verify_and_classify(claim, search_data)
                        
                        status.update(label=f"Claim {idx+1} Checked: {result.status}", state="complete", expanded=False)
                    
                    # Render Result Card
                    status_class = result.status.lower()
                    if result.is_system_error:
                        status_class = "error"
                    
                    # Logic for displaying value
                    value_label = "Correction:" if result.status != "Verified" else "Evidence Value:"
                    show_value = result.correct_value and not result.is_system_error

                    st.markdown(f"""
                        <div class="claim-card">
                            <span class="status-{status_class}">{result.status.upper()}</span>
                            <p style="margin-top:10px; font-weight: 500;">{result.claim_text}</p>
                            <p><strong>Explanation:</strong> {result.explanation}</p>
                            {f'<p><strong>{value_label}</strong> {result.correct_value}</p>' if show_value else ''}
                            <p><strong>Sources:</strong></p>
                            <ul>
                                {''.join([f'<li><a href="{url}" target="_blank">{url}</a></li>' for url in result.source_links])}
                            </ul>
                        </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("No factual claims identified in the document.")
        else:
            st.error("Failed to extract text. Please check the PDF file.")

st.markdown("---")
st.caption("Built with Streamlit, Groq (LLaMA 3), and Tavily Search.")
