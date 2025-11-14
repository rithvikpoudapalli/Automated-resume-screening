import re
import os
import logging
from typing import List, Union

logger = logging.getLogger(__name__)

def normalize_skills(skills: List[str]) -> List[str]:
    """
    Normalize skills by removing special characters, standardizing format,
    and handling common variations.
    """
    normalized = []
    for skill in skills:
        # Basic cleaning
        skill = skill.strip().lower()
        
        # Remove special characters but keep hyphens and spaces
        skill = re.sub(r'[^\w\s\-]', '', skill)
        
        # Remove extra whitespace
        skill = re.sub(r'\s+', ' ', skill)
        
        # Handle common variations
        skill = skill.replace('&', 'and')
        
        # Handle common abbreviations and variations
        variations = {
            'js': 'javascript',
            'py': 'python',
            'j2ee': 'java',
            'j2se': 'java',
            'reactjs': 'react',
            'react.js': 'react',
            'nodejs': 'node.js',
            'node.js': 'node',
            'html5': 'html',
            'css3': 'css',
            'sql server': 'sql',
            'mysql': 'sql',
            'postgresql': 'sql',
            'mongodb': 'nosql',
            'aws': 'amazon web services',
            'azure': 'microsoft azure',
            'gcp': 'google cloud platform',
            'ml': 'machine learning',
            'ai': 'artificial intelligence',
            'ui': 'user interface',
            'ux': 'user experience',
            'devops': 'development operations',
            'ci/cd': 'continuous integration',
            'rest': 'rest api',
            'api': 'application programming interface'
        }
        
        # Apply variations
        for variant, standard in variations.items():
            if skill == variant:
                skill = standard
                break
        
        # Remove common prefixes/suffixes
        skill = re.sub(r'^(the|a|an)\s+', '', skill)
        skill = re.sub(r'\s+(language|framework|tool|technology|development|programming)$', '', skill)
        
        if skill and len(skill) > 1:  # Only add non-empty skills
            normalized.append(skill)
    
    # Remove duplicates while preserving order
    return list(dict.fromkeys(normalized))

def allowed_file(filename: str) -> bool:
    """
    Check if the file is allowed based on extension and basic security checks.
    """
    if not filename:
        logger.warning("Empty filename provided")
        return False
        
    # Check for basic security issues
    if '..' in filename or '/' in filename or '\\' in filename:
        logger.warning(f"Security issue detected in filename: {filename}")
        return False
        
    # Get the extension
    try:
        ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        logger.info(f"Checking file extension: {ext} for file: {filename}")
    except Exception as e:
        logger.error(f"Error getting file extension: {str(e)}")
        return False
    
    # Check if extension is allowed (including common variations)
    allowed_extensions = {'pdf', 'docx', 'doc', 'rtf'}
    if ext not in allowed_extensions:
        logger.warning(f"Unsupported file extension: {ext} for file: {filename}")
        return False
        
    # Check file size (5MB limit)
    try:
        size = os.path.getsize(filename)
        logger.info(f"File size: {size} bytes for file: {filename}")
        if size > 5 * 1024 * 1024:  # 5MB in bytes
            logger.warning(f"File too large: {filename}")
            return False
    except OSError as e:
        logger.error(f"Error checking file size: {str(e)}")
        return False
        
    logger.info(f"File validation passed for: {filename}")
    return True
