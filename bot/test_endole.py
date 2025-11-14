import requests
import json

# Your credentials
APP_ID = "22940"
APP_KEY = "KnN3IkfuRnzlpfuHz6TiSdHQbq1c71xY"

# Test company number (Health Choice Limited)
company_number = "03996371"

# API endpoint
url = f"https://api.endole.co.uk/company/{company_number}"

# Make request with Basic Auth
response = requests.get(url, auth=(APP_ID, APP_KEY))

# Show results
print(f"Status Code: {response.status_code}\n")

if response.status_code == 200:
    print("✅ SUCCESS! API is working!\n")
    data = response.json()
    print("Company Data:")
    print(json.dumps(data, indent=2))
    
    # Check what data is available
    print("\n" + "="*50)
    print("📋 Available Data:")
    print("="*50)
    if 'companyName' in data:
        print(f"✅ Company Name: {data.get('companyName')}")
    if 'website' in data and data['website']:
        print(f"✅ Website: {data.get('website')}")
    if 'email' in data and data['email']:
        print(f"✅ Email: {data.get('email')}")
    if 'telephone' in data and data['telephone']:
        print(f"✅ Phone: {data.get('telephone')}")
        
elif response.status_code == 403:
    print("❌ 403 Forbidden")
    print("\nYour IP needs to be whitelisted!")
    print("Current IP: 102.213.250.122")
    print("\nGo to: Edit App Details → Add IP to Whitelist")
    print("\nResponse:", response.text)
    
elif response.status_code == 401:
    print("❌ 401 Unauthorized")
    print("API credentials are incorrect")
    print("\nResponse:", response.text)
    
else:
    print(f"❌ Error {response.status_code}:")
    print(response.text)