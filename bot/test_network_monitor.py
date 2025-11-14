"""
Test script to verify network monitoring functionality
This will simulate the pause/resume behavior
"""
import asyncio
import socket
import time
from logger_config import setup_logger

logger = setup_logger(__name__)

def check_internet(timeout=5):
    """Check if internet is available"""
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=timeout)
        return True
    except OSError:
        return False

async def wait_for_internet():
    """Wait for internet to return"""
    if check_internet():
        return True
    
    logger.warning("=" * 70)
    logger.warning("⏸️  INTERNET CONNECTION LOST - BOT PAUSED")
    logger.warning("⏸️  Waiting for connection to resume...")
    logger.warning("=" * 70)
    
    start_time = time.time()
    check_count = 0
    
    while True:
        check_count += 1
        elapsed = int(time.time() - start_time)
        
        await asyncio.sleep(10)
        
        if check_internet():
            logger.info("=" * 70)
            logger.info(f"✅ INTERNET RESTORED after {elapsed} seconds!")
            logger.info("✅ Bot resuming work...")
            logger.info("=" * 70)
            return True
        
        if check_count % 3 == 0:
            minutes = elapsed // 60
            seconds = elapsed % 60
            if minutes > 0:
                logger.info(f"⏳ Still waiting... ({minutes}m {seconds}s elapsed)")
            else:
                logger.info(f"⏳ Still waiting... ({seconds}s elapsed)")

async def test_network_monitoring():
    """Test the network monitoring"""
    logger.info("🧪 Testing Network Monitoring")
    logger.info("=" * 70)
    
    # Test 1: Check if internet is available
    if check_internet():
        logger.info("✅ Internet is available")
    else:
        logger.warning("❌ No internet connection detected")
        logger.info("⏸️  Waiting for internet...")
        await wait_for_internet()
    
    logger.info("\n" + "=" * 70)
    logger.info("🎉 Network monitoring test completed!")
    logger.info("=" * 70)
    logger.info("\nTo test pause/resume:")
    logger.info("1. Run this script")
    logger.info("2. Disconnect your internet")
    logger.info("3. Watch it pause and wait")
    logger.info("4. Reconnect your internet")
    logger.info("5. Watch it resume automatically")

if __name__ == "__main__":
    asyncio.run(test_network_monitoring())
