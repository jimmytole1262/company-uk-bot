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
from typing import Tuple, List, Dict, Optional

# ==========================================================
# CONFIGURATION
# ==========================================================
API_KEY = "05cc24a0-5db9-435c-9d78-7641677d2990"
LOCATIONIQ_API_KEY = "pk.d6a782bd815364548cfc7ac1b81bd629"
MIGIT_PATH = r"D:\Work\Tole\COMPANIES\migit.xlsx"
SECTOR_PATH = r"D:\Work\Tole\COMPANIES\sectors.xlsx"
CITIES_PATH = r"D:\Work\Tole\COMPANIES\Cities.xlsx"
SIC_PATH = r"D:\Work\Tole\COMPANIES\sic_mapping.csv"
OUTPUT_PATH = r"D:\Work\Tole\COMPANIES\migit_updated.xlsx"
CACHE_PATH = r"D:\Work\Tole\COMPANIES\sector_embeddings_cache.pkl"
CITY_COORDS_CACHE = r"D:\Work\Tole\COMPANIES\city_coordinates_cache.pkl"

AUTOSAVE_INTERVAL = 20
SEMANTIC_THRESHOLD = 0.52
LOCATIONIQ_RATE_LIMIT = 1.1  # seconds between API calls
# ==========================================================

def clean_text(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).strip()

def haversine_distance(lat1, lon1, lat2, lon2):
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon, dlat = lon2 - lon1, lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return 6371 * 2 * asin(sqrt(a))

print("📂 Loading Excel files...")

# ==========================================================
# LOAD FILES
# ==========================================================
df = pd.read_excel(MIGIT_PATH, sheet_name="Sheet1")
sector_df = pd.read_excel(SECTOR_PATH)
sector_list = sector_df["Sector"].dropna().astype(str).tolist()
cities_df = pd.read_excel(CITIES_PATH)
city_list = cities_df["City"].dropna().astype(str).tolist()
print(f"✅ Loaded {len(city_list)} cities")

# Load SIC mapping (official UK SIC07 condensed list)
sic_dict = {}
if os.path.exists(SIC_PATH):
    sic_df = pd.read_csv(SIC_PATH)
    sic_dict = dict(zip(sic_df["SIC Code"].astype(str).str.strip(), sic_df["Description"].astype(str).str.strip()))
    print(f"✅ Loaded {len(sic_dict)} SIC mappings")
else:
    print("⚠️ SIC mapping file not found! Please include sic_mapping.csv.")

# Ensure required columns exist
for col in ["Adress", "City", "Zip Code", "Company Status", "Date", "Description", "Sector", "Notes", "Short Description"]:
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
# LOAD MODEL
# ==========================================================
print("🔧 Loading semantic model (MiniLM)...")
model = SentenceTransformer("all-MiniLM-L6-v2")

if os.path.exists(CACHE_PATH):
    with open(CACHE_PATH, "rb") as f:
        cache = pickle.load(f)
        sector_embeddings = cache["embeddings"]
else:
    sector_embeddings = model.encode(sector_list, convert_to_tensor=True)
    with open(CACHE_PATH, "wb") as f:
        pickle.dump({"embeddings": sector_embeddings, "sectors": sector_list}, f)

# ==========================================================
# CITY COORDINATES CACHE
# ==========================================================
print("🗺️ Preparing city coordinates...")
city_coords: Dict[str, Tuple[float, float]] = {}
if os.path.exists(CITY_COORDS_CACHE):
    with open(CITY_COORDS_CACHE, "rb") as f:
        city_coords = pickle.load(f)
        print(f"⚡ Loaded {len(city_coords)} cached city coordinates.")
else:
    print("🌍 Geocoding cities via LocationIQ (once only)...")
    for city in tqdm(city_list, desc="Geocoding cities"):
        try:
            r = requests.get("https://us1.locationiq.com/v1/search",
                             params={"key": LOCATIONIQ_API_KEY, "q": f"{city}, UK", "format": "json", "limit": 1},
                             timeout=15)
            if r.status_code == 200 and r.json():
                data = r.json()[0]
                city_coords[city] = (float(data["lat"]), float(data["lon"]))
            time.sleep(LOCATIONIQ_RATE_LIMIT)
        except Exception:
            pass
    with open(CITY_COORDS_CACHE, "wb") as f:
        pickle.dump(city_coords, f)
print(f"✅ City coordinates ready: {len(city_coords)}")

# ==========================================================
# LOCATIONIQ GEOCODING
# ==========================================================
def geocode_address(query: str) -> Optional[Tuple[float, float, dict]]:
    try:
        time.sleep(LOCATIONIQ_RATE_LIMIT)
        params = {
            "key": LOCATIONIQ_API_KEY,
            "q": query,
            "format": "json",
            "addressdetails": 1,
            "limit": 1,
            "countrycodes": "gb"
        }
        r = requests.get("https://us1.locationiq.com/v1/search", params=params, timeout=15)
        if r.status_code == 200:
            data = r.json()
            if data:
                d = data[0]
                return float(d["lat"]), float(d["lon"]), d.get("address", {})
    except Exception:
        pass
    return None

def find_nearest_city(lat, lon):
    nearest_city, nearest_dist = None, float("inf")
    for c, (clat, clon) in city_coords.items():
        dist = haversine_distance(lat, lon, clat, clon)
        if dist < nearest_dist:
            nearest_city, nearest_dist = c, dist
    return nearest_city

def infer_city(addr: dict) -> Tuple[str, bool]:
    full = ", ".join([v for v in addr.values() if v])
    res = geocode_address(full)
    if not res:
        return "", False
    lat, lon, address_details = res
    city = address_details.get("city") or address_details.get("town") or address_details.get("village") or ""
    if not city:
        city = find_nearest_city(lat, lon)
    if city in city_list:
        return city, True
    nearest = find_nearest_city(lat, lon)
    return (nearest or ""), (nearest in city_list)

# ==========================================================
# ADDRESS CLEANING
# ==========================================================
UNIT_PREFIXES = ("room", "rm", "unit", "suite", "flat", "apt", "apartment", "level", "floor", "block")

def clean_address_line1(addr_line: str) -> str:
    if not addr_line:
        return ""
    part = addr_line.split(",")[0].strip()
    low = part.lower().lstrip()
    for p in UNIT_PREFIXES:
        if low.startswith(p + " "):
            part = part.split(" ", 1)[1].strip() if " " in part else part
            break
    return part

# ==========================================================
# SECTOR DETECTION
# ==========================================================
def strip_leading_code(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"^\s*\d+\s*[-–—:]\s*", "", str(text)).strip()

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
    for kws, sector in KEYWORD_RULES:
        if any(kw in t for kw in kws):
            return sector
    return None

def semantic_sector(desc: str):
    emb = model.encode([desc], convert_to_tensor=True)
    scores = util.cos_sim(emb, sector_embeddings)[0]
    idx = int(scores.argmax())
    return sector_list[idx], float(scores[idx])

def fuzzy_sector(desc: str):
    t = clean_text(desc)
    best = max(sector_list, key=lambda s: fuzz.partial_ratio(t, clean_text(s)))
    return best, fuzz.partial_ratio(t, clean_text(best)) / 100.0

def choose_sector(desc: str):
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

# ==========================================================
# API ENDPOINTS
# ==========================================================
SEARCH_URL = "https://api.company-information.service.gov.uk/search/companies"
DETAIL_URL = "https://api.company-information.service.gov.uk/company/"

# ==========================================================
# MAIN LOOP
# ==========================================================
print("\n🚀 Starting enrichment...\n")
processed = 0

for i, row in tqdm(df.iterrows(), total=len(df), desc="Processing companies", ncols=100):
    company_name = str(row.get("Business Name", "")).strip()
    if not company_name:
        continue

    try:
        res = requests.get(SEARCH_URL, params={"q": company_name}, auth=(API_KEY, ""))
        if res.status_code != 200:
            continue
        items = res.json().get("items", [])
        if not items:
            df.at[i, "Notes"] = "No Companies House match."
            continue

        company_number = items[0]["company_number"]
        details = requests.get(f"{DETAIL_URL}{company_number}", auth=(API_KEY, "")).json()
        addr = details.get("registered_office_address", {}) or {}
        df.at[i, "Adress"] = clean_address_line1(addr.get("address_line_1", ""))
        df.at[i, "Zip Code"] = addr.get("postal_code", "")
        df.at[i, "Date"] = details.get("date_of_creation", "")

        # City
        city, is_uk = infer_city(addr)
        df.at[i, "City"] = city or ""
        df.at[i, "Company Status"] = "Company out of location creterea" if not is_uk else details.get("company_status", "Active")

        # Short Description (from SIC + mapping)
        sic_codes = details.get("sic_codes", [])
        if sic_codes:
            descs = [f"{code} - {sic_dict.get(str(code).strip(), '')}" for code in sic_codes]
            short_desc_raw = " | ".join(descs)
        else:
            short_desc_raw = get_short_description_from_row(row)
        df.at[i, "Short Description"] = short_desc_raw or ""
        df.at[i, "Description"] = strip_leading_code(short_desc_raw)

        # Sector
        df.at[i, "Sector"] = choose_sector(df.at[i, "Description"])

        # Notes
        df.at[i, "Notes"] = "" if df.at[i, "Description"] else "No Short Description found."

        processed += 1
        print(f"✅ {company_name} → {df.at[i, 'City']}")

        if processed % AUTOSAVE_INTERVAL == 0:
            tmp = OUTPUT_PATH.replace(".xlsx", f"_autosave_{processed}.xlsx")
            df.to_excel(tmp, index=False)
            print(f"💾 Autosaved {processed} → {tmp}")

    except Exception as e:
        print(f"⚠️ Error for {company_name}: {e}")

    time.sleep(0.4)

df.to_excel(OUTPUT_PATH, index=False)
print(f"\n✅ Done. Processed {processed} companies.")
print(f"📁 Saved → {OUTPUT_PATH}")
