import streamlit as st
from transformers import pipeline
import PyPDF2
import docx
from io import BytesIO
import re
from typing import Dict

# --- AI Model Loading ---

@st.cache_resource
def load_summarizer_model():
    """Loads and caches the summarization model."""
    return pipeline("summarization", model="facebook/bart-large-cnn")

@st.cache_resource
def load_classifier_model():
    """Loads and caches the classification model."""
    # Using a smaller model for stability in this demo.
    try:
        model = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    except Exception as e:
        # Fallback if the large model fails to load on smaller machines
        model = pipeline("zero-shot-classification", model="valhalla/distilbart-mnli-12-1")
    return model

# --- Text Extraction ---

def extract_text_from_file(uploaded_file):
    """Extracts raw text from PDF, DOCX, or TXT files."""
    text = ""
    try:
        if uploaded_file.type == "application/pdf":
            pdf_reader = PyPDF2.PdfReader(BytesIO(uploaded_file.read()))
            for page in pdf_reader.pages[:5]: # Limit pages for speed
                text += page.extract_text() or ""
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            doc = docx.Document(BytesIO(uploaded_file.read()))
            text = "\n".join([p.text for p in doc.paragraphs])
        elif uploaded_file.type == "text/plain":
            text = str(uploaded_file.read(), "utf-8", errors='ignore')
        else:
            return "Error: Unsupported file format."
            
        if not text.strip():
             return "Error: No text could be extracted. File might be empty or a scanned PDF."
             
    except Exception as e:
        return f"Error reading file: {e}"
        
    return text

# --- Document Classification Logic ---

LEGAL_CATEGORIES = [
    "Contract Agreement", "Court Document", "Legal Notice", "Property Document",
    "Will and Testament", "Power of Attorney", "Affidavit", "Legal Opinion",
    "Company Incorporation", "Intellectual Property", "Loan Agreement",
    "Employment Contract", "Lease Agreement", "Settlement Agreement", "Non-Disclosure Agreement"
]

CATEGORY_KEYWORDS = {
    "Contract Agreement": ["contract", "agreement", "parties", "terms", "obligations", "consideration", "breach"],
    "Court Document": ["court", "honorable", "plaintiff", "defendant", "petition", "summons", "judgment", "order"],
    "Legal Notice": ["notice", "whereas", "hereinafter", "demand", "cease", "desist", "legal notice"],
    "Property Document": ["property", "deed", "title", "ownership", "mortgage", "registry", "encumbrance"],
    "Will and Testament": ["will", "testament", "executor", "beneficiary", "bequeath", "inheritance", "estate"],
    "Power of Attorney": ["power of attorney", "attorney", "principal", "agent", "authority", "poa"],
    "Affidavit": ["affidavit", "sworn", "solemnly affirm", "notary", "deponent", "oath"],
    "Legal Opinion": ["opinion", "legal analysis", "interpretation", "statute", "precedent", "counsel"],
    "Company Incorporation": ["company", "incorporation", "articles", "memorandum", "director", "shareholder"],
    "Intellectual Property": ["trademark", "copyright", "patent", "intellectual property", "ip", "infringement"],
    "Loan Agreement": ["loan", "borrower", "lender", "principal", "interest", "repayment", "default"],
    "Employment Contract": ["employment", "employee", "employer", "salary", "termination", "confidentiality"],
    "Lease Agreement": ["lease", "lessor", "lessee", "premises", "rent", "security deposit", "tenancy"],
    "Settlement Agreement": ["settlement", "dispute", "compromise", "release", "discharge", "resolution"],
    "Non-Disclosure Agreement": ["confidential", "non-disclosure", "nda", "proprietary", "trade secret"]
}

def preprocess_text(text: str) -> str:
    """Clean and preprocess document text"""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text) # Remove extra whitespace
    text = re.sub(r'[^\w\s.,;:!?()-]', '', text) # Remove special chars
    return text[:500] # Limit text length for processing

def extract_key_information(text: str, category: str) -> Dict:
    """Extract key information based on document category"""
    text_lower = text.lower()
    info = {}
    
    # Common legal elements
    parties_match = re.search(r'between\s+([^.]*?)\s+and\s+([^.]*?)', text, re.IGNORECASE)
    if parties_match:
        info["Parties"] = [parties_match.group(1).strip()[:30], parties_match.group(2).strip()[:30]]
    
    # Date extraction
    date_pattern = r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2},? \d{4}\b'
    dates = re.findall(date_pattern, text, re.IGNORECASE)
    if dates:
        info["Important Dates"] = dates[:2]
    
    # Category-specific information
    if category == "Contract Agreement":
        amount_match = re.search(r'\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', text)
        if amount_match:
            info["Contract Value"] = f"${amount_match.group(1)}"
    elif category == "Court Document":
        if any(word in text_lower for word in ["plaintiff", "petitioner"]):
            info["Document Type"] = "Complaint/Petition"
        elif any(word in text_lower for word in ["defendant", "respondent"]):
            info["Document Type"] = "Answer/Response"
    elif category == "Property Document":
        if "deed" in text_lower:
            info["Document Type"] = "Deed"
        elif "lease" in text_lower:
            info["Document Type"] = "Lease"

    return info

def classify_legal_document(text: str) -> Dict:
    """Classify legal document using AI and keyword matching"""
    if not text.strip():
        return {"error": "No text extracted from document"}
    
    clean_text = preprocess_text(text)
    
    if len(clean_text) < 30:
        return {"error": "Document text too short for classification"}
    
    classifier = load_classifier_model()
    
    # Get AI classification
    try:
        ai_result = classifier(clean_text, LEGAL_CATEGORIES, multi_label=False)
        primary_category = ai_result['labels'][0]
        confidence = ai_result['scores'][0]
    except Exception as e:
        # Fallback if AI fails
        primary_category = "Unknown"
        confidence = 0.0
    
    # Enhanced classification with keyword matching
    keyword_scores = {}
    text_lower = clean_text.lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        keyword_scores[category] = score
    
    best_keyword_match = max(keyword_scores, key=keyword_scores.get)
    keyword_confidence = keyword_scores[best_keyword_match] / max(len(CATEGORY_KEYWORDS[best_keyword_match]), 1)
    
    # Combine AI and keyword results
    if keyword_confidence > 0.2:
        final_category = best_keyword_match
        final_confidence = max(confidence, keyword_confidence)
    else:
        final_category = primary_category
        final_confidence = confidence
    
    key_info = extract_key_information(clean_text, final_category)
    
    return {
        "category": final_category,
        "confidence": round(final_confidence * 100, 2),
        "key_information": key_info,
        "text_preview": clean_text[:200] + "..."
    }