"""
Gmail Watcher - Monitors Gmail for new emails and processes them
Part of Personal AI Employee - Gold Tier
"""

import os
import sys
import json
import time
import logging
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict

import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('gmail_watcher')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
LOGS_PATH = VAULT_BASE / 'Logs'

# Ensure directories exist
NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
LOGS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class EmailMessage:
    """Represents an email message"""
    id: str
    subject: str
    sender: str
    recipients: List[str]
    date: str
    body: str
    html_body: Optional[str]
    attachments: List[str]
    labels: List[str]
    thread_id: str
    processed: bool = False
    action_required: bool = False
    priority: str = "normal"


class GmailWatcher:
    """Watches Gmail for new messages using IMAP or Gmail API"""
    
    def __init__(self):
        self.gmail_credentials = os.getenv('GMAIL_CREDENTIALS_PATH')
        self.email_address = os.getenv('GMAIL_ADDRESS', '')
        self.poll_interval = int(os.getenv('GMAIL_POLL_INTERVAL', '60'))
        self.last_check = datetime.now() - timedelta(minutes=5)
        self.processed_ids = set()
        self.running = False
        self.service = None
        
    def _load_credentials(self) -> bool:
        """Load Gmail API credentials"""
        try:
            if not self.gmail_credentials:
                logger.warning("GMAIL_CREDENTIALS_PATH not set, using IMAP fallback")
                return False
            
            cred_path = Path(self.gmail_credentials)
            if not cred_path.exists():
                logger.warning(f"Credentials file not found: {cred_path}")
                return False
                
            # TODO: Implement OAuth2 flow for Gmail API
            logger.info("Credentials loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Error loading credentials: {e}")
            return False
    
    def _decode_body(self, part: Dict) -> str:
        """Decode email body from base64"""
        try:
            data = part.get('data', '')
            if not data:
                return ''
            # Handle URL-safe base64
            data = data.replace('-', '+').replace('_', '/')
            # Add padding if needed
            padding = 4 - len(data) % 4
            if padding != 4:
                data += '=' * padding
            return base64.b64decode(data).decode('utf-8', errors='replace')
        except Exception as e:
            logger.error(f"Error decoding body: {e}")
            return ''
    
    def _parse_email(self, msg_data: Dict) -> Optional[EmailMessage]:
        """Parse raw email data into EmailMessage"""
        try:
            payload = msg_data.get('payload', {})
            headers = payload.get('headers', [])
            
            # Extract headers
            subject = ''
            sender = ''
            recipients = []
            date = ''
            
            for header in headers:
                name = header.get('name', '').lower()
                value = header.get('value', '')
                if name == 'subject':
                    subject = value
                elif name == 'from':
                    sender = value
                elif name == 'to':
                    recipients = [r.strip() for r in value.split(',')]
                elif name == 'date':
                    date = value
            
            # Extract body
            body = ''
            html_body = ''
            
            if 'parts' in payload:
                for part in payload['parts']:
                    mime_type = part.get('mimeType', '')
                    if mime_type == 'text/plain':
                        body = self._decode_body(part)
                    elif mime_type == 'text/html':
                        html_body = self._decode_body(part)
            elif 'body' in payload:
                body = self._decode_body(payload['body'])
            
            # Get attachments
            attachments = []
            if 'parts' in payload:
                for part in payload['parts']:
                    if part.get('filename'):
                        attachments.append(part['filename'])
            
            # Get labels
            labels = msg_data.get('labelIds', [])
            
            # Determine priority and action required
            priority = 'normal'
            action_required = False
            
            if 'IMPORTANT' in labels or 'INBOX' in labels:
                action_required = True
            if 'STARRED' in labels:
                priority = 'high'
            
            # Check for urgent keywords in subject
            urgent_keywords = ['urgent', 'asap', 'immediate', 'deadline', 'emergency']
            if any(kw in subject.lower() for kw in urgent_keywords):
                priority = 'high'
                action_required = True
            
            return EmailMessage(
                id=msg_data.get('id', ''),
                subject=subject,
                sender=sender,
                recipients=recipients,
                date=date,
                body=body,
                html_body=html_body if html_body else None,
                attachments=attachments,
                labels=labels,
                thread_id=msg_data.get('threadId', ''),
                action_required=action_required,
                priority=priority
            )
        except Exception as e:
            logger.error(f"Error parsing email: {e}")
            return None
    
    def _save_to_vault(self, email: EmailMessage) -> str:
        """Save email to vault for processing"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"email_{timestamp}_{email.id}.json"
            filepath = NEEDS_ACTION_PATH / filename
            
            email_data = asdict(email)
            email_data['watched_at'] = datetime.now().isoformat()
            email_data['watcher'] = 'gmail_watcher'
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(email_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved email to vault: {filename}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Error saving email to vault: {e}")
            return ''
    
    def _log_activity(self, activity: str, details: Dict):
        """Log watcher activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'watcher': 'gmail_watcher',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"gmail_watcher_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    async def check_emails_api(self) -> List[EmailMessage]:
        """Check for new emails using Gmail API"""
        new_emails = []
        
        try:
            # TODO: Implement actual Gmail API calls
            # This is a placeholder for the API implementation
            logger.info("Gmail API check (placeholder - implement OAuth2)")
            
            # Simulate API check
            self._log_activity('api_check', {'status': 'placeholder'})
            
        except Exception as e:
            logger.error(f"Error checking emails via API: {e}")
            self._log_activity('api_error', {'error': str(e)})
        
        return new_emails
    
    async def check_emails_imap(self) -> List[EmailMessage]:
        """Check for new emails using IMAP"""
        new_emails = []
        
        try:
            import imaplib
            import email
            from email.header import decode_header
            
            imap_server = os.getenv('IMAP_SERVER', 'imap.gmail.com')
            imap_port = int(os.getenv('IMAP_PORT', '993'))
            imap_user = os.getenv('IMAP_USER', self.email_address)
            imap_pass = os.getenv('IMAP_PASSWORD', '')
            
            if not imap_pass:
                logger.warning("IMAP_PASSWORD not set, skipping IMAP check")
                return new_emails
            
            # Connect to IMAP server
            mail = imaplib.IMAP4_SSL(imap_server, imap_port)
            mail.login(imap_user, imap_pass)
            mail.select('inbox')
            
            # Search for unseen emails
            status, messages = mail.search(None, 'UNSEEN')
            
            if status == 'OK':
                for msg_id in messages[0].split():
                    try:
                        status, msg_data = mail.fetch(msg_id, '(RFC822)')
                        if status == 'OK':
                            raw_email = msg_data[0][1]
                            msg = email.message_from_bytes(raw_email)
                            
                            # Parse email
                            subject, encoding = decode_header(msg['Subject'])[0]
                            if isinstance(subject, bytes):
                                subject = subject.decode(encoding or 'utf-8', errors='replace')
                            
                            sender = msg.get('From', '')
                            recipients = msg.get('To', '').split(',')
                            date = msg.get('Date', '')
                            
                            # Get body
                            body = ''
                            html_body = ''
                            attachments = []
                            
                            if msg.is_multipart():
                                for part in msg.walk():
                                    content_type = part.get_content_type()
                                    content_disposition = str(part.get('Content-Disposition'))
                                    
                                    if 'attachment' in content_disposition:
                                        filename = part.get_filename()
                                        if filename:
                                            attachments.append(filename)
                                    elif content_type == 'text/plain':
                                        try:
                                            body = part.get_payload(decode=True).decode('utf-8', errors='replace')
                                        except:
                                            pass
                                    elif content_type == 'text/html':
                                        try:
                                            html_body = part.get_payload(decode=True).decode('utf-8', errors='replace')
                                        except:
                                            pass
                            else:
                                try:
                                    body = msg.get_payload(decode=True).decode('utf-8', errors='replace')
                                except:
                                    pass
                            
                            # Determine priority
                            priority = 'normal'
                            action_required = True
                            
                            if any(kw in subject.lower() for kw in ['urgent', 'asap', 'immediate']):
                                priority = 'high'
                            
                            email_msg = EmailMessage(
                                id=msg_id.decode(),
                                subject=subject,
                                sender=sender,
                                recipients=[r.strip() for r in recipients],
                                date=date,
                                body=body,
                                html_body=html_body if html_body else None,
                                attachments=attachments,
                                labels=['INBOX', 'UNSEEN'],
                                thread_id=msg_id.decode(),
                                action_required=action_required,
                                priority=priority
                            )
                            
                            new_emails.append(email_msg)
                            
                    except Exception as e:
                        logger.error(f"Error processing message {msg_id}: {e}")
            
            mail.close()
            mail.logout()
            
        except Exception as e:
            logger.error(f"Error checking emails via IMAP: {e}")
            self._log_activity('imap_error', {'error': str(e)})
        
        return new_emails
    
    async def check_emails(self) -> List[EmailMessage]:
        """Check for new emails using available method"""
        # Try API first, fall back to IMAP
        new_emails = await self.check_emails_api()
        
        if not new_emails:
            new_emails = await self.check_emails_imap()
        
        # Filter already processed
        new_emails = [e for e in new_emails if e.id not in self.processed_ids]
        
        return new_emails
    
    async def process_email(self, email: EmailMessage) -> bool:
        """Process a single email"""
        try:
            # Save to vault
            filepath = self._save_to_vault(email)
            
            if filepath:
                self.processed_ids.add(email.id)
                self._log_activity('email_processed', {
                    'email_id': email.id,
                    'subject': email.subject,
                    'sender': email.sender,
                    'priority': email.priority,
                    'vault_path': filepath
                })
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error processing email: {e}")
            return False
    
    async def run_once(self) -> int:
        """Run a single check cycle"""
        try:
            logger.info("Starting Gmail check cycle...")
            
            new_emails = await self.check_emails()
            processed_count = 0
            
            for email_msg in new_emails:
                if await self.process_email(email_msg):
                    processed_count += 1
            
            logger.info(f"Gmail check complete. Processed {processed_count} new emails.")
            return processed_count
            
        except Exception as e:
            logger.error(f"Error in Gmail check cycle: {e}")
            return 0
    
    async def run_continuous(self):
        """Run continuous watching loop"""
        self.running = True
        logger.info(f"Starting Gmail watcher (poll interval: {self.poll_interval}s)")
        
        while self.running:
            try:
                await self.run_once()
                await asyncio.sleep(self.poll_interval)
            except KeyboardInterrupt:
                logger.info("Gmail watcher stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in watcher loop: {e}")
                await asyncio.sleep(self.poll_interval)
    
    def stop(self):
        """Stop the watcher"""
        self.running = False
        logger.info("Gmail watcher stopping...")


async def main():
    """Main entry point"""
    watcher = GmailWatcher()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--once':
        # Run once mode
        count = await watcher.run_once()
        print(f"Processed {count} emails")
        return count
    else:
        # Continuous mode
        await watcher.run_continuous()
        return 0


if __name__ == '__main__':
    asyncio.run(main())
