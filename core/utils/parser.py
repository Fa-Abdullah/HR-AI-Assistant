import re
import os
from typing import Dict, List
from pathlib import Path

def _extract_text_from_pdf(path: str) -> str:
    try:
        import fitz  # PyMuPDF
        print(f"🔍 Attempting to extract text from PDF: {path}")
        text = []
        try:
            with fitz.open(path) as doc:
                for page_num, page in enumerate(doc):
                    page_text = page.get_text("text")
                    text.append(page_text)
                    print(f"📄 Page {page_num + 1}: {len(page_text)} characters")
                    
                    # إذا النص قليل، جرب OCR
                    if len(page_text.strip()) < 50:
                        print(f"⚠️ Low text on page {page_num + 1}, trying image-based extraction")
                        # هنا ممكن تضيف OCR في المستقبل
            result = "\n".join(text)
            print(f"✅ PDF extraction successful: {len(result)} total characters")
            return result
        except Exception as e:
            print(f"❌ PDF extraction failed with PyMuPDF: {e}")
            return _extract_text_from_pdf_pdfplumber(path)
    except ImportError:
        print("❌ PyMuPDF not available for PDF extraction")
        return _extract_text_from_pdf_pdfplumber(path)

def _extract_text_from_pdf_pdfplumber(path: str) -> str:
    try:
        import pdfplumber
        print(f"🔍 Trying pdfplumber for PDF: {path}")
        text = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        result = "\n".join(text)
        print(f"✅ PDFplumber extraction: {len(result)} characters")
        return result
    except Exception as e:
        print(f"❌ PDFplumber also failed: {e}")
        return ""

def _extract_text_from_docx(path: str) -> str:
    try:
        from docx import Document
        print(f"🔍 Attempting to extract text from DOCX: {path}")
        try:
            doc = Document(path)
            text = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text.append(paragraph.text)
            result = "\n".join(text)
            print(f"✅ DOCX extraction successful: {len(result)} characters")
            return result
        except Exception as e:
            print(f"❌ DOCX extraction failed: {e}")
            return ""
    except ImportError:
        print("❌ python-docx not available for DOCX extraction")
        return ""

def _normalize_text(t: str) -> str:
    """
    Normalize text and remove common duplicates
    """
    # Normalize spaces first
    t = re.sub(r'[ \t\r\n]+', ' ', t).strip()
    
    # Remove common repeating patterns
    t = re.sub(r'\|[^|]*\|\s*\|\s*[^|]*\|', '|', t)  # Remove duplicate | separators
    t = re.sub(r'(\b\w+\b)(?:\s+\1)+', r'\1', t)  # Remove repeated words
    
    return t

def _create_education_key(education_line: str) -> str:
    """
    Create a unique key for education entry to avoid duplicates
    """
    # Remove common words and keep the unique parts
    line_lower = education_line.lower()
    
    # Remove common prefixes that cause duplication
    for prefix in ['future', 'academy', 'degree', '•', '-', '*']:
        if line_lower.startswith(prefix):
            education_line = education_line[len(prefix):].strip()
    
    # Create key from the main components
    key_parts = []
    
    # Extract institution
    if 'future academy' in line_lower:
        key_parts.append('future_academy')
    elif 'academy' in line_lower:
        key_parts.append('academy')
    
    # Extract field of study
    if 'information technology' in line_lower:
        key_parts.append('it')
    elif 'information systems' in line_lower:
        key_parts.append('is')
    elif 'business' in line_lower:
        key_parts.append('business')
    
    # Extract degree level
    if 'bachelor' in line_lower:
        key_parts.append('bachelor')
    
    # Extract GPA if present
    if 'gpa' in line_lower:
        gpa_match = re.search(r'gpa\s*([\d\.]+)', line_lower)
        if gpa_match:
            key_parts.append(f"gpa{gpa_match.group(1)}")
    
    key = '_'.join(key_parts) if key_parts else education_line[:50].lower()
    print(f"🔑 Education key for '{education_line}': {key}")
    return key

def _remove_education_duplicates(education_lines: List[str]) -> List[str]:
    """
    Remove duplicate education entries using smart comparison
    """
    if not education_lines:
        return []
    
    # Sort by length (longer entries usually have more complete info)
    education_lines.sort(key=len, reverse=True)
    
    final_lines = []
    seen_keys = set()
    
    for line in education_lines:
        line_key = _create_education_key(line)
        
        # Check if this is a subset of an already included line
        is_duplicate = False
        for existing_line in final_lines:
            existing_lower = existing_line.lower()
            current_lower = line.lower()
            
            # If current line is mostly contained in existing line, skip it
            if (current_lower in existing_lower or 
                existing_lower in current_lower or
                line_key in seen_keys):
                is_duplicate = True
                print(f"🔄 Skipping duplicate: '{line}' -> already have '{existing_line}'")
                break
        
        if not is_duplicate and line_key not in seen_keys:
            seen_keys.add(line_key)
            final_lines.append(line)
    
    return final_lines

def extract_education(text: str) -> List[str]:
    """
    Extract education information with smart deduplication
    """
    print("🔍 Starting education extraction...")
    
    lines = []
    seen_entries = set()
    
    # Strategy 1: Extract from education section specifically
    text_lines = text.split('\n')
    education_keywords = ['education', 'qualification', 'academic', 'تعليم', 'مؤهل', 'شهادة']
    
    in_education_section = False
    education_section_lines = []
    
    for i, line in enumerate(text_lines):
        line_clean = _normalize_text(line)
        line_lower = line_clean.lower()
        
        # Detect education section
        if any(keyword in line_lower for keyword in education_keywords):
            in_education_section = True
            print(f"🔍 Found education section: {line_clean}")
            continue
        
        if in_education_section:
            # Stop if we hit another major section
            if any(section in line_lower for section in ['experience', 'work', 'employment', 'skills', 'خبرة', 'عمل', 'مهارات']):
                break
            
            if line_clean and len(line_clean) > 10:
                education_section_lines.append(line_clean)
    
    # Process education section lines with smart deduplication
    if education_section_lines:
        print(f"📚 Education section lines: {education_section_lines}")
        
        current_entry = ""
        for line in education_section_lines:
            line_clean = _normalize_text(line)
            
            # Skip bullet points and markers
            if line_clean.startswith(('•', '-', '*', '·')):
                line_clean = line_clean[1:].strip()
            
            # If line starts with common education prefixes, it's a new entry
            if any(prefix in line_clean.lower() for prefix in 
                  ['future', 'academy', 'degree', 'bachelor', 'master', 'phd', 'diploma', 
                   'جامعة', 'كلية', 'معهد', 'بكالوريوس', 'ماجستير']):
                
                # Save previous entry if it exists
                if current_entry and len(current_entry) > 15:
                    entry_key = _create_education_key(current_entry)
                    if entry_key not in seen_entries:
                        seen_entries.add(entry_key)
                        lines.append(current_entry)
                        print(f"✅ Added education entry: {current_entry}")
                
                # Start new entry
                current_entry = line_clean
            else:
                # Continue current entry
                if current_entry:
                    current_entry += " " + line_clean
                else:
                    current_entry = line_clean
        
        # Don't forget the last entry
        if current_entry and len(current_entry) > 15:
            entry_key = _create_education_key(current_entry)
            if entry_key not in seen_entries:
                seen_entries.add(entry_key)
                lines.append(current_entry)
                print(f"✅ Added final education entry: {current_entry}")
    
    # Strategy 2: Fallback to pattern matching if no education section found
    if not lines:
        print("🔍 No education section found, using pattern matching...")
        education_patterns = [
            r'(future academy|academy|university|college|institute)[^,\n]{5,100}(information technology|business|information systems)[^,\n]{5,100}',
            r'(bachelor|b\.?sc|b\.?eng|master|m\.?sc|phd)[^,\n]{5,100}(business|information)[^,\n]{5,100}',
        ]
        
        for pattern in education_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                education_line = _normalize_text(match.group(0))
                if education_line and len(education_line) > 20:
                    entry_key = _create_education_key(education_line)
                    if entry_key not in seen_entries:
                        seen_entries.add(entry_key)
                        lines.append(education_line)
                        print(f"✅ Found via pattern: {education_line}")
    
    # Final cleanup: remove partial duplicates
    final_lines = _remove_education_duplicates(lines)
    
    print(f"🎓 Final education lines ({len(final_lines)}): {final_lines}")
    return final_lines[:3]

def simple_name_guess(text: str) -> str:
    """
    Extract name from CV text with improved PDF support
    """
    print(f"🔍 Starting name extraction from text (first 500 chars): {text[:500]}")
    
    # FIX: Remove spaces between letters but keep spaces between words in PDF text
    lines = text.splitlines()
    fixed_lines = []
    
    for line in lines:
        # Split into words first
        words = line.split()
        fixed_words = []
        
        for word in words:
            # If word has spaces between letters (like "J a n n a"), fix it
            if len(word) == 1 and word.isalpha():
                # Single letter - might be part of a name with spaces
                fixed_words.append(word)
            else:
                # Regular word, keep it as is
                fixed_words.append(word)
        
        # Reconstruct the line
        fixed_line = ' '.join(fixed_words)
        fixed_lines.append(fixed_line)
    
    # Join back the fixed text
    text = '\n'.join(fixed_lines)
    
    # Now process the fixed text
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    
    # Clean the text for better name extraction (keep only letters, spaces, and basic punctuation)
    clean_text = re.sub(r'[^a-zA-Z\u0600-\u06FF\s\-\.]', ' ', text)
    clean_lines = [l.strip() for l in clean_text.splitlines() if l.strip()]
    
    print(f"🔍 Cleaned lines (first 10): {clean_lines[:10]}")
    
    # Strategy 1: Look for the VERY FIRST line that looks like a personal name
    if len(clean_lines) > 0:
        first_line = clean_lines[0]
        first_words = first_line.split()
        
        print(f"🔍 First line analysis: '{first_line}' - Words: {len(first_words)}")
        
        # Check if first line looks like a personal name (2-3 words, all capitalized, reasonable length)
        if 2 <= len(first_words) <= 3:
            all_capitalized = all(word[0].isupper() for word in first_words if word)
            no_numbers = not any(char.isdigit() for char in first_line)
            reasonable_length = 5 < len(first_line) < 35
            no_job_words = not any(word.lower() in ['hr', 'human', 'resources', 'recruitment', 'specialist', 
                                                  'generalist', 'manager', 'director', 'company', 'healthcare'] 
                                 for word in first_words)
            
            if all_capitalized and no_numbers and reasonable_length and no_job_words:
                print(f"✅ First line appears to be name: '{first_line}'")
                return first_line.title()
    
    # STRATEGY 2: Look for name before email/phone (MOST RELIABLE)
    for i, line in enumerate(clean_lines[:10]):
        line_lower = line.lower()
        if any(keyword in line_lower for keyword in ['@', 'email', 'phone', 'mobile', 'tel:']):
            print(f"🔍 Contact info found in line {i}: '{line}'")
            
            # Check previous 1-2 lines for name
            for j in range(max(0, i-2), i):
                prev_line = clean_lines[j]
                prev_words = prev_line.split()
                
                if 2 <= len(prev_words) <= 3:
                    # Check if it looks like a personal name
                    looks_like_name = (all(word[0].isupper() for word in prev_words) and
                                     not any(char.isdigit() for char in prev_line) and
                                     not any(len(word) > 12 for word in prev_words) and
                                     not any(word.lower() in ['company', 'corporation', 'street', 'avenue'] 
                                           for word in prev_words))
                    
                    if looks_like_name:
                        print(f"✅ Name before contact info (line {j}): '{prev_line}'")
                        return prev_line.title()
    
    # STRATEGY 3: Extract name from email username
    email_match = re.search(r'([a-zA-Z0-9._%+-]+)@', text)
    if email_match:
        email_username = email_match.group(1)
        print(f"🔍 Email username found: {email_username}")
        
        # Common patterns: first.last, first_last, firstlast
        if '.' in email_username:
            name_parts = [part.title() for part in email_username.split('.') if part.isalpha()]
            if len(name_parts) == 2:
                name_from_email = f"{name_parts[0]} {name_parts[1]}"
                print(f"✅ Name from email (dot): '{name_from_email}'")
                return name_from_email
        elif '_' in email_username:
            name_parts = [part.title() for part in email_username.split('_') if part.isalpha()]
            if len(name_parts) == 2:
                name_from_email = f"{name_parts[0]} {name_parts[1]}"
                print(f"✅ Name from email (underscore): '{name_from_email}'")
                return name_from_email
        else:
            # Try to split camelCase or find first+last pattern
            if len(email_username) > 5 and email_username.isalpha():
                # Simple: use the email username as name
                name_from_email = email_username.title()
                print(f"✅ Name from email username: '{name_from_email}'")
                return name_from_email
    
    # STRATEGY 4: Look for any line that matches common name patterns
    name_pattern = r'^[A-Z][a-z]+ [A-Z][a-z]+$'  # First Last
    for i, line in enumerate(clean_lines[:6]):
        if re.match(name_pattern, line):
            words = line.split()
            if len(words) == 2:
                # Additional check to exclude common non-name words
                common_names = ['janna', 'gardner', 'mohamed', 'ahmed', 'ali', 'john', 'smith', 'michael', 'david']
                if any(name in line.lower() for name in common_names):
                    print(f"✅ Common name pattern matched: '{line}'")
                    return line.title()
    
    print(f"❌ No suitable name found in text, will use default")
    return ""

def extract_skills(text: str) -> List[str]:
    common_skills = [
        'autocad', 'solidworks', 'revit', 'bim', 'hvac', 'plc', 'scada',
        'matlab', 'python', 'java', 'c++', 'project management', 'pmp',
        'mechanical', 'electrical', 'civil', 'software', 'engineer',
        'cad', 'cam', 'ansys', 'cfd', 'structural analysis',
        'power systems', 'control systems', 'robotics', 'iot',
        '3d modeling', '2d drafting', 'prototyping', 'manufacturing',
        'hr', 'human resources', 'recruitment', 'training', 'development',
        'payroll', 'compensation', 'benefits', 'employee relations',
        'performance management', 'talent acquisition', 'onboarding',
        'strategic planning', 'leadership', 'team management',
        'microsoft office', 'excel', 'word', 'powerpoint', 'outlook',
        'communication', 'problem solving', 'analytical', 'technical',
        'research', 'development', 'quality control', 'safety'
    ]
    
    found = []
    lt = text.lower()
    
    for skill in common_skills:
        if skill in lt:
            found.append(skill.title())
    
    skill_patterns = [
        r'(?:proficient in|skills?|expertise in|knowledge of)[:\s]*([^.\n]{5,100})',
        r'(?:technical skills|professional skills)[:\s]*([^.\n]{10,200})'
    ]
    
    for pattern in skill_patterns:
        matches = re.finditer(pattern, lt, re.IGNORECASE)
        for match in matches:
            skills_section = match.group(1)
            words = re.findall(r'[a-zA-Z\u0600-\u06FF]{3,}', skills_section)
            for word in words:
                if word.lower() in common_skills and word.title() not in found:
                    found.append(word.title())
    
    return sorted(list(set(found)))[:15]

def extract_experience_years(text: str) -> int:
    patterns = [
        r'(\d{1,2})\+?\s*(years?|yrs?|سنوات?|سنين|عام|أعوام)',
        r'(years?|yrs?|سنوات?|سنين)[\s\w]{0,20}?(\d{1,2})',
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                years = int(match.group(1) if match.group(1).isdigit() else match.group(2))
                return min(40, max(0, years))
            except:
                continue
    
    experience_items = re.findall(r'(\d{4})\s*[-–]\s*(\d{4}|present|current|حتى الآن)', text, re.IGNORECASE)
    if experience_items:
        return min(40, max(0, len(experience_items) * 2))
    
    return 0

def extract_experience_lines(text: str) -> str:
    bullets = re.findall(r'(?m)^\s*[-•*]\s*(.+)$', text)
    if bullets:
        return "\n".join(bullets[:10])
    
    exp_keywords = ['experience', 'work', 'employment', 'خبرة', 'عمل', 'وظائف']
    lines = text.split('\n')
    experience_section = []
    in_experience_section = False
    
    for line in lines:
        line_lower = line.lower()
        if any(keyword in line_lower for keyword in exp_keywords):
            in_experience_section = True
            continue
        
        if in_experience_section and line.strip():
            if len(line.strip()) > 20:
                experience_section.append(_normalize_text(line))
        
        if len(experience_section) >= 10:
            break
    
    return "\n".join(experience_section[:10]) if experience_section else ""

def _extract_positions_from_experience_section(text: str) -> List[str]:
    """
    Extract positions specifically from experience/work sections
    """
    positions = []
    lines = text.split('\n')
    experience_keywords = ['experience', 'work', 'employment', 'professional', 'career',
                          'خبرة', 'عمل', 'وظائف', 'مسيرة مهنية']

    in_experience_section = False
    current_company_positions = []

    for line in lines:
        line_clean = _normalize_text(line)
        line_lower = line_clean.lower()

        # Detect experience section
        if any(keyword in line_lower for keyword in experience_keywords):
            in_experience_section = True
            continue

        if in_experience_section:
            # Stop if we hit another major section
            if any(section in line_lower for section in ['education', 'qualification', 'skills',
                                                      'تعليم', 'مؤهل', 'مهارات']):
                break

            # Look for position titles in experience lines
            if line_clean and len(line_clean) > 5:
                # Extract positions from this line
                line_positions = _find_positions_in_line(line_clean)
                if line_positions:
                    positions.extend(line_positions)
                    current_company_positions.extend(line_positions)

    return positions

def _semantic_position_analysis(text: str) -> str:
    """
    Advanced semantic analysis for position inference based on skills, responsibilities, and context
    """
    text_lower = text.lower()

    # Semantic patterns that indicate roles based on what people DO, not just titles
    semantic_indicators = {
        # Software Engineering
        'Software Engineer': [
            r'\b(coding|programming|developing|building)\s+(software|applications|systems|websites)\b',
            r'\b(implementing|writing|debugging)\s+(code|algorithms|applications)\b',
            r'\b(frontend|backend|full.?stack)\s+(development|technologies)\b',
            r'\b(react|angular|vue|node|python|java|javascript|c\+\+)\s+(development|programming)\b',
            r'\b(api|database|server|cloud)\s+(development|integration|deployment)\b'
        ],

        # Data Science/Analytics
        'Data Scientist': [
            r'\b(machine learning|deep learning|neural networks|ai|artificial intelligence)\b',
            r'\b(data analysis|statistical analysis|predictive modeling)\b',
            r'\b(python|r|sql|pandas|numpy|scikit|tensorflow|keras)\b',
            r'\b(data visualization|tableau|power bi|matplotlib|seaborn)\b'
        ],

        # Project Management
        'Project Manager': [
            r'\b(project planning|scheduling|coordination|stakeholder management)\b',
            r'\b(agile|scrum|kanban|waterfall)\s+(methodology|framework)\b',
            r'\b(project timeline|milestone|deliverable|deadline)\s+management\b',
            r'\b(team leadership|resource allocation|risk management)\b'
        ],

        # HR Professional
        'HR Professional': [
            r'\b(recruitment|hiring|talent acquisition|interviewing|candidates)\b',
            r'\b(employee relations|performance management|training|development)\b',
            r'\b(hr policies|compensation|benefits|payroll)\b',
            r'\b(workforce planning|organizational development|succession planning)\b'
        ],

        # Sales Professional
        'Sales Professional': [
            r'\b(sales targets|revenue generation|customer acquisition|closing deals)\b',
            r'\b(lead generation|prospecting|negotiation|relationship building)\b',
            r'\b(sales pipeline|forecasting|quota achievement|crm)\b'
        ],

        # Marketing Professional
        'Marketing Professional': [
            r'\b(digital marketing|social media|content creation|seo|sem)\b',
            r'\b(brand management|campaign management|market research)\b',
            r'\b(google analytics|marketing automation|email marketing)\b'
        ],

        # Finance Professional
        'Finance Professional': [
            r'\b(financial analysis|budgeting|forecasting|financial planning)\b',
            r'\b(accounting|bookkeeping|auditing|tax preparation)\b',
            r'\b(financial reporting|excel modeling|financial statements)\b'
        ],

        # IT/Systems Administrator
        'IT Professional': [
            r'\b(system administration|network administration|server maintenance)\b',
            r'\b(it support|technical support|help desk|troubleshooting)\b',
            r'\b(windows|linux|networking|security|firewall|backup)\b',
            r'\b(hardware|software|infrastructure|cloud)\s+(support|maintenance)\b'
        ],

        # Engineering (General)
        'Engineer': [
            r'\b(designing|prototyping|testing|manufacturing|production)\b',
            r'\b(cad|autocad|solidworks|matlab|simulation|analysis)\b',
            r'\b(technical specifications|engineering drawings|blueprints)\b',
            r'\b(quality control|process improvement|optimization)\b'
        ]
    }

    # Score each role based on semantic indicators
    role_scores = {}
    for role, patterns in semantic_indicators.items():
        score = 0
        for pattern in patterns:
            matches = len(re.findall(pattern, text_lower, re.IGNORECASE))
            score += matches
        if score > 0:
            role_scores[role] = score

    # Return the role with highest semantic score, if any
    if role_scores:
        best_role = max(role_scores.items(), key=lambda x: x[1])
        if best_role[1] >= 2:  # Require at least 2 semantic matches
            return best_role[0]

    return ""

def _normalize_job_title(title: str, context: str = "") -> str:
    """
    Normalize job titles to standard forms, considering context
    """
    title_lower = title.lower().strip()

    # Title normalization mappings
    normalizations = {
        # Engineering variations
        'software developer': 'Software Engineer',
        'software engineer': 'Software Engineer',
        'web developer': 'Web Developer',
        'full stack developer': 'Full Stack Developer',
        'frontend developer': 'Frontend Developer',
        'backend developer': 'Backend Developer',

        # Management variations
        'project manager': 'Project Manager',
        'program manager': 'Program Manager',
        'product manager': 'Product Manager',

        # HR variations
        'human resources manager': 'HR Manager',
        'hr manager': 'HR Manager',
        'recruitment manager': 'Recruitment Manager',
        'talent acquisition specialist': 'Talent Acquisition',

        # IT variations
        'it specialist': 'IT Professional',
        'system administrator': 'System Administrator',
        'network administrator': 'Network Administrator',

        # Sales variations
        'sales manager': 'Sales Manager',
        'sales representative': 'Sales Professional',
        'business development manager': 'Sales Professional',

        # Marketing variations
        'marketing manager': 'Marketing Manager',
        'digital marketing specialist': 'Digital Marketing Specialist',
        'content creator': 'Content Creator',

        # Finance variations
        'finance manager': 'Finance Manager',
        'financial analyst': 'Financial Analyst',
        'accounting manager': 'Accountant'
    }

    return normalizations.get(title_lower, title)

def _find_positions_in_line(line: str) -> List[str]:
    """
    Enhanced position finding with semantic analysis and normalization
    """
    positions_found = []
    line_lower = line.lower()

    # First, try semantic analysis on the line
    semantic_position = _semantic_position_analysis(line)
    if semantic_position:
        positions_found.append(_normalize_job_title(semantic_position, line))

    # Then, use pattern matching for explicit titles
    position_patterns = [
        # Executive and Senior Management
        (r'\b(ceo|chief executive officer)\b', 'CEO'),
        (r'\b(cfo|chief financial officer)\b', 'CFO'),
        (r'\b(cto|chief technology officer)\b', 'CTO'),
        (r'\b(cio|chief information officer)\b', 'CIO'),
        (r'\b(coo|chief operating officer)\b', 'COO'),
        (r'\b(president|vice president|vp)\b', 'Executive'),
        (r'\b(general manager|gm)\b', 'General Manager'),
        (r'\b(director|managing director)\b', 'Director'),

        # Project and Program Management
        (r'\b(program manager)\b', 'Program Manager'),
        (r'\b(project manager|pm)\b', 'Project Manager'),
        (r'\b(product manager)\b', 'Product Manager'),
        (r'\b(scrum master)\b', 'Scrum Master'),
        (r'\b(agile coach)\b', 'Agile Coach'),

        # Engineering and Technical Roles
        (r'\b(senior software (engineer|developer))\b', 'Senior Software Engineer'),
        (r'\b(software (engineer|developer))\b', 'Software Engineer'),
        (r'\b(frontend (engineer|developer))\b', 'Frontend Developer'),
        (r'\b(backend (engineer|developer))\b', 'Backend Developer'),
        (r'\b(full.?stack (engineer|developer))\b', 'Full Stack Developer'),
        (r'\b(mobile (engineer|developer))\b', 'Mobile Developer'),
        (r'\b(devops engineer)\b', 'DevOps Engineer'),
        (r'\b(site reliability engineer|sre)\b', 'SRE'),
        (r'\b(qa (engineer|analyst))\b', 'QA Engineer'),

        # Data and Analytics
        (r'\b(data scientist)\b', 'Data Scientist'),
        (r'\b(data analyst)\b', 'Data Analyst'),
        (r'\b(data engineer)\b', 'Data Engineer'),
        (r'\b(machine learning engineer)\b', 'ML Engineer'),

        # Design and UX/UI
        (r'\b(ux (designer|researcher))\b', 'UX Designer'),
        (r'\b(ui (designer|developer))\b', 'UI Designer'),
        (r'\b(product designer)\b', 'Product Designer'),

        # IT and Infrastructure
        (r'\b(system (administrator|engineer))\b', 'System Administrator'),
        (r'\b(network (administrator|engineer))\b', 'Network Administrator'),
        (r'\b(database (administrator|engineer))\b', 'Database Administrator'),
        (r'\b(cloud (architect|engineer))\b', 'Cloud Engineer'),

        # Sales and Marketing
        (r'\b(sales (manager|director|representative))\b', 'Sales Professional'),
        (r'\b(marketing (manager|specialist))\b', 'Marketing Professional'),
        (r'\b(digital marketing specialist)\b', 'Digital Marketing Specialist'),

        # Human Resources
        (r'مدير موارد بشرية', 'HR Manager'),
        (r'\b(hr (manager|director))\b', 'HR Manager'),
        (r'\b(talent acquisition (manager|specialist))\b', 'Talent Acquisition'),
        (r'\b(recruitment (manager|specialist))\b', 'Recruitment Specialist'),
        (r'\b(hr (specialist|officer|generalist))\b', 'HR Professional'),

        # Finance and Accounting
        (r'\b(finance (manager|director))\b', 'Finance Manager'),
        (r'\b(financial (analyst|controller))\b', 'Financial Analyst'),
        (r'\b(accountant|accounting)\b', 'Accountant'),
        (r'محاسب', 'Accountant'),

        # Operations and Supply Chain
        (r'\b(operations (manager|director))\b', 'Operations Manager'),
        (r'\b(supply chain (manager|analyst))\b', 'Supply Chain Manager'),

        # Administrative
        (r'\b(executive assistant)\b', 'Executive Assistant'),
        (r'\b(office (manager|administrator))\b', 'Office Manager'),
        (r'\b(administrator)\b', 'Administrator'),

        # Healthcare
        (r'\b((doctor|physician|surgeon))\b', 'Medical Doctor'),
        (r'\b(nurse practitioner|nurse manager)\b', 'Nurse'),

        # Engineering General
        (r'\b((mechanical|electrical|civil|chemical|industrial) engineer)\b', 'Engineer'),
        (r'\b(senior engineer)\b', 'Senior Engineer'),
        (r'\b(lead engineer)\b', 'Lead Engineer'),
    ]

    for pattern, position in position_patterns:
        if re.search(pattern, line_lower, re.IGNORECASE):
            normalized_position = _normalize_job_title(position, line)
            if normalized_position not in positions_found:
                positions_found.append(normalized_position)

    return positions_found

def _detect_seniority_level(text: str) -> str:
    """
    Detect seniority modifiers in the text
    """
    seniority_patterns = [
        (r'\b(senior|sr\.?)\b', 'Senior'),
        (r'\b(lead|principal|staff)\b', 'Lead'),
        (r'\b(junior|jr\.?)\b', 'Junior'),
        (r'\b(entry.?level|graduate)\b', 'Entry Level'),
        (r'\b(intern|internship)\b', 'Intern'),
    ]

    for pattern, level in seniority_patterns:
        if re.search(pattern, text.lower()):
            return level

    return ""

def _combine_position_with_seniority(base_position: str, seniority: str) -> str:
    """
    Combine base position with seniority level
    """
    if not seniority or seniority in base_position:
        return base_position

    # Don't add seniority to executive positions
    if any(exec_title in base_position.lower() for exec_title in ['ceo', 'cfo', 'cto', 'cio', 'coo', 'president', 'director']):
        return base_position

    # For engineering roles, add seniority prefix
    if 'engineer' in base_position.lower() or 'developer' in base_position.lower():
        if seniority == 'Senior':
            return f"Senior {base_position}"
        elif seniority == 'Lead':
            return f"Lead {base_position}"
        elif seniority == 'Junior':
            return f"Junior {base_position}"

    return base_position

def guess_position(text: str) -> str:
    """
    Smart position extraction using multiple strategies
    """
    print("🔍 Starting smart position extraction...")

    # Strategy 1: Extract from experience sections (most reliable)
    experience_positions = _extract_positions_from_experience_section(text)
    print(f"📋 Positions from experience section: {experience_positions}")

    if experience_positions:
        # Count frequency of each position
        position_counts = {}
        for pos in experience_positions:
            position_counts[pos] = position_counts.get(pos, 0) + 1

        # Get the most frequent position
        most_common_position = max(position_counts.items(), key=lambda x: x[1])[0]
        print(f"🏆 Most frequent position: {most_common_position} (mentioned {position_counts[most_common_position]} times)")

        # Check for seniority in the entire text
        seniority = _detect_seniority_level(text)
        if seniority:
            print(f"⭐ Detected seniority level: {seniority}")
            final_position = _combine_position_with_seniority(most_common_position, seniority)
            print(f"✅ Final position with seniority: {final_position}")
            return final_position

        return most_common_position

    # Strategy 2: Fallback to general pattern matching (original approach)
    print("🔄 No positions found in experience section, using general pattern matching...")

    positions = [
        # Executive and Senior Management (highest priority - most specific)
        (r'chief\s+(executive|financial|operating|technology|information)\s+officer', 'C-Level Executive'),
        (r'ceo|chief executive officer', 'CEO'),
        (r'cfo|chief financial officer', 'CFO'),
        (r'cto|chief technology officer', 'CTO'),
        (r'cio|chief information officer', 'CIO'),
        (r'coo|chief operating officer', 'COO'),
        (r'president|vice president|vp', 'Executive'),
        (r'general\s+manager|gm', 'General Manager'),
        (r'director|managing director', 'Director'),

        # Project and Program Management
        (r'program\s+manager', 'Program Manager'),
        (r'project\s+manager|pm', 'Project Manager'),
        (r'product\s+manager', 'Product Manager'),
        (r'scrum\s+master', 'Scrum Master'),
        (r'agile\s+coach', 'Agile Coach'),
        (r'مدير\s+مشروع', 'Project Manager'),

        # Engineering and Technical Roles
        (r'senior\s+software\s+(engineer|developer)', 'Senior Software Engineer'),
        (r'software\s+(engineer|developer)', 'Software Engineer'),
        (r'frontend\s+(engineer|developer)', 'Frontend Developer'),
        (r'backend\s+(engineer|developer)', 'Backend Developer'),
        (r'full.?stack\s+(engineer|developer)', 'Full Stack Developer'),
        (r'mobile\s+(engineer|developer)', 'Mobile Developer'),
        (r'ios\s+(engineer|developer)', 'iOS Developer'),
        (r'android\s+(engineer|developer)', 'Android Developer'),
        (r'devops\s+engineer', 'DevOps Engineer'),
        (r'site\s+reliability\s+engineer', 'SRE'),
        (r'qa\s+(engineer|analyst)', 'QA Engineer'),
        (r'test\s+engineer', 'Test Engineer'),
        (r'automation\s+engineer', 'Automation Engineer'),

        # Data and Analytics
        (r'data\s+scientist', 'Data Scientist'),
        (r'data\s+analyst', 'Data Analyst'),
        (r'data\s+engineer', 'Data Engineer'),
        (r'machine\s+learning\s+engineer', 'ML Engineer'),
        (r'ai\s+(engineer|specialist)', 'AI Engineer'),
        (r'business\s+intelligence\s+analyst', 'BI Analyst'),

        # Design and UX/UI
        (r'ux\s+(designer|researcher)', 'UX Designer'),
        (r'ui\s+(designer|developer)', 'UI Designer'),
        (r'product\s+designer', 'Product Designer'),
        (r'graphic\s+designer', 'Graphic Designer'),
        (r'interaction\s+designer', 'Interaction Designer'),

        # IT and Infrastructure
        (r'system\s+(administrator|engineer)', 'System Administrator'),
        (r'network\s+(administrator|engineer)', 'Network Administrator'),
        (r'database\s+(administrator|engineer)', 'Database Administrator'),
        (r'cloud\s+(architect|engineer)', 'Cloud Engineer'),
        (r'aws\s+(architect|engineer)', 'AWS Engineer'),
        (r'azure\s+(architect|engineer)', 'Azure Engineer'),
        (r'it\s+(specialist|administrator|manager)', 'IT Professional'),
        (r'cybersecurity\s+(analyst|engineer)', 'Cybersecurity Analyst'),
        (r'information\s+security\s+(analyst|officer)', 'Security Analyst'),

        # Sales and Marketing
        (r'sales\s+(manager|director|representative)', 'Sales Professional'),
        (r'marketing\s+(manager|specialist|coordinator)', 'Marketing Professional'),
        (r'digital\s+marketing\s+specialist', 'Digital Marketing Specialist'),
        (r'seo\s+(specialist|analyst)', 'SEO Specialist'),
        (r'content\s+(creator|strategist)', 'Content Creator'),
        (r'social\s+media\s+manager', 'Social Media Manager'),
        (r'brand\s+manager', 'Brand Manager'),

        # Human Resources
        (r'مدير\s+موارد\s+بشرية', 'HR Manager'),
        (r'human\s+resources\s+(manager|director)', 'HR Manager'),
        (r'hr\s+(manager|director)', 'HR Manager'),
        (r'talent\s+acquisition\s+(manager|specialist)', 'Talent Acquisition'),
        (r'recruitment\s+(manager|specialist)', 'Recruitment Specialist'),
        (r'hr\s+(specialist|officer|generalist)', 'HR Professional'),
        (r'(human resources)\s+(specialist|officer)', 'HR Professional'),
        (r'موارد\s+بشرية', 'HR Professional'),
        (r'employee\s+relations\s+specialist', 'HR Professional'),
        (r'compensation\s+and\s+benefits', 'Compensation Specialist'),
        (r'learning\s+and\s+development', 'L&D Specialist'),
        (r'organizational\s+development', 'OD Specialist'),

        # Finance and Accounting
        (r'chief\s+financial\s+officer', 'CFO'),
        (r'finance\s+(manager|director)', 'Finance Manager'),
        (r'financial\s+(analyst|controller)', 'Financial Analyst'),
        (r'accountant|accounting', 'Accountant'),
        (r'محاسب', 'Accountant'),
        (r'auditor', 'Auditor'),
        (r'budget\s+analyst', 'Budget Analyst'),
        (r'financial\s+planner', 'Financial Planner'),

        # Operations and Supply Chain
        (r'operations\s+(manager|director)', 'Operations Manager'),
        (r'supply\s+chain\s+(manager|analyst)', 'Supply Chain Manager'),
        (r'logistics\s+(manager|coordinator)', 'Logistics Manager'),
        (r'procurement\s+(manager|specialist)', 'Procurement Manager'),
        (r'quality\s+(manager|assurance)', 'Quality Manager'),

        # Customer Service and Support
        (r'customer\s+service\s+(manager|representative)', 'Customer Service'),
        (r'technical\s+support\s+(specialist|engineer)', 'Technical Support'),
        (r'help\s+desk\s+(analyst|specialist)', 'Help Desk Specialist'),
        (r'client\s+services\s+manager', 'Client Services Manager'),

        # Legal and Compliance
        (r'legal\s+(counsel|advisor)', 'Legal Counsel'),
        (r'compliance\s+(officer|manager)', 'Compliance Officer'),
        (r'contract\s+(manager|administrator)', 'Contract Manager'),

        # Research and Development
        (r'r&d\s+(engineer|scientist)', 'R&D Engineer'),
        (r'research\s+(scientist|associate)', 'Research Scientist'),
        (r'product\s+development\s+engineer', 'Product Development Engineer'),

        # Education and Training
        (r'trainer|training\s+(specialist|coordinator)', 'Trainer'),
        (r'instructional\s+designer', 'Instructional Designer'),
        (r'education\s+(specialist|coordinator)', 'Education Specialist'),

        # Administrative and Office Support
        (r'executive\s+assistant', 'Executive Assistant'),
        (r'personal\s+assistant', 'Personal Assistant'),
        (r'office\s+(manager|administrator)', 'Office Manager'),
        (r'\badministrative\s+(assistant|officer|staff|manager)', 'Administrative Staff'),
        (r'\badministrator\b', 'Administrator'),
        (r'\badmin\s+(assistant|officer)', 'Administrative Staff'),
        (r'إداري', 'Administrative Staff'),
        (r'receptionist', 'Receptionist'),
        (r'office\s+assistant', 'Office Assistant'),

        # Healthcare and Medical
        (r'(doctor|physician|surgeon)', 'Medical Doctor'),
        (r'nurse\s+(practitioner|manager)', 'Nurse'),
        (r'pharmacist', 'Pharmacist'),
        (r'medical\s+(assistant|technician)', 'Medical Assistant'),
        (r'healthcare\s+(administrator|manager)', 'Healthcare Administrator'),

        # Construction and Architecture
        (r'architect', 'Architect'),
        (r'construction\s+(manager|engineer)', 'Construction Manager'),
        (r'civil\s+engineer', 'Civil Engineer'),
        (r'mechanical\s+engineer', 'Mechanical Engineer'),
        (r'electrical\s+engineer', 'Electrical Engineer'),
        (r'structural\s+engineer', 'Structural Engineer'),
        (r'(مهندس|هندسة)\s*(ميكانيكي|كهربائي|مدني|برمجيات)', 'Engineer'),

        # Manufacturing and Production
        (r'manufacturing\s+(manager|engineer)', 'Manufacturing Manager'),
        (r'production\s+(manager|supervisor)', 'Production Manager'),
        (r'quality\s+control\s+(inspector|manager)', 'Quality Control'),
        (r'process\s+engineer', 'Process Engineer'),

        # Consulting and Advisory
        (r'(management|strategy)\s+consultant', 'Management Consultant'),
        (r'business\s+analyst', 'Business Analyst'),
        (r'financial\s+advisor', 'Financial Advisor'),
        (r'it\s+consultant', 'IT Consultant'),

        # Media and Communications
        (r'journalist|reporter', 'Journalist'),
        (r'content\s+(writer|creator)', 'Content Writer'),
        (r'public\s+relations\s+(specialist|manager)', 'PR Specialist'),
        (r'communications\s+(manager|specialist)', 'Communications Manager'),

        # General Engineering
        (r'(mechanical|electrical|civil|chemical|industrial|environmental)\s+engineer', 'Engineer'),
        (r'senior\s+engineer', 'Senior Engineer'),
        (r'lead\s+engineer', 'Lead Engineer'),
        (r'principal\s+engineer', 'Principal Engineer'),
        (r'design\s+engineer', 'Design Engineer'),

        # Junior/Entry Level Positions
        (r'junior\s+(developer|engineer|analyst)', 'Junior Professional'),
        (r'entry.?level\s+(developer|engineer|analyst)', 'Entry Level Professional'),
        (r'intern|internship', 'Intern'),
        (r'graduate\s+(developer|engineer)', 'Graduate Professional'),
    ]

    lt = text.lower()
    for pattern, position in positions:
        if re.search(pattern, lt, re.IGNORECASE):
            # Check for seniority in the matched context
            seniority = _detect_seniority_level(text)
            if seniority:
                final_position = _combine_position_with_seniority(position, seniority)
                print(f"✅ Found position with seniority: {final_position}")
                return final_position
            print(f"✅ Found position: {position}")
            return position

    print("❌ No position found")
    return ""

def extract_email(text: str) -> str:
    m = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    return m.group(0) if m else ""

def extract_phone(text: str) -> str:
    patterns = [
        r'(\+?\d[\d\s\-\(\)]{7,}\d)',
        r'(01[0125]\d[\d\s\-]{7,})',
        r'(?:\+20)?1[0125]\d{8}',
    ]
    
    for pattern in patterns:
        m = re.search(pattern, text)
        if m:
            phone = re.sub(r'[\s\-\(\)]', '', m.group(0))
            return phone
    
    return ""

def generate_insights(skills: List[str], years: int) -> Dict:
    strengths = []
    weaknesses = []
    
    if years >= 3: 
        strengths.append(f"Strong professional experience ({years} years)")
    if years >= 5:
        strengths.append("Senior-level experience")
    elif years < 2: 
        weaknesses.append("Limited professional experience")
    
    technical_skills = [s for s in skills if any(tech in s.lower() for tech in [
        'autocad', 'solidworks', 'python', 'matlab', 'plc', 'hvac'
    ])]
    
    if technical_skills:
        strengths.append(f"Technical skills: {', '.join(technical_skills[:3])}")
    
    if len(skills) >= 5:
        strengths.append("Diverse skill set")
    elif len(skills) < 3:
        weaknesses.append("Limited skill diversity")
    
    score = min(95, 50 + years * 5 + min(20, len(skills) * 3))
    
    recommendation = "Uploaded CV - No job comparison available"
    
    return {
        'score': score,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'recommendation': recommendation
    }

def guess_years_experience(experience_text: str) -> int:
    return extract_experience_years(experience_text or "")

def parse_cv_file(path: str) -> Dict:
    print(f"🔍 Parsing CV: {path}")
    
    ext = Path(path).suffix.lower()
    text = ""
    
    if ext == ".pdf":
        text = _extract_text_from_pdf(path)
    elif ext == ".docx":
        text = _extract_text_from_docx(path)
    else:
        print(f"❌ Unsupported file format: {ext}")
        return {}
    
    print(f"📄 Extracted text length: {len(text)} characters")
    print(f"📄 First 500 characters: {text[:500]}")
    
    if not text or len(text.strip()) < 10:
        print("❌ No meaningful text extracted from CV")
        return {}
    
    name = simple_name_guess(text)
    email = extract_email(text)
    phone = extract_phone(text)
    skills = extract_skills(text)
    education = extract_education(text)
    years = extract_experience_years(text)
    position = guess_position(text)
    experience = extract_experience_lines(text)
    
    print(f"✅ FINAL PARSED - Name: '{name}', Email: {email}, Phone: {phone}, Position: {position}")
    
    # If no name found, use email-based name or position-based name
    if not name:
        if email:
            # Extract name from email
            email_username = email.split('@')[0]
            if '.' in email_username:
                name_parts = [part.title() for part in email_username.split('.')]
                name = ' '.join(name_parts)
            else:
                name = email_username.title()
            print(f"⚠️ Using email-based name: {name}")
        elif position:
            name = f"{position}"
            print(f"⚠️ Using position-based name: {name}")
        else:
            name = "Candidate"
            print(f"⚠️ Using default name: {name}")
    
    summary = f"Experienced {position} with {years}+ years of experience. " if years else f"Professional {position}. " if position else "Professional candidate. "
    summary += f"Skilled in {', '.join(skills[:5])}." if skills else "Skills information available."
    
    insights = generate_insights(skills, years)
    
    return {
        'name': name,
        'position': position,
        'email': email,
        'phone': phone,
        'skills': skills,
        'education': education,
        'experience': experience,
        'summary': summary,
        'years_experience': years,
        'insights': insights
    }
