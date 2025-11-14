"""
Validation functions for UK Company data
STRICT RULES ENFORCEMENT - No guessing, no fake data
✅ FIXED: Better validation to prevent false positives
"""
import re
import phonenumbers
from urllib.parse import urlparse

# ===== HELPER FUNCTIONS (Replacing validators library) =====
def _is_valid_url(url):
    """Internal helper to validate URL format (replaces validators.url)"""
    if not url or not isinstance(url, str):
        return False
    
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,}\.?|'  # domain
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # or IP
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    return bool(url_pattern.match(url))

def _is_valid_email(email):
    """Internal helper to validate email format (replaces validators.email)"""
    if not email or not isinstance(email, str):
        return False
    
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(email_pattern, email))

def _is_directory_or_listing_site(url, domain, path):
    """
    INTELLIGENT DETECTION: Check if URL is a directory/listing/news site
    This catches ALL directory sites automatically without listing them all
    """
    url_lower = url.lower()
    domain_lower = domain.lower()
    path_lower = path.lower()
    
    # Pattern 1: Directory site keywords in domain
    directory_keywords = [
        'compan', 'business', 'director', 'register', 'listing', 
        'database', 'info', 'check', 'search', 'find', 'data',
        'stats', 'report', 'accounts', 'filing', 'incorporation',
        'kompass', 'dnb', 'endole', 'duedil', 'opencorporate'
    ]
    
    for keyword in directory_keywords:
        if keyword in domain_lower:
            return True
    
    # Pattern 2: Company registry/government sites
    if any(x in domain_lower for x in ['gov.uk', 'gov.', 'companies-house', 'companieshouse']):
        return True
    
    # Pattern 3: News/Media sites
    news_keywords = ['news', 'chronicle', 'gazette', 'times', 'post', 'daily', 
                     'telegraph', 'guardian', 'bbc', 'itv', 'sky', 'media',
                     'press', 'journal', 'echo', 'live.co.uk', 'mail.co.uk']
    
    for keyword in news_keywords:
        if keyword in domain_lower:
            return True
    
    # Pattern 4: Path contains company listing indicators
    listing_path_patterns = [
        '/company/', '/companies/', '/business/', '/firm/', '/organization/',
        '/profile/', '/listing/', '/directory/', '/search/', '/find/',
        '/uk/', '/gb/', '/england/', '/scotland/', '/wales/',
        '-ltd/', '-limited/', '-plc/', '-llp/'
    ]
    
    for pattern in listing_path_patterns:
        if pattern in path_lower:
            return True
    
    # Pattern 5: URL structure typical of listings (has company number or generic ID)
    # Example: /company/12345678 or /uk/12693235/company-name
    if re.search(r'/\d{7,}/', url_lower):
        return True
    
    # Pattern 6: Generic business domains
    generic_domains = [
        'gbr', 'ukcompany', 'ukbusiness', 'britishcompan', 'bizstat',
        'corporat', 'enterprise', 'traded', 'registered'
    ]
    
    for generic in generic_domains:
        if generic in domain_lower:
            return True
    
    return False

def _domain_matches_company(domain, company_name):
    """
    Check if domain name actually matches the company name
    Returns True if domain seems to belong to the company
    """
    if not company_name:
        return True  # Can't verify, so allow it
    
    # Clean domain (remove www, TLD, hyphens)
    domain_clean = domain.lower().replace('www.', '')
    domain_clean = re.sub(r'\.(com|co\.uk|org|net|uk|io|biz).*$', '', domain_clean)
    domain_clean = re.sub(r'[^a-z0-9]', '', domain_clean)
    
    # Clean company name (remove legal suffixes, special chars)
    company_clean = company_name.lower()
    company_clean = re.sub(r'\b(limited|ltd|plc|llp|company|co|group|inc|corp)\b', '', company_clean)
    company_clean = re.sub(r'[^a-z0-9]', '', company_clean)
    
    # Skip if company name too short to validate
    if len(company_clean) < 4:
        return True
    
    # Check 1: Domain contains significant part of company name
    # Get significant words (>3 chars) from company name
    company_words = [w for w in re.findall(r'[a-z]{4,}', company_clean)]
    
    if company_words:
        # At least one significant word should be in domain
        for word in company_words:
            if word in domain_clean:
                return True
        return False  # No company words found in domain
    
    # Check 2: Fuzzy match - domain and company name are similar
    # At least 60% of shorter string should be in longer string
    shorter = min(domain_clean, company_clean, key=len)
    longer = max(domain_clean, company_clean, key=len)
    
    if len(shorter) >= 4:
        match_ratio = sum(c in longer for c in shorter) / len(shorter)
        return match_ratio >= 0.6
    
    return True  # Can't determine, allow it

# ===== YOUR ORIGINAL VALIDATION FUNCTIONS (Enhanced Logic) =====

def validate_website(url, company_name=""):
    """
    Validate website URL according to STRICT rules:
    - Must begin with http:// or https://
    - Must include domain name
    - No search results or fake links
    - Must be actual company website (not directory/listing site)
    - Domain should match company name (if provided)
    - Return empty string if invalid (DO NOT GUESS)
    """
    if not url or not str(url).strip():
        return ""
    
    url = str(url).strip()
    
    # Must start with http:// or https://
    if not url.startswith(('http://', 'https://')):
        # Try adding https:// once
        test_url = f"https://{url}"
        if _is_valid_url(test_url):
            url = test_url
        else:
            return ""  # Invalid - don't guess
    
    # Validate URL format
    if not _is_valid_url(url):
        return ""
    
    # Parse URL
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        path = parsed.path
        
        # Must have valid domain
        if not domain or len(domain) < 4:
            return ""
        
        # Block search engines and known non-company sites
        blocked_domains = [
            'google.com', 'bing.com', 'yahoo.com', 'duckduckgo.com',
            'search.', '/search', 'wikipedia.org', 'linkedin.com/search',
            'facebook.com/search', 'instagram.com/explore'
        ]
        
        for blocked in blocked_domains:
            if blocked in url.lower():
                return ""  # This is a search result, not a company website
        
        # Check if it's a real domain (has TLD)
        if '.' not in domain:
            return ""
        
        # INTELLIGENT CHECK: Detect directory/listing/news sites automatically
        if _is_directory_or_listing_site(url, domain, path):
            return ""  # This is a directory/listing site, not a company website
        
        # INTELLIGENT CHECK: Verify domain matches company name (if provided)
        if company_name:
            if not _domain_matches_company(domain, company_name):
                return ""  # Domain doesn't match company name
        
        return url
    
    except:
        return ""

def validate_email(email):
    """
    Validate email format - STRICT rules:
    - Must be valid format (example@company.co.uk)
    - DO NOT GUESS - leave blank if missing
    ✅ FIXED: Block image files and fake patterns
    """
    if not email or not str(email).strip():
        return ""
    
    email = str(email).strip().lower()
    
    # Remove mailto: if present
    if email.startswith('mailto:'):
        email = email[7:].strip()
    
    # Remove query parameters
    if '?' in email:
        email = email.split('?')[0]
    
    # ✅ FIX 1: Block image file extensions FIRST
    image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.ico', '.bmp', '.tiff']
    for ext in image_extensions:
        if email.endswith(ext):
            return ""
    
    # ✅ FIX 2: Block retina image patterns (@2x, @3x)
    if '@2x.' in email or '@3x.' in email or '_2x@' in email or '_3x@' in email:
        return ""
    
    # ✅ FIX 3: Block if email looks like a filename with @ in it
    if any(pattern in email for pattern in ['_@', '@_', '@@', '@2x', '@3x']):
        return ""
    
    # Validate format
    if not _is_valid_email(email):
        return ""
    
    # ✅ FIX 4: Expanded fake email patterns
    fake_email_patterns = [
        'example@', 'test@', 'noreply@', 'no-reply@',
        'info@example', '@example.com', 'admin@test',
        'contact@test', 'email@domain', 'your@email',
        'someone@somewhere', 'user@host', '@localhost',
        # ✅ NEW: Common placeholder patterns
        'user@domain', 'name@domain', 'email@email',
        'test@test', 'admin@admin', 'info@info',
        'username@', 'yourname@', 'youremail@',
        '@domain.com', '@test.com', '@example.org'
    ]
    
    for pattern in fake_email_patterns:
        if pattern in email:
            return ""
    
    # ✅ FIX 5: Block common fake domains
    fake_domains = ['domain.com', 'example.com', 'test.com', 'email.com', 
                    'yoursite.com', 'website.com', 'company.com']
    email_domain = email.split('@')[1] if '@' in email else ''
    if email_domain in fake_domains:
        return ""
    
    # Must have reasonable domain (at least 4 chars after @)
    if '@' in email:
        domain_part = email.split('@')[1]
        if len(domain_part) < 4 or '.' not in domain_part:
            return ""
    
    # ✅ FIX 6: Check that local part (before @) is reasonable
    local_part = email.split('@')[0] if '@' in email else ''
    if len(local_part) < 2:
        return ""
    
    return email

def validate_phone(phone):
    """
    Validate UK phone number - STRICT rules:
    - Must start with 0 or +44
    - Spaces ALLOWED
    - NO brackets, hyphens, or slashes
    - NO shortened numbers
    - Must be valid if dialled
    ✅ FIXED: Block invalid UK prefixes and fake numbers
    """
    if not phone or not str(phone).strip():
        return ""
    
    phone = str(phone).strip()
    
    # Remove tel: if present
    if phone.lower().startswith('tel:'):
        phone = phone[4:].strip()
    
    # Check for FORBIDDEN characters
    forbidden_chars = ['(', ')', '-', '/', '\\']
    for char in forbidden_chars:
        if char in phone:
            return ""  # Contains forbidden character - reject immediately
    
    # Check for mixed format like +44(0)
    if '+44(0)' in phone.replace(' ', '') or '+44 (0)' in phone:
        return ""  # Forbidden mixed format
    
    # Only digits, spaces, and + allowed
    allowed_chars = set('0123456789+ ')
    if not all(c in allowed_chars for c in phone):
        return ""
    
    # Remove spaces for validation (but keep in final output)
    phone_no_spaces = phone.replace(' ', '')
    
    # Must start with 0 or +44
    if not (phone_no_spaces.startswith('0') or phone_no_spaces.startswith('+44')):
        return ""
    
    # Check length (without spaces and +)
    digits_only = phone_no_spaces.replace('+', '').replace('44', '', 1) if phone_no_spaces.startswith('+44') else phone_no_spaces
    
    # ✅ FIX 1: Block obviously fake patterns - all same digit
    if re.match(r'^(\d)\1{9,}$', digits_only):
        return ""  # All same digit like 0000000000
    
    # ✅ FIX 2: Block numbers with too many zeros
    if '00000000' in digits_only or '0000000' in digits_only:
        return ""  # Too many consecutive zeros
    
    # ✅ FIX 3: Validate UK prefix BEFORE phonenumbers library
    if digits_only.startswith('0'):
        prefix_2 = digits_only[:2]
        prefix_3 = digits_only[:3]
        
        # Valid UK prefixes:
        # 01xxx - Geographic landline
        # 02xxx - Geographic landline (London, etc.)
        # 03xxx - Non-geographic (0300, 0330, 0333, 0345, 0370)
        # 07xxx - Mobile
        # 08xxx - Freephone/Special (0800, 0808, 0843, 0844, 0845, 0870, 0871, 0872, 0873)
        
        valid_prefixes = ['01', '02', '03', '07', '08']
        
        if prefix_2 not in valid_prefixes:
            return ""  # Invalid UK prefix
        
        # ✅ FIX 4: Block specific invalid prefixes
        invalid_prefixes = ['055', '056', '057', '058', '059', '070', '076', '090', '091']
        if any(digits_only.startswith(p) for p in invalid_prefixes):
            return ""  # These are not valid UK business numbers
        
        # ✅ FIX 5: For 03 numbers, validate specific patterns and check for fake
        if prefix_2 == '03':
            valid_03_prefixes = ['0300', '0330', '0333', '0343', '0344', '0345', '0370', '0371']
            if not any(digits_only.startswith(p) for p in valid_03_prefixes):
                return ""  # Invalid 03 number
            
            # Check if it's all zeros after prefix (fake number like 03000000000)
            rest_of_number = digits_only[4:]
            if set(rest_of_number) == {'0'}:
                return ""  # Fake 03 number
        
        # ✅ FIX 6: For 08 numbers, only allow valid business patterns
        if prefix_2 == '08':
            valid_08_prefixes = ['0800', '0808', '0843', '0844', '0845', '0870', '0871', '0872', '0873']
            if not any(digits_only.startswith(p) for p in valid_08_prefixes):
                return ""  # Invalid 08 number (might be premium rate or invalid)
    
    # UK numbers: 10-11 digits (without country code)
    # With +44: 12-13 characters total
    if phone_no_spaces.startswith('+44'):
        if len(phone_no_spaces) < 12 or len(phone_no_spaces) > 17:  # Allow spaces
            return ""
    else:  # starts with 0
        if len(digits_only) < 10 or len(digits_only) > 11:
            return ""
    
    # Check for fake numbers (all same digit) - additional check
    unique_digits = set(c for c in digits_only if c.isdigit())
    if len(unique_digits) <= 1:
        return ""  # Fake number like 0000000000
    
    # Validate with phonenumbers library
    try:
        # Parse as GB number
        parsed = phonenumbers.parse(phone, "GB")
        
        # Must be valid
        if not phonenumbers.is_valid_number(parsed):
            return ""
        
        # Must be possible
        if not phonenumbers.is_possible_number(parsed):
            return ""
    
    except:
        return ""  # Failed validation
    
    # Return with original spacing preserved (if valid)
    return phone

def validate_social_media(url, platform, company_name=""):
    """
    Validate social media URL - RELAXED rules for better matching:
    - Must be full profile/page link
    - NO search links or hashtags
    - NO shortened links (bit.ly, m.facebook.com)
    - Must be from correct platform
    - ✅ RELAXED: Username matching is now more flexible
    """
    if not url or not str(url).strip():
        return ""
    
    url = str(url).strip()
    
    # Must start with http:// or https://
    if not url.startswith(('http://', 'https://')):
        url = f"https://{url}"
    
    # Validate URL format
    if not _is_valid_url(url):
        return ""
    
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    
    # Remove www.
    if domain.startswith('www.'):
        domain = domain[4:]
    
    # FORBIDDEN: Shortened/redirect links
    blocked_domains = [
        'bit.ly', 'tinyurl.com', 'ow.ly', 't.co', 'goo.gl',
        'buff.ly', 'tiny.cc', 'is.gd', 'cli.gs', 'shorturl.at'
    ]
    
    for blocked in blocked_domains:
        if blocked in domain:
            return ""
    
    # FORBIDDEN: Mobile redirects
    if domain.startswith('m.'):
        return ""
    
    # FORBIDDEN: Search results or hashtags
    if any(x in path for x in ['/search', '/hashtag', '/explore', '/tag/']):
        return ""
    
    if path.startswith('/#') or '?q=' in url or 'search?' in url:
        return ""
    
    # Platform-specific validation
    valid_domains = {
        'facebook': ['facebook.com', 'fb.com'],
        'linkedin': ['linkedin.com'],
        'instagram': ['instagram.com'],
        'twitter': ['twitter.com', 'x.com'],
        'youtube': ['youtube.com', 'youtu.be']
    }
    
    platform_domains = valid_domains.get(platform, [])
    if not any(pd in domain for pd in platform_domains):
        return ""  # Wrong platform
    
    # Must have a profile path (not just homepage)
    if path in ['/', '']:
        return ""
    
    # STRICT: Block directory/listing site social media (like CompanyCheck)
    blocked_usernames = [
        'companycheck', 'companieslist', 'ukcompanydir', 'endole',
        'opencorporates', 'duedil', 'companieshouse', 'dnb',
        'chronicle', 'news', 'gazette', 'times', 'post', 'daily',
        'gbrbusiness', 'kompass', 'bizstats', 'globaldatabase'
    ]
    
    # Extract username from path
    username = path.strip('/').split('/')[0].lower()
    
    for blocked in blocked_usernames:
        if blocked in username:
            return ""  # This is a directory site's social media, not the company's
    
    # ✅ COMPANY NAME VALIDATION: If company name provided, validate match
    if company_name:
        # Clean company name for comparison
        company_clean = re.sub(r'[^a-z0-9]', '', company_name.lower())
        company_words = company_name.lower().split()
        
        # Skip common words
        skip_words = {'ltd', 'limited', 'company', 'co', 'inc', 'corp', 'group', 'the', 'and', 'of', 'uk'}
        significant_words = [w for w in company_words if w not in skip_words and len(w) > 2]
        
        # Clean username
        username_clean = re.sub(r'[^a-z0-9]', '', username)
        
        # ✅ Multiple matching strategies (any one passes = valid)
        if significant_words:
            # Strategy 1: Any significant word in username
            has_word_match = any(word in username_clean for word in significant_words)
            
            # Strategy 2: Partial match - check if parts of words match
            has_partial_match = False
            for word in significant_words:
                if len(word) >= 4:  # Only check words 4+ chars
                    # Check if 75% of word is in username
                    match_len = sum(1 for i, c in enumerate(word) if i < len(username_clean) and c in username_clean)
                    if match_len >= len(word) * 0.75:
                        has_partial_match = True
                        break
            
            # Strategy 3: Check if username is CONTAINED in combined company name
            # Example: "backuprigging" should match "BACKUP RIGGING LIMITED"
            has_substring_match = username_clean in company_clean
            
            # Strategy 4: Reverse check - company name parts in username
            # Example: username "backuprigginguk" should match "BACKUP RIGGING"
            company_in_username = company_clean in username_clean
            
            # ✅ ACCEPT if ANY strategy matches
            if not (has_word_match or has_partial_match or has_substring_match or company_in_username):
                # Only reject if we have strong evidence it doesn't match
                # Allow it if username is too short to validate properly
                if len(username_clean) < 3:
                    return url  # Too short to validate, accept it
                
                return ""  # Username doesn't relate to company
    
    return url

def clean_address(address_dict):
    """
    Clean and format registered address from Endole API
    DO NOT modify format - just extract and combine
    """
    if not address_dict:
        return ""
    
    parts = []
    fields = ['address_line_1', 'address_line_2', 'locality', 'postal_code']
    
    for field in fields:
        value = str(address_dict.get(field, '')).strip()
        if value and value.lower() not in ['', 'nan', 'none']:
            parts.append(value)
    
    return ', '.join(parts) if parts else ""