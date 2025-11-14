import re
import os
import fitz  # PyMuPDF
import docx2txt
import logging
from backend.nlp_eng import calculate_similarity  # assuming your nlp.py is in the same folder or PYTHONPATH

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_text(file_path):
    try:
        if file_path.endswith('.pdf'):
            text = ''
            try:
                with fitz.open(file_path) as doc:
                    for page in doc:
                        text += page.get_text()
                if not text.strip():
                    # If no text was extracted, try alternative method
                    logger.warning("No text extracted from PDF using primary method, trying alternative...")
                    import PyPDF2
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        for page in pdf_reader.pages:
                            text += page.extract_text()
            except Exception as e:
                logger.error(f"Error extracting text from PDF: {str(e)}")
                # Try alternative PDF library as last resort
                try:
                    import PyPDF2
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        for page in pdf_reader.pages:
                            text += page.extract_text()
                except Exception as e2:
                    logger.error(f"Error with alternative PDF extraction: {str(e2)}")
                    raise Exception("Failed to extract text from PDF using multiple methods")
            
            if not text.strip():
                raise Exception("No text could be extracted from the PDF file")
                
            logger.info(f"PDF text extraction successful. First 200 chars: {text[:200]}")
            return text.strip()
            
        elif file_path.endswith('.docx'):
            text = docx2txt.process(file_path)
            if not text.strip():
                raise Exception("No text could be extracted from the DOCX file")
            logger.info(f"DOCX text extraction successful. First 200 chars: {text[:200]}")
            return text.strip()
        else:
            logger.error(f"Unsupported file format: {file_path}")
            raise Exception(f"Unsupported file format: {os.path.splitext(file_path)[1]}")
    except Exception as e:
        logger.error(f"Error extracting text from {file_path}: {str(e)}")
        raise Exception(f"Failed to extract text: {str(e)}")

def extract_name(text):
    try:
        logger.info("Starting name extraction process...")
        # First try to find name in the first few lines
        lines = text.split('\n')[:20]  # Increased to 20 lines for better coverage
        for line in lines:
            line = line.strip()
            # Skip empty lines or lines that are too short
            if not line or len(line) < 3:  # Reduced minimum length to 3
                continue
                
            # Try to find name patterns
            patterns = [
                r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*$',
                r'Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'Full Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'Candidate Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'Applicant Name:\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'Resume of\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'CURRICULUM VITAE\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'CV\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'([A-Z][a-z]+(?: [A-Z][a-z]+)+)',
                r'([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*\|',
                r'([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*[-–—]',
                r'([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*\(',
                r'([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*@',
                r'([A-Z]+(?: [A-Z]+)+)',
                r'Name:\s*([A-Z]+(?: [A-Z]+)+)',
                r'Full Name:\s*([A-Z]+(?: [A-Z]+)+)',
                r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)(?:\s*[-–—]|\s*\|)',
                r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)(?:\s*\(|\s*\))',
                r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)(?:\s*@|\s*email)',
                r'^([A-Z][a-z]+(?: [A-Z][a-z]+)+)(?:\s*Phone|\s*Tel)',
                r'^([A-Z][a-z]+)\s+([A-Z][a-z]+)',  # Added simple first name last name pattern
                r'^([A-Z][a-z]+)\s+([A-Z][a-z]+)\s+([A-Z][a-z]+)',  # Added three name pattern
            ]
            
            for pattern in patterns:
                match = re.search(pattern, line)
                if match:
                    name = match.group(1).strip()
                    # Clean the name
                    name = re.sub(r'[^a-zA-Z\s-]', '', name)
                    name = re.sub(r'\s+', ' ', name)
                    
                    # Validate the name
                    if len(name.split()) >= 1 and 3 <= len(name) <= 50:  # Reduced minimum length to 3 and allowed single names
                        # Check if it's not a common word or title
                        if not any(word.lower() in ['university', 'college', 'school', 'street', 'avenue', 'road', 'lane', 'drive', 'boulevard', 'department', 'faculty', 'professor', 'dr.', 'mr.', 'mrs.', 'ms.', 'phone', 'email', 'address', 'resume', 'cv', 'curriculum', 'vitae']
                                   for word in name.lower().split()):
                            logger.info(f"Validated name found: {name}")
                            return name

        # If no name found in patterns, try to find any capitalized words that look like names
        for line in lines:
            words = line.split()
            if len(words) >= 1:  # Allow single names
                potential_name = ' '.join(words[:2])  # Take first two words
                if re.match(r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?$', potential_name):  # Modified to allow single names
                    if 3 <= len(potential_name) <= 50:
                        return potential_name

        logger.warning("No valid name found")
        return 'Name Not Found'
    except Exception as e:
        logger.error(f"Error extracting name: {str(e)}")
        return 'Name Not Found'

def extract_email(text):
    try:
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        return match.group(0) if match else 'Email Not Found'
    except Exception as e:
        logger.error(f"Error extracting email: {str(e)}")
        return 'Email Not Found'

def extract_phone(text):
    try:
        patterns = [
            r'\b\d{10}\b',
            r'\+\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\(\d{3}\)[-.\s]?\d{3}[-.\s]?\d{4}'
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return 'Phone Not Found'
    except Exception as e:
        logger.error(f"Error extracting phone: {str(e)}")
        return 'Phone Not Found'

def extract_skills(text, skill_set):
    try:
        found = []
        text_lower = text.lower()
        # Add spaces around text to handle skills at the start or end
        text_lower = f" {text_lower} "
        
        # Common variations mapping
        variations = {
            'javascript': ['js', 'javascript', 'js.', 'javascript.', 'js,', 'javascript,'],
            'python': ['python', 'py', 'python3', 'python 3', 'python.', 'py.', 'python,', 'py,'],
            'java': ['java', 'j2ee', 'j2se', 'java.', 'java,', 'j2ee.', 'j2se.'],
            'html': ['html', 'html5', 'html.', 'html5.', 'html,', 'html5,'],
            'css': ['css', 'css3', 'css.', 'css3.', 'css,', 'css3,'],
            'react': ['react', 'reactjs', 'react.js', 'reactjs.', 'react.', 'react,', 'reactjs,'],
            'node': ['node', 'nodejs', 'node.js', 'nodejs.', 'node.', 'node,', 'nodejs,'],
            'sql': ['sql', 'mysql', 'postgresql', 'sql server', 'sql.', 'mysql.', 'postgresql.'],
            'nosql': ['nosql', 'mongodb', 'nosql.', 'mongodb.'],
            'aws': ['aws', 'amazon web services', 'aws.', 'amazon web services.'],
            'azure': ['azure', 'microsoft azure', 'azure.', 'microsoft azure.'],
            'gcp': ['gcp', 'google cloud platform', 'gcp.', 'google cloud platform.'],
            'machine learning': ['ml', 'machine learning', 'ml.', 'machine learning.'],
            'artificial intelligence': ['ai', 'artificial intelligence', 'ai.', 'artificial intelligence.'],
            'user interface': ['ui', 'user interface', 'ui.', 'user interface.'],
            'user experience': ['ux', 'user experience', 'ux.', 'user experience.'],
            'development operations': ['devops', 'development operations', 'devops.', 'development operations.'],
            'continuous integration': ['ci/cd', 'continuous integration', 'ci/cd.', 'continuous integration.'],
            'rest api': ['rest', 'rest api', 'rest.', 'rest api.'],
            'application programming interface': ['api', 'application programming interface', 'api.', 'application programming interface.']
        }
        
        for skill in skill_set:
            skill_lower = skill.lower()
            
            # Check for exact matches
            if f" {skill_lower} " in text_lower:
                found.append(skill_lower)
                continue
                
            # Check for variations
            if skill_lower in variations:
                for variant in variations[skill_lower]:
                    if f" {variant} " in text_lower:
                        found.append(skill_lower)
                        break
            
            # Check for partial matches with word boundaries
            words = text_lower.split()
            for word in words:
                if skill_lower in word or word in skill_lower:
                    # Only add if the match is significant (more than 3 characters)
                    if len(word) > 3 and len(skill_lower) > 3:
                        found.append(skill_lower)
                        break
        
        # Remove duplicates and sort
        return sorted(list(set(found)))
    except Exception as e:
        logger.error(f"Error extracting skills: {str(e)}")
        return []

def extract_experience(text):
    try:
        patterns = [
            r'(\d+)(?:\+)?\s*(?:years?|yrs?)\s*(?:of)?\s*experience',
            r'experience:\s*(\d+)(?:\+)?\s*(?:years?|yrs?)',
            r'(\d+)(?:\+)?\s*(?:years?|yrs?)\s*(?:in)?\s*(?:the)?\s*field'
        ]
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return int(match.group(1))
        return 0
    except Exception as e:
        logger.error(f"Error extracting experience: {str(e)}")
        return 0

def parse_resume(file_path, skill_set, jd_text=''):
    try:
        logger.info(f"Parsing resume: {file_path}")
        text = extract_text(file_path)
        if not text:
            raise Exception("No text could be extracted from the file")

        similarity = None
        if jd_text:
            similarity = calculate_similarity(jd_text, text)

        result = {
            "file": os.path.basename(file_path),
            "name": extract_name(text),
            "email": extract_email(text),
            "phone": extract_phone(text),
            "skills": extract_skills(text, skill_set),
            "experience": extract_experience(text),
            "similarity": round(similarity, 3) if similarity is not None else None,
            "text": text.strip()  # Make sure to include the text field
        }
        
        # Validate required fields
        if result["name"] in ['Error', 'Name Not Found']:
            logger.warning(f"Could not extract name from {file_path}")
        if result["email"] == 'Email Not Found':
            logger.warning(f"Could not extract email from {file_path}")
        if result["phone"] == 'Phone Not Found':
            logger.warning(f"Could not extract phone from {file_path}")
            
        return result
    except Exception as e:
        logger.error(f"Error parsing resume: {str(e)}")
        raise Exception(f"Failed to parse resume: {str(e)}")

# Example usage
if __name__ == "__main__":
    resume_path = "example_resume.pdf"  # Change path accordingly
    skills = ['python', 'java', 'sql', 'django', 'flask', 'html', 'css', 'javascript']
    jd_text = ""  # Or load your job description text here for similarity
    
    result = parse_resume(resume_path, skills, jd_text)
    for key, value in result.items():
        print(f"{key.capitalize()}: {value}")
