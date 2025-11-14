import os
import re
import time
import pickle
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
MIGIT_PATH = r"D:\Work\Tole\COMPANIES\migit.xlsx"
SECTOR_PATH = r"D:\Work\Tole\COMPANIES\sectors.xlsx"
CITIES_PATH = r"D:\Work\Tole\COMPANIES\Cities.xlsx"
SIC_PATH = r"D:\Work\Tole\COMPANIES\sic07.csv"  # official SIC07 mapping file
OUTPUT_PATH = r"D:\Work\Tole\COMPANIES\migit_updated.xlsx"
CACHE_PATH = r"D:\Work\Tole\COMPANIES\sector_embeddings_cache.pkl"
CITY_COORDS_CACHE = r"D:\Work\Tole\COMPANIES\city_coordinates_cache.pkl"

AUTOSAVE_INTERVAL = 20
SEMANTIC_THRESHOLD = 0.52
LOCATIONIQ_RATE_LIMIT = 1.1

# ==========================================================
# BASIC HELPERS
# ==========================================================
def clean_text(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).strip()

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon, dlat = lon2 - lon1, lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return 6371 * 2 * asin(sqrt(a))

# ==========================================================
# LOAD EXCEL FILES
# ==========================================================
print("📂 Loading Excel files...")

df = pd.read_excel(MIGIT_PATH, sheet_name="Sheet1")
sector_df = pd.read_excel(SECTOR_PATH)
sector_list = sector_df["Sector"].dropna().astype(str).tolist()
cities_df = pd.read_excel(CITIES_PATH)
city_list = cities_df["City"].dropna().astype(str).tolist()

print(f"✅ Loaded {len(city_list)} official cities from Cities.xlsx")

for col in ["Adress", "City", "Zip Code", "Company Status", "Date", "Short Description", "Description", "Sector", "Notes"]:
    if col not in df.columns:
        df[col] = ""
    df[col] = df[col].astype("string")

SHORT_DESC_COLS = ["Short Description", "Short Desciption", "Short Desc", "Short_Description"]

def get_short_description_from_row(row) -> str:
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

# ==========================================================
# LOAD SEMANTIC MODEL
# ==========================================================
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

# ==========================================================
# CITY & GEOCODING
# ==========================================================
print("🗺️ Loading/building city coordinates cache...")

city_coords: Dict[str, Tuple[float, float]] = {}
last_geocode_time = 0.0

def geocode_with_locationiq(query: str, country_code: str = "gb") -> Optional[Tuple[float, float, dict]]:
    global last_geocode_time
    try:
        elapsed = time.time() - last_geocode_time
        if elapsed < LOCATIONIQ_RATE_LIMIT:
            time.sleep(LOCATIONIQ_RATE_LIMIT - elapsed)
        params = {"key": LOCATIONIQ_API_KEY, "q": query, "format": "json", "countrycodes": country_code, "limit": 1, "addressdetails": 1}
        r = requests.get("https://us1.locationiq.com/v1/search", params=params, timeout=15)
        last_geocode_time = time.time()
        if r.status_code == 200:
            data = r.json()
            if data:
                lat = float(data[0]["lat"])
                lon = float(data[0]["lon"])
                address_details = data[0].get("address", {}) or {}
                return (lat, lon, address_details)
        elif r.status_code == 429:
            print("⚠️ Rate limit hit, waiting 2 seconds...")
            time.sleep(2)
    except Exception as e:
        print(f"⚠️ Geocoding error: {e}")
    return None

# Load cache or geocode cities
if os.path.exists(CITY_COORDS_CACHE):
    try:
        with open(CITY_COORDS_CACHE, "rb") as f:
            city_coords = pickle.load(f)
        print(f"⚡ Loaded coordinates for {len(city_coords)} cities from cache")
    except Exception:
        print("⚠️ City coords cache invalid, will rebuild")
        city_coords = {}

# ==========================================================
# CITY DETECTION FUNCTIONS (FULL LOGIC RESTORED)
# ==========================================================
NON_UK_HINTS = ["ireland","france","germany","spain","italy","usa","canada","australia","india","china","dubai","uae"]
UK_POSTCODE_RE = re.compile(r"\b([A-Z]{1,2}\d{1,2}[A-Z]?\s?\d[A-Z]{2})\b", re.IGNORECASE)

def extract_postcode(text: str) -> str:
    m = UK_POSTCODE_RE.search(text or "")
    return m.group(0).upper().strip() if m else ""

def fuzzy_match_city(target: str, cities: List[str], threshold: int = 70) -> Tuple[str, int]:
    if not target:
        return "", 0
    t = clean_text(target)
    best_city, best_score = "", -1
    for c in cities:
        score = max(
            fuzz.ratio(t, clean_text(c)),
            fuzz.partial_ratio(t, clean_text(c)),
            fuzz.token_sort_ratio(t, clean_text(c)),
            fuzz.token_set_ratio(t, clean_text(c))
        )
        if score > best_score:
            best_city, best_score = c, score
    return (best_city, best_score) if best_score >= threshold else ("", 0)

def get_city_from_address_details(address: dict, cities: List[str]) -> Tuple[str, int]:
    candidates = [address.get(k, "") for k in ["city","town","village","county","state_district","region"] if address.get(k)]
    for c in list(candidates):
        match, score = fuzzy_match_city(c, cities, 60)
        if match:
            return match, score
    return "", 0

def find_nearest_cities_by_coords(lat: float, lon: float, city_coords: dict, top_n: int = 3):
    dists = [(city, haversine_distance(lat, lon, clat, clon)) for city, (clat, clon) in city_coords.items()]
    return sorted(dists, key=lambda x: x[1])[:top_n]

def infer_city_cascading(addr: dict, cities: list[str], city_coords: dict) -> Tuple[str, bool, str]:
    full_address = ", ".join(str(v) for v in addr.values() if v)
    t = clean_text(full_address)
    if any(h in t for h in NON_UK_HINTS):
        return "", False, "non-uk"
    postcode = extract_postcode(full_address)
    res = geocode_with_locationiq(full_address)
    if res:
        lat, lon, address_details = res
        matched_city, score = get_city_from_address_details(address_details, cities)
        if matched_city:
            return matched_city, True, f"geocode match ({score})"
        nearest = find_nearest_cities_by_coords(lat, lon, city_coords, 1)
        if nearest:
            return nearest[0][0], True, f"nearest ({nearest[0][1]:.1f}km)"
    return "", False, "no-match"

# ==========================================================
# SECTOR DETECTION
# ==========================================================
KEYWORD_RULES = [
    (["watch", "jewel"], "Luxury Goods & Jewelry"),
    (["hair", "beauty"], "Beauty"),
    (["account"], "Accountants"),
    (["restaurant"], "Restaurants and Pub Food"),
    (["software", "app"], "Software Development"),
    (["construction"], "Construction"),
    (["logistic"], "Courier & Logistics"),
    (["education"], "Education"),
    (["health"], "Healthcare"),
    (["law"], "Legal Services"),
    (["estate"], "Estate Agents"),
    (["finance"], "Financial Services"),
    (["retail"], "Retail"),
]

def rule_based_sector(desc: str):
    t = clean_text(desc)
    if not t: return None
    for kws, sec in KEYWORD_RULES:
        if any(k in t for k in kws): return sec
    return None

def semantic_sector(desc: str):
    try:
        emb = model.encode([desc], convert_to_tensor=True)
        scores = util.cos_sim(emb, sector_embeddings)[0]
        idx = int(scores.argmax())
        return sector_list[idx], float(scores[idx])
    except: return "Unknown", 0.0

def choose_sector(desc: str):
    if not desc: return "Unknown"
    rb = rule_based_sector(desc)
    if rb: return rb
    sem, sc = semantic_sector(desc)
    return sem if sc >= SEMANTIC_THRESHOLD else "Unknown"

def strip_leading_code(text: str) -> str:
    return re.sub(r"^\s*\d+\s*[-–—:]\s*", "", str(text or "")).strip()

# ==========================================================
# MAIN LOOP
# ==========================================================
SEARCH_URL = "https://api.company-information.service.gov.uk/search/companies"
DETAIL_URL = "https://api.company-information.service.gov.uk/company/"

print("\n🚀 Starting data enrichment with LocationIQ...\n")
processed = 0

for i, row in tqdm(df.iterrows(), total=len(df), desc="Processing companies", ncols=100):
    company_name = str(row.get("Business Name", "")).strip()
    if not company_name:
        continue
    print(f"\n{'='*80}\n🔍 [{i+1}/{len(df)}] Searching for: {company_name}\n{'='*80}")
    try:
        res = requests.get(SEARCH_URL, params={"q": company_name}, auth=(API_KEY, ""))
        items = res.json().get("items", []) if res.status_code == 200 else []
        if not items:
            df.at[i,"Notes"]="No Companies House match."
            continue
        company_number = items[0]["company_number"]
        details = requests.get(f"{DETAIL_URL}{company_number}", auth=(API_KEY,"")).json()
        addr = details.get("registered_office_address",{}) or {}
        df.at[i,"Adress"]=addr.get("address_line_1","")
        df.at[i,"Zip Code"]=addr.get("postal_code","")
        df.at[i,"Date"]=details.get("date_of_creation","")
        city_detected,is_uk,method=infer_city_cascading(addr,city_list,city_coords)
        df.at[i,"City"]=city_detected or ""
        ch_status=details.get("company_status","") or ""
        df.at[i,"Company Status"]=ch_status if is_uk else "Company out of location creterea"
        sic_codes=details.get("sic_codes",[])
        if sic_codes:
            desc_parts=[]
            for code in sic_codes:
                c=str(code).strip().lstrip("0").replace(".0","")
                text=sic_dict.get(c,"").strip()
                desc_parts.append(f"{c} - {text}" if text else f"{c} -")
            short_desc_raw=" | ".join(desc_parts)
        else:
            short_desc_raw=get_short_description_from_row(row)
        df.at[i,"Short Description"]=short_desc_raw or ""
        df.at[i,"Description"]=strip_leading_code(short_desc_raw)
        df.at[i,"Sector"]=choose_sector(df.at[i,"Description"])
        df.at[i,"Notes"]=f"City via: {method}" if city_detected else "No city found"
        processed+=1
        print(f"✅ Updated: {company_name} | City: {city_detected} | Status: {df.at[i,'Company Status']}")
        if processed%AUTOSAVE_INTERVAL==0:
            tmp=OUTPUT_PATH.replace(".xlsx",f"_autosave_{processed}.xlsx")
            df.to_excel(tmp,index=False)
            print(f"💾 Autosaved at {processed}: {tmp}")
    except Exception as e:
        print(f"⚠️ Error for {company_name}: {e}")
        import traceback;traceback.print_exc()
    time.sleep(0.4)

df.to_excel(OUTPUT_PATH,index=False)
print(f"\n✅ Done! Processed {processed} companies. Saved → {OUTPUT_PATH}")
