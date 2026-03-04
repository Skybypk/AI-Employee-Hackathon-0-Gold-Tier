# Personal AI Employee - Gold Tier

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.13+-green.svg)](https://www.python.org/downloads/)
[![Node](https://img.shields.io/badge/node-20+-green.svg)](https://nodejs.org/)
[![Next.js](https://img.shields.io/badge/next.js-16.1.6-black.svg?logo=next.js)](https://nextjs.org/)

An autonomous AI employee system designed to manage communications, finances, social media, and tasks with minimal human intervention. Built for the AI Employee Hackathon - Gold Tier.

## 🌟 Features

### Core Capabilities

| Capability | Description |
|------------|-------------|
| 📧 **Email Management** | Monitor Gmail, categorize emails, draft responses, organize with labels |
| 💬 **WhatsApp Monitoring** | Track WhatsApp Web messages, detect urgent communications |
| 📁 **File System Watching** | Monitor directories for file changes, identify important documents |
| 💰 **Financial Management** | Track income/expenses, monitor invoices, Stripe integration |
| 📱 **Social Media Management** | Create & schedule posts for Twitter, Facebook, Instagram, LinkedIn |
| 🌐 **Browser Automation** | Navigate web pages, fill forms, extract data, take screenshots |
| 🔗 **Odoo ERP Integration** | Full CRUD operations for Sales, CRM, Inventory, Accounting, HR |
| 📊 **CEO Briefing Generation** | Weekly executive reports with KPIs and recommendations |
| 🏥 **System Health Monitoring** | Component health checks, alerts, automatic recovery |

### Ralph Wiggum Loop Pattern

An autonomous multi-step task completion system that:
- Breaks complex tasks into simple, executable steps
- Executes steps sequentially with error handling
- Automatically retries failed steps
- Escalates blocked tasks for human intervention
- Learns from completed tasks for optimization

## 🛠️ Tech Stack

### Frontend
- **Next.js 16** - React framework
- **React 19** - UI library
- **TypeScript** - Type safety
- **Tailwind CSS v4** - Styling
- **Radix UI** - Accessible components
- **Recharts** - Data visualization
- **Zustand** - State management

### Backend
- **Python 3.13+** - Core logic
- **Model Context Protocol (MCP)** - AI agent communication

### MCP Servers
- **email-mcp** - Gmail/IMAP email operations
- **browser-mcp** - Playwright browser automation
- **social-mcp** - Social media management
- **odoo-mcp** - Odoo ERP integration

## 📦 Installation

### Prerequisites

- Node.js 20+
- Python 3.13+
- pnpm or npm

### 1. Clone the Repository

```bash
git clone https://github.com/Skybypk/AI-Employee-Hackathon-0-Gold-Tier.git
cd AI-Employee-Hackathon-0-Gold-Tier
```

### 2. Install Dependencies

```bash
# Install Node.js dependencies
npm install

# Install Python dependencies
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy environment example
cp .env.example .env

# Edit .env with your credentials
```

### 4. Configure MCP Servers

Update `mcp.json` with your API keys and settings for:
- Gmail API credentials
- Odoo ERP connection
- Social media API keys
- Stripe API keys

## 🚀 Usage

### Start Development Server

```bash
# Start Next.js frontend
npm run dev

# Start Python watchers (in another terminal)
npm run watchers

# Start system health watchdog (in another terminal)
npm run watchdog
```

### MCP Servers

```bash
# Start individual MCP servers
npm run mcp:email
npm run mcp:browser
npm run mcp:social
npm run mcp:odoo
```

### Production Build

```bash
npm run build
npm start
```

## 📁 Project Structure

```
gold/
├── components/          # React components
│   └── ui/             # UI component library
├── lib/                # Utility libraries
├── mcp-servers/        # MCP server implementations
│   ├── email-mcp/      # Email management server
│   ├── browser-mcp/    # Browser automation server
│   ├── social-mcp/     # Social media server
│   └── odoo-mcp/       # Odoo ERP server
├── public/             # Static assets
├── watchers/           # Python watcher scripts
│   ├── orchestrator.py # Task orchestration
│   └── watchdog.py     # System health monitoring
├── vault/              # Data storage (auto-created)
│   ├── Needs_Action/   # Items requiring attention
│   ├── Plans/          # Active tasks
│   ├── Done/           # Completed items
│   ├── Pending_Approval/ # Awaiting approval
│   ├── Approved/       # Approved items
│   ├── Rejected/       # Rejected items
│   ├── Accounting/     # Financial records
│   ├── Reports/        # Generated reports
│   ├── Social/         # Published social posts
│   └── Logs/           # System logs
├── main.py             # Python entry point
├── SKILL.md            # Detailed capability documentation
└── mcp.json            # MCP configuration
```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GMAIL_API_KEY` | Gmail API credentials | Yes |
| `ODOO_URL` | Odoo ERP instance URL | Yes |
| `ODOO_API_KEY` | Odoo API key | Yes |
| `STRIPE_API_KEY` | Stripe payment key | No |
| `TWITTER_API_KEY` | Twitter API credentials | No |
| `FACEBOOK_API_KEY` | Facebook API credentials | No |
| `LINKEDIN_API_KEY` | LinkedIn API credentials | No |

See `.env.example` for all available options.

### Vault Integration

The system uses a file-based vault for data persistence:
- **Incoming emails** → `vault/Needs_Action/`
- **Processed emails** → `vault/Done/`
- **Outgoing drafts** → `vault/Pending_Approval/`
- **Financial transactions** → `vault/Accounting/`

## 🔌 MCP Tools

### Email Tools
```
send_email(to, subject, body, attachments)
read_emails(limit, from, subject, unreadOnly)
search_emails(query, limit)
mark_email_read(emailId)
list_labels()
apply_label(emailId, label)
```

### Social Media Tools
```
social_create_post(platforms, content, media, scheduleTime)
social_approve_post(postId)
social_reject_post(postId, reason)
social_list_drafts(platform, status)
social_publish_now(platforms, content, media)
social_get_analytics(platform, postId, days)
social_schedule_post(postId, scheduleTime)
social_get_trending(platform, category)
```

### Browser Tools
```
browser_navigate(url, waitForLoad)
browser_screenshot(selector, fullPage, name)
browser_click(selector, doubleClick)
browser_fill(selector, value, clear)
browser_extract(selector, attribute, all)
browser_evaluate(script)
```

### Odoo Tools
```
odoo_search(model, domain, limit, offset, fields, orderBy)
odoo_read(model, id, fields)
odoo_create(model, values)
odoo_write(model, id, values)
odoo_delete(model, id)
odoo_execute(model, method, args, kwargs)
odoo_dashboard(module, period)
```

## 📊 CEO Briefing

Auto-generated weekly executive reports include:
1. **Executive Summary** - Key highlights
2. **Email Communications** - Inbox metrics
3. **Financial Overview** - Income/expenses
4. **Social Media Performance** - Engagement metrics
5. **Task Completion Status** - Progress tracking
6. **System Health** - Component status

Reports are generated every Monday at 8:00 AM and available in:
- JSON: `vault/Reports/briefing_YYYY_wNN.json`
- Markdown: `vault/Reports/briefing_YYYY_wNN.md`

## 🏥 System Health

Watchdog monitors:
- Component health status
- Resource usage (CPU, memory, disk)
- Port availability
- Process status

Alert severity levels:
- 🟢 Info
- 🟡 Warning
- 🔴 Error
- 🔴🔴 Critical

## 🔒 Security

- API keys stored in environment variables
- Credentials never logged
- Session data stored locally with proper permissions
- Audit logging for all actions
- Approval workflow for sensitive operations

## 📖 Documentation

- **[SKILL.md](SKILL.md)** - Detailed capability documentation
- **mcp.json** - MCP server configuration

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built for the AI Employee Hackathon
- Powered by Model Context Protocol (MCP)
- Uses Radix UI primitives

---

**Version:** 1.0.0 (Gold Tier)  
**Last Updated:** March 2026
