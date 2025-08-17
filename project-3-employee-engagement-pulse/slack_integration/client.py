import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SlackClient:
    def __init__(self, token: str = None):
        self.token = token or os.environ.get("SLACK_BOT_TOKEN")
        if not self.token:
            raise ValueError("Slack token not provided. Set SLACK_BOT_TOKEN environment variable.")
        self.client = WebClient(token=self.token)
        self._validate_connection()
    
    def _validate_connection(self):
        try:
            response = self.client.auth_test()
            logger.info(f"Connected to Slack as {response['user']}")
        except SlackApiError as e:
            logger.error(f"Failed to connect to Slack: {e.response['error']}")
            raise
    
    def get_channels(self, include_private: bool = False) -> List[Dict]:
        try:
            channels = []
            cursor = None
            
            while True:
                response = self.client.conversations_list(
                    exclude_archived=True,
                    limit=200,
                    cursor=cursor,
                    types="public_channel,private_channel" if include_private else "public_channel"
                )
                
                channels.extend(response['channels'])
                
                cursor = response.get('response_metadata', {}).get('next_cursor')
                if not cursor:
                    break
            
            return channels
        except SlackApiError as e:
            error_msg = e.response['error']
            logger.error(f"Error fetching channels: {error_msg}")
            if error_msg == 'missing_scope':
                logger.error("Please add 'channels:read' scope to your Slack app OAuth permissions")
                logger.error("Visit: https://api.slack.com/apps and update your app's OAuth & Permissions")
            return []
    
    def get_messages(self, channel_id: str, start_time: datetime = None, 
                    end_time: datetime = None) -> List[Dict]:
        try:
            messages = []
            cursor = None
            
            # Default to last 14 days if no start time provided
            if not start_time:
                start_time = datetime.now() - timedelta(days=14)
            
            oldest = str(start_time.timestamp())
            latest = str(end_time.timestamp()) if end_time else None
            
            while True:
                response = self.client.conversations_history(
                    channel=channel_id,
                    oldest=oldest,
                    latest=latest,
                    cursor=cursor,
                    limit=200
                )
                
                messages.extend(response['messages'])
                
                cursor = response.get('response_metadata', {}).get('next_cursor')
                if not cursor:
                    break
            
            # Enrich messages with thread replies and reactions
            enriched_messages = []
            for msg in messages:
                enriched_msg = msg.copy()
                
                # Get thread replies if message has threads
                if msg.get('thread_ts') and msg.get('reply_count', 0) > 0:
                    thread_messages = self.get_thread_replies(channel_id, msg['thread_ts'])
                    enriched_msg['thread_messages'] = thread_messages
                
                # Get user info
                if 'user' in msg:
                    user_info = self.get_user_info(msg['user'])
                    enriched_msg['user_info'] = user_info
                
                enriched_messages.append(enriched_msg)
            
            return enriched_messages
            
        except SlackApiError as e:
            logger.error(f"Error fetching messages: {e.response['error']}")
            return []
    
    def get_thread_replies(self, channel_id: str, thread_ts: str) -> List[Dict]:
        try:
            response = self.client.conversations_replies(
                channel=channel_id,
                ts=thread_ts,
                limit=200
            )
            # Return all except the parent message (first one)
            return response['messages'][1:] if len(response['messages']) > 1 else []
        except SlackApiError as e:
            logger.error(f"Error fetching thread replies: {e.response['error']}")
            return []
    
    def get_user_info(self, user_id: str) -> Optional[Dict]:
        try:
            response = self.client.users_info(user=user_id)
            user = response['user']
            return {
                'id': user['id'],
                'name': user.get('real_name', user.get('name', 'Unknown')),
                'display_name': user.get('profile', {}).get('display_name', ''),
                'team': user.get('team_id'),
                'is_bot': user.get('is_bot', False)
            }
        except SlackApiError as e:
            logger.error(f"Error fetching user info: {e.response['error']}")
            return None
    
    def get_channel_info(self, channel_id: str) -> Optional[Dict]:
        try:
            response = self.client.conversations_info(channel=channel_id)
            return response['channel']
        except SlackApiError as e:
            logger.error(f"Error fetching channel info: {e.response['error']}")
            return None