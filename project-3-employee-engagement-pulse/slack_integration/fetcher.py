from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd
import emoji
import re
import time
from .client import SlackClient
from utils.logging_config import get_logger

logger = get_logger(__name__)


class MessageFetcher:
    def __init__(self, slack_client: SlackClient):
        self.slack = slack_client
        self.emoji_pattern = re.compile(r':([a-z0-9_+-]+):')
    
    def fetch_channel_messages(self, channel_ids: List[str], 
                              lookback_days: int = 14,
                              include_bots: bool = False) -> pd.DataFrame:
        all_messages = []
        start_time = datetime.now() - timedelta(days=lookback_days)
        
        for channel_id in channel_ids:
            logger.info(f"Fetching messages from channel {channel_id}")
            channel_info = self.slack.get_channel_info(channel_id)
            channel_name = channel_info['name'] if channel_info else channel_id
            
            messages = self.slack.get_messages(channel_id, start_time=start_time)
            
            for msg in messages:
                # Skip bot messages if include_bots is False
                is_bot = msg.get('bot_id') is not None or msg.get('user_info', {}).get('is_bot', False)
                if not include_bots and is_bot:
                    logger.debug(f"Skipping bot message from {msg.get('bot_id', msg.get('user', 'unknown'))}")
                    continue
                
                processed_msg = self._process_message(msg, channel_id, channel_name)
                all_messages.append(processed_msg)
                
                # Process thread messages if they exist
                if 'thread_messages' in msg:
                    for thread_msg in msg['thread_messages']:
                        thread_is_bot = thread_msg.get('bot_id') is not None or thread_msg.get('user_info', {}).get('is_bot', False)
                        if not include_bots and thread_is_bot:
                            continue
                        processed_thread = self._process_message(
                            thread_msg, channel_id, channel_name, is_thread=True
                        )
                        all_messages.append(processed_thread)
        
        df = pd.DataFrame(all_messages)
        if not df.empty:
            # Convert Unix timestamp (seconds since epoch) to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
            # Filter out invalid dates (anything before 2020)
            df = df[df['timestamp'] >= pd.Timestamp('2020-01-01')]
            df = df.sort_values('timestamp')
        
        return df
    
    def _process_message(self, msg: Dict, channel_id: str, 
                        channel_name: str, is_thread: bool = False) -> Dict:
        # Extract emojis from text
        text = msg.get('text', '')
        text_emojis = self._extract_emojis(text)
        custom_emojis = self.emoji_pattern.findall(text)
        
        # Extract reactions
        reactions = []
        reaction_count = 0
        if 'reactions' in msg:
            for reaction in msg['reactions']:
                reactions.append({
                    'name': reaction['name'],
                    'count': reaction['count'],
                    'users': reaction.get('users', [])
                })
                reaction_count += reaction['count']
        
        return {
            'message_id': msg.get('ts', ''),
            'channel_id': channel_id,
            'channel_name': channel_name,
            'user_id': msg.get('user', ''),
            'user_name': msg.get('user_info', {}).get('name', 'Unknown'),
            'text': text,
            'timestamp': float(msg.get('ts', time.time())),
            'is_thread': is_thread,
            'thread_ts': msg.get('thread_ts'),
            'text_emojis': text_emojis,
            'custom_emojis': custom_emojis,
            'reactions': reactions,
            'reaction_count': reaction_count,
            'has_reactions': len(reactions) > 0,
            'word_count': len(text.split()),
            'message_type': msg.get('subtype', 'message')
        }
    
    def _extract_emojis(self, text: str) -> List[str]:
        emojis = []
        for char in text:
            if emoji.is_emoji(char):
                emojis.append(char)
        return emojis
    
    def get_message_stats(self, df: pd.DataFrame) -> Dict:
        if df.empty:
            return {}
        
        stats = {
            'total_messages': len(df),
            'unique_users': df['user_id'].nunique(),
            'channels_analyzed': df['channel_id'].nunique(),
            'date_range': {
                'start': df['timestamp'].min().isoformat(),
                'end': df['timestamp'].max().isoformat()
            },
            'messages_with_reactions': df['has_reactions'].sum(),
            'total_reactions': df['reaction_count'].sum(),
            'thread_messages': df['is_thread'].sum(),
            'avg_message_length': df['word_count'].mean()
        }
        
        return stats