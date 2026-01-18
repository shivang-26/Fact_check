import pdfplumber
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

def extract_text_from_pdf(pdf_file):
    """Extracts text from a PDF file using pdfplumber."""
    text = ""
    try:
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return None
    return text.strip()

def get_llm(model_name="llama-3.1-8b-instant"):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables.")
    return ChatGroq(
        groq_api_key=api_key,
        model_name=model_name,
        temperature=0
    )
