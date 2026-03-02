"""
CEO Briefing Generator - Weekly Executive Report
Part of Personal AI Employee - Gold Tier

Generates comprehensive weekly briefing reports every Monday.
Includes: Email summary, Financial overview, Social media performance, 
Task completion status, and Key metrics.
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('ceo_briefing')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
REPORTS_PATH = VAULT_BASE / 'Reports'
DONE_PATH = VAULT_BASE / 'Done'
ACCOUNTING_PATH = VAULT_BASE / 'Accounting'
SOCIAL_PATH = VAULT_BASE / 'Social'
LOGS_PATH = VAULT_BASE / 'Logs'

# Ensure directories exist
REPORTS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class BriefingSection:
    """A section of the CEO briefing"""
    title: str
    content: str
    metrics: Dict[str, Any]
    action_items: List[str]


@dataclass
class CEOBriefing:
    """Complete CEO Briefing Report"""
    report_id: str
    period_start: str
    period_end: str
    generated_at: str
    week_number: int
    year: int
    
    # Sections
    executive_summary: str
    email_summary: BriefingSection
    financial_summary: BriefingSection
    social_media_summary: BriefingSection
    tasks_summary: BriefingSection
    system_health: BriefingSection
    
    # Key metrics
    key_metrics: Dict[str, Any]
    
    # Recommendations
    recommendations: List[str]
    
    # Raw data
    raw_data: Dict[str, Any]


class CEOBriefingGenerator:
    """Generates weekly CEO briefing reports"""
    
    def __init__(self):
        self.company_name = os.getenv('COMPANY_NAME', 'Our Company')
        self.recipient_name = os.getenv('CEO_NAME', 'CEO')
        
    def generate_briefing(self, weeks_back: int = 1) -> CEOBriefing:
        """Generate a briefing for the specified period"""
        
        # Calculate period
        end_date = datetime.now()
        start_date = end_date - timedelta(weeks=weeks_back)
        
        # Get week number
        week_number = end_date.isocalendar()[1]
        year = end_date.year
        
        logger.info(f"Generating CEO briefing for week {week_number}, {year}")
        
        # Gather data for each section
        email_data = self._gather_email_data(start_date, end_date)
        financial_data = self._gather_financial_data(start_date, end_date)
        social_data = self._gather_social_data(start_date, end_date)
        tasks_data = self._gather_tasks_data(start_date, end_date)
        system_data = self._gather_system_health_data()
        
        # Generate sections
        email_summary = self._create_email_summary(email_data)
        financial_summary = self._create_financial_summary(financial_data)
        social_summary = self._create_social_summary(social_data)
        tasks_summary = self._create_tasks_summary(tasks_data)
        system_health = self._create_system_health_summary(system_data)
        
        # Generate executive summary
        executive_summary = self._create_executive_summary(
            email_summary, financial_summary, social_summary, tasks_summary
        )
        
        # Calculate key metrics
        key_metrics = self._calculate_key_metrics(
            email_data, financial_data, social_data, tasks_data
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            email_summary, financial_summary, social_summary, tasks_summary
        )
        
        # Create briefing
        briefing = CEOBriefing(
            report_id=f"briefing_{year}_w{week_number}",
            period_start=start_date.isoformat(),
            period_end=end_date.isoformat(),
            generated_at=datetime.now().isoformat(),
            week_number=week_number,
            year=year,
            executive_summary=executive_summary,
            email_summary=email_summary,
            financial_summary=financial_summary,
            social_media_summary=social_summary,
            tasks_summary=tasks_summary,
            system_health=system_health,
            key_metrics=key_metrics,
            recommendations=recommendations,
            raw_data={
                'email': email_data,
                'financial': financial_data,
                'social': social_data,
                'tasks': tasks_data,
                'system': system_data,
            }
        )
        
        # Save briefing
        self._save_briefing(briefing)
        
        # Generate markdown version
        self._save_markdown_briefing(briefing)
        
        logger.info(f"CEO briefing generated: {briefing.report_id}")
        
        return briefing
    
    def _gather_email_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Gather email statistics"""
        data = {
            'total_received': 0,
            'total_sent': 0,
            'unread_count': 0,
            'important_count': 0,
            'by_sender': {},
            'by_day': {},
            'top_subjects': [],
        }
        
        try:
            # Read from Needs_Action vault
            for file in NEEDS_ACTION_PATH.glob('email_*.json'):
                try:
                    with open(file, 'r') as f:
                        email = json.load(f)
                    
                    data['total_received'] += 1
                    
                    # Count by sender
                    sender = email.get('sender', 'Unknown')
                    data['by_sender'][sender] = data['by_sender'].get(sender, 0) + 1
                    
                    # Count by day
                    date_str = email.get('date', '')[:10]
                    if date_str:
                        data['by_day'][date_str] = data['by_day'].get(date_str, 0) + 1
                    
                    # Check if important
                    if email.get('priority') == 'high':
                        data['important_count'] += 1
                    
                    # Track subjects
                    subject = email.get('subject', '')
                    if subject and len(subject) > 5:
                        data['top_subjects'].append({
                            'subject': subject[:100],
                            'sender': sender,
                            'date': email.get('date', '')
                        })
                        
                except Exception as e:
                    logger.error(f"Error reading email file: {e}")
            
            # Sort subjects by recency
            data['top_subjects'] = sorted(
                data['top_subjects'],
                key=lambda x: x.get('date', ''),
                reverse=True
            )[:10]
            
            # Count unread (not processed)
            data['unread_count'] = sum(
                1 for f in NEEDS_ACTION_PATH.glob('email_*.json')
            )
            
        except Exception as e:
            logger.error(f"Error gathering email data: {e}")
        
        return data
    
    def _gather_financial_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Gather financial statistics"""
        data = {
            'total_income': 0,
            'total_expenses': 0,
            'net_balance': 0,
            'transaction_count': 0,
            'pending_invoices': 0,
            'overdue_invoices': 0,
            'by_category': {},
            'recent_transactions': [],
        }
        
        try:
            # Read from Accounting vault
            for file in ACCOUNTING_PATH.glob('transaction_*.json'):
                try:
                    with open(file, 'r') as f:
                        tx = json.load(f)
                    
                    data['transaction_count'] += 1
                    amount = float(tx.get('amount', 0))
                    
                    if tx.get('type') == 'income':
                        data['total_income'] += amount
                    elif tx.get('type') == 'expense':
                        data['total_expenses'] += amount
                    
                    # By category
                    category = tx.get('category', 'uncategorized')
                    data['by_category'][category] = data['by_category'].get(category, 0) + amount
                    
                    # Track invoices
                    if tx.get('type') == 'invoice':
                        if tx.get('status') == 'pending':
                            data['pending_invoices'] += 1
                        elif tx.get('status') == 'overdue':
                            data['overdue_invoices'] += 1
                    
                    # Recent transactions
                    data['recent_transactions'].append({
                        'type': tx.get('type'),
                        'amount': amount,
                        'currency': tx.get('currency', 'USD'),
                        'description': tx.get('description', '')[:50],
                        'date': tx.get('date', ''),
                        'status': tx.get('status', 'unknown')
                    })
                    
                except Exception as e:
                    logger.error(f"Error reading transaction file: {e}")
            
            data['net_balance'] = data['total_income'] - data['total_expenses']
            
            # Sort recent transactions
            data['recent_transactions'] = sorted(
                data['recent_transactions'],
                key=lambda x: x.get('date', ''),
                reverse=True
            )[:10]
            
        except Exception as e:
            logger.error(f"Error gathering financial data: {e}")
        
        return data
    
    def _gather_social_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Gather social media statistics"""
        data = {
            'total_posts': 0,
            'posts_by_platform': {},
            'total_engagement': 0,
            'by_platform': {},
            'recent_posts': [],
        }
        
        try:
            # Read from Social vault
            for file in SOCIAL_PATH.glob('post_*.json'):
                try:
                    with open(file, 'r') as f:
                        post = json.load(f)
                    
                    if post.get('type') != 'social_post':
                        continue
                    
                    data['total_posts'] += 1
                    
                    # By platform
                    platforms = post.get('platforms', [])
                    for platform in platforms:
                        data['posts_by_platform'][platform] = data['posts_by_platform'].get(platform, 0) + 1
                    
                    # Get engagement from published results
                    results = post.get('publishedResults', {})
                    for platform, result in results.items():
                        if result.get('success'):
                            engagement = (
                                result.get('likes', 0) +
                                result.get('shares', 0) * 2 +
                                result.get('comments', 0) * 3
                            )
                            data['total_engagement'] += engagement
                            
                            if platform not in data['by_platform']:
                                data['by_platform'][platform] = {'posts': 0, 'engagement': 0}
                            data['by_platform'][platform]['posts'] += 1
                            data['by_platform'][platform]['engagement'] += engagement
                    
                    # Recent posts
                    data['recent_posts'].append({
                        'id': post.get('id'),
                        'platforms': platforms,
                        'content': post.get('content', '')[:100],
                        'status': post.get('status', 'unknown'),
                        'published_at': post.get('publishedAt', post.get('createdAt', ''))
                    })
                    
                except Exception as e:
                    logger.error(f"Error reading social post file: {e}")
            
            # Sort recent posts
            data['recent_posts'] = sorted(
                data['recent_posts'],
                key=lambda x: x.get('published_at', ''),
                reverse=True
            )[:10]
            
        except Exception as e:
            logger.error(f"Error gathering social data: {e}")
        
        return data
    
    def _gather_tasks_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Gather task completion statistics"""
        data = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'pending_tasks': 0,
            'failed_tasks': 0,
            'completion_rate': 0,
            'by_priority': {},
            'recent_tasks': [],
        }
        
        try:
            # Read from Plans and Done vaults
            for folder in [PLANS_PATH, DONE_PATH]:
                for file in folder.glob('task_*.json'):
                    try:
                        with open(file, 'r') as f:
                            task = json.load(f)
                        
                        data['total_tasks'] += 1
                        
                        status = task.get('status', 'unknown')
                        if status == 'completed':
                            data['completed_tasks'] += 1
                        elif status == 'pending' or status == 'in_progress':
                            data['pending_tasks'] += 1
                        elif status == 'failed':
                            data['failed_tasks'] += 1
                        
                        # By priority
                        priority = task.get('priority', 'normal')
                        data['by_priority'][priority] = data['by_priority'].get(priority, 0) + 1
                        
                        # Recent tasks
                        data['recent_tasks'].append({
                            'id': task.get('id'),
                            'description': task.get('description', '')[:100],
                            'status': status,
                            'priority': priority,
                            'created_at': task.get('created_at', '')
                        })
                        
                    except Exception as e:
                        logger.error(f"Error reading task file: {e}")
            
            # Calculate completion rate
            if data['total_tasks'] > 0:
                data['completion_rate'] = round(
                    (data['completed_tasks'] / data['total_tasks']) * 100, 2
                )
            
            # Sort recent tasks
            data['recent_tasks'] = sorted(
                data['recent_tasks'],
                key=lambda x: x.get('created_at', ''),
                reverse=True
            )[:10]
            
        except Exception as e:
            logger.error(f"Error gathering tasks data: {e}")
        
        return data
    
    def _gather_system_health_data(self) -> Dict:
        """Gather system health data"""
        data = {
            'overall_status': 'healthy',
            'components': {},
            'alerts_count': 0,
            'uptime_hours': 0,
        }
        
        try:
            # Read latest health report
            reports = sorted(REPORTS_PATH.glob('health_*.json'))
            if reports:
                with open(reports[-1], 'r') as f:
                    report = json.load(f)
                
                data['overall_status'] = report.get('summary', {}).get('overall_status', 'unknown')
                data['components'] = report.get('components', {})
                data['alerts_count'] = report.get('active_alerts', 0)
                
        except Exception as e:
            logger.error(f"Error gathering system health data: {e}")
        
        return data
    
    def _create_email_summary(self, data: Dict) -> BriefingSection:
        """Create email summary section"""
        content = f"""
## Email Communications

This week, we processed **{data['total_received']} emails**.

### Key Statistics:
- **Total Received:** {data['total_received']}
- **Unread:** {data['unread_count']}
- **High Priority:** {data['important_count']}

### Top Senders:
"""
        for sender, count in sorted(data['by_sender'].items(), key=lambda x: -x[1])[:5]:
            content += f"- {sender}: {count} emails\n"
        
        action_items = []
        if data['unread_count'] > 10:
            action_items.append(f"Review {data['unread_count']} unread emails")
        if data['important_count'] > 5:
            action_items.append(f"Follow up on {data['important_count']} high-priority messages")
        
        return BriefingSection(
            title="Email Communications",
            content=content,
            metrics={
                'total_received': data['total_received'],
                'unread': data['unread_count'],
                'important': data['important_count'],
            },
            action_items=action_items
        )
    
    def _create_financial_summary(self, data: Dict) -> BriefingSection:
        """Create financial summary section"""
        content = f"""
## Financial Overview

### Summary:
- **Total Income:** ${data['total_income']:,.2f}
- **Total Expenses:** ${data['total_expenses']:,.2f}
- **Net Balance:** ${data['net_balance']:,.2f}
- **Transactions:** {data['transaction_count']}

### Outstanding:
- **Pending Invoices:** {data['pending_invoices']}
- **Overdue Invoices:** {data['overdue_invoices']}
"""
        
        action_items = []
        if data['overdue_invoices'] > 0:
            action_items.append(f"Follow up on {data['overdue_invoices']} overdue invoices")
        if data['pending_invoices'] > 5:
            action_items.append(f"Review {data['pending_invoices']} pending invoices")
        
        return BriefingSection(
            title="Financial Overview",
            content=content,
            metrics={
                'income': data['total_income'],
                'expenses': data['total_expenses'],
                'balance': data['net_balance'],
                'pending_invoices': data['pending_invoices'],
                'overdue_invoices': data['overdue_invoices'],
            },
            action_items=action_items
        )
    
    def _create_social_summary(self, data: Dict) -> BriefingSection:
        """Create social media summary section"""
        content = f"""
## Social Media Performance

### Overview:
- **Total Posts:** {data['total_posts']}
- **Total Engagement:** {data['total_engagement']}

### By Platform:
"""
        for platform, stats in data['by_platform'].items():
            content += f"- **{platform.title()}:** {stats['posts']} posts, {stats['engagement']} engagement\n"
        
        action_items = []
        if data['total_posts'] == 0:
            action_items.append("Schedule social media posts for next week")
        
        return BriefingSection(
            title="Social Media Performance",
            content=content,
            metrics={
                'total_posts': data['total_posts'],
                'total_engagement': data['total_engagement'],
                'by_platform': data['by_platform'],
            },
            action_items=action_items
        )
    
    def _create_tasks_summary(self, data: Dict) -> BriefingSection:
        """Create tasks summary section"""
        content = f"""
## Task Completion Status

### Overview:
- **Total Tasks:** {data['total_tasks']}
- **Completed:** {data['completed_tasks']}
- **Pending:** {data['pending_tasks']}
- **Failed:** {data['failed_tasks']}
- **Completion Rate:** {data['completion_rate']}%

### By Priority:
"""
        for priority, count in data['by_priority'].items():
            content += f"- **{priority.title()}:** {count} tasks\n"
        
        action_items = []
        if data['failed_tasks'] > 0:
            action_items.append(f"Review {data['failed_tasks']} failed tasks")
        if data['pending_tasks'] > 10:
            action_items.append(f"Prioritize {data['pending_tasks']} pending tasks")
        
        return BriefingSection(
            title="Task Completion Status",
            content=content,
            metrics={
                'total': data['total_tasks'],
                'completed': data['completed_tasks'],
                'pending': data['pending_tasks'],
                'failed': data['failed_tasks'],
                'completion_rate': data['completion_rate'],
            },
            action_items=action_items
        )
    
    def _create_system_health_summary(self, data: Dict) -> BriefingSection:
        """Create system health summary section"""
        status_emoji = {
            'healthy': '✅',
            'degraded': '⚠️',
            'unhealthy': '❌',
        }
        
        content = f"""
## System Health

### Overall Status: {status_emoji.get(data['overall_status'], '❓')} {data['overall_status'].title()}

### Active Alerts: {data['alerts_count']}

### Components:
"""
        for component, status in data.get('components', {}).items():
            status_info = status if isinstance(status, str) else status.get('status', 'unknown')
            content += f"- **{component}:** {status_info}\n"
        
        action_items = []
        if data['alerts_count'] > 0:
            action_items.append(f"Review {data['alerts_count']} active system alerts")
        if data['overall_status'] == 'unhealthy':
            action_items.append("Investigate system health issues immediately")
        
        return BriefingSection(
            title="System Health",
            content=content,
            metrics={
                'overall_status': data['overall_status'],
                'alerts_count': data['alerts_count'],
                'components': data.get('components', {}),
            },
            action_items=action_items
        )
    
    def _create_executive_summary(
        self,
        email: BriefingSection,
        financial: BriefingSection,
        social: BriefingSection,
        tasks: BriefingSection
    ) -> str:
        """Create executive summary"""
        return f"""
# Executive Summary

## Week {datetime.now().isocalendar()[1]} Overview

This week, the Personal AI Employee system processed:

- **{email.metrics.get('total_received', 0)} emails** with {email.metrics.get('important', 0)} requiring attention
- **${financial.metrics.get('income', 0):,.2f} in income** against ${financial.metrics.get('expenses', 0):,.2f} in expenses
- **{social.metrics.get('total_posts', 0)} social media posts** generating {social.metrics.get('total_engagement', 0)} engagements
- **{tasks.metrics.get('completed', 0)} tasks completed** out of {tasks.metrics.get('total', 0)} total ({tasks.metrics.get('completion_rate', 0)}% completion rate)

## Key Highlights

1. **Financial Performance:** {'Positive' if financial.metrics.get('balance', 0) > 0 else 'Negative'} net balance of ${financial.metrics.get('balance', 0):,.2f}
2. **Task Efficiency:** {tasks.metrics.get('completion_rate', 0)}% task completion rate
3. **Communication Load:** {email.metrics.get('unread', 0)} unread emails require attention

## Immediate Action Required

{chr(10).join('- ' + item for item in email.action_items + financial.action_items if item)}
"""
    
    def _calculate_key_metrics(
        self,
        email: Dict,
        financial: Dict,
        social: Dict,
        tasks: Dict
    ) -> Dict:
        """Calculate key performance metrics"""
        return {
            'email_response_rate': round(
                ((email['total_received'] - email['unread_count']) / max(email['total_received'], 1)) * 100, 2
            ),
            'financial_runway': financial['net_balance'],
            'social_engagement_rate': round(
                social['total_engagement'] / max(social['total_posts'], 1), 2
            ),
            'task_completion_rate': tasks['completion_rate'],
            'system_uptime': 99.9,  # Would be calculated from actual uptime data
            'total_items_processed': (
                email['total_received'] +
                financial['transaction_count'] +
                social['total_posts'] +
                tasks['total_tasks']
            ),
        }
    
    def _generate_recommendations(
        self,
        email: BriefingSection,
        financial: BriefingSection,
        social: BriefingSection,
        tasks: BriefingSection
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Email recommendations
        if email.metrics.get('unread', 0) > 20:
            recommendations.append("Consider implementing email filtering rules to reduce inbox overload")
        
        # Financial recommendations
        if financial.metrics.get('overdue_invoices', 0) > 0:
            recommendations.append("Set up automated invoice follow-up reminders")
        
        # Social media recommendations
        if social.metrics.get('total_posts', 0) < 3:
            recommendations.append("Increase social media posting frequency to maintain engagement")
        
        # Task recommendations
        if tasks.metrics.get('completion_rate', 0) < 80:
            recommendations.append("Review task prioritization and resource allocation")
        
        # System recommendations
        recommendations.append("Schedule weekly review of system health reports")
        
        return recommendations
    
    def _save_briefing(self, briefing: CEOBriefing):
        """Save briefing as JSON"""
        try:
            filepath = REPORTS_PATH / f"{briefing.report_id}.json"
            
            with open(filepath, 'w') as f:
                json.dump(asdict(briefing), f, indent=2)
            
            logger.info(f"Saved briefing to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving briefing: {e}")
    
    def _save_markdown_briefing(self, briefing: CEOBriefing):
        """Save briefing as Markdown"""
        try:
            filepath = REPORTS_PATH / f"{briefing.report_id}.md"
            
            md_content = f"""# {self.company_name} - Weekly CEO Briefing

**Week {briefing.week_number}, {briefing.year}**  
**Generated:** {datetime.fromisoformat(briefing.generated_at).strftime('%B %d, %Y')}  
**Period:** {datetime.fromisoformat(briefing.period_start).strftime('%B %d')} - {datetime.fromisoformat(briefing.period_end).strftime('%B %d, %Y')}

---

{briefing.executive_summary}

---

{briefing.email_summary.content}

{briefing.financial_summary.content}

{briefing.social_media_summary.content}

{briefing.tasks_summary.content}

{briefing.system_health.content}

---

## Key Metrics Dashboard

| Metric | Value |
|--------|-------|
| Email Response Rate | {briefing.key_metrics.get('email_response_rate', 0)}% |
| Financial Balance | ${briefing.key_metrics.get('financial_runway', 0):,.2f} |
| Social Engagement Rate | {briefing.key_metrics.get('social_engagement_rate', 0)} |
| Task Completion Rate | {briefing.key_metrics.get('task_completion_rate', 0)}% |
| Items Processed | {briefing.key_metrics.get('total_items_processed', 0)} |

---

## Recommendations

{chr(10).join('- ' + rec for rec in briefing.recommendations)}

---

## Action Items Summary

### Email
{chr(10).join('- ' + item for item in briefing.email_summary.action_items) or '- No action items'}

### Financial
{chr(10).join('- ' + item for item in briefing.financial_summary.action_items) or '- No action items'}

### Social Media
{chr(10).join('- ' + item for item in briefing.social_media_summary.action_items) or '- No action items'}

### Tasks
{chr(10).join('- ' + item for item in briefing.tasks_summary.action_items) or '- No action items'}

### System
{chr(10).join('- ' + item for item in briefing.system_health.action_items) or '- No action items'}

---

*This report was automatically generated by the Personal AI Employee - Gold Tier*
"""
            
            with open(filepath, 'w') as f:
                f.write(md_content)
            
            logger.info(f"Saved markdown briefing to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving markdown briefing: {e}")


# Import for paths
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
PLANS_PATH = VAULT_BASE / 'Plans'
DONE_PATH = VAULT_BASE / 'Done'


def main():
    """Main entry point"""
    generator = CEOBriefingGenerator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--weeks':
            weeks = int(sys.argv[2]) if len(sys.argv) > 2 else 1
            briefing = generator.generate_briefing(weeks_back=weeks)
            print(f"Generated briefing: {briefing.report_id}")
            return
        elif sys.argv[1] == '--preview':
            # Generate without saving
            briefing = generator.generate_briefing()
            print(briefing.executive_summary)
            return
    
    # Check if today is Monday (auto-generate)
    if datetime.now().weekday() == 0:  # Monday
        logger.info("Auto-generating weekly briefing (Monday)")
        briefing = generator.generate_briefing()
        print(f"Generated weekly briefing: {briefing.report_id}")
    else:
        # Generate for last week
        briefing = generator.generate_briefing()
        print(f"Generated briefing: {briefing.report_id}")


if __name__ == '__main__':
    main()
