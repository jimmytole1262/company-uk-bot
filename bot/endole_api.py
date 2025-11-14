"""
Endole API handler
"""
import requests
import time
import socket
from config import ENDOLE_APP_ID, ENDOLE_APP_KEY, DELAY_BETWEEN_REQUESTS, JITTER, MAX_RETRIES
from validators import clean_address
import random

class EndoleAPIHandler:
    def __init__(self):
        self.app_id = ENDOLE_APP_ID
        self.app_key = ENDOLE_APP_KEY
        self.base_url = "https://api.endole.co.uk"
    
    # ============================================================================
    # NETWORK MONITORING - PAUSE/RESUME FUNCTIONALITY
    # ============================================================================
    
    def check_internet(self, timeout=5):
        """Check if internet is available"""
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=timeout)
            return True
        except OSError:
            return False
    
    def wait_for_internet(self):
        """PAUSE until internet comes back"""
        if self.check_internet():
            return True
        
        print("=" * 70)
        print("⏸️  INTERNET CONNECTION LOST - API PAUSED")
        print("⏸️  Waiting for connection to resume...")
        print("=" * 70)
        
        start_time = time.time()
        check_count = 0
        
        while True:
            check_count += 1
            elapsed = int(time.time() - start_time)
            
            time.sleep(10)
            
            if self.check_internet():
                print("=" * 70)
                print(f"✅ INTERNET RESTORED after {elapsed} seconds!")
                print("✅ API resuming...")
                print("=" * 70)
                return True
            
            if check_count % 3 == 0:
                minutes = elapsed // 60
                seconds = elapsed % 60
                if minutes > 0:
                    print(f"⏳ Still waiting... ({minutes}m {seconds}s elapsed)")
                else:
                    print(f"⏳ Still waiting... ({seconds}s elapsed)")
    
    def is_network_error(self, error):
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
            'dns'
        ]
        return any(keyword in error_str for keyword in network_keywords)
    
    # ============================================================================
    # END NETWORK MONITORING
    # ============================================================================
    
    def get_company_data(self, company_number):
        """
        Get company data from Endole API (free tier)
        Returns: dict with company info or None if failed
        """
        # Check internet before starting
        if not self.check_internet():
            print(f"⚠️ No internet before API call")
            self.wait_for_internet()
        
        url = f"{self.base_url}/company/{company_number}"
        
        for attempt in range(MAX_RETRIES):
            try:
                response = requests.get(
                    url,
                    auth=(self.app_id, self.app_key),
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Extract relevant fields
                    result = {
                        'company_name': data.get('company_name', ''),
                        'company_number': data.get('company_number', ''),
                        'status': data.get('company_status', ''),
                        'address': clean_address(data.get('registered_office_address', {})),
                        'date_created': data.get('date_of_creation', ''),
                    }
                    
                    # Add delay with jitter
                    time.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
                    
                    return result
                
                elif response.status_code == 404:
                    return {'error': 'Company not found'}
                
                elif response.status_code == 403:
                    return {'error': 'IP not whitelisted or API key invalid'}
                
                else:
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    return {'error': f'API error: {response.status_code}'}
            
            except Exception as e:
                # Check if it's a network error
                if self.is_network_error(e):
                    print(f"⚠️ Network error in API call: {str(e)[:100]}")
                    
                    if not self.check_internet():
                        print(f"⏸️ No internet connection detected")
                        self.wait_for_internet()
                        # Retry after internet returns
                        continue
                
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {'error': f'Request failed: {str(e)}'}
        
        return {'error': 'Max retries exceeded'}
    
    # ✅ NEW METHOD 1: search_company (required by main.py)
    def search_company(self, company_name, company_number=None):
        """
        Search for company using Endole API
        Wrapper method that main.py expects
        """
        if company_number:
            return self.get_company_data(company_number)
        
        # If no company number, we can't search by name in free tier
        # Return None so web scraper takes over
        return None
    
    # ✅ NEW METHOD 2: parse_api_response (required by main.py)
    def parse_api_response(self, api_data):
        """
        Parse API response into standard format for main.py
        """
        if not api_data or 'error' in api_data:
            return {}
        
        return {
            'email': '',  # Endole free tier doesn't provide contact info
            'phone': '',
            'website': '',
            'company_name': api_data.get('company_name', ''),
            'status': api_data.get('status', '')
        }