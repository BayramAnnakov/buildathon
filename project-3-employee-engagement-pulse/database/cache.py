import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import json
import os
from typing import Optional, Dict, List
import logging

logger = logging.getLogger(__name__)


class SentimentCache:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or os.environ.get('DATABASE_PATH', './sentiment_cache.db')
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                channel_id TEXT,
                channel_name TEXT,
                user_id TEXT,
                user_name TEXT,
                text TEXT,
                timestamp REAL,
                sentiment_score REAL,
                final_sentiment REAL,
                burnout_indicators TEXT,
                emotional_tone TEXT,
                processed_at TIMESTAMP,
                UNIQUE(message_id, channel_id)
            )
        ''')
        
        # Create analysis cache table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_cache (
                cache_key TEXT PRIMARY KEY,
                data TEXT,
                created_at TIMESTAMP,
                expires_at TIMESTAMP
            )
        ''')
        
        # Create channel config table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channel_config (
                channel_id TEXT PRIMARY KEY,
                channel_name TEXT,
                is_active BOOLEAN DEFAULT 1,
                last_fetched TIMESTAMP,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_messages(self, messages_df: pd.DataFrame):
        if messages_df.empty:
            return
        
        conn = sqlite3.connect(self.db_path)
        
        # Prepare data for insertion
        messages_df = messages_df.copy()
        messages_df['processed_at'] = datetime.now()
        
        # Convert all complex types (lists, dicts) to JSON strings
        for col in messages_df.columns:
            if messages_df[col].dtype == 'object':
                messages_df[col] = messages_df[col].apply(
                    lambda x: json.dumps(x) if isinstance(x, (list, dict)) else str(x) if x is not None else ''
                )
        
        # Select only columns that exist in the database schema
        db_columns = ['message_id', 'channel_id', 'channel_name', 'user_id', 'user_name', 
                     'text', 'timestamp', 'sentiment_score', 'final_sentiment', 
                     'burnout_indicators', 'emotional_tone', 'processed_at']
        
        # Keep only columns that exist in both DataFrame and schema
        columns_to_save = [col for col in db_columns if col in messages_df.columns]
        messages_to_save = messages_df[columns_to_save]
        
        # Save to database
        try:
            messages_to_save.to_sql('messages', conn, if_exists='replace', index=False)
            logger.info(f"Saved {len(messages_to_save)} messages to cache")
        except Exception as e:
            logger.error(f"Error saving messages to cache: {e}")
        finally:
            conn.close()
    
    def get_cached_messages(self, channel_ids: List[str], hours_back: int = 24) -> Optional[pd.DataFrame]:
        conn = sqlite3.connect(self.db_path)
        
        cutoff_time = (datetime.now() - timedelta(hours=hours_back)).timestamp()
        channel_list = "','".join(channel_ids)
        
        query = f"""
            SELECT * FROM messages 
            WHERE channel_id IN ('{channel_list}')
            AND timestamp > {cutoff_time}
            ORDER BY timestamp DESC
        """
        
        try:
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            if not df.empty:
                # Parse JSON fields
                if 'burnout_indicators' in df.columns:
                    df['burnout_indicators'] = df['burnout_indicators'].apply(
                        lambda x: json.loads(x) if x and x != 'None' else []
                    )
                logger.info(f"Retrieved {len(df)} cached messages")
                return df
            
        except Exception as e:
            logger.error(f"Error retrieving cached messages: {e}")
            conn.close()
        
        return None
    
    def save_analysis_cache(self, key: str, data: Dict, ttl_hours: int = 1):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        expires_at = datetime.now() + timedelta(hours=ttl_hours)
        
        cursor.execute('''
            INSERT OR REPLACE INTO analysis_cache (cache_key, data, created_at, expires_at)
            VALUES (?, ?, ?, ?)
        ''', (key, json.dumps(data), datetime.now(), expires_at))
        
        conn.commit()
        conn.close()
    
    def get_analysis_cache(self, key: str) -> Optional[Dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT data FROM analysis_cache 
            WHERE cache_key = ? AND expires_at > ?
        ''', (key, datetime.now()))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return json.loads(result[0])
        return None
    
    def save_channel_config(self, channel_id: str, channel_name: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO channel_config (channel_id, channel_name, is_active, last_fetched)
            VALUES (?, ?, 1, ?)
        ''', (channel_id, channel_name, datetime.now()))
        
        conn.commit()
        conn.close()
    
    def get_active_channels(self) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT channel_id, channel_name, last_fetched 
            FROM channel_config 
            WHERE is_active = 1
        ''')
        
        channels = []
        for row in cursor.fetchall():
            channels.append({
                'id': row[0],
                'name': row[1],
                'last_fetched': row[2]
            })
        
        conn.close()
        return channels
    
    def cleanup_old_data(self, days_to_keep: int = 30):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_time = (datetime.now() - timedelta(days=days_to_keep)).timestamp()
        
        # Delete old messages
        cursor.execute('DELETE FROM messages WHERE timestamp < ?', (cutoff_time,))
        
        # Delete expired cache
        cursor.execute('DELETE FROM analysis_cache WHERE expires_at < ?', (datetime.now(),))
        
        conn.commit()
        rows_deleted = cursor.rowcount
        conn.close()
        
        logger.info(f"Cleaned up {rows_deleted} old records")