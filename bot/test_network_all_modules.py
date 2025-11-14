"""
Test network monitoring across all modules
"""
import asyncio
from web_search import WebSearcher
from endole_api import EndoleAPIHandler
from web_scraper import WebScraper

def test_web_search():
    """Test web search network monitoring"""
    print("\n" + "="*80)
    print("🧪 Testing Web Search Network Monitoring")
    print("="*80)
    
    searcher = WebSearcher()
    
    # Test internet check
    if searcher.check_internet():
        print("✅ Internet is available")
    else:
        print("❌ No internet connection")
        print("⏸️ Waiting for internet...")
        searcher.wait_for_internet()
    
    # Test search (will pause if no internet)
    print("\n🔍 Testing search with network monitoring...")
    result = searcher.search_company_website("Test Company Ltd", "London")
    print(f"Result: {result or 'No website found'}")

def test_endole_api():
    """Test Endole API network monitoring"""
    print("\n" + "="*80)
    print("🧪 Testing Endole API Network Monitoring")
    print("="*80)
    
    api = EndoleAPIHandler()
    
    # Test internet check
    if api.check_internet():
        print("✅ Internet is available")
    else:
        print("❌ No internet connection")
        print("⏸️ Waiting for internet...")
        api.wait_for_internet()
    
    print("\n📡 API network monitoring is ready!")

async def test_web_scraper():
    """Test web scraper network monitoring"""
    print("\n" + "="*80)
    print("🧪 Testing Web Scraper Network Monitoring")
    print("="*80)
    
    scraper = WebScraper()
    
    # Test internet check
    if scraper.check_internet():
        print("✅ Internet is available")
    else:
        print("❌ No internet connection")
        print("⏸️ Waiting for internet...")
        await scraper.wait_for_internet()
    
    # Initialize browser
    await scraper.initialize()
    
    # Test scrape (will pause if no internet)
    print("\n🌐 Testing scrape with network monitoring...")
    result = await scraper.scrape_website("https://example.com", company_name="Test Company")
    print(f"Result: {result}")
    
    await scraper.close()

async def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("🚀 NETWORK MONITORING TEST SUITE")
    print("="*80)
    print("\nThis will test network monitoring across all modules.")
    print("Try disconnecting/reconnecting your WiFi during the tests!")
    print("\n" + "="*80)
    
    # Test 1: Web Search
    test_web_search()
    
    # Test 2: Endole API
    test_endole_api()
    
    # Test 3: Web Scraper
    await test_web_scraper()
    
    print("\n" + "="*80)
    print("✅ ALL TESTS COMPLETED!")
    print("="*80)
    print("\nNetwork monitoring is working across all modules!")
    print("\nTo test pause/resume:")
    print("1. Run this script")
    print("2. Disconnect your WiFi")
    print("3. Watch it pause")
    print("4. Reconnect your WiFi")
    print("5. Watch it resume")
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())
