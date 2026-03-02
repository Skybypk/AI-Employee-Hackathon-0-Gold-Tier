"""
WhatsApp Watcher - Monitors WhatsApp Web for new messages using Playwright
Part of Personal AI Employee - Gold Tier
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('whatsapp_watcher')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
LOGS_PATH = VAULT_BASE / 'Logs'

# Ensure directories exist
NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
LOGS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class WhatsAppMessage:
    """Represents a WhatsApp message"""
    id: str
    sender: str
    sender_name: str
    message: str
    timestamp: str
    chat_name: str
    chat_type: str  # 'individual' or 'group'
    is_from_me: bool
    has_media: bool
    media_type: Optional[str]
    reply_to: Optional[str]
    processed: bool = False
    action_required: bool = False
    priority: str = "normal"


class WhatsAppWatcher:
    """Watches WhatsApp Web for new messages using Playwright"""
    
    def __init__(self):
        self.poll_interval = int(os.getenv('WHATSAPP_POLL_INTERVAL', '30'))
        self.headless = os.getenv('WHATSAPP_HEADLESS', 'true').lower() == 'true'
        self.session_path = os.getenv('WHATSAPP_SESSION_PATH', str(Path(__file__).parent.parent / '.whatsapp_session'))
        self.running = False
        self.page = None
        self.browser = None
        self.context = None
        self.processed_messages = set()
        self.playwright = None
        
    async def initialize(self):
        """Initialize Playwright and browser"""
        try:
            from playwright.async_api import async_playwright
            
            self.playwright = await async_playwright().start()
            
            # Launch browser
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-accelerated-2d-canvas',
                    '--disable-gpu'
                ]
            )
            
            # Create context with persistent storage for session
            self.context = await self.browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            self.page = await self.context.new_page()
            
            logger.info("Playwright initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing Playwright: {e}")
            return False
    
    async def navigate_to_whatsapp(self) -> bool:
        """Navigate to WhatsApp Web"""
        try:
            await self.page.goto('https://web.whatsapp.com', wait_until='networkidle')
            
            # Check if QR code is present (not logged in)
            qr_present = await self.page.is_visible('div[data-ref]')
            
            if qr_present:
                logger.warning("QR code detected - please scan to login")
                logger.info("Waiting for QR scan (max 60 seconds)...")
                
                # Wait for QR scan (max 60 seconds)
                try:
                    await self.page.wait_for_selector('div[data-testid="default-user"]', timeout=60000)
                    logger.info("QR code scanned successfully!")
                except Exception as e:
                    logger.error("QR scan timeout or error")
                    return False
            
            # Wait for chat list to load
            await self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=30000)
            logger.info("WhatsApp Web loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error navigating to WhatsApp: {e}")
            return False
    
    async def get_chat_list(self) -> List[Dict]:
        """Get list of chats"""
        try:
            chats = []
            
            # Wait for chat list
            await self.page.wait_for_selector('[data-testid="chat-list"] [role="row"]', timeout=10000)
            
            # Get all chat rows
            chat_rows = await self.page.query_selector_all('[data-testid="chat-list"] [role="row"]')
            
            for i, row in enumerate(chat_rows[:20]):  # Limit to 20 chats
                try:
                    # Extract chat info
                    name_elem = await row.query_selector('[data-testid="chat-item-name"]')
                    name = await name_elem.inner_text() if name_elem else f"Chat {i}"
                    
                    msg_elem = await row.query_selector('[data-testid="chat-item-last-message"]')
                    last_msg = await msg_elem.inner_text() if msg_elem else ""
                    
                    time_elem = await row.query_selector('[data-testid="chat-item-time"]')
                    time_str = await time_elem.inner_text() if time_elem else ""
                    
                    # Check for unread indicator
                    unread_elem = await row.query_selector('[data-testid="unread-chat-msg-count"]')
                    unread_count = 0
                    if unread_elem:
                        try:
                            count_text = await unread_elem.inner_text()
                            unread_count = int(count_text) if count_text.isdigit() else 99
                        except:
                            unread_count = 1
                    
                    chats.append({
                        'name': name,
                        'last_message': last_msg,
                        'time': time_str,
                        'unread_count': unread_count,
                        'index': i
                    })
                except Exception as e:
                    logger.error(f"Error parsing chat row: {e}")
            
            return chats
            
        except Exception as e:
            logger.error(f"Error getting chat list: {e}")
            return []
    
    async def open_chat(self, chat_name: str) -> bool:
        """Open a specific chat"""
        try:
            # Search for chat
            search_box = await self.page.query_selector('[data-testid="search"]')
            if search_box:
                await search_box.fill(chat_name)
                await self.page.keyboard.press('Enter')
                await self.page.wait_for_timeout(1000)
            
            # Click on chat
            chat_elem = await self.page.query_selector(f'text="{chat_name}"')
            if chat_elem:
                await chat_elem.click()
                await self.page.wait_for_timeout(1000)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error opening chat: {e}")
            return False
    
    async def get_messages(self, chat_name: str) -> List[WhatsAppMessage]:
        """Get messages from a chat"""
        messages = []
        
        try:
            # Open chat if not already open
            await self.open_chat(chat_name)
            
            # Wait for messages
            await self.page.wait_for_selector('[data-testid="message-container"]', timeout=5000)
            
            # Get message elements
            msg_elements = await self.page.query_selector_all('[data-testid="message"]')
            
            for elem in msg_elements[-50:]:  # Last 50 messages
                try:
                    # Get message content
                    content_elem = await elem.query_selector('[data-testid="message-text"]')
                    content = await content_elem.inner_text() if content_elem else ""
                    
                    # Get sender
                    sender_elem = await elem.query_selector('[data-testid="message-sender"]')
                    sender = await sender_elem.inner_text() if sender_elem else "Unknown"
                    
                    # Get timestamp
                    time_elem = await elem.query_selector('[data-testid="message-timestamp"]')
                    timestamp = await time_elem.get_attribute('data-timestamp') or datetime.now().isoformat()
                    
                    # Check if from me
                    is_from_me = await elem.get_attribute('data-testid') == 'message-out'
                    
                    # Check for media
                    has_media = await elem.is_visible('[data-testid="image-message"]') or \
                               await elem.is_visible('[data-testid="video-message"]') or \
                               await elem.is_visible('[data-testid="audio-message"]')
                    
                    # Generate unique ID
                    msg_id = f"{chat_name}_{timestamp}_{hash(content)}"
                    
                    # Skip if already processed
                    if msg_id in self.processed_messages:
                        continue
                    
                    # Determine priority
                    priority = 'normal'
                    action_required = not is_from_me
                    
                    urgent_keywords = ['urgent', 'asap', 'call', 'emergency', 'important']
                    if any(kw in content.lower() for kw in urgent_keywords):
                        priority = 'high'
                    
                    msg = WhatsAppMessage(
                        id=msg_id,
                        sender=sender,
                        sender_name=sender,
                        message=content,
                        timestamp=timestamp,
                        chat_name=chat_name,
                        chat_type='group' if sender != 'Unknown' else 'individual',
                        is_from_me=is_from_me,
                        has_media=has_media,
                        media_type='image' if has_media else None,
                        reply_to=None,
                        action_required=action_required,
                        priority=priority
                    )
                    
                    messages.append(msg)
                    self.processed_messages.add(msg_id)
                    
                except Exception as e:
                    logger.error(f"Error parsing message: {e}")
            
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
        
        return messages
    
    def _save_to_vault(self, message: WhatsAppMessage) -> str:
        """Save message to vault"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"whatsapp_{timestamp}_{message.id[:8]}.json"
            filepath = NEEDS_ACTION_PATH / filename
            
            msg_data = asdict(message)
            msg_data['watched_at'] = datetime.now().isoformat()
            msg_data['watcher'] = 'whatsapp_watcher'
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(msg_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved WhatsApp message to vault: {filename}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error saving message to vault: {e}")
            return ''
    
    def _log_activity(self, activity: str, details: Dict):
        """Log watcher activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'watcher': 'whatsapp_watcher',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"whatsapp_watcher_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    async def check_messages(self) -> List[WhatsAppMessage]:
        """Check for new messages in all chats"""
        all_messages = []
        
        try:
            # Get chat list
            chats = await self.get_chat_list()
            
            # Check chats with unread messages
            for chat in chats:
                if chat['unread_count'] > 0:
                    messages = await self.get_messages(chat['name'])
                    all_messages.extend(messages)
                    logger.info(f"Found {len(messages)} messages in {chat['name']}")
            
        except Exception as e:
            logger.error(f"Error checking messages: {e}")
        
        return all_messages
    
    async def process_message(self, message: WhatsAppMessage) -> bool:
        """Process a single message"""
        try:
            # Save to vault
            filepath = self._save_to_vault(message)
            
            if filepath:
                self._log_activity('message_processed', {
                    'message_id': message.id,
                    'sender': message.sender,
                    'chat': message.chat_name,
                    'priority': message.priority,
                    'vault_path': filepath
                })
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return False
    
    async def run_once(self) -> int:
        """Run a single check cycle"""
        try:
            logger.info("Starting WhatsApp check cycle...")
            
            # Ensure we're on WhatsApp
            if not await self.navigate_to_whatsapp():
                logger.error("Failed to navigate to WhatsApp")
                return 0
            
            new_messages = await self.check_messages()
            processed_count = 0
            
            for msg in new_messages:
                if await self.process_message(msg):
                    processed_count += 1
            
            logger.info(f"WhatsApp check complete. Processed {processed_count} new messages.")
            return processed_count
            
        except Exception as e:
            logger.error(f"Error in WhatsApp check cycle: {e}")
            return 0
    
    async def run_continuous(self):
        """Run continuous watching loop"""
        self.running = True
        logger.info(f"Starting WhatsApp watcher (poll interval: {self.poll_interval}s)")
        
        # Initialize
        if not await self.initialize():
            logger.error("Failed to initialize WhatsApp watcher")
            return
        
        while self.running:
            try:
                await self.run_once()
                await asyncio.sleep(self.poll_interval)
            except KeyboardInterrupt:
                logger.info("WhatsApp watcher stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in watcher loop: {e}")
                await asyncio.sleep(self.poll_interval)
    
    async def close(self):
        """Close browser and cleanup"""
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("WhatsApp watcher closed")
        except Exception as e:
            logger.error(f"Error closing watcher: {e}")
    
    def stop(self):
        """Stop the watcher"""
        self.running = False
        logger.info("WhatsApp watcher stopping...")


async def main():
    """Main entry point"""
    watcher = WhatsAppWatcher()
    
    try:
        if len(sys.argv) > 1 and sys.argv[1] == '--once':
            # Run once mode
            if await watcher.initialize():
                count = await watcher.run_once()
                print(f"Processed {count} messages")
                await watcher.close()
                return count
        else:
            # Continuous mode
            await watcher.run_continuous()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        await watcher.close()
    
    return 0


if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
