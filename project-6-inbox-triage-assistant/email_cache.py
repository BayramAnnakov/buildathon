"""
Email Caching Module for Inbox Triage Assistant
Provides caching functionality to speed up re-processing
"""

import os
import pickle
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from pathlib import Path
import hashlib

class EmailCache:
    """Email cache manager with automatic expiry"""
    
    def __init__(self, cache_dir: str = ".cache", expiry_hours: int = 24):
        """
        Initialize email cache
        
        Args:
            cache_dir: Directory to store cache files
            expiry_hours: Cache expiry time in hours
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.expiry_hours = expiry_hours
        self.cache_file = self.cache_dir / "emails_cache.pkl"
        self.metadata_file = self.cache_dir / "cache_metadata.json"
    
    def _get_cache_key(self, user_email: str, num_emails: int) -> str:
        """Generate unique cache key based on user and email count"""
        key_string = f"{user_email}_{num_emails}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _is_cache_valid(self) -> bool:
        """Check if cache exists and is not expired"""
        if not self.cache_file.exists() or not self.metadata_file.exists():
            return False
        
        try:
            with open(self.metadata_file, 'r') as f:
                metadata = json.load(f)
            
            cached_time = datetime.fromisoformat(metadata['cached_at'])
            expiry_time = cached_time + timedelta(hours=self.expiry_hours)
            
            return datetime.now() < expiry_time
        except Exception:
            return False
    
    def get_cached_emails(self, user_email: str, num_emails: int) -> Optional[List[Dict]]:
        """
        Retrieve cached emails if available and valid
        
        Args:
            user_email: User's email address
            num_emails: Number of emails requested
            
        Returns:
            List of cached emails or None if cache miss
        """
        if not self._is_cache_valid():
            return None
        
        try:
            with open(self.metadata_file, 'r') as f:
                metadata = json.load(f)
            
            # Check if cache matches request
            cache_key = self._get_cache_key(user_email, num_emails)
            if metadata.get('cache_key') != cache_key:
                return None
            
            # Load cached emails
            with open(self.cache_file, 'rb') as f:
                emails = pickle.load(f)
            
            print(f"✅ Cache hit! Loaded {len(emails)} emails from cache")
            print(f"📅 Cached at: {metadata['cached_at']}")
            print(f"⏰ Expires at: {metadata['expires_at']}")
            
            return emails
            
        except Exception as e:
            print(f"❌ Error loading cache: {e}")
            return None
    
    def save_emails_to_cache(self, emails: List[Dict], user_email: str, num_emails: int) -> bool:
        """
        Save emails to cache
        
        Args:
            emails: List of email dictionaries
            user_email: User's email address
            num_emails: Number of emails requested
            
        Returns:
            True if successfully cached, False otherwise
        """
        try:
            # Save emails
            with open(self.cache_file, 'wb') as f:
                pickle.dump(emails, f)
            
            # Save metadata
            cached_at = datetime.now()
            expires_at = cached_at + timedelta(hours=self.expiry_hours)
            
            metadata = {
                'cache_key': self._get_cache_key(user_email, num_emails),
                'user_email': user_email,
                'num_emails': num_emails,
                'actual_count': len(emails),
                'cached_at': cached_at.isoformat(),
                'expires_at': expires_at.isoformat(),
                'expiry_hours': self.expiry_hours
            }
            
            with open(self.metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"✅ Cached {len(emails)} emails successfully")
            print(f"⏰ Cache expires in {self.expiry_hours} hours")
            
            return True
            
        except Exception as e:
            print(f"❌ Error saving cache: {e}")
            return False
    
    def clear_cache(self) -> bool:
        """Clear all cached data"""
        try:
            if self.cache_file.exists():
                self.cache_file.unlink()
            if self.metadata_file.exists():
                self.metadata_file.unlink()
            
            print("🗑️ Cache cleared successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error clearing cache: {e}")
            return False
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get information about current cache"""
        if not self._is_cache_valid():
            return {
                'valid': False,
                'message': 'No valid cache available'
            }
        
        try:
            with open(self.metadata_file, 'r') as f:
                metadata = json.load(f)
            
            cached_at = datetime.fromisoformat(metadata['cached_at'])
            expires_at = datetime.fromisoformat(metadata['expires_at'])
            time_remaining = expires_at - datetime.now()
            
            # Get cache file size
            cache_size = self.cache_file.stat().st_size / (1024 * 1024)  # MB
            
            return {
                'valid': True,
                'user_email': metadata.get('user_email', 'Unknown'),
                'num_emails': metadata.get('actual_count', 0),
                'cached_at': cached_at.strftime('%Y-%m-%d %H:%M:%S'),
                'expires_at': expires_at.strftime('%Y-%m-%d %H:%M:%S'),
                'time_remaining': str(time_remaining).split('.')[0],
                'cache_size_mb': round(cache_size, 2)
            }
            
        except Exception as e:
            return {
                'valid': False,
                'message': f'Error reading cache info: {e}'
            }

# Singleton instance
_cache_instance = None

def get_email_cache(cache_dir: str = ".cache", expiry_hours: int = 24) -> EmailCache:
    """Get or create email cache instance"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = EmailCache(cache_dir, expiry_hours)
    return _cache_instance