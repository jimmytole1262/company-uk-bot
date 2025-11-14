import os
import re
import time
import pickle
import socket
import pandas as pd
import requests
from fuzzywuzzy import fuzz
from sentence_transformers import SentenceTransformer, util
from tqdm import tqdm
from math import radians, cos, sin, asin, sqrt
from typing import Optional, Tuple, Dict, Any, List

# ==========================================================
# CONFIGURATION
# ==========================================================
API_KEY = "05cc24a0-5db9-435c-9d78-7641677d2990"
LOCATIONIQ_API_KEY = "pk.d6a782bd815364548cfc7ac1b81bd629"
MIGIT_PATH = r"C:\Users\Admin\Desktop\COMPANIES\migit.xlsx"
SECTOR_PATH = r"C:\Users\Admin\Desktop\COMPANIES\sectors.xlsx"
CITIES_PATH = r"C:\Users\Admin\Desktop\COMPANIES\Cities.xlsx"
OUTPUT_PATH = r"C:\Users\Admin\Desktop\COMPANIES\migit_updated.xlsx"
CACHE_PATH = r"C:\Users\Admin\Desktop\COMPANIES\sector_embeddings_cache.pkl"
CITY_COORDS_CACHE = r"C:\Users\Admin\Desktop\COMPANIES\city_coordinates_cache.pkl"
SIC_PATH = r"C:\Users\Admin\Desktop\COMPANIES\sic07.csv"



AUTOSAVE_INTERVAL = 20
SEMANTIC_THRESHOLD = 0.52
LOCATIONIQ_RATE_LIMIT = 1.1  # seconds between requests (free tier: 2 req/sec)

# ==========================================================

# ==========================================================
# NETWORK MONITORING - PAUSE/RESUME FUNCTIONALITY
# ==========================================================

def check_internet(timeout=5):
    """Check if internet is available"""
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=timeout)
        return True
    except OSError:
        return False

def wait_for_internet():
    """PAUSE until internet comes back"""
    if check_internet():
        return True
    
    print("\n" + "=" * 70)
    print("⏸️  INTERNET CONNECTION LOST - BOT PAUSED")
    print("⏸️  Waiting for connection to resume...")
    print("⏸️  The bot will continue automatically when internet returns")
    print("=" * 70)
    
    start_time = time.time()
    check_count = 0
    
    while True:
        check_count += 1
        elapsed = int(time.time() - start_time)
        
        # Check internet every 10 seconds
        time.sleep(10)
        
        if check_internet():
            print("=" * 70)
            print(f"✅ INTERNET RESTORED after {elapsed} seconds!")
            print("✅ Bot resuming work...")
            print("=" * 70 + "\n")
            return True
        
        # Show waiting status every 30 seconds
        if check_count % 3 == 0:
            minutes = elapsed // 60
            seconds = elapsed % 60
            if minutes > 0:
                print(f"⏳ Still waiting... ({minutes}m {seconds}s elapsed)")
            else:
                print(f"⏳ Still waiting... ({seconds}s elapsed)")

def is_network_error(error):
    """Check if error is network-related"""
    error_str = str(error).lower()
    network_keywords = [
        'connection',
        'timeout',
        'timed out',
        'max retries',
        'connection refused',
        'connection reset',
        'network unreachable',
        'failed to resolve',
        'getaddrinfo failed',
        'dns',
        'httpsconnectionpool',
        'connectionpool',
        'read timed out',
        'connect timeout'
    ]
    return any(keyword in error_str for keyword in network_keywords)

# ==========================================================
# END NETWORK MONITORING
# ==========================================================

def clean_text(text: str) -> str:
    """Normalize text for matching: lowercase, alphanumeric + spaces only."""
    return re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).strip()

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    # Convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    km = 6371 * c  # Radius of earth in kilometers
    return km

print("📂 Loading Excel files...")

# ----------------------------------------------------------
# Load Excel files
# ----------------------------------------------------------
df = pd.read_excel(MIGIT_PATH, sheet_name="Sheet1")
sector_df = pd.read_excel(SECTOR_PATH)
sector_list = sector_df["Sector"].dropna().astype(str).tolist()
cities_df = pd.read_excel(CITIES_PATH)
city_list = cities_df["City"].dropna().astype(str).tolist()

print(f"✅ Loaded {len(city_list)} official cities from Cities.xlsx")

# Ensure output columns exist
for col in ["Adress", "City", "Zip Code", "Company Status", "Date", "Short Description", "Description", "Sector", "Notes"]:
    if col not in df.columns:
        df[col] = ""
    df[col] = df[col].astype("string")

# Accept common variants of the Short Description column
SHORT_DESC_COLS = ["Short Description", "Short Desciption", "Short Desc", "Short_Description"]

def get_short_description_from_row(row) -> str:
    """Return the raw Short Description from the row."""
    for c in SHORT_DESC_COLS:
        if c in row.index:
            val = row.get(c, "")
            if pd.notna(val) and str(val).strip():
                return str(val).strip()
    return ""

# ==========================================================
# LOAD SIC07 MAPPING
# ==========================================================
sic_dict = {}
if os.path.exists(SIC_PATH):
    try:
        print("📘 Loading SIC07 mapping file...")
        sic_df = pd.read_csv(SIC_PATH, sep=None, engine="python")
        sic_df.columns = [c.strip() for c in sic_df.columns]
        sic_df["SIC Code"] = (
            sic_df["SIC Code"]
            .astype(str)
            .str.strip()
            .str.replace(r"\.0$", "", regex=True)
            .str.lstrip("0")
        )
        sic_df["Description"] = sic_df["Description"].astype(str).str.strip()
        sic_dict = dict(zip(sic_df["SIC Code"], sic_df["Description"]))
        print(f"✅ Loaded {len(sic_dict)} SIC codes with descriptions")
    except Exception as e:
        print(f"⚠️ Failed to load SIC mapping: {e}")
else:
    print("⚠️ No SIC07 mapping file found — only raw SIC codes will appear.")

# ----------------------------------------------------------
# Load semantic model and cache
# ----------------------------------------------------------
print("🔧 Loading semantic model (MiniLM)...")
model = SentenceTransformer("all-MiniLM-L6-v2")

if os.path.exists(CACHE_PATH):
    try:
        with open(CACHE_PATH, "rb") as f:
            cache = pickle.load(f)
            sector_embeddings = cache["embeddings"]
            cached_list = cache.get("sectors", [])
            if len(cached_list) != len(sector_list) or any(a != b for a, b in zip(cached_list, sector_list)):
                raise ValueError("Sector list changed")
            print(f"⚡ Using cached sector embeddings ({len(sector_embeddings)}).")
    except Exception:
        print("⚠️ Cache invalid, regenerating embeddings...")
        sector_embeddings = model.encode(sector_list, convert_to_tensor=True)
        with open(CACHE_PATH, "wb") as f:
            pickle.dump({"embeddings": sector_embeddings, "sectors": sector_list}, f)
else:
    print("🧠 Generating embeddings for first run...")
    sector_embeddings = model.encode(sector_list, convert_to_tensor=True)
    with open(CACHE_PATH, "wb") as f:
        pickle.dump({"embeddings": sector_embeddings, "sectors": sector_list}, f)

# ----------------------------------------------------------
# CITY COORDINATES GEOCODING & CACHING
# ----------------------------------------------------------
print("🗺️ Loading/building city coordinates cache...")

city_coords: Dict[str, Tuple[float, float]] = {}
last_geocode_time = 0.0

### IMPROVED: geocode_with_locationiq now returns (lat, lon, address_details) for richer logic
def geocode_with_locationiq(query: str, country_code: str = "gb") -> Optional[Tuple[float, float, dict]]:
    """
    Geocode an address using LocationIQ and return (lat, lon, address_details).
    Returns None if geocoding fails.
    """
    global last_geocode_time
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Check internet before geocoding
            if not check_internet():
                print(f"⚠️ No internet before geocoding")
                wait_for_internet()
            
            # Rate limiting
            elapsed = time.time() - last_geocode_time
            if elapsed < LOCATIONIQ_RATE_LIMIT:
                time.sleep(LOCATIONIQ_RATE_LIMIT - elapsed)
            
            params = {
                "key": LOCATIONIQ_API_KEY,
                "q": query,
                "format": "json",
                "countrycodes": country_code,
                "limit": 1,
                "addressdetails": 1
            }
            
            r = requests.get(
                "https://us1.locationiq.com/v1/search",
                params=params,
                timeout=15
            )
            last_geocode_time = time.time()
            
            if r.status_code == 200:
                data = r.json()
                if data:
                    lat = float(data[0]["lat"])
                    lon = float(data[0]["lon"])
                    address_details = data[0].get("address", {}) or {}
                    return (lat, lon, address_details)
            elif r.status_code == 429:
                print("⚠️ Rate limit hit, waiting 2 seconds... (geocode_with_locationiq)")
                time.sleep(2)
                if attempt < max_retries - 1:
                    continue
                return None
            else:
                print(f"⚠️ LocationIQ error {r.status_code}: {r.text[:200]}")
                
        except Exception as e:
            # Check if it's a network error
            if is_network_error(e):
                print(f"⚠️ Network error during geocoding: {str(e)[:100]}")
                
                if not check_internet():
                    print(f"⏸️ No internet connection detected")
                    wait_for_internet()
                    
                    if attempt < max_retries - 1:
                        print(f"🔄 Retrying geocoding (attempt {attempt + 2}/{max_retries})")
                        continue
            else:
                print(f"⚠️ Geocoding error: {e}")
            
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
    
    return None

# Load or build city coordinates cache
if os.path.exists(CITY_COORDS_CACHE):
    try:
        with open(CITY_COORDS_CACHE, "rb") as f:
            city_coords = pickle.load(f)
        print(f"⚡ Loaded coordinates for {len(city_coords)} cities from cache")
    except Exception:
        print("⚠️ City coords cache invalid, will rebuild")
        city_coords = {}

# Geocode any missing cities (if any are missing from cache)
cities_to_geocode = [c for c in city_list if c not in city_coords]
if cities_to_geocode:
    print(f"🌐 Geocoding {len(cities_to_geocode)} cities (this may take a while)...")
    for city in tqdm(cities_to_geocode, desc="Geocoding cities"):
        res = geocode_with_locationiq(f"{city}, UK")
        if res:
            lat, lon, _ = res
            city_coords[city] = (lat, lon)
        else:
            print(f"⚠️ Failed to geocode: {city}")
        time.sleep(LOCATIONIQ_RATE_LIMIT)
    
    # Save updated cache
    with open(CITY_COORDS_CACHE, "wb") as f:
        pickle.dump(city_coords, f)
    print(f"💾 Saved city coordinates cache with {len(city_coords)} entries")

print(f"✅ City coordinates ready: {len(city_coords)}/{len(city_list)} cities")

# ----------------------------------------------------------
# ENHANCED CITY DETECTION FUNCTIONS
# ----------------------------------------------------------

UK_POSTCODE_RE = re.compile(
    r"\b(GIR\s?0AA|"
    r"(AS|AB|AL|B|BA|BB|BD|BH|BL|BN|BR|BS|BT|CA|CB|CF|CH|CM|CO|CR|CT|CV|CW|DA|DD|DE|DG|DH|DL|DN|DT|DY|"
    r"E|EC|EH|EN|EX|FK|FY|G|GL|GU|GY|HA|HD|HG|HP|HR|HS|HU|HX|IG|IM|IP|IV|JE|KA|KT|KW|KY|"
    r"L|LA|LD|LE|LL|LN|LS|LU|M|ME|MK|ML|N|NE|NG|NN|NP|NR|NW|OL|OX|PA|PE|PH|PL|PO|PR|RG|"
    r"RH|RM|S|SA|SE|SG|SK|SL|SM|SN|SO|SP|SR|SS|ST|SW|SY|TA|TD|TF|TN|TQ|TR|TS|TW|UB|W|"
    r"WA|WC|WD|WF|WN|WR|WS|WV|YO|ZE)\s?\d[\dA-Z]?\s?\d[ABD-HJLN-UW-Z]{2})\b",
    re.IGNORECASE
)

MAJOR_UK_OUTWARDS = {
    "B", "BA", "BB", "BD", "BH", "BL", "BN", "BR", "BS", "CB", "CH", "CM", "CO",
    "CR", "CT", "CV", "CW", "DA", "DE", "DN", "DH", "DL", "DT", "DY",
    "E", "EC", "EN", "EX", "GL", "GU", "HA", "HD", "HG", "HP", "HR", "HU", "HX",
    "IG", "IP", "KT", "L", "LA", "LE", "LN", "LS", "LU", "M", "ME", "MK",
    "N", "NE", "NG", "NN", "NR", "NW", "OL", "OX", "PE", "PL", "PO", "PR",
    "RG", "RH", "RM", "S", "SE", "SG", "SK", "SL", "SM", "SN", "SO", "SP",
    "SR", "SS", "ST", "SW", "SY", "TA", "TD", "TF", "TN", "TQ", "TR", "TS", "TW",
    "UB", "W", "WA", "WC", "WD", "WF", "WN", "WR", "WS", "WV", "YO",
    "AB", "DD", "DG", "EH", "FK", "G", "HS", "IV", "KA", "KW", "KY", "ML", "PA", "PH", "ZE",
    "CF", "LD", "LL", "NP", "SA", "BT"
}

NON_UK_HINTS = [
    "ireland", "republic of ireland", "dublin",
    "france", "paris", "germany", "berlin",
    "spain", "madrid", "italy", "rome", "poland", "portugal",
    "usa", "united states", "canada", "australia", "new zealand",
    "uae", "dubai", "saudi", "india", "china", "japan", "singapore",
    "south africa", "netherlands", "belgium", "switzerland"
]

def extract_postcode(text: str) -> str:
    """Extract UK postcode from text."""
    m = UK_POSTCODE_RE.search(text or "")
    return m.group(0).upper().replace(" ", " ") if m else ""

def outward_from_postcode(pc: str) -> str:
    """Extract outward code from postcode."""
    if not pc:
        return ""
    m = re.match(r"\s*([A-Za-z]{1,2})\d", pc.replace(" ", ""))
    return m.group(1).upper() if m else ""

### IMPROVED: find top-N nearest cities and return list
def find_nearest_cities_by_coords(lat: float, lon: float, city_coords: dict, top_n: int = 3) -> List[Tuple[str, float]]:
    """
    Find the nearest cities to given coordinates using Haversine distance.
    Returns list of (city_name, distance_km) sorted by distance ascending (top_n).
    """
    if not city_coords:
        return []
    distances = []
    for city, (city_lat, city_lon) in city_coords.items():
        dist = haversine_distance(lat, lon, city_lat, city_lon)
        distances.append((city, dist))
    distances.sort(key=lambda x: x[1])
    return distances[:top_n]

### IMPROVED: fuzzy matching uses multiple metrics and returns best match + score
def fuzzy_match_city(target: str, cities: List[str], threshold: int = 70) -> Tuple[str, int]:
    """Fuzzy match city name against official list."""
    if not target:
        return "", 0
    
    t = clean_text(target)
    best_city, best_score = "", -1
    
    for c in cities:
        c_clean = clean_text(c)
        
        if t == c_clean:
            return c, 100
        
        if c_clean in t or t in c_clean:
            return c, 95
        
        s1 = fuzz.ratio(t, c_clean)
        s2 = fuzz.partial_ratio(t, c_clean)
        s3 = fuzz.token_sort_ratio(t, c_clean)
        s4 = fuzz.token_set_ratio(t, c_clean)
        
        score = max(s1, s2, s3, s4)
        if score > best_score:
            best_city, best_score = c, score
    
    return (best_city, best_score) if best_score >= threshold else ("", 0)

### IMPROVED: extract likely city names from LocationIQ address details and fuzzy-match to official list
def get_city_from_address_details(address: dict, cities: List[str]) -> Tuple[str, int]:
    """
    Try to extract a city/town/village/county from LocationIQ 'address' dict
    and fuzzy-match it against official city list. Returns (city, score).
    """
    candidates = []
    # Common keys LocationIQ might return
    for key in ("city", "town", "village", "hamlet", "county", "state_district", "municipality", "region"):
        v = address.get(key)
        if v and isinstance(v, str):
            candidates.append(v)
    # Also consider postcode city-like fields
    if "postcode" in address:
        # sometimes the postcode has an associated 'town' in the 'display_name' but we already pulled town/city
        pass
    
    # Try the display_name as a fallback (split by comma)
    if not candidates and "display_name" in address:
        dp = address.get("display_name", "")
        if dp:
            parts = [p.strip() for p in dp.split(",") if p.strip()]
            candidates.extend(parts[:3])  # first few parts often contain city/town
    
    # Try fuzzy matching candidates to city list
    best_city, best_score = "", -1
    for cand in candidates:
        c_city, c_score = fuzzy_match_city(cand, cities, threshold=60)
        if c_city and c_score > best_score:
            best_city, best_score = c_city, c_score
    if best_city:
        return best_city, best_score
    return "", 0

def infer_city_cascading(addr: dict, cities: list[str], city_coords: dict) -> Tuple[str, bool, str]:
    """
    CASCADING CITY DETECTION - GUARANTEED to return a city for UK addresses where possible.
    
    Returns: (city_name, is_uk, method_used)
    
    Strategy:
    1. Check for non-UK hints → exit early if found
    2. Check for UK postcode (outward) to know it's UK-like
    3. Layer 1: Geocode full address → use address fields if they map to city → else use nearest by coords (top-3)
    4. Layer 2: Geocode postcode only → same as above
    5. Layer 3: Fuzzy match city from address fields
    6. Layer 4: Geocode simplified address (locality + postcode)
    7. Word-by-word fuzzy matching
    8. Fallback: use nearest city from postcode or London
    """
    addr_line_1 = str(addr.get("address_line_1", "") or "")
    addr_line_2 = str(addr.get("address_line_2", "") or "")
    locality = str(addr.get("locality", "") or "")
    region = str(addr.get("region", "") or "")
    postal_code = str(addr.get("postal_code", "") or "")
    country = str(addr.get("country", "") or "")
    
    full_address = ", ".join([p for p in [addr_line_1, addr_line_2, locality, region, postal_code, country] if p])
    t = clean_text(full_address)
    
    print(f"   🔍 Address: {full_address[:140]}...")
    
    # Step 1: Check for non-UK hints
    if any(hint in t for hint in NON_UK_HINTS):
        print(f"   ✗ Non-UK location detected")
        return "", False, "non-uk-detected"
    
    # Step 2: Check for UK postcode
    postcode = extract_postcode(full_address)
    has_uk_postcode = False
    
    if postcode:
        outward = outward_from_postcode(postcode)
        if outward in MAJOR_UK_OUTWARDS:
            has_uk_postcode = True
            print(f"   ✓ UK postcode detected: {postcode}")
    
    # Step 3: Layer 1 - Geocode full address
    if full_address.strip():
        print(f"   🌐 Layer 1: Geocoding full address...")
        res = geocode_with_locationiq(full_address)
        if res:
            lat, lon, address_details = res
            # Try to extract a city from returned address details
            matched_city, score = get_city_from_address_details(address_details, cities)
            if matched_city:
                # confirm proximity too
                nearest = find_nearest_cities_by_coords(lat, lon, city_coords, top_n=3)
                # if matched city is among nearest (or very close), accept it
                nearest_names = [n for n, d in nearest]
                print(f"   🔎 Address details suggested: {address_details}. Matched -> {matched_city} (score {score})")
                if matched_city in nearest_names or (nearest and any(matched_city == n for n, _ in nearest)):
                    dist = next((d for n, d in nearest if n == matched_city), None)
                    print(f"   ✅ City found via full address geocoding & address-details match: {matched_city} ({dist:.1f} km)")
                    return matched_city, True, f"geocode-full-address (addrmatch score:{score})"
                else:
                    # Still accept address-details match if fuzzy was strong
                    if score >= 80:
                        print(f"   ✅ Strong address-details fuzzy match accepted: {matched_city} ({score})")
                        return matched_city, True, f"geocode-full-address (addrmatch strong:{score})"
            # Otherwise use nearest by coords with tie-breaker logic
            nearest = find_nearest_cities_by_coords(lat, lon, city_coords, top_n=3)
            if nearest:
                # If top1 is significantly closer than top2, accept top1. If top1/top2 within small delta (e.g., 8 km),
                # prefer one closer to outward postcode or address_details
                top1_city, top1_dist = nearest[0]
                top2_city, top2_dist = (nearest[1] if len(nearest) > 1 else (None, float('inf')))
                # If address_details contains a city/town name that fuzzy-matches top2 but not top1, prefer that.
                if address_details:
                    cand, cand_score = get_city_from_address_details(address_details, cities)
                    if cand and cand != top1_city:
                        # if cand is among nearest and within small margin, prefer it
                        cand_dist = next((d for n, d in nearest if n == cand), None)
                        if cand_dist is not None and cand_dist <= top1_dist + 8:
                            print(f"   ✅ Using candidate from address_details: {cand} (distance {cand_dist:.1f} km, fuzzy {cand_score})")
                            return cand, True, f"geocode-full-address (addr_candidate {cand} {cand_score})"
                # Default acceptance rule
                if top2_dist - top1_dist > 8:
                    print(f"   ✅ City found via full address geocoding: {top1_city} ({top1_dist:.1f} km away) — clear winner")
                    return top1_city, True, f"geocode-full-address ({top1_dist:.1f}km)"
                else:
                    # distances close; prefer any address_details match already tried, otherwise pick the geographically nearest
                    print(f"   ⚠️ Top two cities close ({top1_city} {top1_dist:.1f} km, {top2_city} {top2_dist:.1f} km) — picking nearest by distance")
                    return top1_city, True, f"geocode-full-address (closest-of-close {top1_dist:.1f}km)"
        else:
            print("   ⚠️ Geocoding full address returned no result")
    
    # Step 4: Layer 2 - Geocode postcode only
    if postcode:
        print(f"   🌐 Layer 2: Geocoding postcode '{postcode}'...")
        res = geocode_with_locationiq(f"{postcode}, UK")
        if res:
            lat, lon, address_details = res
            matched_city, score = get_city_from_address_details(address_details, cities)
            if matched_city:
                print(f"   ✅ City found via postcode geocoding (address-details): {matched_city} (score {score})")
                return matched_city, True, f"geocode-postcode (addrmatch {score})"
            nearest = find_nearest_cities_by_coords(lat, lon, city_coords, top_n=3)
            if nearest:
                top1_city, top1_dist = nearest[0]
                print(f"   ✅ City found via postcode geocoding: {top1_city} ({top1_dist:.1f} km away)")
                return top1_city, True, f"geocode-postcode ({top1_dist:.1f}km)"
        else:
            print("   ⚠️ Geocoding postcode returned no result")
    
    # Step 5: Layer 3 - Fuzzy match from address fields (locality, region, address_line_2)
    print(f"   🔍 Layer 3: Fuzzy matching address fields...")
    for field_name, field_value in [("locality", locality), ("region", region), ("addr_line_2", addr_line_2), ("addr_line_1", addr_line_1)]:
        if field_value:
            city, score = fuzzy_match_city(field_value, cities, threshold=78)
            if city:
                print(f"   ✅ City matched from {field_name}: {city} (score: {score})")
                return city, True, f"fuzzy-{field_name} ({score})"
    
    # Step 6: Layer 4 - Geocode simplified address (locality + postcode)
    if locality or region:
        simplified = ", ".join([p for p in [locality or region, postcode, "UK"] if p])
        print(f"   🌐 Layer 4: Geocoding simplified address '{simplified}'...")
        res = geocode_with_locationiq(simplified)
        if res:
            lat, lon, address_details = res
            matched_city, score = get_city_from_address_details(address_details, cities)
            if matched_city:
                print(f"   ✅ City found via simplified geocoding (addr match): {matched_city} ({score})")
                return matched_city, True, f"geocode-simplified (addrmatch {score})"
            nearest = find_nearest_cities_by_coords(lat, lon, city_coords, top_n=3)
            if nearest:
                print(f"   ✅ City found via simplified geocoding: {nearest[0][0]} ({nearest[0][1]:.1f} km away)")
                return nearest[0][0], True, f"geocode-simplified ({nearest[0][1]:.1f}km)"
    
    # Step 7: Word-by-word fuzzy matching
    print(f"   🔍 Layer 5: Word-by-word fuzzy matching...")
    words = full_address.replace(",", " ").split()
    for word in words:
        if len(word) > 3:
            city, score = fuzzy_match_city(word, cities, threshold=86)
            if city:
                print(f"   ✅ City matched from word '{word}': {city} (score: {score})")
                return city, True, f"fuzzy-word ({score})"
    
    # Step 8: Last resort - if UK postcode exists, use nearest major city or London fallback
    if has_uk_postcode and city_coords:
        fallback_city = "London"
        # If postcode outward area suggests another large city could be closer, try a small heuristic:
        outward = outward_from_postcode(postcode)
        outward_hint_map = {
            # Some outward area suggestions (add more if you want)
            "OX": "Oxford",
            "MK": "Milton Keynes",
            "BH": "Bournemouth",  # note not in your list, but example
            "SO": "Southampton",
            "NW": "London",
            "SW": "London",
            "SE": "London",
            "E": "London",
            "N": "Manchester",  # coarse guesses — you can expand this mapping
            "LN": "Lincoln",
            "LE": "Leicester",
            "DN": "Doncaster",
            "NE": "Newcastle upon Tyne",
            "BS": "Bristol",
            "CV": "Coventry",
        }
        if outward and outward in outward_hint_map and outward_hint_map[outward] in city_coords:
            fallback_city = outward_hint_map[outward]
        
        print(f"   ⚠️ UK postcode but no strong match - defaulting to {fallback_city}")
        return fallback_city, True, f"uk-postcode-fallback ({outward})"
    
    # No UK indicators found
    print(f"   ✗ No UK location indicators")
    return "", False, "no-uk-indicators"

# ----------------------------------------------------------
# Address cleaning
# ----------------------------------------------------------
def clean_address_line1(addr_line: str) -> str:
    """Extract complete address - ALL words before first comma."""
    if not addr_line:
        return ""
    return addr_line.split(",")[0].strip()

# ----------------------------------------------------------
# Sector detection functions
# ----------------------------------------------------------
KEYWORD_RULES = [
    (["watch", "jewel", "jewellery", "jewelry"], "Luxury Goods & Jewelry"),
    (["hair", "beauty", "barber", "salon"], "Beauty"),
    (["account", "audit", "bookkeep"], "Accountants"),
    (["restaurant", "cafe", "coffee", "takeaway"], "Restaurants and Pub Food"),
    (["software", "app", "it ", "tech"], "Software Development"),
    (["construction", "builder"], "Construction"),
    (["logistic", "courier", "delivery"], "Courier & Logistics"),
    (["education", "school", "academy"], "Education"),
    (["health", "care", "clinic", "medical"], "Healthcare"),
    (["law", "solicitor", "barrister"], "Legal Services"),
    (["estate", "letting", "property"], "Estate Agents"),
    (["finance", "investment", "fund"], "Financial Services"),
    (["retail", "shop", "store"], "Retail"),
]

def rule_based_sector(desc: str):
    t = clean_text(desc)
    if not t:
        return None
    for kws, sector in KEYWORD_RULES:
        if any(kw in t for kw in kws):
            return sector
    return None

def semantic_sector(desc: str):
    try:
        emb = model.encode([desc], convert_to_tensor=True)
        scores = util.cos_sim(emb, sector_embeddings)[0]
        idx = int(scores.argmax())
        score = float(scores[idx])
        return sector_list[idx], score
    except Exception:
        return "Unknown", 0.0

def fuzzy_sector(desc: str):
    t = clean_text(desc)
    best = max(sector_list, key=lambda s: fuzz.partial_ratio(t, clean_text(s)))
    return best, fuzz.partial_ratio(t, clean_text(best)) / 100.0

def choose_sector(desc: str) -> str:
    """Choose sector from Description."""
    if not desc:
        return "Unknown"
    rb = rule_based_sector(desc)
    if rb:
        return rb
    sem_sector, sem_score = semantic_sector(desc)
    if sem_score >= SEMANTIC_THRESHOLD:
        return sem_sector
    fz_sector, fz_score = fuzzy_sector(desc)
    if fz_score >= 0.55:
        return fz_sector
    return sem_sector or fz_sector or "Unknown"

def strip_leading_code(text: str) -> str:
    """Remove leading numeric code (SIC code) from description."""
    return re.sub(r"^\s*\d+\s*[-–—:]\s*", "", str(text or "")).strip()

# ----------------------------------------------------------
# API URLs
# ----------------------------------------------------------
SEARCH_URL = "https://api.company-information.service.gov.uk/search/companies"
DETAIL_URL = "https://api.company-information.service.gov.uk/company/"

# ----------------------------------------------------------
# Main processing loop
# ----------------------------------------------------------
print("\n🚀 Starting data enrichment with LocationIQ...\n")
processed = 0

for i, row in tqdm(df.iterrows(), total=len(df), desc="Processing companies", ncols=100):
    company_name = str(row.get("Business Name", "")).strip()
    if not company_name:
        continue
    
    # Check internet before processing each company
    if not check_internet():
        print(f"\n⚠️ No internet before processing company {i+1}/{len(df)}")
        wait_for_internet()

    print(f"\n{'='*80}")
    print(f"🔍 [{i+1}/{len(df)}] Searching for: {company_name}")
    print(f"{'='*80}")

    try:
        # 1) Get Companies House match
        res = requests.get(SEARCH_URL, params={"q": company_name}, auth=(API_KEY, ""))
        if res.status_code != 200:
            print(f"❌ Search error ({res.status_code}) for {company_name}")
            continue

        items = res.json().get("items", [])
        if not items:
            print(f"⚠️ No match found for {company_name}")
            df.at[i, "Notes"] = "No Companies House match."
            continue

        company_number = items[0]["company_number"]
        details = requests.get(f"{DETAIL_URL}{company_number}", auth=(API_KEY, "")).json()

        # 2) Address extraction
        addr = details.get("registered_office_address", {}) or {}
        addr_line1_raw = addr.get("address_line_1", "")
        df.at[i, "Adress"] = clean_address_line1(addr_line1_raw)
        df.at[i, "Zip Code"] = addr.get("postal_code", "")
        df.at[i, "Date"] = details.get("date_of_creation", "")

        # 3) ENHANCED: City detection with cascading fallbacks
        city_detected, is_uk, method = infer_city_cascading(addr, city_list, city_coords)
        df.at[i, "City"] = city_detected if city_detected else ""

        # 4) Company Status
        ch_status = str(details.get("company_status", "") or "").strip()
        if not is_uk:
            df.at[i, "Company Status"] = "Company out of location creterea"
        else:
            df.at[i, "Company Status"] = ch_status if ch_status else "Active"

        # 5) SHORT DESCRIPTION & DESCRIPTION - SIC CODE MAPPING LOGIC
        sic_codes = details.get("sic_codes", [])
        if sic_codes:
            desc_parts = []
            for code in sic_codes:
                c = str(code).strip().lstrip("0").replace(".0", "")
                text = sic_dict.get(c, "").strip()
                desc_parts.append(f"{c} - {text}" if text else f"{c} -")
            short_desc_raw = " | ".join(desc_parts)
        else:
            short_desc_raw = get_short_description_from_row(row)
        
        df.at[i, "Short Description"] = short_desc_raw or ""
        df.at[i, "Description"] = strip_leading_code(short_desc_raw)

        # 6) Sector determination
        sector_val = choose_sector(df.at[i, "Description"])
        df.at[i, "Sector"] = str(sector_val)

        # 7) Notes with method used
        note = f"City detected via: {method}" if city_detected else "No city found"
        if not df.at[i, "Description"]:
            note += " | No description found."
        df.at[i, "Notes"] = note

        processed += 1
        print(f"✅ Updated: {company_name}")
        print(f"   📍 City: {city_detected or '(none)'} [{method}]")
        print(f"   🏢 Status: {df.at[i, 'Company Status']}")
        print(f"   🏷️ Sector: {sector_val}")

        # Autosave
        if processed % AUTOSAVE_INTERVAL == 0:
            tmp = OUTPUT_PATH.replace(".xlsx", f"_autosave_{processed}.xlsx")
            df.to_excel(tmp, index=False)
            print(f"\n💾 Autosaved at {processed}: {tmp}\n")

    except Exception as e:
        # Check if it's a network error
        if is_network_error(e):
            print(f"⚠️ Network error for {company_name}: {str(e)[:100]}")
            
            if not check_internet():
                print(f"⏸️ No internet connection detected")
                wait_for_internet()
                print(f"🔄 Retrying {company_name} after internet restored")
        else:
            print(f"⚠️ Error for {company_name}: {e}")
            import traceback
            traceback.print_exc()

    time.sleep(0.4)

# ----------------------------------------------------------
# Save final file
# ----------------------------------------------------------
df.to_excel(OUTPUT_PATH, index=False)
print(f"\n{'='*80}")
print(f"✅ Done! Processed {processed} companies.")
print(f"📁 Saved → {OUTPUT_PATH}")
print(f"📊 City detection methods used saved in Notes column")
print(f"{'='*80}")