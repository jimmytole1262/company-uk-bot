# ==========================================================
# FILE PATHS
# ==========================================================
INPUT_FILE = r"C:\Users\Admin\Desktop\COMPANIES\migit_final_cleaned.xlsx"
OUTPUT_FILE = r"C:\Users\Admin\Desktop\COMPANIES\migit_final_cleaned.xlsx"
LOG_FILE = r"C:\Users\Admin\Desktop\COMPANIES\logs\contact_scraper.log"
BACKUP_FILE = r"C:\Users\Admin\Desktop\COMPANIES\backups\migit_before_contacts.xlsx"

# ==========================================================
# ENDOLE API CREDENTIALS
# ==========================================================
ENDOLE_APP_ID = "22940"
ENDOLE_APP_KEY = "KnN3IkfuRnzlpfuHz6TiSdHQbq1c71xY"

# ==========================================================
# PROXY SETTINGS
# ==========================================================
PROXIES = [
    # Add your proxies here when ready
    # Format examples:
    # "http://123.45.67.89:8080",
    # "http://username:password@proxy.com:8080",
    # "socks5://proxy.com:1080",
]

# ADD THIS LINE - Alias for main.py compatibility
PROXY_LIST = PROXIES  # ← NEW LINE ADDED

# ==========================================================
# SCRAPING SETTINGS
# ==========================================================
DELAY_BETWEEN_REQUESTS = 3.0
JITTER = 1.0
MAX_RETRIES = 2
REQUEST_TIMEOUT = 10000

# ADD THESE LINES - Missing settings for main.py
BATCH_SIZE = 10  # ← NEW LINE ADDED
RATE_LIMIT_DELAY = 5  # ← NEW LINE ADDED

# Browser Settings
HEADLESS = True
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# ==========================================================
# SPREADSHEET RULES - STRICT ENFORCEMENT
# ==========================================================
# ❌ DO NOT ADD COLUMNS
# ❌ DO NOT DELETE COLUMNS  
# ❌ DO NOT RENAME COLUMNS
# ❌ DO NOT MOVE COLUMNS
# ❌ DO NOT CHANGE SECTORS
# ✅ ONLY: Add missing info, correct wrong info

# EXACT column names from your Excel (DO NOT CHANGE)
COLUMN_MAPPING = {
    'business_name': 'Business Name',
    'address': 'Adress',  # Keep your spelling
    'city': 'City',
    'zip_code': 'Zip Code',
    'website': 'Website',
    'email': 'Email',
    'telephone': 'Telephone',
    'facebook': 'Compnay Facebook',
    'linkedin': 'LinkedIn',
    'instagram': 'Instagram',
    'youtube': 'Youtube',
    # 'twitter': 'Twitter',  # ✅ REMOVED - Column doesn't exist in Excel
    'company_status': 'Company Status',
    'notes': 'Notes',
    'sector': 'Sector',
    'short_description': 'Short Description',
    'description': 'Description'
}

# Columns this bot is ALLOWED to update (ONLY these)
COLUMNS_TO_UPDATE = [
    'Website',
    'Email',
    'Telephone',
    'Compnay Facebook',
    'LinkedIn',
    'Instagram',
    'Youtube'
    # ✅ REMOVED 'Twitter' - Column doesn't exist in Excel
]

# Columns to NEVER touch
PROTECTED_COLUMNS = [
    'Business Name',
    'Adress',
    'City',
    'Zip Code',
    'Company Status',
    'Sector',  # NEVER change sectors
    'Short Description',
    'Description',
    'Date',
    'Premium Listing',
    'Short Desciption',
    'Researcher',
    'Row Fixed',
    'QA Status',
    'QA Date',
    'Data Cleaner S'
]

# ==========================================================
# PROCESSING RULES
# ==========================================================
PROCESS_IF_ACTIVE = True  # Only process Active companies
PROCESS_IF_MISSING_CONTACTS = True  # Only if contacts missing
SKIP_IF_ALL_FILLED = True  # Skip if all contacts exist
SKIP_OUT_OF_LOCATION = True  # Skip "Company out of location creterea"

# Social Media Domains
SOCIAL_MEDIA_DOMAINS = {
    'facebook': ['facebook.com', 'fb.com'],
    'linkedin': ['linkedin.com'],
    'instagram': ['instagram.com'],
    'twitter': ['twitter.com', 'x.com'],
    'youtube': ['youtube.com', 'youtu.be']
}

# ==========================================================
# BLANK FIELD RULES - STRICT
# ==========================================================
# ❌ DO NOT add: "N/A", "None", "-", "Unknown", spaces
# ✅ Leave empty string "" if data not found
BLANK_VALUE = ""  # Use this for all missing data
NO_GUESSING = True  # Never guess or fabricate data

# ==========================================================
# AUTOSAVE SETTINGS
# ==========================================================
AUTOSAVE_INTERVAL = 20
AUTOSAVE_PATH = r"C:\Users\Admin\Desktop\COMPANIES\backups"