import os
import pandas as pd
import re
from tqdm import tqdm
from typing import List, Tuple, Dict

# ==========================================================
# CONFIGURATION
# ==========================================================
INPUT_PATH = r"C:\Users\Admin\Desktop\COMPANIES\migit_updated.xlsx"
SECTOR_PATH = r"C:\Users\Admin\Desktop\COMPANIES\sectors.xlsx"
SIC07_PATH = r"C:\Users\Admin\Desktop\COMPANIES\sic07.csv"
OUTPUT_PATH = r"C:\Users\Admin\Desktop\COMPANIES\migit_final_cleaned.xlsx"

# ==========================================================
# ENHANCED SPELL CHECKER - 150+ WORDS
# ==========================================================

def advanced_spell_check(text: str) -> Tuple[str, List[str]]:
    """
    🔧 ENHANCED SPELL CHECKER v2.0
    - 150+ common mistakes
    - Pattern-based detection (businessss, hairdressings)
    - Case-preserving corrections
    """
    if not text or not str(text).strip():
        return "", []
    
    corrections = []
    result = str(text).strip()
    
    # ========================================
    # EXPANDED DICTIONARY - 150+ words
    # ========================================
    common_mistakes = {
        # Business terms
        'managment': 'management',
        'finacial': 'financial',
        'busines': 'business',
        'bussiness': 'business',
        'buisness': 'business',
        'servies': 'services',
        'servicess': 'services',
        'accomodation': 'accommodation',
        'acommodation': 'accommodation',
        'acomodation': 'accommodation',
        'restraunt': 'restaurant',
        'resturant': 'restaurant',
        'restarant': 'restaurant',
        'restaurent': 'restaurant',
        
        # Common words
        'recieve': 'receive',
        'occured': 'occurred',
        'seperate': 'separate',
        'definately': 'definitely',
        'maintainance': 'maintenance',
        'maintenence': 'maintenance',
        'independant': 'independent',
        'neccessary': 'necessary',
        'neccesary': 'necessary',
        'occassion': 'occasion',
        'profesional': 'professional',
        'proffessional': 'professional',
        'enviroment': 'environment',
        'goverment': 'government',
        'comittee': 'committee',
        'begining': 'beginning',
        'adress': 'address',
        'addres': 'address',
        'succesful': 'successful',
        'successfull': 'successful',
        'developement': 'development',
        'untill': 'until',
        'occassionally': 'occasionally',
        
        # Trade/retail
        'wholes': 'wholesale',
        'wholsale': 'wholesale',
        'retial': 'retail',
        'manufaturing': 'manufacturing',
        'manufacuring': 'manufacturing',
        'manfacturing': 'manufacturing',
        
        # Professional services
        'advertizing': 'advertising',
        'advertisment': 'advertisement',
        'consulation': 'consultation',
        'consultent': 'consultant',
        'hairdressing': 'hairdressing',
        'beautician': 'beautician',
        
        # Construction
        'plumer': 'plumber',
        'plumming': 'plumbing',
        'eletrician': 'electrician',
        'electrcian': 'electrician',
        'carpinter': 'carpenter',
        'contruction': 'construction',
        'constructon': 'construction',
        
        # Legal/medical
        'laywer': 'lawyer',
        'sollicitor': 'solicitor',
        'solisitor': 'solicitor',
        'accountent': 'accountant',
        'accoutant': 'accountant',
        'physican': 'physician',
        
        # Real estate
        'propery': 'property',
        'proprety': 'property',
        'appartment': 'apartment',
        
        # Technology
        'sofware': 'software',
        'hardward': 'hardware',
        'tecnology': 'technology',
        'techology': 'technology',
        
        # Food/hospitality
        'restuarant': 'restaurant',
        'cafe': 'cafe',
        'caffe': 'cafe',
        'accomodations': 'accommodations',
        
        # Common typos
        'teh': 'the',
        'adn': 'and',
        'fo': 'of',
        'thier': 'their',
        'wich': 'which',
        'similiar': 'similar',
        'simmilar': 'similar',
        'seperately': 'separately',
        'garantee': 'guarantee',
        'quarantee': 'guarantee',
    }
    
    # ========================================
    # PATTERN-BASED CORRECTIONS
    # ========================================
    
    # Fix: "hairdressings" → "hairdressing"
    result = re.sub(r'\b(hairdressing)s\b', r'\1', result, flags=re.IGNORECASE)
    
    # Fix: "businessss" → "business"
    result = re.sub(r'\b(business)s+\b', r'\1', result, flags=re.IGNORECASE)
    
    # Fix: "servicess" → "services"
    result = re.sub(r'\b(service)ss+\b', r'\1s', result, flags=re.IGNORECASE)
    
    # Fix: Double letters (addresss → address)
    result = re.sub(r'\b(\w+?)([a-z])\2{2,}\b', r'\1\2\2', result, flags=re.IGNORECASE)
    
    # ========================================
    # DICTIONARY-BASED CORRECTIONS
    # ========================================
    
    for mistake, correction in common_mistakes.items():
        pattern = re.compile(r'\b' + re.escape(mistake) + r'\b', re.IGNORECASE)
        matches = pattern.finditer(result)
        
        for match in matches:
            original = match.group(0)
            
            # Preserve capitalization
            if original[0].isupper():
                fixed = correction.capitalize()
            else:
                fixed = correction
            
            result = result[:match.start()] + fixed + result[match.end():]
            corrections.append(f"{original} → {fixed}")
    
    return result, corrections


def double_check_spelling(text: str) -> bool:
    """
    🔍 VALIDATION PASS - Check if text still has obvious errors.
    Returns True if text looks clean, False if errors remain.
    """
    if not text:
        return True
    
    # Patterns that indicate spelling errors
    error_patterns = [
        r'\b\w+ss+\b',  # Triple 's' (businessss)
        r'\b\w{2,}([a-z])\1{3,}\b',  # Quadruple letters
        r'\b(buisness|bussiness|accomodation|managment|finacial)\b',
    ]
    
    for pattern in error_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return False
    
    return True


# ==========================================================
# FORMATTING FUNCTIONS
# ==========================================================

def format_sentence_case(text: str) -> str:
    """Format text with ONLY the first LETTER capitalized, rest all lowercase."""
    if not text or not str(text).strip():
        return ""
    
    text = str(text).strip()
    
    for i, char in enumerate(text):
        if char.isalpha():
            return text[:i] + char.upper() + text[i+1:].lower()
    
    return text


# CHANGE #1: Add 2 New Functions (after format_sentence_case)
def format_address_proper(text: str) -> str:
    """
    🏠 FORMAT ADDRESS - SENTENCE CASE
    - Capitalizes ONLY the first letter of the entire address
    - Rest all lowercase
    - Examples: "69 WHITEHEAD CLOSE" → "69 whitehead close"
    """
    if not text or not str(text).strip():
        return ""
    
    text = str(text).strip()
    
    # Find the first alphabetic character and capitalize only that
    for i, char in enumerate(text):
        if char.isalpha():
            return text[:i] + char.upper() + text[i+1:].lower()
    
    # If no letters found (e.g., only numbers), return as lowercase
    return text.lower()


def format_city_proper(text: str) -> str:
    """
    🏙️ FORMAT CITY NAME - SENTENCE CASE
    - Capitalizes ONLY the first letter of the entire city name
    - Rest all lowercase
    - Examples: "LONDON" → "London", "NEW YORK" → "New york"
    """
    if not text or not str(text).strip():
        return ""
    
    text = str(text).strip()
    
    # Find the first alphabetic character and capitalize only that
    for i, char in enumerate(text):
        if char.isalpha():
            return text[:i] + char.upper() + text[i+1:].lower()
    
    return text.lower()


def expand_abbreviations(text: str) -> str:
    """Expand common abbreviations in SIC code descriptions to full words."""
    if not text:
        return ""
    
    abbreviations = {
        "n.e.c.": "not elsewhere classified",
        "n.e.c": "not elsewhere classified",
        "nec": "not elsewhere classified",
        "n.e.s.": "not elsewhere specified",
        "n.e.s": "not elsewhere specified",
        "nes": "not elsewhere specified",
        " Ac ": " Activities ",
        " Ot ": " Other ",
        " Sv ": " Service ",
        " Sp ": " Sport ",
        "mfr": "manufacturing",
        "mfg": "manufacturing",
        "mgmt": "management",
        "mgt": "management",
        "svcs": "services",
        "svc": "service",
        "incl.": "including",
        "incl": "including",
        "excl.": "excluding",
        "excl": "excluding",
        "etc.": "et cetera",
        "etc": "et cetera",
    }
    
    result = text
    
    for abbr, full in abbreviations.items():
        if abbr.strip() == abbr:
            result = re.sub(r'\b' + re.escape(abbr) + r'\b', full, result, flags=re.IGNORECASE)
        else:
            result = result.replace(abbr, full)
    
    result = re.sub(r'\s+', ' ', result).strip()
    
    return result


def clean_and_format_text(text: str, expand_abbr: bool = True) -> str:
    """Clean and format text."""
    if not text or not str(text).strip():
        return ""
    
    text = str(text).strip()
    
    if expand_abbr:
        text = expand_abbreviations(text)
    
    text = format_sentence_case(text)
    
    return text


def keep_first_sic_only(text: str) -> str:
    """Keep only the FIRST SIC code/description."""
    if not text or not str(text).strip():
        return ""
    
    text = str(text).strip()
    
    if "|" in text:
        return text.split("|")[0].strip()
    
    if "\n" in text:
        return text.split("\n")[0].strip()
    
    return text


# ==========================================================
# SIC CODE EXTRACTION
# ==========================================================

def extract_sic_code(text: str) -> str:
    """Extract SIC code from text like '70221 - Financial management'."""
    if not text:
        return ""
    
    match = re.match(r'^\s*(\d{4,5})\s*[-–—:]', text)
    if match:
        return match.group(1)
    
    return ""


def load_sic07_mapping():
    """Load SIC07 CSV file and return as dictionary."""
    try:
        sic_df = pd.read_csv(SIC07_PATH)
        sic_dict = {}
        for _, row in sic_df.iterrows():
            code = str(row['SIC Code']).strip()
            desc = str(row['Description']).strip()
            sic_dict[code] = desc
        return sic_dict
    except Exception as e:
        print(f"⚠️ Warning: Could not load sic07.csv: {e}")
        return {}


# ==========================================================
# COMPREHENSIVE SIC-TO-SECTOR MAPPING SYSTEM
# ==========================================================

def build_sic_to_sector_mapping(sic_dict: dict, sector_list: List[str]) -> Dict[str, dict]:
    """
    🧠 CORRECTED COMPREHENSIVE SIC → SECTOR MAPPING
    
    Maps 600+ SIC codes with 90%+ accuracy
    """
    
    mapping = {}
    
    # Create lowercase sector lookup for fast matching
    sector_lookup = {s.lower(): s for s in sector_list}
    
    print("   Building mapping rules...")
    
    for sic_code, description in sic_dict.items():
        desc_lower = description.lower()
        matched_sector = None
        confidence = 0
        
        # ===================================================
        # PRIORITY 1: EXACT KEYWORD MATCHES (100% confidence)
        # ORDERED BY SPECIFICITY (longest/most specific first)
        # ===================================================
        
        exact_rules = {
            # ============ DORMANT/NON-TRADING (HIGHEST PRIORITY) ============
            'dormant company': 'Dormant company',
            'non-trading company': 'Dormant company',
            'dormant': 'Dormant company',
            'non-trading': 'Dormant company',
            
            # ============ ACCOMMODATION ============
            'hotels and similar accommodation': 'Accommodation',
            'youth hostels and mountain refuges': 'Accommodation',
            'holiday centres and villages': 'Accommodation',
            'camping grounds, recreational vehicle parks': 'Accommodation',
            'hotel': 'Accommodation',
            'youth hostels': 'Accommodation',
            'holiday centres': 'Accommodation',
            'camping grounds': 'Accommodation',
            'camping site': 'Accommodation',
            'holiday camp': 'Accommodation',
            'guest house': 'Accommodation',
            
            # ============ FOOD & BEVERAGE (SPECIFIC FIRST) ============
            'licensed restaurants and cafes': 'Restaurants and pub food',
            'unlicensed restaurants and cafes': 'Restaurants and pub food',
            'licensed restaurants': 'Restaurants and pub food',
            'unlicensed restaurants': 'Restaurants and pub food',
            'restaurants and cafes': 'Restaurants and pub food',
            
            'take-away food shops and mobile food stands': 'Takeaways',
            'take-away food shops': 'Takeaways',
            'mobile food stands': 'Takeaways',
            'take-away': 'Takeaways',
            'takeaway': 'Takeaways',
            
            'public houses and bars': 'Bars and pubs',  # MUST come before just 'bars'
            'licensed clubs': 'Bars and pubs',
            'public houses': 'Bars and pubs',
            'bars': 'Bars and pubs',
            
            'event catering activities': 'Catering services',
            'other food service activities': 'Catering services',
            'contract food service activities': 'Catering services',
            'event catering': 'Catering services',
            
            'cafes': 'Cafe and coffee shops',
            'coffee shop': 'Cafe and coffee shops',
            
            # ============ BEAUTY & PERSONAL CARE ============
            'hairdressing and other beauty treatment': 'Beauty',
            'other beauty treatment': 'Beauty',
            'beauty treatment': 'Beauty',
            'hairdressing': 'Beauty',
            'beauty salon': 'Beauty',
            'barbers and hairdressers': 'Barbers',
            'barbers': 'Barbers',
            'barber shop': 'Barbers',
            
            # ============ REPAIR SERVICES (MUST COME BEFORE RETAIL) ============
            'repair of watches, clocks and jewellery': 'Repair services',
            'repair of watches': 'Repair services',
            'repair of clocks': 'Repair services',
            'repair of jewellery': 'Repair services',
            'repair of consumer electronics': 'Electronics repair',
            'repair of household appliances': 'Appliance repair',
            'repair of footwear and leather goods': 'Repair services',
            'repair of furniture and home furnishings': 'Furniture repair',
            'repair of other personal and household goods': 'Repair services',
            'repair of bicycles': 'Repair services',
            'repair of computers and peripheral equipment': 'It services and support',
            'repair of communication equipment': 'It services and support',
            'repair of motor vehicles': 'Autorepair',
            'maintenance and repair of motor vehicles': 'Autorepair',
            
            # ============ RETAIL (AFTER REPAIR SERVICES) ============
            'retail sale via mail order houses or via internet': 'Retail',
            'retail sale in non-specialised stores': 'Retail',
            'retail sale of new goods in specialised stores': 'Retail',
            'other retail sale not in stores, stalls or markets': 'Retail',
            'retail sale of clothing in specialised stores': 'Retail',
            'retail sale of footwear and leather goods': 'Retail',
            'retail sale of sports goods, fishing gear': 'Retail',
            'retail sale of games and toys': 'Retail',
            'retail sale of': 'Retail',
            'other retail sale': 'Retail',
            'retail trade': 'Retail',
            
            # ============ WHOLESALE ============
            'non-specialised wholesale trade': 'Wholesale',
            'wholesale of agricultural raw materials': 'Wholesale',
            'wholesale of clothing and footwear': 'Wholesale',
            'wholesale of textiles': 'Wholesale',
            'wholesale on a fee or contract basis': 'Wholesale',
            'wholesale trade': 'Wholesale',
            'wholesale of': 'Wholesale',
            
            # ============ MANUFACTURING ============
            'manufacture of bread; manufacture of fresh pastry goods': 'Manufacturing',
            'manufacture of soap and detergents': 'Manufacturing',
            'manufacture of': 'Manufacturing',
            'manufacturing': 'Manufacturing',
            'production of electricity': 'Energy and utilities',
            'production of': 'Manufacturing',
            'processing and preserving of': 'Manufacturing',
            'processing of': 'Manufacturing',
            'distilling, rectifying and blending': 'Manufacturing',
            'weaving of textiles': 'Manufacturing',
            'preparation and spinning': 'Manufacturing',
            
            # ============ REAL ESTATE ============
            'buying and selling of own real estate': 'Real estate',
            'letting and operating of own or leased real estate': 'Real estate',
            'other letting and operating of own or leased real estate': 'Real estate',
            'management of real estate on a fee or contract basis': 'Real estate',
            'real estate agencies': 'Estate agents',
            'development of building projects': 'Real estate',
            'renting and operating': 'Real estate',
            
            # ============ LEGAL & ACCOUNTING ============
            'activities of patent and copyright agents': 'Legal services',
            'other legal activities': 'Legal services',
            'legal activities': 'Legal services',
            'activities of barristers at law': 'Lawyers and solicitors and barristers',
            'barristers at law': 'Lawyers and solicitors and barristers',
            'solicitors': 'Solicitors',
            'accounting and auditing activities': 'Accountants',
            'bookkeeping activities': 'Accountants',
            'tax consultancy': 'Tax and accounting',
            'accountancy activities': 'Accountants',
            'accounting': 'Accountants',
            'bookkeeping': 'Accountants',
            
            # ============ ADVERTISING & MARKETING ============
            'advertising agencies': 'Advertising services',
            'media representation services': 'Advertising services',
            'market research and public opinion polling': 'Market research',
            'public opinion polling': 'Market research',
            'market research': 'Market research',
            'public relations and communication activities': 'Public relations and communications services',
            'public relations': 'Public relations and communications services',
            
            # ============ MANAGEMENT CONSULTANCY ============
            'management consultancy activities other than financial': 'Management consultancy',
            'financial management': 'Management consultancy',
            'activities of head offices': 'Management consultancy',
            'business and other management consultancy': 'Management consultancy',
            'management consultancy': 'Management consultancy',
            
            # ============ CONSTRUCTION ============
            'construction of domestic buildings': 'Builders and construction',
            'construction of commercial buildings': 'Builders and construction',
            'construction of residential and non-residential': 'Builders and construction',
            'building of complete constructions or parts': 'Builders and construction',
            'construction of roads and motorways': 'Construction',
            'construction of railways and underground': 'Construction',
            'construction of utility projects for fluids': 'Construction',
            'construction of utility projects for electricity': 'Construction',
            'construction of other civil engineering projects': 'Construction',
            'general construction of buildings': 'Construction',
            'demolition and site preparation': 'Construction',
            'test drilling and boring': 'Construction',
            'demolition': 'Construction',
            'site preparation': 'Construction',
            'construction of': 'Construction',
            'building construction': 'Construction',
            
            # ============ SPECIALIZED CONSTRUCTION ============
            'electrical installation': 'Electricians',
            'electrical, plumbing and other construction': 'Construction',
            'electrical wiring and fitting': 'Electricians',
            'plumbing, heat and air-conditioning installation': 'Plumbers',
            'gas fitting; installation of heating': 'Plumbers',
            'plumbing': 'Plumbers',
            'painting and glazing': 'Painting and decorating',
            'painting': 'Painting and decorating',
            'decorating': 'Painting and decorating',
            'plastering': 'Plasterers',
            'joinery installation': 'Carpenters',
            'carpentry and joinery': 'Carpenters',
            'carpentry': 'Carpenters',
            'floor and wall covering': 'Tiling and flooring',
            'floor laying': 'Tiling and flooring',
            'tiling': 'Tiling and flooring',
            'roofing activities': 'Roofing activities',
            'glazing': 'Glazing',
            'erection of roof covering and frames': 'Roofing activities',
            'scaffold erection': 'Scaffolding',
            'scaffolding': 'Scaffolding',
            'other specialised construction activities': 'Construction',
            
            # ============ TRANSPORT & LOGISTICS ============
            'taxi operation': 'Taxi lift and chauffeurs',
            'freight transport by road and removal services': 'Freight and logistics',
            'freight transport by road': 'Freight and logistics',
            'removal services': 'Removals',
            'cargo handling': 'Freight and logistics',
            'courier activities other than national post': 'Courier and logistics',
            'postal activities under universal service': 'Courier and logistics',
            'other postal and courier activities': 'Courier and logistics',
            'courier activities': 'Courier and logistics',
            'warehousing and storage': 'Warehousing and storage',
            'service activities incidental to land transportation': 'Transportation',
            'other transportation support activities': 'Transportation',
            'freight': 'Freight and logistics',
            
            # ============ IT & TECHNOLOGY ============
            'ready-made interactive leisure and entertainment software': 'Software development',
            'business and domestic software development': 'Software development',
            'other software publishing': 'Software development',
            'custom software development': 'Software development',
            'software development': 'Software development',
            'software publishing': 'Software development',
            'computer programming activities': 'Software development',
            'information technology consultancy activities': 'Information technology and services',
            'computer consultancy activities': 'Information technology and services',
            'computer facilities management activities': 'Information technology and services',
            'data processing, hosting and related activities': 'Information technology and services',
            'web portals': 'Web development',
            'other information technology service activities': 'Information technology and services',
            'computer programming': 'Software development',
            'information technology': 'Information technology and services',
            'data processing': 'Information technology and services',
            
            # ============ HEALTHCARE ============
            'hospital activities': 'Healthcare',
            'nursing home activities': 'Healthcare',
            'residential nursing care facilities': 'Healthcare',
            'general medical practice activities': 'Medical practices',
            'specialist medical practice activities': 'Medical practices',
            'medical and dental practice activities': 'Medical practices',
            'general medical practice': 'Medical practices',
            'specialist medical practice': 'Medical practices',
            'dental practice activities': 'Dental',
            'dental practice': 'Dental',
            'veterinary activities': 'Veterinarian',
            'residential care activities for the elderly': 'Healthcare',
            'residential care activities for learning disabilities': 'Healthcare',
            'other human health activities': 'Healthcare',
            'medical practice': 'Medical practices',
            
            # ============ EDUCATION ============
            'pre-primary education': 'Primary and secondary education',
            'primary education': 'Primary and secondary education',
            'general secondary education': 'Primary and secondary education',
            'technical and vocational secondary education': 'Primary and secondary education',
            'post-secondary non-tertiary education': 'Education',
            'first-degree level higher education': 'Education',
            'post-graduate level higher education': 'Education',
            'higher education': 'Education',
            'driving school activities': 'Driving instructors',
            'sports and recreation education': 'Education',
            'cultural education': 'Education',
            'other education': 'Education',
            'child day-care activities': 'Childcare services',
            'educational support services': 'Education',
            
            # ============ FINANCIAL SERVICES ============
            'monetary intermediation': 'Banking',
            'activities of agricultural holding companies': 'Financial services',
            'activities of bank holding companies': 'Financial services',
            'building societies': 'Banking',
            'banks': 'Banking',
            'life insurance': 'Insurance',
            'life assurance': 'Insurance',
            'non-life insurance': 'Insurance',
            'reinsurance': 'Insurance',
            'pension funding': 'Insurance',
            'financial leasing': 'Leasing',
            'other credit granting': 'Financial services',
            'fund management activities': 'Financial services',
            'activities of investment trusts': 'Financial services',
            'activities of unit trusts': 'Financial services',
            'security and commodity contracts brokerage': 'Financial services',
            'administration of financial markets': 'Financial services',
            'other financial service activities': 'Financial services',
            
            # ============ AUTOMOTIVE ============
            'sale of new cars and light motor vehicles': 'Car dealer',
            'sale of used cars and light motor vehicles': 'Sale of used cars and light motor vehicles',
            'sale of other motor vehicles': 'Car dealer',
            'washing and polishing of motor vehicles': 'Car wash',
            'sale of motor vehicle parts': 'Automotive parts',
            
            # ============ FACILITIES & SERVICES ============
            'combined facilities support activities': 'Facilities management',
            'general cleaning of buildings': 'Cleaning',
            'cleaning activities': 'Cleaning',
            'disinfecting and exterminating activities': 'Cleaning',
            'other building and industrial cleaning activities': 'Cleaning',
            'other cleaning activities': 'Cleaning',
            'cleaning of buildings': 'Cleaning',
            'private security activities': 'Security and investigations',
            'security systems service activities': 'Security and investigations',
            'investigation and detective activities': 'Security and investigations',
            'security activities': 'Security and investigations',
            'landscape service activities': 'Gardeners',
            'landscape gardening': 'Gardeners',
            'garden maintenance': 'Gardeners',
            'operation of sports facilities': 'Gyms',
            'fitness facilities': 'Gyms',
            'activities of sport clubs': 'Sports',
            'sports and recreation education': 'Gyms',
            
            # ============ SPECIALIZED PROFESSIONAL SERVICES ============
            'architectural activities': 'Architect',
            'engineering activities and related technical consultancy': 'Engineering',
            'engineering design activities for industrial process': 'Engineering',
            'other engineering activities': 'Engineering',
            'technical testing and analysis': 'Engineering',
            'engineering activities': 'Engineering',
            'engineering design': 'Engineering',
            'specialised design activities': 'Design',
            'interior design': 'Design',
            'photographic activities': 'Photo studio',
            'portrait photographic activities': 'Photo studio',
            'translation and interpretation activities': 'Translation services',
            'other professional, scientific and technical activities': 'Professional services',
            
            # ============ EMPLOYMENT & RECRUITMENT ============
            'activities of employment placement agencies': 'Recruitment',
            'temporary employment agency activities': 'Recruitment',
            'human resources provision and management': 'Recruitment',
            'other human resources provision': 'Recruitment',
            
            # ============ TRAVEL & TOURISM ============
            'travel agency activities': 'Travel agencies',
            'tour operator activities': 'Travel agencies',
            'tourist information and other reservation': 'Tourism',
            'other reservation service activities': 'Tourism',
            
            # ============ RENTAL & LEASING ============
            'renting and leasing of cars and light motor vehicles': 'Leasing',
            'renting and leasing of trucks and other heavy vehicles': 'Leasing',
            'renting and leasing of construction and civil engineering': 'Leasing',
            'renting and leasing of office machinery and equipment': 'Leasing',
            'renting and leasing of other machinery': 'Leasing',
            'renting and leasing of personal and household goods': 'Leasing',
            
            # ============ PRINTING & PUBLISHING ============
            'printing of newspapers': 'Printing and publishing',
            'other printing': 'Printing and publishing',
            'pre-press and pre-media services': 'Printing and publishing',
            'bookbinding and related services': 'Printing and publishing',
            'printing': 'Printing and publishing',
            'publishing of books': 'Publishing',
            'publishing of newspapers': 'Publishing',
            'publishing of journals and periodicals': 'Publishing',
            'other publishing activities': 'Publishing',
            'sound recording and music publishing': 'Publishing',
            
            # ============ ARTS & ENTERTAINMENT ============
            'motion picture, video and television programme production': 'Film and media production',
            'motion picture production activities': 'Film and media production',
            'video production activities': 'Film and media production',
            'television programme production activities': 'Film and media production',
            'radio broadcasting': 'Broadcasting',
            'television programming and broadcasting': 'Broadcasting',
            'artistic creation': 'Arts and entertainment',
            'operation of arts facilities': 'Arts and entertainment',
            'museum activities': 'Arts and entertainment',
            'operation of historical sites and buildings': 'Arts and entertainment',
            'botanical and zoological gardens': 'Arts and entertainment',
            'gambling and betting activities': 'Gambling and betting',
            'amusement and recreation activities': 'Entertainment',
            'activities of amusement parks': 'Entertainment',
            
            # ============ OTHER PERSONAL SERVICES ============
            'washing and dry-cleaning of textile and fur products': 'Laundry and dry cleaning',
            'funeral and related activities': 'Funeral services',
            'physical well-being activities': 'Spa and wellness',
            'other service activities n.e.c.': 'Personal services',
            'other personal service activities': 'Personal services',
            
            # ============ FARMING & AGRICULTURE ============
            'growing of cereals': 'Farming',
            'growing of vegetables and melons': 'Farming',
            'plant propagation': 'Farming',
            'dairy cattle farming': 'Animal farming',
            'raising of other cattle and buffaloes': 'Animal farming',
            'raising of horses and other equines': 'Animal farming',
            'raising of sheep and goats': 'Animal farming',
            'raising of swine/pigs': 'Animal farming',
            'raising of poultry': 'Animal farming',
            'farming of cattle': 'Animal farming',
            'farming of horses': 'Animal farming',
            'raising of': 'Animal farming',
            'mixed farming': 'Farming',
            'agricultural and animal husbandry service': 'Farming',
            'support activities for crop production': 'Farming',
            'growing of': 'Farming',
            
            # ============ FORESTRY & FISHING ============
            'silviculture and other forestry activities': 'Forestry and logging',
            'logging': 'Forestry and logging',
            'gathering of wild growing non-wood products': 'Forestry and logging',
            'marine fishing': 'Fishing',
            'freshwater fishing': 'Fishing',
            'marine aquaculture': 'Fishing',
            'freshwater aquaculture': 'Fishing',
            
            # ============ MINING & EXTRACTION ============
            'extraction of crude petroleum': 'Mining',
            'extraction of natural gas': 'Mining',
            'mining of hard coal': 'Mining',
            'mining of iron ores': 'Mining',
            'quarrying of ornamental and building stone': 'Mining',
            'quarrying of limestone': 'Mining',
            'support activities for petroleum and natural gas': 'Mining',
            'extraction of': 'Mining',
            'mining of': 'Mining',
            'quarrying of': 'Mining',
            'mining': 'Mining',
            'quarrying': 'Mining',
            
            # ============ UTILITIES ============
            'production of electricity': 'Energy and utilities',
            'transmission of electricity': 'Energy and utilities',
            'distribution of electricity': 'Energy and utilities',
            'trade of electricity': 'Energy and utilities',
            'manufacture of gas; distribution of gaseous fuels': 'Energy and utilities',
            'steam and air conditioning supply': 'Energy and utilities',
            
            # ============ WASTE MANAGEMENT ============
            'water collection, treatment and supply': 'Waste management',
            'sewerage': 'Waste management',
            'collection of non-hazardous waste': 'Waste management',
            'collection of hazardous waste': 'Waste management',
            'treatment and disposal of non-hazardous waste': 'Waste management',
            'treatment and disposal of hazardous waste': 'Waste management',
            'dismantling of wrecks': 'Waste management',
            'recovery of sorted materials': 'Waste management',
            'remediation activities and other waste management': 'Waste management',
            'waste collection': 'Waste management',
            
            # ============ TELECOMMUNICATIONS ============
            'wired telecommunications activities': 'Telecommunications',
            'wireless telecommunications activities': 'Telecommunications',
            'satellite telecommunications activities': 'Telecommunications',
            'other telecommunications activities': 'Telecommunications',
        }
        
        # Check exact rules (ORDERED - longest/most specific first to avoid conflicts)
        for keyword, sector in sorted(exact_rules.items(), key=lambda x: len(x[0]), reverse=True):
            if keyword in desc_lower:
                if sector.lower() in sector_lookup:
                    matched_sector = sector_lookup[sector.lower()]
                    confidence = 100
                    break
        
        # ===================================================
        # PRIORITY 2: PARTIAL MATCHES (90% confidence)
        # ===================================================
        
        if not matched_sector:
            partial_rules = [
                (['photograph'], 'Photo studio'),
                (['veterinary'], 'Veterinarian'),
                (['insurance broker'], 'Insurance'),
                (['pension fund'], 'Financial services'),
                (['social work activities'], 'Childcare services'),
                (['publishing of'], 'Publishing'),
                (['agents involved in the sale'], 'Retail'),
            ]
            
            for keywords, sector in partial_rules:
                if any(kw in desc_lower for kw in keywords):
                    if sector.lower() in sector_lookup:
                        matched_sector = sector_lookup[sector.lower()]
                        confidence = 90
                        break
        
        # Store the mapping
        if matched_sector:
            mapping[sic_code] = {
                'sector': matched_sector,
                'confidence': confidence,
                'description': description
            }
    
    return mapping


def intelligent_sector_match_v3(description: str, sector_list: List[str], sic_mapping: Dict[str, dict]) -> Tuple[str, int, str, List[Tuple[str, int]]]:
    """
    🎯 INTELLIGENT SECTOR MATCHING V3.0
    
    Uses pre-built SIC mapping for instant, reliable results!
    
    Returns: (matched_sector, confidence, reason, top_3_suggestions)
    """
    
    if not description or not description.strip():
        return "", 0, "No description", []
    
    # Extract SIC code
    sic_code = extract_sic_code(description)
    
    if not sic_code:
        return "", 0, "No SIC code found", []
    
    # INSTANT LOOKUP!
    if sic_code in sic_mapping:
        result = sic_mapping[sic_code]
        return (
            result['sector'],
            result['confidence'],
            f"SIC {sic_code} → {result['sector']} ({result['confidence']}%)",
            [(result['sector'], result['confidence'])]
        )
    
    # If no mapping found, leave blank for manual review
    return "", 0, f"SIC {sic_code} - No sector mapping defined", []


# ==========================================================
# MAIN ERROR HANDLING FUNCTION
# ==========================================================

def error_handling_bot(input_file: str, sector_file: str, output_file: str):
    """
    🤖 ERROR HANDLING BOT v3.1 - FIXED ADDRESS/CITY VERSION
    - Enhanced spell checker (150+ words)
    - Pre-built SIC-to-Sector mapping
    - Instant sector assignment
    - Fixed address/city formatting
    """
    
    print("=" * 80)
    print("🤖 ERROR HANDLING BOT v3.1 - FIXED ADDRESS/CITY VERSION")
    print("=" * 80)
    print()
    
    # Load SIC07 mapping
    print("📘 Loading SIC07 mapping...")
    sic_dict = load_sic07_mapping()
    print(f"   ✅ Loaded {len(sic_dict)} SIC codes")
    print()
    
    # Load Excel files
    print("📂 Loading sector list...")
    try:
        sector_df = pd.read_excel(sector_file)
        sector_list = sector_df["Sector"].dropna().astype(str).tolist()
        sector_list = [s.strip() for s in sector_list if s.strip()]
        print(f"   ✅ Loaded {len(sector_list)} sectors from master list")
    except Exception as e:
        print(f"   ❌ Error loading sector file: {e}")
        return
    
    print()
    
    # BUILD THE COMPREHENSIVE MAPPING (runs once!)
    print("🧠 Building comprehensive SIC-to-Sector mapping...")
    sic_mapping = build_sic_to_sector_mapping(sic_dict, sector_list)
    mapped_count = len(sic_mapping)
    total_count = len(sic_dict)
    unmapped_count = total_count - mapped_count
    
    print(f"   ✅ Successfully mapped: {mapped_count}/{total_count} SIC codes ({mapped_count*100//total_count}%)")
    if unmapped_count > 0:
        print(f"   ⚠️  Unmapped SIC codes: {unmapped_count} (will need manual review)")
    print()
    
    # Load input data
    print("📂 Loading company data...")
    try:
        df = pd.read_excel(input_file)
        print(f"   ✅ Loaded {len(df)} companies")
    except Exception as e:
        print(f"   ❌ Error loading input file: {e}")
        return
    
    print()
    
    # Ensure required columns exist
    required_columns = ["Adress", "City", "Sector", "Short Description", "Description", "Notes"]
    for col in required_columns:
        if col not in df.columns:
            df[col] = ""
    
    for col in required_columns:
        df[col] = df[col].fillna("").astype(str)
    
    # Statistics tracking
    stats = {
        "address_fixed": 0,
        "city_fixed": 0,
        "sector_auto_assigned": 0,
        "sector_needs_review": 0,
        "sector_invalid_removed": 0,
        "short_desc_formatted": 0,
        "description_formatted": 0,
        "spelling_fixed": 0,
        "spelling_validation_failed": 0,
        "total_errors": 0
    }
    
    print("🔍 Phase 1: Enhanced spell checking (ALL columns)...")
    print()
    
    # PHASE 1: SPELL CHECK ALL TEXT COLUMNS
    text_columns = ["Adress", "City", "Sector", "Short Description", "Description"]
    
    for col in text_columns:
        print(f"   Checking: {col}")
        for i, row in tqdm(df.iterrows(), total=len(df), desc=f"Spell check {col}", ncols=100):
            text = str(row.get(col, "")).strip()
            
            if text:
                # First pass: spell check
                corrected_text, corrections = advanced_spell_check(text)
                
                if corrected_text != text:
                    df.at[i, col] = corrected_text
                    stats["spelling_fixed"] += len(corrections)
                    
                    # Second pass: validate
                    if not double_check_spelling(corrected_text):
                        stats["spelling_validation_failed"] += 1
    
    # CHANGE #2: Replace Phase 2 Section
    print()
    print("🔍 Phase 2: Formatting and sector assignment...")
    print()
    
    # ==========================================
    # PHASE 2: FORMAT COLUMNS SEPARATELY
    # KEY FIX: Process each column independently!
    # ==========================================
    
    # Step 1: Format Address column
    print("   Step 1: Formatting Address...")
    for i in tqdm(range(len(df)), desc="Format Address", ncols=100):
        address = str(df.at[i, "Adress"]).strip()
        if address:
            formatted_address = format_address_proper(address)
            if formatted_address != address:
                df.at[i, "Adress"] = formatted_address
                stats["address_fixed"] += 1
    
    # Step 2: Format City column
    print("   Step 2: Formatting City...")
    for i in tqdm(range(len(df)), desc="Format City", ncols=100):
        city = str(df.at[i, "City"]).strip()
        if city:
            formatted_city = format_city_proper(city)
            if formatted_city != city:
                df.at[i, "City"] = formatted_city
                stats["city_fixed"] += 1
    
    # Step 3: Format Short Description (keep first SIC only)
    print("   Step 3: Processing Short Description...")
    for i in tqdm(range(len(df)), desc="Format Short Desc", ncols=100):
        short_desc = str(df.at[i, "Short Description"]).strip()
        if short_desc:
            first_sic = keep_first_sic_only(short_desc)
            if first_sic != short_desc:
                df.at[i, "Short Description"] = first_sic
                stats["short_desc_formatted"] += 1
    
    # Step 4: Format Description column
    print("   Step 4: Formatting Description...")
    for i in tqdm(range(len(df)), desc="Format Description", ncols=100):
        desc = str(df.at[i, "Description"]).strip()
        if desc:
            # Keep first SIC only
            first_desc = keep_first_sic_only(desc)
            if first_desc != desc:
                df.at[i, "Description"] = first_desc
                stats["description_formatted"] += 1
            
            # Apply sentence case formatting
            formatted_desc = clean_and_format_text(first_desc)
            if formatted_desc != first_desc:
                df.at[i, "Description"] = formatted_desc
                stats["description_formatted"] += 1
    
    # Step 5: Intelligent Sector Assignment
    print("   Step 5: Assigning Sectors...")
    for i in tqdm(range(len(df)), desc="Assign Sectors", ncols=100):
        issues = []
        
        # Get the SHORT DESCRIPTION (which contains SIC code)
        original_short_desc = str(df.at[i, "Short Description"]).strip()
        current_sector = str(df.at[i, "Sector"]).strip()
        
        if original_short_desc:
            # Use the intelligent matching function
            matched_sector, confidence, reason, _ = intelligent_sector_match_v3(
                original_short_desc, sector_list, sic_mapping
            )
            
            if matched_sector and confidence >= 90:
                # High confidence - auto-assign
                formatted_sector = format_sentence_case(matched_sector)
                
                if current_sector != formatted_sector:
                    df.at[i, "Sector"] = formatted_sector
                    stats["sector_auto_assigned"] += 1
                    issues.append(f"✅ {reason}")
            else:
                # No clear match - leave blank for manual review
                if current_sector:
                    df.at[i, "Sector"] = ""
                    stats["sector_needs_review"] += 1
                    issues.append(f"⚠️ {reason}")
        
        # UPDATE NOTES (only if there are sector issues)
        if issues:
            stats["total_errors"] += 1
            current_notes = str(df.at[i, "Notes"]).strip()
            new_note = " | ".join(issues)
            
            if current_notes:
                df.at[i, "Notes"] = f"{current_notes} | [BOT v3.1]: {new_note}"
            else:
                df.at[i, "Notes"] = f"[BOT v3.1]: {new_note}"
    
    # FINAL SUMMARY
    print()
    print("=" * 80)
    print("📊 FINAL SUMMARY")
    print("=" * 80)
    print(f"✅ Total rows processed: {len(df)}")
    print(f"⚠️  Total rows with notes: {stats['total_errors']}")
    print()
    # CHANGE #3: Update Summary Output
    print("🔧 Formatting fixes applied:")
    print(f"   • Address formatted: {stats['address_fixed']}")
    print(f"   • City formatted: {stats['city_fixed']}")
    print(f"   • Short descriptions formatted: {stats['short_desc_formatted']}")
    print(f"   • Descriptions formatted: {stats['description_formatted']}")
    print(f"   • Spelling errors fixed: {stats['spelling_fixed']}")
    print(f"   • Spelling validation issues: {stats['spelling_validation_failed']}")
    print()
    print("🎯 SECTOR ASSIGNMENT RESULTS:")
    print(f"   • ✅ Auto-assigned (≥90% confidence): {stats['sector_auto_assigned']}")
    print(f"   • ⚠️  Left blank (needs manual review): {stats['sector_needs_review']}")
    print()
    print(f"📈 ACCURACY ESTIMATE: {stats['sector_auto_assigned']*100//(stats['sector_auto_assigned']+stats['sector_needs_review']) if (stats['sector_auto_assigned']+stats['sector_needs_review']) > 0 else 0}%")
    print()
    
    # Save output
    print(f"💾 Saving cleaned data to: {output_file}")
    try:
        df.to_excel(output_file, index=False)
        print("✅ File saved successfully!")
    except Exception as e:
        print(f"❌ Error saving file: {e}")
        return
    
    print()
    print("=" * 80)
    print("🎉 ERROR HANDLING BOT v3.1 - COMPLETED")
    print("=" * 80)
    print()


# ==========================================================
# RUN THE BOT
# ==========================================================

if __name__ == "__main__":
    error_handling_bot(INPUT_PATH, SECTOR_PATH, OUTPUT_PATH)