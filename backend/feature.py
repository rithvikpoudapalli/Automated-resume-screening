def skill_score(required_skills, candidate_skills):
    if not required_skills:
        return 0
    if not candidate_skills:
        return 0
    
    # Normalize and expand skills
    required_set = set()
    for skill in required_skills:
        skill = skill.lower().strip()
        required_set.add(skill)
        # Add common variations
        if ' ' in skill:
            required_set.add(skill.replace(' ', ''))
            required_set.add(skill.replace(' ', '-'))
            required_set.add(skill.replace(' ', '_'))
        # Add common abbreviations
        if skill == 'javascript':
            required_set.add('js')
        elif skill == 'python':
            required_set.add('py')
        elif skill == 'java':
            required_set.add('j2ee')
            required_set.add('j2se')
    
    candidate_set = set()
    for skill in candidate_skills:
        skill = skill.lower().strip()
        candidate_set.add(skill)
        # Add common variations
        if ' ' in skill:
            candidate_set.add(skill.replace(' ', ''))
            candidate_set.add(skill.replace(' ', '-'))
            candidate_set.add(skill.replace(' ', '_'))
        # Add common abbreviations
        if skill == 'javascript':
            candidate_set.add('js')
        elif skill == 'python':
            candidate_set.add('py')
        elif skill == 'java':
            candidate_set.add('j2ee')
            candidate_set.add('j2se')
    
    # Calculate matches
    matched = required_set & candidate_set
    
    # If no exact matches found, return 0
    if not matched:
        return 0
    
    # Calculate score based on matched skills
    return round(len(matched) / len(required_set), 2)

def final_score(similarity, skill_score):
    if not isinstance(similarity, (int, float)) or not isinstance(skill_score, (int, float)):
        return 0
    
    # Ensure scores are between 0 and 1
    similarity = max(0, min(1, similarity))
    skill_score = max(0, min(1, skill_score))
    
    # Adjusted weights: 40% similarity, 60% skills
    # This gives more importance to skill matching as it's more reliable
    return round((similarity * 0.4) + (skill_score * 0.6), 4)
