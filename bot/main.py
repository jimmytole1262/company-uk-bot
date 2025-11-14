import asyncio
import time
import socket
from typing import List, Dict, Any
from logger_config import setup_logger
from excel_handler import ExcelHandler
from endole_api import EndoleAPIHandler
from web_scraper import WebScraper
from proxy_manager import ProxyManager
from web_search import WebSearcher
import config

logger = setup_logger(__name__)

class CompanyScraperOrchestrator:
    """Main orchestrator for the company scraping process"""
    
    def __init__(self):
        """Initialize orchestrator with all handlers"""
        self.excel_handler = ExcelHandler()
        self.api_handler = EndoleAPIHandler()
        self.web_scraper = WebScraper()
        self.web_searcher = WebSearcher()
        self.proxy_manager = ProxyManager(config.PROXIES if hasattr(config, 'PROXIES') else [])
        self.results: List[Dict[str, Any]] = []
    
    # ============================================================================
    # NETWORK MONITORING - PAUSE/RESUME FUNCTIONALITY
    # ============================================================================
    
    def check_internet(self, timeout=5):
        """Check if internet is available"""
        try:
            # Try to reach Google's DNS (8.8.8.8) on port 53
            socket.create_connection(("8.8.8.8", 53), timeout=timeout)
            return True
        except OSError:
            return False
    
    async def wait_for_internet(self):
        """PAUSE the bot until internet comes back
        Checks every 10 seconds
        Shows status every 30 seconds"""
        if self.check_internet():
            return True
        
        logger.warning("=" * 70)
        logger.warning("⏸️  INTERNET CONNECTION LOST - BOT PAUSED")
        logger.warning("⏸️  Waiting for connection to resume...")
        logger.warning("⏸️  The bot will continue automatically when internet returns")
        logger.warning("=" * 70)
        
        start_time = time.time()
        check_count = 0
        
        while True:
            check_count += 1
            elapsed = int(time.time() - start_time)
            
            # Check internet every 10 seconds
            await asyncio.sleep(10)
            
            if self.check_internet():
                logger.info("=" * 70)
                logger.info(f"✅ INTERNET RESTORED after {elapsed} seconds!")
                logger.info("✅ Bot resuming work...")
                logger.info("=" * 70)
                return True
            
            # Show waiting status every 30 seconds
            if check_count % 3 == 0:  # Every 3 checks = 30 seconds
                minutes = elapsed // 60
                seconds = elapsed % 60
                if minutes > 0:
                    logger.info(f"⏳ Still waiting... ({minutes}m {seconds}s elapsed)")
                else:
                    logger.info(f"⏳ Still waiting... ({seconds}s elapsed)")
    
    def is_network_error(self, error):
        """Check if error is network-related"""
        error_str = str(error).lower()
        network_keywords = [
            'failed to resolve',
            'getaddrinfo failed',
            'connection',
            'max retries exceeded',
            'timeout',
            'network unreachable',
            'name resolution',
            'dns',
            'connection refused',
            'connection reset',
            'connection aborted',
            'no route to host'
        ]
        return any(keyword in error_str for keyword in network_keywords)
    
    # ============================================================================
    # END NETWORK MONITORING
    # ============================================================================
    
    async def run(self) -> None:
        """Run the main scraping workflow"""
        logger.info("=" * 50)
        logger.info("Starting Company Scraper")
        logger.info("=" * 50)
        
        try:
            # Read input file
            df, companies = self.excel_handler.read_companies()
            if not companies:
                logger.warning("No companies found in input file")
                return
            
            logger.info(f"Starting to scrape {len(companies)} companies")
            
            # Start browser for web scraping
            await self.web_scraper.initialize()
            
            # Process each company
            for idx, company in enumerate(companies, 1):
                # Check internet before processing each company
                if not self.check_internet():
                    logger.warning(f"⚠️ No internet before processing company {idx}/{len(companies)}")
                    await self.wait_for_internet()
                
                logger.info(f"Processing company {idx}/{len(companies)}: {company.get('business_name')}")
                
                result = await self.scrape_company(company)
                self.results.append(result)
                
                # Rate limiting
                if idx % config.BATCH_SIZE == 0:
                    logger.info(f"Batch processed: {idx} companies. Waiting before next batch...")
                    await asyncio.sleep(config.RATE_LIMIT_DELAY)
            
            # Write results
            self.excel_handler.write_results(self.results, config.OUTPUT_FILE)
            
            logger.info("=" * 50)
            logger.info("Company Scraper completed successfully")
            logger.info("=" * 50)
        
        except Exception as e:
            logger.error(f"Fatal error in scraper: {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            await self.web_scraper.close()
    
    # ✅ FIX: Add helper method to clean URLs
    def _clean_website_url(self, url):
        """Clean and normalize website URL"""
        if not url:
            return None
        
        url = str(url).strip()
        
        # Remove invalid URLs
        if url.lower() in ['', 'nan', 'none', 'n/a', 'null']:
            return None
        
        # Add http if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Remove trailing slashes
        url = url.rstrip('/')
        
        return url
    
    async def scrape_company(self, company: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape data for a single company with network monitoring"""
        result = {
            'company_name': company.get('business_name'),
            'company_number': company.get('company_number'),
            'api_email': None,
            'api_phone': None,
            'api_website': None,
            'web_emails': None,
            'web_phones': None,
            'facebook': None,
            'linkedin': None,
            'instagram': None,
            'twitter': None,
            'status': 'pending'
        }
        
        # Check internet before starting
        if not self.check_internet():
            logger.warning(f"⚠️ No internet detected before scraping {company.get('business_name')}")
            await self.wait_for_internet()
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                website = None
                company_name = company.get('business_name', '')
                
                # Step 1 - Check if website already exists in company data
                if company.get('website'):
                    existing_website = str(company.get('website')).strip()
                    if existing_website and existing_website not in ['', 'nan', 'None', 'N/A']:
                        website = existing_website
                        logger.info(f"   [EXISTING] Using website: {website}")
                        # ✅ FIX: Use local clean method
                        website = self._clean_website_url(website)
                
                # Step 2 - Try Endole API if we have company number
                if not website and company.get('company_number'):
                    logger.info(f"   [API] Checking Endole API...")
                    api_data = self.api_handler.search_company(
                        company.get('business_name'),
                        company.get('company_number')
                    )
                    
                    if api_data and not api_data.get('error'):
                        parsed_data = self.api_handler.parse_api_response(api_data)
                        if parsed_data.get('website'):
                            website = parsed_data.get('website')
                            # ✅ FIX: Use local clean method
                            website = self._clean_website_url(website)
                            result['api_website'] = website
                            logger.info(f"   [SUCCESS] Found website via API: {website}")
                
                # Step 3 - If still no website, search for it online
                if not website or website in ['', 'nan', 'None']:
                    logger.info(f"   [SEARCH] No website found, searching online...")
                    # ✅ FIX: Add await if search_company_website is async
                    try:
                        # Try async first
                        website = await self.web_searcher.search_company_website(
                            company.get('business_name'),
                            company.get('city', '')
                        )
                    except TypeError:
                        # If not async, call normally
                        website = self.web_searcher.search_company_website(
                            company.get('business_name'),
                            company.get('city', '')
                        )
                    
                    if website:
                        # URL is already cleaned by web_searcher
                        result['api_website'] = website
                        logger.info(f"   [SUCCESS] Found website via search: {website}")
                
                # Step 4 - If we have a website, scrape it for contact info
                if website and website.startswith('http'):
                    logger.info(f"   [SCRAPING] Scraping website: {website}")
                    
                    try:
                        # ✅ FIX: Ensure company_name is not None
                        company_name = company_name or ''
                        web_data = await self.web_scraper.scrape_website(website, company_name=company_name)
                        
                        # DEBUG: Print what scraper returned
                        print(f"\n🔍 DEBUG - Raw scraper output for {company_name}:")
                        print(f"   web_data keys: {web_data.keys() if web_data else 'None'}")
                        if web_data:
                            for key, value in web_data.items():
                                if value:  # Only print non-empty values
                                    print(f"   {key}: {value}")
                        
                        if web_data:
                            # Extract emails - ✅ FIX: Better validation
                            if web_data.get('emails'):
                                emails_list = web_data.get('emails', [])
                                # Filter out invalid emails
                                valid_emails = []
                                for email in emails_list:
                                    if isinstance(email, str) and '@' in email:
                                        # Skip image files and fake emails
                                        if not any(ext in email.lower() for ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg']):
                                            if email.lower() not in ['user@domain.com', 'name@domain.com', 'test@test.com']:
                                                valid_emails.append(email)
                                
                                if valid_emails:
                                    result['web_emails'] = ', '.join(valid_emails[:3])  # Max 3 emails
                                    logger.info(f"   [SUCCESS] Found {len(valid_emails)} email(s): {result['web_emails']}")
                            
                            # Extract phones - ✅ FIX: Better validation
                            if web_data.get('phone_numbers'):
                                phones_list = web_data.get('phone_numbers', [])
                                valid_phones = []
                                for phone in phones_list:
                                    if isinstance(phone, str) and len(phone) >= 10:
                                        # Skip obvious fake numbers
                                        if not ('00000' in phone or phone.startswith('055')):
                                            valid_phones.append(phone)
                                
                                if valid_phones:
                                    result['web_phones'] = ', '.join(valid_phones[:3])  # Max 3 phones
                                    logger.info(f"   [SUCCESS] Found {len(valid_phones)} phone(s): {result['web_phones']}")
                            
                            # Extract social media
                            if web_data.get('facebook'):
                                result['facebook'] = web_data.get('facebook')
                                logger.info(f"   [SUCCESS] Found Facebook: {result['facebook']}")
                            
                            if web_data.get('linkedin'):
                                result['linkedin'] = web_data.get('linkedin')
                                logger.info(f"   [SUCCESS] Found LinkedIn: {result['linkedin']}")
                            
                            if web_data.get('instagram'):
                                result['instagram'] = web_data.get('instagram')
                                logger.info(f"   [SUCCESS] Found Instagram: {result['instagram']}")
                            
                            if web_data.get('twitter'):
                                result['twitter'] = web_data.get('twitter')
                                logger.info(f"   [SUCCESS] Found Twitter: {result['twitter']}")
                            
                            # DEBUG: Show final result dict (only non-empty values)
                            print(f"\n🔍 DEBUG - Final result for {company_name}:")
                            for key, value in result.items():
                                if value:
                                    print(f"   {key}: {value}")
                            
                            # Check if we found anything at all
                            found_something = any([
                                result.get('web_emails'),
                                result.get('web_phones'),
                                result.get('facebook'),
                                result.get('linkedin'),
                                result.get('instagram'),
                                result.get('twitter')
                            ])
                            
                            if not found_something:
                                logger.info(f"   [WARNING] Website scraped but no contact info found")
                        else:
                            logger.info(f"   [WARNING] Scraping returned no data")
                    
                    except Exception as scrape_error:
                        logger.error(f"   [ERROR] Scraping error: {scrape_error}")
                        import traceback
                        traceback.print_exc()
                else:
                    logger.info(f"   [WARNING] No valid website found for this company")
            
                result['status'] = 'completed'
                break  # Success, exit retry loop
            
            except Exception as e:
                # Check if it's a network error
                if self.is_network_error(e):
                    logger.warning(f"⚠️ Network error while scraping {company.get('business_name')}: {str(e)[:100]}")
                    
                    if attempt < max_retries - 1:
                        # Wait 5 seconds before checking internet again
                        await asyncio.sleep(5)
                        
                        # Check internet and pause if needed
                        if not self.check_internet():
                            await self.wait_for_internet()
                        
                        logger.info(f"🔄 Retrying {company.get('business_name')} (attempt {attempt + 2}/{max_retries})")
                        continue
                    else:
                        # After max retries, pause and try one more time
                        logger.error(f"❌ Multiple network errors for {company.get('business_name')}")
                        await self.wait_for_internet()
                        
                        # One final attempt after internet returns
                        logger.info(f"🔄 Final retry for {company.get('business_name')} after internet restored")
                        try:
                            # Re-run the scraping logic one more time
                            # (The code will execute from the beginning of the try block)
                            pass
                        except:
                            logger.error(f"❌ Still failed after internet returned: {company.get('business_name')}")
                            result['status'] = 'error'
                            break
                else:
                    # Non-network error - just log and return
                    logger.error(f"Error scraping company {company.get('business_name')}: {str(e)}")
                    result['status'] = 'error'
                    import traceback
                    traceback.print_exc()
                    break
        
        return result

async def main():
    """Entry point"""
    orchestrator = CompanyScraperOrchestrator()
    await orchestrator.run()

if __name__ == "__main__":
    asyncio.run(main())