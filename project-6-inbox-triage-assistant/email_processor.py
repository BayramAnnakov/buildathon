import base64
from datetime import datetime
import re
from typing import List, Dict, Any
import pandas as pd

def get_message_details(service, msg_id):
    """Get details of a single email message"""
    try:
        message = service.users().messages().get(
            userId='me', 
            id=msg_id,
            format='full'
        ).execute()
        
        # Extract headers
        headers = message['payload'].get('headers', [])
        header_dict = {h['name']: h['value'] for h in headers}
        
        # Extract body
        body = extract_body(message['payload'])
        
        # Extract metadata
        return {
            'id': msg_id,
            'thread_id': message.get('threadId', ''),
            'subject': header_dict.get('Subject', 'No Subject'),
            'from': header_dict.get('From', ''),
            'to': header_dict.get('To', ''),
            'date': header_dict.get('Date', ''),
            'snippet': message.get('snippet', ''),
            'body': body,
            'labels': message.get('labelIds', []),
            'size_estimate': message.get('sizeEstimate', 0),
            'internal_date': message.get('internalDate', ''),
        }
    except Exception as e:
        print(f"Error getting message {msg_id}: {e}")
        return None

def extract_body(payload):
    """Extract body from email payload"""
    body = ''
    
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body']['data']
                body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            elif part['mimeType'] == 'text/html' and not body:
                data = part['body']['data']
                html = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                # Simple HTML to text conversion
                body = re.sub('<[^<]+?>', '', html)
    elif payload['body'].get('data'):
        body = base64.urlsafe_b64decode(
            payload['body']['data']).decode('utf-8', errors='ignore')
    
    return body[:2000]  # Limit body size for processing

def fetch_emails(service, max_results=200, progress_callback=None):
    """Fetch the last N emails from inbox with optional progress updates"""
    try:
        # Get list of messages
        if progress_callback:
            progress_callback("📧 Getting email list from Gmail...", 5)
        
        results = service.users().messages().list(
            userId='me',
            maxResults=max_results,
            q='in:inbox'  # Only fetch inbox emails
        ).execute()
        
        messages = results.get('messages', [])
        
        if not messages:
            return []
        
        # Fetch details for each message
        email_list = []
        total_messages = len(messages)
        
        for i, msg in enumerate(messages):
            # Update progress for each email
            if progress_callback:
                # Progress from 5% to 30% during email fetching
                fetch_progress = 5 + ((i + 1) / total_messages) * 25
                progress_callback(
                    f"📥 Fetching email {i+1}/{total_messages}...", 
                    fetch_progress
                )
            elif i % 20 == 0:
                # Fallback to print if no callback
                print(f"Fetching email {i+1}/{total_messages}...")
            
            details = get_message_details(service, msg['id'])
            if details:
                email_list.append(details)
        
        if progress_callback:
            progress_callback(f"✅ Fetched {len(email_list)} emails successfully", 30)
        
        return email_list
    
    except Exception as e:
        print(f"Error fetching emails: {e}")
        return []

def parse_email_metadata(emails: List[Dict]) -> pd.DataFrame:
    """Convert email list to DataFrame with parsed metadata"""
    df_data = []
    
    for email in emails:
        # Parse date with multiple format attempts
        date_obj = None
        if email.get('date'):
            date_str = email['date']
            # Try different date formats
            date_formats = [
                '%a, %d %b %Y %H:%M:%S',
                '%d %b %Y %H:%M:%S',
                '%Y-%m-%d %H:%M:%S',
                '%a, %d %b %Y %H:%M:%S %z',
                '%d %b %Y %H:%M:%S %z'
            ]
            
            for fmt in date_formats:
                try:
                    # Handle timezone info
                    if '+' in date_str or '-' in date_str[-6:]:
                        # Remove timezone for simple parsing
                        date_str_clean = date_str.rsplit(' ', 1)[0] if '(' in date_str else date_str.rsplit(' ', 1)[0]
                        date_obj = datetime.strptime(date_str_clean[:31], fmt[:19])
                    else:
                        date_obj = datetime.strptime(date_str[:31], fmt)
                    break
                except:
                    continue
            
            # If still no date, try using internal date
            if not date_obj and email.get('internal_date'):
                try:
                    # Gmail internal date is in milliseconds
                    timestamp = int(email['internal_date']) / 1000
                    date_obj = datetime.fromtimestamp(timestamp)
                except:
                    pass
            
            # Ensure datetime is naive (no timezone) for consistency
            if date_obj and date_obj.tzinfo is not None:
                date_obj = date_obj.replace(tzinfo=None)
        
        # Extract sender name and email
        from_str = email['from']
        sender_name = from_str.split('<')[0].strip().strip('"')
        sender_email = re.findall(r'<(.+?)>', from_str)
        sender_email = sender_email[0] if sender_email else from_str
        
        df_data.append({
            'id': email['id'],
            'thread_id': email['thread_id'],
            'subject': email['subject'],
            'sender_name': sender_name,
            'sender_email': sender_email,
            'date': date_obj,
            'snippet': email['snippet'],
            'body': email['body'],
            'labels': ','.join(email['labels']),
            'size': email['size_estimate']
        })
    
    return pd.DataFrame(df_data)

def archive_emails(service, email_ids: List[str]):
    """Archive multiple emails by removing INBOX label"""
    archived_count = 0
    failed_ids = []
    
    for email_id in email_ids:
        try:
            service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'removeLabelIds': ['INBOX']}
            ).execute()
            archived_count += 1
        except Exception as e:
            print(f"Failed to archive {email_id}: {e}")
            failed_ids.append(email_id)
    
    return archived_count, failed_ids

def batch_archive_emails(service, email_ids: List[str], batch_size=50):
    """Archive emails in batches for better performance"""
    total_archived = 0
    all_failed = []
    
    for i in range(0, len(email_ids), batch_size):
        batch = email_ids[i:i+batch_size]
        archived, failed = archive_emails(service, batch)
        total_archived += archived
        all_failed.extend(failed)
    
    return total_archived, all_failed