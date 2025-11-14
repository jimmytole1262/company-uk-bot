import pandas as pd
import requests
import time

# 🔑 Replace this with your *new* API key (keep private!)
API_KEY = "05cc24a0-5db9-435c-9d78-7641677d2990"

# 📄 Path to your Excel file
file_path = r"D:\Work\Tole\COMPANIES\migit.xlsx"
output_path = r"D:\Work\Tole\COMPANIES\migit_updated.xlsx"

# Load Excel file
df = pd.read_excel(file_path, sheet_name="Sheet1")

# Check that the company name column exists
if "Business Name" not in df.columns:
    raise ValueError("Column 'Business Name' not found in Excel file.")

# API endpoints
SEARCH_URL = "https://api.company-information.service.gov.uk/search/companies"
DETAIL_URL = "https://api.company-information.service.gov.uk/company/"
OFFICERS_URL = "https://api.company-information.service.gov.uk/company/{company_number}/officers"

# 🔢 Limit to first 5 companies
max_companies = 5
count = 0

for i, row in df.iterrows():
    if count >= max_companies:
        break  # stop after 5 companies

    company_name = str(row["Business Name"]).strip()
    if not company_name:
        continue

    print(f"🔍 Searching for: {company_name}")
    try:
        # Search for the company
        params = {"q": company_name}
        search_response = requests.get(SEARCH_URL, params=params, auth=(API_KEY, ""))
        if search_response.status_code != 200:
            print(f"❌ Search error ({search_response.status_code}) for {company_name}")
            continue

        items = search_response.json().get("items", [])
        if not items:
            print(f"⚠️ No match found for {company_name}")
            continue

        # Pick the first (best) result
        company = items[0]
        company_number = company["company_number"]

        # Get company details
        detail_response = requests.get(f"{DETAIL_URL}{company_number}", auth=(API_KEY, ""))
        if detail_response.status_code != 200:
            print(f"❌ Error fetching details for {company_name}")
            continue

        details = detail_response.json()

        # Extract address info
        addr = details.get("registered_office_address", {})
        df.at[i, "Adress"] = addr.get("address_line_1", "")
        df.at[i, "City"] = addr.get("locality", "")
        df.at[i, "Zip Code"] = addr.get("postal_code", "")
        df.at[i, "Company Status"] = details.get("company_status", "")
        df.at[i, "Date"] = details.get("date_of_creation", "")

        # SIC codes (business activities)
        sic_codes = details.get("sic_codes", [])
        df.at[i, "Sector"] = ", ".join(sic_codes) if sic_codes else ""

        # Get officers (directors)
        officer_response = requests.get(OFFICERS_URL.format(company_number=company_number), auth=(API_KEY, ""))
        if officer_response.status_code == 200:
            officers = officer_response.json().get("items", [])
            if officers:
                director_names = [o.get("name") for o in officers if o.get("officer_role") == "director"]
                df.at[i, "Notes"] = ", ".join(director_names)
        
        print(f"✅ Retrieved info for: {company_name}")
        count += 1  # increment counter after successful run

    except Exception as e:
        print(f"⚠️ Error for {company_name}: {e}")

    # Be polite with the API
    time.sleep(0.5)

# Save results to new Excel file
df.to_excel(output_path, index=False)
print(f"\n✅ All done! Processed {count} companies. Updated file saved to:\n{output_path}")
