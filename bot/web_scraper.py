"""
Web scraper using Playwright to extract contact information from company websites
CONVERTED TO ASYNC
✅ FIXED: Strict extraction from visible text only, no image files or fake data
"""
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
import re
import asyncio
import random
import socket
import time
from urllib.parse import urlparse
from config import (
    DELAY_BETWEEN_REQUESTS, JITTER, REQUEST_TIMEOUT, 
    HEADLESS, USER_AGENT, PROXIES, MAX_RETRIES
)
from validators import validate_website, validate_email, validate_phone, validate_social_media

class WebScraper:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.current_proxy_index = 0
    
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
    
    async def wait_for_internet(self):
        """PAUSE until internet comes back (ASYNC version)"""
        if self.check_internet():
            return True
        
        print("=" * 70)
        print("⏸️  INTERNET CONNECTION LOST - SCRAPER PAUSED")
        print("⏸️  Waiting for connection to resume...")
        print("=" * 70)
        
        start_time = time.time()
        check_count = 0
        
        while True:
            check_count += 1
            elapsed = int(time.time() - start_time)
            
            await asyncio.sleep(10)
            
            if self.check_internet():
                print("=" * 70)
                print(f"✅ INTERNET RESTORED after {elapsed} seconds!")
                print("✅ Scraper resuming...")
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
            'dns',
            'net::err'
        ]
        return any(keyword in error_str for keyword in network_keywords)
    
    # ============================================================================
    # END NETWORK MONITORING
    # ============================================================================
    
    async def initialize(self):
        """Initialize Playwright browser (async)"""
        self.playwright = await async_playwright().start()
        await self._launch_browser()
    
    async def close(self):
        """Cleanup browser resources"""
        try:
            if self.browser:
                await self.browser.close()
                print("✅ Browser closed")
        except Exception as e:
            print(f"⚠️ Error closing browser: {e}")
        
        try:
            if self.playwright:
                await self.playwright.stop()
                print("✅ Playwright stopped")
        except Exception as e:
            print(f"⚠️ Error stopping playwright: {e}")
    
    async def _launch_browser(self):
        """Launch browser with or without proxy"""
        launch_options = {
            'headless': HEADLESS,
            'args': ['--no-sandbox', '--disable-setuid-sandbox']
        }
        
        self.browser = await self.playwright.chromium.launch(**launch_options)
    
    async def _get_context(self):
        """Create browser context with proxy rotation"""
        context_options = {'user_agent': USER_AGENT}
        
        if PROXIES and len(PROXIES) > 0:
            proxy = PROXIES[self.current_proxy_index % len(PROXIES)]
            context_options['proxy'] = {'server': proxy}
            self.current_proxy_index += 1
        
        return await self.browser.new_context(**context_options)
    
    def clean_website_url(self, url):
        """Extract root domain from URL, remove /news/, /blog/, etc."""
        if not url:
            return url
        
        try:
            parsed = urlparse(url)
            # Get root domain without paths
            root_url = f"{parsed.scheme}://{parsed.netloc}"
            
            # Check if path contains bad indicators
            bad_paths = ['/news/', '/blog/', '/article/', '/press/', '/media/', '/post/']
            if any(bad in parsed.path.lower() for bad in bad_paths):
                print(f"   🧹 Cleaned URL from: {url}")
                print(f"   🧹 Cleaned URL to: {root_url}")
                return root_url
            
            return url
        except:
            return url
    
    async def scrape_endole_page(self, company_number, company_name):
        """
        Scrape Endole public web page for website link
        """
        # Generate Endole URL
        company_slug = company_name.lower().replace(' ', '-').replace('limited', '').strip('-')
        endole_url = f"https://open.endole.co.uk/insight/company/{company_number}-{company_slug}"
        
        context = await self._get_context()
        page = await context.new_page()
        
        try:
            await page.goto(endole_url, timeout=REQUEST_TIMEOUT, wait_until='domcontentloaded')
            await asyncio.sleep(2)  # Let page settle
            
            # Look for website link on page
            website = ""
            try:
                # Try to find website element (adjust selector based on actual page structure)
                website_elem = await page.query_selector('a[href*="http"]:has-text("Website")')
                if not website_elem:
                    # Alternative: look for external links in company info section
                    links = await page.query_selector_all('a[href^="http"]')
                    for link in links:
                        href = await link.get_attribute('href')
                        if href and 'endole.co.uk' not in href and 'companieshouse.gov.uk' not in href:
                            website = validate_website(href, company_name=company_name)
                            if website:
                                website = self.clean_website_url(website)
                                break
            except:
                pass
            
            return website
        
        except Exception as e:
            return ""
        
        finally:
            await context.close()
            await asyncio.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
    
    async def scrape_website(self, website_url, company_name=""):
        """
        Wrapper method for compatibility with main.py
        Returns: dict with emails and phone_numbers lists
        """
        # Clean the URL before scraping
        website_url = self.clean_website_url(website_url)
        
        result = await self.scrape_company_website(website_url, company_name=company_name)
        
        # Convert to format main.py expects - return ALL emails/phones as comma-separated
        return {
            'emails': result.get('emails', []),
            'phone_numbers': result.get('phones', []),
            'facebook': result.get('facebook', ''),
            'linkedin': result.get('linkedin', ''),
            'instagram': result.get('instagram', ''),
            'twitter': result.get('twitter', '')
        }
    
    async def scrape_company_website(self, website_url, company_name=""):
        """
        Scrape company website for contact information
        Returns: dict with emails, phones (as lists), and social media links
        """
        result = {
            'emails': [],
            'phones': [],
            'facebook': '',
            'linkedin': '',
            'instagram': '',
            'twitter': ''
        }
        
        if not website_url:
            return result
        
        # Check internet before scraping
        if not self.check_internet():
            print(f"⚠️ No internet before scraping {website_url}")
            await self.wait_for_internet()
        
        context = await self._get_context()
        page = await context.new_page()
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                await page.goto(website_url, timeout=REQUEST_TIMEOUT, wait_until='domcontentloaded')
                await asyncio.sleep(2)
                
                # Get page content
                content = await page.content()
                
                # Extract emails - ✅ FIXED: Pass page object for visible text extraction
                emails = await self._extract_emails(content, page)
                result['emails'] = emails
                
                # Extract phones - ✅ FIXED: Pass page object for visible text extraction
                phones = await self._extract_phones(content, page)
                result['phones'] = phones
                
                # Extract social media - ✅ FIXED: Pass company_name for validation
                social = await self._extract_social_media(page, company_name)
                result.update(social)
                
                # If no contact info found, try /contact page
                if not result['emails'] and not result['phones']:
                    contact_result = await self._try_contact_page(page, website_url)
                    if contact_result:
                        if contact_result.get('emails'):
                            result['emails'].extend(contact_result['emails'])
                        if contact_result.get('phones'):
                            result['phones'].extend(contact_result['phones'])
                
                break  # Success, exit retry loop
            
            except PlaywrightTimeout as e:
                if self.is_network_error(str(e)):
                    print(f"⚠️ Network timeout while scraping: {str(e)[:100]}")
                    
                    if not self.check_internet():
                        print(f"⏸️ No internet connection detected")
                        await self.wait_for_internet()
                        
                        if attempt < max_retries - 1:
                            print(f"🔄 Retrying scrape (attempt {attempt + 2}/{max_retries})")
                            continue
                break
            
            except Exception as e:
                if self.is_network_error(str(e)):
                    print(f"⚠️ Network error while scraping: {str(e)[:100]}")
                    
                    if not self.check_internet():
                        print(f"⏸️ No internet connection detected")
                        await self.wait_for_internet()
                        
                        if attempt < max_retries - 1:
                            print(f"🔄 Retrying scrape (attempt {attempt + 2}/{max_retries})")
                            continue
                break
        
        await context.close()
        await asyncio.sleep(DELAY_BETWEEN_REQUESTS + random.uniform(-JITTER, JITTER))
        
        return result
    
    async def _extract_emails(self, content, page):
        """
        Extract and validate emails from page
        ✅ FIXED: Extract from VISIBLE TEXT only, not HTML source
        """
        emails = []
        
        # Method 1: Find mailto: links (MOST RELIABLE)
        try:
            mailto_links = await page.query_selector_all('a[href^="mailto:"]')
            for link in mailto_links:
                href = await link.get_attribute('href')
                if href:
                    email = validate_email(href)
                    if email and email not in emails:
                        emails.append(email)
        except:
            pass
        
        # Method 2: Extract from VISIBLE TEXT only (not HTML attributes)
        try:
            # ✅ FIX: Get only visible text, not HTML source code
            visible_text = await page.evaluate('''() => {
                // Get text from elements that typically contain contact info
                const elements = document.querySelectorAll('p, span, div, li, td, footer, header, address, [class*="contact"], [id*="contact"]');
                let text = '';
                elements.forEach(el => {
                    // Only get text if element is visible
                    const style = window.getComputedStyle(el);
                    if (style.display !== 'none' && style.visibility !== 'hidden' && el.offsetParent !== null) {
                        text += ' ' + (el.innerText || el.textContent || '');
                    }
                });
                return text;
            }''')
            
            # Search for emails in visible text only
            email_pattern = r'\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Z|a-z]{2,}\b'
            found_emails = re.findall(email_pattern, visible_text, re.IGNORECASE)
            
            for email in found_emails:
                validated = validate_email(email)
                if validated and validated not in emails:
                    # ✅ FIX: Additional filtering for system emails
                    skip_patterns = [
                        'example@', 'noreply@', 'no-reply@', 'support@wordpress',
                        'donotreply@', 'notification@', 'alert@',
                        '.png', '.jpg', '.jpeg', '.gif', '.svg',  # Image extensions
                        '@2x.', '@3x.',  # Retina images
                        'user@domain', 'name@domain', 'test@test'  # Fake emails
                    ]
                    
                    if not any(pattern in validated.lower() for pattern in skip_patterns):
                        emails.append(validated)
        
        except Exception as e:
            pass
        
        return emails[:5]
    
    async def _extract_phones(self, content, page):
        """
        Extract and validate UK phone numbers from page
        ✅ FIXED: Extract from VISIBLE TEXT only with strict UK patterns
        """
        phones = []
        
        # Method 1: Find tel: links (MOST RELIABLE)
        try:
            tel_links = await page.query_selector_all('a[href^="tel:"]')
            for link in tel_links:
                href = await link.get_attribute('href')
                if href:
                    phone = validate_phone(href)
                    if phone and phone not in phones:
                        phones.append(phone)
        except:
            pass
        
        # Method 2: Extract from VISIBLE TEXT only
        try:
            # ✅ FIX: Get only visible text from contact areas
            visible_text = await page.evaluate('''() => {
                // Get text from elements that typically contain phone numbers
                const elements = document.querySelectorAll('p, span, div, li, td, footer, header, address, [class*="phone"], [class*="tel"], [class*="contact"], [id*="phone"], [id*="tel"], [id*="contact"]');
                let text = '';
                elements.forEach(el => {
                    // Only get text if element is visible
                    const style = window.getComputedStyle(el);
                    if (style.display !== 'none' && style.visibility !== 'hidden' && el.offsetParent !== null) {
                        text += ' ' + (el.innerText || el.textContent || '');
                    }
                });
                return text;
            }''')
            
            # ✅ FIX: Use STRICT UK phone patterns only
            phone_patterns = [
                # International format with +44
                r'\+44\s?(?:\(0\))?\s?[1237]\d{1,4}\s?\d{3,4}\s?\d{3,4}',
                r'\+44\s?[1237]\d{8,9}',
                # UK format starting with 0 (only valid prefixes: 01, 02, 03, 07)
                r'\b0[1237]\d{1,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4}\b',
                r'\b0[1237]\d{8,9}\b',
                # Common business numbers (0800, 0808, 0845, 0844)
                r'\b08(?:00|08|4[345])\s?\d{3}\s?\d{3,4}\b',
            ]
            
            for pattern in phone_patterns:
                found_phones = re.findall(pattern, visible_text)
                for phone in found_phones:
                    # ✅ FIX: Skip if it looks like a product code (e.g., "05598908 180")
                    if re.search(r'\d{6,}\s+\d{3}', phone):
                        continue
                    
                    validated = validate_phone(phone)
                    if validated and validated not in phones:
                        phones.append(validated)
        
        except Exception as e:
            pass
        
        return phones[:3]
    
    async def _extract_social_media(self, page, company_name=""):
        """
        Extract social media links
        ✅ FIXED: Require company_name validation for accuracy
        """
        result = {
            'facebook': '',
            'linkedin': '',
            'instagram': '',
            'twitter': ''
        }
        
        # ✅ FIX: Log if no company name provided
        if not company_name:
            print(f"   ⚠️ No company_name provided for social media validation")
        
        # Find all links
        links = await page.query_selector_all('a[href]')
        
        # DEBUG: Track what we find
        found_links = {'facebook': [], 'linkedin': [], 'instagram': [], 'twitter': []}
        
        for link in links:
            href = await link.get_attribute('href') or ''
            
            if 'facebook.com' in href and not result['facebook']:
                found_links['facebook'].append(href)
                # ✅ FIX: Only validate WITH company_name (strict mode)
                if company_name:
                    validated = validate_social_media(href, 'facebook', company_name=company_name)
                    if validated:
                        result['facebook'] = validated
            
            elif 'linkedin.com' in href and not result['linkedin']:
                found_links['linkedin'].append(href)
                if company_name:
                    validated = validate_social_media(href, 'linkedin', company_name=company_name)
                    if validated:
                        result['linkedin'] = validated
            
            elif 'instagram.com' in href and not result['instagram']:
                found_links['instagram'].append(href)
                if company_name:
                    validated = validate_social_media(href, 'instagram', company_name=company_name)
                    if validated:
                        result['instagram'] = validated
            
            elif ('twitter.com' in href or 'x.com' in href) and not result['twitter']:
                found_links['twitter'].append(href)
                if company_name:
                    validated = validate_social_media(href, 'twitter', company_name=company_name)
                    if validated:
                        result['twitter'] = validated
        
        # DEBUG: Print what we found vs what passed validation
        print(f"\n🔍 SOCIAL MEDIA DEBUG for: {company_name}")
        for platform, links_list in found_links.items():
            if links_list:
                print(f"   Found {len(links_list)} {platform} link(s):")
                for link in links_list[:3]:  # Show first 3
                    print(f"      - {link}")
                print(f"   ✅ Validated result: {result[platform] or 'REJECTED'}")
            else:
                print(f"   ❌ No {platform} links found on page")
        
        return result
    
    async def _try_contact_page(self, page, base_url):
        """Try to visit /contact page for more info"""
        result = {'emails': [], 'phones': []}
        contact_paths = ['/contact', '/contact-us', '/about', '/about-us']
        
        for path in contact_paths:
            try:
                contact_url = base_url.rstrip('/') + path
                await page.goto(contact_url, timeout=REQUEST_TIMEOUT, wait_until='domcontentloaded')
                await asyncio.sleep(1)
                
                content = await page.content()
                
                emails = await self._extract_emails(content, page)
                if emails:
                    result['emails'].extend(emails)
                
                phones = await self._extract_phones(content, page)
                if phones:
                    result['phones'].extend(phones)
                
                if result['emails'] or result['phones']:
                    break
            
            except:
                continue
        
        return result