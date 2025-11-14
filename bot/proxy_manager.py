import random
from typing import Optional, List
from logger_config import setup_logger

logger = setup_logger(__name__)

class ProxyManager:
    """Manages proxy rotation for requests"""
    
    def __init__(self, proxies: Optional[List[str]] = None):
        """Initialize proxy manager with proxy list"""
        self.proxies = proxies or []
        self.current_index = 0
        logger.info(f"ProxyManager initialized with {len(self.proxies)} proxies")
    
    def get_next_proxy(self) -> Optional[str]:
        """Get next proxy in rotation"""
        if not self.proxies:
            return None
        
        proxy = self.proxies[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.proxies)
        return proxy
    
    def get_random_proxy(self) -> Optional[str]:
        """Get random proxy from list"""
        if not self.proxies:
            return None
        return random.choice(self.proxies)
    
    def add_proxy(self, proxy: str) -> None:
        """Add proxy to the list"""
        if proxy not in self.proxies:
            self.proxies.append(proxy)
            logger.debug(f"Proxy added: {proxy}")
    
    def remove_proxy(self, proxy: str) -> None:
        """Remove proxy from the list"""
        if proxy in self.proxies:
            self.proxies.remove(proxy)
            logger.debug(f"Proxy removed: {proxy}")
    
    def load_proxies_from_file(self, file_path: str) -> None:
        """Load proxies from file (one per line)"""
        try:
            with open(file_path, 'r') as f:
                self.proxies = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(self.proxies)} proxies from {file_path}")
        except FileNotFoundError:
            logger.error(f"Proxy file not found: {file_path}")
