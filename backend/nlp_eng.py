from sentence_transformers import SentenceTransformer, util
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import logging
import re
import spacy
import os

# -------------------- Logging Setup --------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------- Load Models --------------------
def load_models():
    global model, nlp_spacy, tfidf_vectorizer
    
    # Initialize TF-IDF vectorizer with improved parameters
    tfidf_vectorizer = TfidfVectorizer(
        max_features=10000,
        stop_words='english',
        ngram_range=(1, 3),  # Increased to capture more context
        min_df=2,  # Minimum document frequency
        max_df=0.95  # Maximum document frequency
    )
    
    # Load sentence-transformer model with better error handling
    try:
        model_path = os.path.join(os.path.dirname(__file__), 'models', 'bert-base-nli-mean-tokens')
        if os.path.exists(model_path):
            model = SentenceTransformer(model_path)
        else:
            logger.info("Downloading SentenceTransformer model...")
            model = SentenceTransformer('bert-base-nli-mean-tokens')
            os.makedirs(os.path.dirname(model_path), exist_ok=True)
            model.save(model_path)
        logger.info("SentenceTransformer model loaded successfully")
    except Exception as e:
        logger.error(f"Error loading SentenceTransformer model: {str(e)}")
        model = None
        # Try loading a smaller model as fallback
        try:
            model = SentenceTransformer('paraphrase-MiniLM-L6-v2')
            logger.info("Loaded fallback model successfully")
        except Exception as e:
            logger.error(f"Error loading fallback model: {str(e)}")

    # Load spaCy model with better error handling
    try:
        nlp_path = os.path.join(os.path.dirname(__file__), 'models', 'en_core_web_sm')
        if os.path.exists(nlp_path):
            nlp_spacy = spacy.load(nlp_path)
        else:
            logger.info("Downloading spaCy model...")
            nlp_spacy = spacy.load("en_core_web_sm")
            os.makedirs(os.path.dirname(nlp_path), exist_ok=True)
            nlp_spacy.to_disk(nlp_path)
        logger.info("spaCy model loaded successfully")
    except Exception as e:
        logger.error(f"Error loading spaCy model: {str(e)}")
        nlp_spacy = None

# Initialize models
model = None
nlp_spacy = None
tfidf_vectorizer = None
load_models()

# -------------------- Text Preprocessing --------------------
def preprocess_text(text):
    """Clean and preprocess text for better similarity matching"""
    if not text:
        return ""
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove special characters but keep important ones
    text = re.sub(r'[^\w\s\-\.]', ' ', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove common stop words and add more domain-specific ones
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'with', 'by', 'about', 'as',
        'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
        'will', 'would', 'shall', 'should', 'may', 'might', 'must', 'can', 'could',
        # Add domain-specific stop words
        'resume', 'cv', 'curriculum', 'vitae', 'experience', 'skills', 'education', 'work',
        'job', 'position', 'role', 'responsibilities', 'duties', 'achievements'
    }
    words = text.split()
    words = [word for word in words if word not in stop_words and len(word) > 1]
    
    return ' '.join(words)

# -------------------- Similarity Calculation --------------------
def calculate_similarity(jd_text, resume_text):
    """Calculate similarity using multiple methods and return the best result"""
    if not jd_text or not resume_text:
        return 0
        
    # Preprocess texts
    jd_text = preprocess_text(jd_text)
    resume_text = preprocess_text(resume_text)
    
    if not jd_text or not resume_text:
        logger.warning("Empty text after preprocessing")
        return 0
    
    similarities = []
    
    # Method 1: BERT-based similarity with improved chunking
    if model:
        try:
            # Split long texts into overlapping chunks for better context
            max_length = 512
            overlap = 100
            jd_chunks = []
            resume_chunks = []
            
            # Create overlapping chunks for job description
            for i in range(0, len(jd_text), max_length - overlap):
                chunk = jd_text[i:i + max_length]
                if chunk:
                    jd_chunks.append(chunk)
            
            # Create overlapping chunks for resume
            for i in range(0, len(resume_text), max_length - overlap):
                chunk = resume_text[i:i + max_length]
                if chunk:
                    resume_chunks.append(chunk)
            
            # Calculate similarity for each chunk pair
            bert_similarities = []
            for jd_chunk in jd_chunks:
                chunk_similarities = []
                for resume_chunk in resume_chunks:
                    embeddings = model.encode([jd_chunk, resume_chunk])
                    similarity = util.cos_sim(embeddings[0], embeddings[1]).item()
                    chunk_similarities.append(similarity)
                bert_similarities.append(max(chunk_similarities))
            
            bert_similarity = sum(bert_similarities) / len(bert_similarities) if bert_similarities else 0
            similarities.append(bert_similarity)
            logger.debug(f"BERT similarity score: {bert_similarity}")
        except Exception as e:
            logger.error(f"Error in BERT similarity calculation: {str(e)}")
    
    # Method 2: TF-IDF similarity with improved parameters
    try:
        tfidf_matrix = tfidf_vectorizer.fit_transform([jd_text, resume_text])
        tfidf_similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        similarities.append(tfidf_similarity)
        logger.debug(f"TF-IDF similarity score: {tfidf_similarity}")
    except Exception as e:
        logger.error(f"Error in TF-IDF similarity calculation: {str(e)}")
    
    # Return weighted average of similarities
    if len(similarities) > 1:
        # Give more weight to BERT similarity if available
        final_similarity = (0.7 * similarities[0] + 0.3 * similarities[1]) if model else similarities[0]
    else:
        final_similarity = similarities[0] if similarities else 0
    
    logger.debug(f"Final similarity score: {final_similarity}")
    return round(final_similarity, 4)

# -------------------- Name Extraction --------------------
def extract_name(resume_text):
    """Extract candidate name from resume using multiple methods"""
    if not resume_text:
        return "Unknown"

    # Method 1: spaCy NER
    if nlp_spacy:
        try:
            # Process first 1000 characters for efficiency
            text = resume_text[:1000]
            doc = nlp_spacy(text)
            
            # Look for PERSON entities
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    name = ent.text.strip()
                    # Basic validation
                    if len(name.split()) >= 2 and 4 <= len(name) <= 50:
                        logger.info(f"Candidate name found using spaCy: {name}")
                        return name
        except Exception as e:
            logger.error(f"Error in spaCy name extraction: {str(e)}")

    # Method 2: Pattern-based extraction
    try:
        patterns = [
            r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*$',
            r'Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'Full Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'Candidate Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'Applicant Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'Resume of\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'CURRICULUM VITAE\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
            r'CV\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, resume_text)
            if match:
                name = match.group(1).strip()
                if len(name.split()) >= 2 and 4 <= len(name) <= 50:
                    logger.info(f"Candidate name found using patterns: {name}")
                    return name
    except Exception as e:
        logger.error(f"Error in pattern-based name extraction: {str(e)}")

    logger.warning("No name found in resume using any method")
    return "Unknown"
