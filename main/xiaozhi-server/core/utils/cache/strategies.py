"""
Cache policy and data structure definition
"""

import time
from enum import Enum
from typing import Any, Optional
from dataclasses import dataclass


class CacheStrategy(Enum):
    """Cache Policy Count"""

    TTL = "ttl"  #Due to Expiry
    LRU = "lru"  #Most recently used
    FIXED_SIZE = "fixed_size"  #Fixed Size
    TTL_LRU = "ttl_lru"  #TTL + LRUMixed Policy


@dataclass
class CacheEntry:
    """Cache Entry Data Structure"""

    value: Any
    timestamp: float
    ttl: Optional[float] = None  #Lifetime (seconds)
    access_count: int = 0
    last_access: float = None

    def __post_init__(self):
        if self.last_access is None:
            self.last_access = self.timestamp

    def is_expired(self) -> bool:
        """Check for expiry"""
        if self.ttl is None:
            return False
        return time.time() - self.timestamp > self.ttl

    def touch(self):
        """Update access time and count"""
        self.last_access = time.time()
        self.access_count += 1
