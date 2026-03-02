"""
Finance Watcher - Monitors financial transactions, invoices, and accounting data
Part of Personal AI Employee - Gold Tier
"""

import os
import sys
import json
import time
import logging
import hashlib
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
logger = logging.getLogger('finance_watcher')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
ACCOUNTING_PATH = VAULT_BASE / 'Accounting'
LOGS_PATH = VAULT_BASE / 'Logs'

# Ensure directories exist
NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
ACCOUNTING_PATH.mkdir(parents=True, exist_ok=True)
LOGS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class FinancialTransaction:
    """Represents a financial transaction"""
    id: str
    type: str  # 'income', 'expense', 'invoice', 'payment', 'refund'
    amount: float
    currency: str
    description: str
    counterparty: str
    date: str
    due_date: Optional[str]
    status: str  # 'pending', 'completed', 'overdue', 'cancelled'
    category: str
    reference: Optional[str]
    invoice_number: Optional[str]
    payment_method: Optional[str]
    is_recurring: bool
    processed: bool = False
    action_required: bool = False
    priority: str = "normal"


@dataclass
class FinancialSummary:
    """Daily/weekly financial summary"""
    period: str
    start_date: str
    end_date: str
    total_income: float
    total_expenses: float
    net_balance: float
    pending_invoices: int
    overdue_invoices: int
    transaction_count: int
    generated_at: str


class FinanceWatcher:
    """Watches for financial transactions and accounting data"""
    
    def __init__(self):
        self.poll_interval = int(os.getenv('FINANCE_POLL_INTERVAL', '300'))  # 5 minutes
        self.currency = os.getenv('DEFAULT_CURRENCY', 'USD')
        
        # Stripe configuration
        self.stripe_enabled = os.getenv('STRIPE_SECRET_KEY') is not None
        self.stripe_key = os.getenv('STRIPE_SECRET_KEY', '')
        
        # PayPal configuration
        self.paypal_enabled = os.getenv('PAYPAL_CLIENT_ID') is not None
        
        # Bank API configuration
        self.bank_api_enabled = os.getenv('BANK_API_KEY') is not None
        
        # Odoo configuration
        self.odoo_enabled = os.getenv('ODOO_URL') is not None
        
        self.running = False
        self.processed_transactions: set = set()
        self.last_check = datetime.now() - timedelta(hours=1)
        
    def _generate_transaction_id(self, data: Dict) -> str:
        """Generate unique transaction ID"""
        content = f"{data.get('amount', '')}{data.get('date', '')}{data.get('description', '')}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _determine_priority(self, transaction: FinancialTransaction) -> str:
        """Determine transaction priority"""
        # High priority for large amounts or overdue
        if transaction.status == 'overdue':
            return 'high'
        if abs(transaction.amount) >= 10000:
            return 'high'
        if transaction.type == 'invoice' and transaction.status == 'pending':
            return 'normal'
        return 'low'
    
    def _determine_action_required(self, transaction: FinancialTransaction) -> bool:
        """Determine if action is required"""
        if transaction.status == 'overdue':
            return True
        if transaction.type == 'invoice' and transaction.status == 'pending':
            return True
        if transaction.type == 'payment' and transaction.status == 'pending':
            return True
        return False
    
    def _save_to_vault(self, transaction: FinancialTransaction) -> str:
        """Save transaction to vault"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Save to accounting folder
            filename = f"transaction_{timestamp}_{transaction.id[:8]}.json"
            filepath = ACCOUNTING_PATH / filename
            
            tx_data = asdict(transaction)
            tx_data['watched_at'] = datetime.now().isoformat()
            tx_data['watcher'] = 'finance_watcher'
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(tx_data, f, indent=2, ensure_ascii=False)
            
            # Also save to Needs_Action if action required
            if transaction.action_required:
                action_filepath = NEEDS_ACTION_PATH / filename
                with open(action_filepath, 'w', encoding='utf-8') as f:
                    json.dump(tx_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved transaction to vault: {filename}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error saving transaction to vault: {e}")
            return ''
    
    def _save_summary(self, summary: FinancialSummary):
        """Save financial summary"""
        try:
            filename = f"summary_{summary.period}_{summary.end_date}.json"
            filepath = ACCOUNTING_PATH / 'summaries' / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(asdict(summary), f, indent=2)
            
            logger.info(f"Saved financial summary: {filename}")
            
        except Exception as e:
            logger.error(f"Error saving summary: {e}")
    
    def _log_activity(self, activity: str, details: Dict):
        """Log watcher activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'watcher': 'finance_watcher',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"finance_watcher_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    async def fetch_stripe_transactions(self) -> List[FinancialTransaction]:
        """Fetch transactions from Stripe"""
        transactions = []
        
        if not self.stripe_enabled:
            return transactions
        
        try:
            import stripe
            stripe.api_key = self.stripe_key
            
            # Fetch recent charges
            charges = stripe.Charge.list(limit=50)
            
            for charge in charges.data:
                tx = FinancialTransaction(
                    id=f"stripe_{charge.id}",
                    type='income' if charge.amount > 0 else 'expense',
                    amount=abs(charge.amount) / 100,  # Convert from cents
                    currency=charge.currency.upper(),
                    description=charge.description or 'Stripe payment',
                    counterparty=charge.customer or 'Unknown',
                    date=datetime.fromtimestamp(charge.created).isoformat(),
                    due_date=None,
                    status='completed' if charge.paid else 'pending',
                    category='payment',
                    reference=charge.id,
                    invoice_number=charge.invoice if charge.invoice else None,
                    payment_method='stripe',
                    is_recurring=False
                )
                tx.priority = self._determine_priority(tx)
                tx.action_required = self._determine_action_required(tx)
                transactions.append(tx)
            
            # Fetch recent invoices
            invoices = stripe.Invoice.list(limit=50)
            
            for invoice in invoices.data:
                tx = FinancialTransaction(
                    id=f"stripe_inv_{invoice.id}",
                    type='invoice',
                    amount=invoice.amount_due / 100 if invoice.amount_due else 0,
                    currency=invoice.currency.upper(),
                    description=f"Invoice {invoice.number}" if invoice.number else 'Stripe Invoice',
                    counterparty=invoice.customer or 'Unknown',
                    date=datetime.fromtimestamp(invoice.created).isoformat(),
                    due_date=datetime.fromtimestamp(invoice.due_date).isoformat() if invoice.due_date else None,
                    status='overdue' if invoice.status == 'open' and invoice.due_date and invoice.due_date < time.time() else invoice.status,
                    category='invoice',
                    reference=invoice.id,
                    invoice_number=invoice.number,
                    payment_method='stripe',
                    is_recurring=invoice.subscription is not None
                )
                tx.priority = self._determine_priority(tx)
                tx.action_required = self._determine_action_required(tx)
                transactions.append(tx)
            
        except Exception as e:
            logger.error(f"Error fetching Stripe transactions: {e}")
            self._log_activity('stripe_error', {'error': str(e)})
        
        return transactions
    
    async def fetch_manual_entries(self) -> List[FinancialTransaction]:
        """Fetch manual entries from JSON files"""
        transactions = []
        
        try:
            # Check for manual entry files
            entries_path = Path(__file__).parent.parent / 'data' / 'finance_entries'
            entries_path.mkdir(parents=True, exist_ok=True)
            
            for entry_file in entries_path.glob('*.json'):
                try:
                    with open(entry_file, 'r') as f:
                        data = json.load(f)
                    
                    tx = FinancialTransaction(
                        id=data.get('id', f"manual_{entry_file.stem}"),
                        type=data.get('type', 'expense'),
                        amount=float(data.get('amount', 0)),
                        currency=data.get('currency', self.currency),
                        description=data.get('description', ''),
                        counterparty=data.get('counterparty', 'Unknown'),
                        date=data.get('date', datetime.now().isoformat()),
                        due_date=data.get('due_date'),
                        status=data.get('status', 'pending'),
                        category=data.get('category', 'misc'),
                        reference=data.get('reference'),
                        invoice_number=data.get('invoice_number'),
                        payment_method=data.get('payment_method', 'manual'),
                        is_recurring=data.get('is_recurring', False)
                    )
                    tx.priority = self._determine_priority(tx)
                    tx.action_required = self._determine_action_required(tx)
                    transactions.append(tx)
                    
                except Exception as e:
                    logger.error(f"Error reading entry file {entry_file}: {e}")
            
        except Exception as e:
            logger.error(f"Error fetching manual entries: {e}")
        
        return transactions
    
    async def check_transactions(self) -> List[FinancialTransaction]:
        """Check for new transactions from all sources"""
        all_transactions = []
        
        # Fetch from Stripe
        stripe_txs = await self.fetch_stripe_transactions()
        all_transactions.extend(stripe_txs)
        
        # Fetch manual entries
        manual_txs = await self.fetch_manual_entries()
        all_transactions.extend(manual_txs)
        
        # Filter already processed
        new_transactions = [
            tx for tx in all_transactions 
            if tx.id not in self.processed_transactions
        ]
        
        return new_transactions
    
    async def process_transaction(self, transaction: FinancialTransaction) -> bool:
        """Process a single transaction"""
        try:
            # Save to vault
            filepath = self._save_to_vault(transaction)
            
            if filepath:
                self.processed_transactions.add(transaction.id)
                self._log_activity('transaction_processed', {
                    'transaction_id': transaction.id,
                    'type': transaction.type,
                    'amount': transaction.amount,
                    'currency': transaction.currency,
                    'counterparty': transaction.counterparty,
                    'priority': transaction.priority,
                    'vault_path': filepath
                })
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error processing transaction: {e}")
            return False
    
    def generate_summary(self, days: int = 7) -> FinancialSummary:
        """Generate financial summary for the last N days"""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            total_income = 0.0
            total_expenses = 0.0
            pending_invoices = 0
            overdue_invoices = 0
            transaction_count = 0
            
            # Read transactions from accounting folder
            for tx_file in ACCOUNTING_PATH.glob('transaction_*.json'):
                try:
                    with open(tx_file, 'r') as f:
                        data = json.load(f)
                    
                    tx_date = datetime.fromisoformat(data.get('date', ''))
                    if start_date <= tx_date <= end_date:
                        transaction_count += 1
                        amount = float(data.get('amount', 0))
                        
                        if data.get('type') == 'income':
                            total_income += amount
                        elif data.get('type') == 'expense':
                            total_expenses += amount
                        
                        if data.get('type') == 'invoice':
                            if data.get('status') == 'pending':
                                pending_invoices += 1
                            elif data.get('status') == 'overdue':
                                overdue_invoices += 1
                            
                except Exception as e:
                    logger.error(f"Error reading transaction file: {e}")
            
            summary = FinancialSummary(
                period=f'{days}days',
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                total_income=round(total_income, 2),
                total_expenses=round(total_expenses, 2),
                net_balance=round(total_income - total_expenses, 2),
                pending_invoices=pending_invoices,
                overdue_invoices=overdue_invoices,
                transaction_count=transaction_count,
                generated_at=datetime.now().isoformat()
            )
            
            self._save_summary(summary)
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return FinancialSummary(
                period=f'{days}days',
                start_date='',
                end_date='',
                total_income=0,
                total_expenses=0,
                net_balance=0,
                pending_invoices=0,
                overdue_invoices=0,
                transaction_count=0,
                generated_at=datetime.now().isoformat()
            )
    
    async def run_once(self) -> int:
        """Run a single check cycle"""
        try:
            logger.info("Starting finance check cycle...")
            
            new_transactions = await self.check_transactions()
            processed_count = 0
            
            for tx in new_transactions:
                if await self.process_transaction(tx):
                    processed_count += 1
            
            logger.info(f"Finance check complete. Processed {processed_count} new transactions.")
            return processed_count
            
        except Exception as e:
            logger.error(f"Error in finance check cycle: {e}")
            return 0
    
    async def run_continuous(self):
        """Run continuous watching loop"""
        self.running = True
        logger.info(f"Starting finance watcher (poll interval: {self.poll_interval}s)")
        
        while self.running:
            try:
                await self.run_once()
                
                # Generate daily summary at midnight
                now = datetime.now()
                if now.hour == 0 and now.minute < 5:
                    summary = self.generate_summary(days=1)
                    logger.info(f"Daily summary: Income=${summary.total_income}, Expenses=${summary.total_expenses}")
                
                await asyncio.sleep(self.poll_interval)
            except KeyboardInterrupt:
                logger.info("Finance watcher stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in watcher loop: {e}")
                await asyncio.sleep(self.poll_interval)
    
    def stop(self):
        """Stop the watcher"""
        self.running = False
        logger.info("Finance watcher stopping...")
    
    def get_status(self) -> Dict:
        """Get watcher status"""
        return {
            'running': self.running,
            'stripe_enabled': self.stripe_enabled,
            'paypal_enabled': self.paypal_enabled,
            'bank_api_enabled': self.bank_api_enabled,
            'odoo_enabled': self.odoo_enabled,
            'processed_count': len(self.processed_transactions),
            'poll_interval': self.poll_interval
        }


async def main():
    """Main entry point"""
    watcher = FinanceWatcher()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--status':
            print(json.dumps(watcher.get_status(), indent=2))
            return
        elif sys.argv[1] == '--summary':
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
            summary = watcher.generate_summary(days)
            print(json.dumps(asdict(summary), indent=2))
            return
        elif sys.argv[1] == '--once':
            count = await watcher.run_once()
            print(f"Processed {count} transactions")
            return count
    
    # Run continuous
    await watcher.run_continuous()
    return 0


if __name__ == '__main__':
    asyncio.run(main())
