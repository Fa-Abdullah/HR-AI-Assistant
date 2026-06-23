def calculate_match_score(candidate_skills, candidate_experience, candidate_position, job_required_skills, job_min_experience, job_title):
    """
    Calculate match score between candidate and job with position matching
    """
    if not job_required_skills and job_min_experience == 0:
        return 0  # No job to compare with
    
    candidate_skills = set([s.lower().strip() for s in candidate_skills])
    job_required_skills = set([j.lower().strip() for j in job_required_skills])
    
    print(f"🔍 Matching - Candidate position: {candidate_position}, Job title: {job_title}")
    print(f"🔍 Matching - Candidate skills: {candidate_skills}")
    print(f"🔍 Matching - Job required skills: {job_required_skills}")
    print(f"🔍 Matching - Candidate experience: {candidate_experience}, Job min: {job_min_experience}")
    
    # Position matching (40% weight)
    position_score = 0
    if candidate_position and job_title:
        candidate_pos_lower = candidate_position.lower()
        job_title_lower = job_title.lower()
        
        # Exact match
        if candidate_pos_lower in job_title_lower or job_title_lower in candidate_pos_lower:
            position_score = 1.0
            print("🎯 Exact position match")
        # Partial match
        elif any(word in job_title_lower for word in candidate_pos_lower.split()):
            position_score = 0.7
            print("🎯 Partial position match")
        # Category match (engineer, manager, etc.)
        else:
            common_categories = ['engineer', 'manager', 'specialist', 'developer', 'analyst', 'administrator']
            candidate_category = next((cat for cat in common_categories if cat in candidate_pos_lower), None)
            job_category = next((cat for cat in common_categories if cat in job_title_lower), None)
            
            if candidate_category and job_category and candidate_category == job_category:
                position_score = 0.5
                print(f"🎯 Category match: {candidate_category}")
    
    # Skill matching (40% weight)
    skill_score = 0
    if job_required_skills:
        skill_match_ratio = len(candidate_skills & job_required_skills) / len(job_required_skills)
        skill_score = skill_match_ratio
        print(f"📊 Skill match ratio: {skill_match_ratio}")
    else:
        print("📊 No required skills specified in job")
    
    # Experience matching (20% weight)
    experience_score = 0
    if job_min_experience > 0:
        if candidate_experience >= job_min_experience:
            experience_score = 1.0
        else:
            experience_score = candidate_experience / job_min_experience
        print(f"📊 Experience match: {experience_score}")
    else:
        experience_score = 0.5  # إذا مافيش experience محددة
        print("📊 No experience requirement specified")
    
    # Calculate total score
    total_score = (position_score * 0.4) + (skill_score * 0.4) + (experience_score * 0.2)
    final_score = min(100, int(total_score * 100))
    
    print(f"🎯 Final match score: {final_score}% (Position: {position_score*100}%, Skills: {skill_score*100}%, Experience: {experience_score*100}%)")
    
    return final_score

def derive_strengths_weaknesses(candidate_skills, candidate_experience, candidate_position, job_required_skills, job_min_experience, job_title):
    if not job_required_skills and job_min_experience == 0:
        return ["No job selected for comparison"], ["Please select a job to see match analysis"], "Select a job to compare", 0
    
    candidate_skills = set([s.lower().strip() for s in candidate_skills])
    job_required_skills = set([j.lower().strip() for j in job_required_skills])
    
    strengths, weaknesses = [], []

    # Position matching analysis
    if candidate_position and job_title:
        candidate_pos_lower = candidate_position.lower()
        job_title_lower = job_title.lower()
        
        if candidate_pos_lower in job_title_lower or job_title_lower in candidate_pos_lower:
            strengths.append(f"Perfect position match: {candidate_position}")
        elif any(word in job_title_lower for word in candidate_pos_lower.split()):
            strengths.append(f"Good position alignment: {candidate_position} → {job_title}")
        else:
            weaknesses.append(f"Position mismatch: {candidate_position} vs {job_title}")

    # المهارات المتطابقة
    overlap = candidate_skills & job_required_skills
    missing = job_required_skills - candidate_skills

    if overlap:
        strengths.append(f"Matching skills: {', '.join(list(overlap)[:3])}")
    if len(overlap) >= max(1, len(job_required_skills)//2):
        strengths.append("Strong skill alignment with job requirements")

    # الخبرة
    if candidate_experience >= job_min_experience:
        if candidate_experience > job_min_experience + 2:
            strengths.append(f"Exceeds experience requirement ({candidate_experience} vs {job_min_experience} years)")
        else:
            strengths.append("Meets experience requirement")
    else:
        weaknesses.append(f"Below required experience ({candidate_experience} vs {job_min_experience} years)")

    # المهارات الناقصة
    if missing:
        weaknesses.append(f"Missing skills: {', '.join(list(missing)[:3])}")

    # توصية
    score = calculate_match_score(candidate_skills, candidate_experience, candidate_position, job_required_skills, job_min_experience, job_title)
    if score >= 80:
        recommendation = "Strong match - Schedule interview"
    elif score >= 60:
        recommendation = "Good match - Consider for interview"
    elif score >= 40:
        recommendation = "Moderate match - Review required"
    else:
        recommendation = "Weak match - Consider other candidates"

    return strengths, weaknesses, recommendation, score

def generate_insights(candidate_skills, candidate_experience, candidate_position, job_required_skills=None, job_min_experience=0, job_title=""):
    if job_required_skills is None:
        job_required_skills = []
    
    # إذا مافيش job للمقارنة، نستخدم تحليل عام
    if not job_required_skills and job_min_experience == 0:
        strengths = []
        weaknesses = []
        
        if candidate_experience >= 3:
            strengths.append(f"Experienced professional ({candidate_experience} years)")
        elif candidate_experience < 1:
            weaknesses.append("Limited professional experience")
            
        if len(candidate_skills) >= 5:
            strengths.append("Diverse skill set")
        elif len(candidate_skills) < 2:
            weaknesses.append("Limited skills information")
            
        score = min(95, 50 + candidate_experience * 5 + min(20, len(candidate_skills) * 3))
        recommendation = "Uploaded CV - No job comparison available"
        
        return {
            'score': score,
            'strengths': strengths,
            'weaknesses': weaknesses,
            'recommendation': recommendation
        }
    
    # إذا فيه job للمقارنة
    strengths, weaknesses, recommendation, score = derive_strengths_weaknesses(
        candidate_skills, candidate_experience, candidate_position, job_required_skills, job_min_experience, job_title
    )
    
    return {
        'score': score,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'recommendation': recommendation
    }

def find_best_job_match(candidate, jobs):
    """
    Automatically find the best job match for a candidate
    """
    if not jobs:
        return None, 0
    
    best_match = None
    best_score = 0
    
    for job in jobs:
        match_score = calculate_match_score(
            candidate_skills=candidate.skills,
            candidate_experience=candidate.years_experience,
            candidate_position=candidate.position,
            job_required_skills=job.required_skills,
            job_min_experience=job.min_experience,
            job_title=job.title
        )
        
        if match_score > best_score:
            best_score = match_score
            best_match = job
    
    return best_match, best_score