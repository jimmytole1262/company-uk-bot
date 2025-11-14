"""
Web search module to find company websites
"""
import requests
from bs4 import BeautifulSoup
import time
import random
import re
import socket
from urllib.parse import urlparse  # ✅ NEW: For URL cleaning
from config import DELAY_BETWEEN_REQUESTS, JITTER
from validators import validate_website

class WebSearcher:
    """Search for company websites using DuckDuckGo"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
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
        """PAUSE until internet comes back (SYNCHRONOUS version)"""
        if self.check_internet():
            return True
        
        print("=" * 70)
        print("⏸️  INTERNET CONNECTION LOST - SEARCH PAUSED")
        print("⏸️  Waiting for connection to resume...")
        print("=" * 70)
        
        start_time = time.time()
        check_count = 0
        
        while True:
            check_count += 1
            elapsed = int(time.time() - start_time)
            
            # Check internet every 10 seconds
            time.sleep(10)
            
            if self.check_internet():
                print("=" * 70)
                print(f"✅ INTERNET RESTORED after {elapsed} seconds!")
                print("✅ Search resuming...")
                print("=" * 70)
                return True
            
            # Show waiting status every 30 seconds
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
            'dns',
            'httpsconnectionpool',
            'connectionpool',
            'read timed out',
            'connect timeout'
        ]
        return any(keyword in error_str for keyword in network_keywords)
    
    # ============================================================================
    # END NETWORK MONITORING
    # ============================================================================
    
    # ✅ NEW METHOD: Clean URLs to root domain
    def clean_website_url(self, url):
        """Extract root domain from URL, remove /news/, /blog/, etc."""
        if not url:
            return url
        
        try:
            parsed = urlparse(url)
            # Get root domain without paths
            root_url = f"{parsed.scheme}://{parsed.netloc}"
            
            # Check if path contains bad indicators
            bad_paths = ['/news/', '/blog/', '/article/', '/press/', '/media/', '/post/', '/events/']
            if any(bad in parsed.path.lower() for bad in bad_paths):
                print(f"      🧹 Cleaned URL: {parsed.path} → /")
                return root_url
            
            return url
        except:
            return url
    
    def search_company_website(self, business_name, city=""):
        """
        Search for company website using web search with multiple strategies
        Returns: website URL or empty string
        """
        try:
            # ✅ CHECK INTERNET BEFORE STARTING
            if not self.check_internet():
                print(f"   ⚠️ No internet before searching {business_name}")
                self.wait_for_internet()
            
            # ✅ STRATEGY 1: Full query with city
            if city:
                query1 = f"{business_name} {city} UK website"
                print(f"   [SEARCH] Strategy 1: {query1}")
                website = self._search_duckduckgo(query1, business_name)
                if website:
                    return self.clean_website_url(website)  # ✅ Clean URL
            
            # ✅ CHECK INTERNET BEFORE STRATEGY 2
            if not self.check_internet():
                print(f"   ⚠️ No internet before strategy 2")
                self.wait_for_internet()
            
            # ✅ STRATEGY 2: Company + UK contact (no city)
            query2 = f"{business_name} UK contact"
            print(f"   [SEARCH] Strategy 2: {query2}")
            website = self._search_duckduckgo(query2, business_name)
            if website:
                return self.clean_website_url(website)  # ✅ Clean URL
            
            # ✅ CHECK INTERNET BEFORE STRATEGY 3
            if not self.check_internet():
                print(f"   ⚠️ No internet before strategy 3")
                self.wait_for_internet()
            
            # ✅ STRATEGY 3: Just company + official website
            query3 = f"{business_name} official website"
            print(f"   [SEARCH] Strategy 3: {query3}")
            website = self._search_duckduckgo(query3, business_name)
            if website:
                return self.clean_website_url(website)  # ✅ Clean URL
            
            print(f"   [INFO] No website found after 3 strategies")
            return ""
            
        except Exception as e:
            print(f"   [ERROR] Search error: {e}")
            return ""
    
    def _search_duckduckgo(self, query, business_name):
        """Search using DuckDuckGo HTML"""
        try:
            url = "https://html.duckduckgo.com/html/"
            data = {'q': query}
            
            response = self.session.post(url, data=data, timeout=10)
            
            if response.status_code != 200:
                print(f"      [WARNING] DuckDuckGo returned status {response.status_code}")  # ✅ FIXED typo
                return ""
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find result links
            results = soup.find_all('a', class_='result__url')
            
            if not results:
                print(f"      [INFO] No search results found")
                return ""
            
            # ✅ Check more results (was 5, now 10)
            for result in results[:10]:
                href = result.get('href', '')
                
                if not href:
                    continue
                
                # Skip unwanted domains
                skip_domains = [
                    'facebook.com', 'linkedin.com', 'twitter.com', 'x.com',
                    'instagram.com', 'youtube.com', 'companieshouse.gov.uk',
                    'endole.co.uk', 'wikipedia.org', 'gov.uk',
                    '192.com', 'yell.com', 'yelp.com', 'trustpilot.com',
                    'foursquare.com', 'cylex', 'scoot.co.uk', 'hotfrog',
                    'brownbook.net', 'opendi.co.uk', 'businesslist.co.uk',
                    'freeindex.co.uk', 'thomsonlocal.com', 'approved.business'  # ✅ Added more
                ]
                
                if any(domain in href.lower() for domain in skip_domains):
                    continue
                
                # Basic URL validation
                if self._is_valid_url(href):
                    # Validate website using your existing validator
                    validated = validate_website(href, company_name=business_name)  # ✅ Pass company_name
                    if validated:
                        print(f"      ✅ Validated: {validated}")
                        time.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
                        return validated
            
            time.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
            return ""
            
        except Exception as e:
            # Check if it's a network error
            if self.is_network_error(e):
                print(f"      ⚠️ Network error detected: {str(e)[:100]}")
                
                # Check internet connection
                if not self.check_internet():
                    print(f"      ⏸️ No internet connection detected")
                    self.wait_for_internet()  # PAUSE HERE!
                    
                    # After internet returns, retry the search
                    print(f"      🔄 Retrying search after internet restored...")
                    try:
                        response = self.session.post(url, data=data, timeout=10)
                        
                        if response.status_code == 200:
                            soup = BeautifulSoup(response.text, 'html.parser')
                            results = soup.find_all('a', class_='result__url')
                            
                            if results:
                                for result in results[:10]:
                                    href = result.get('href', '')
                                    if href and self._is_valid_url(href):
                                        validated = validate_website(href, company_name=business_name)
                                        if validated:
                                            print(f"      ✅ Validated after retry: {validated}")
                                            time.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
                                            return validated
                        
                        print(f"      ⚠️ Retry completed but no results found")
                        return ""
                    except Exception as retry_error:
                        print(f"      ❌ Retry failed: {str(retry_error)[:100]}")
                        return ""
                else:
                    # Internet is available but request failed for other reason
                    print(f"      ⚠️ Request failed but internet is available")
                    return ""
            else:
                # Non-network error
                print(f"      [WARNING] DuckDuckGo search failed: {e}")
                return ""
    
    def _is_valid_url(self, url):
        """Simple URL validation without using validators library"""
        if not url:
            return False
        
        # Basic URL pattern check
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        
        return url_pattern.match(url) is not None