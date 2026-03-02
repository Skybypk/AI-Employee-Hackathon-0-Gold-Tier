# SKILL.md - Personal AI Employee Gold Tier Agent Capabilities

## Overview

This document describes the capabilities and skills of the Personal AI Employee - Gold Tier system. The agent is designed to autonomously manage communications, finances, social media, and tasks with minimal human intervention.

---

## Core Capabilities

### 1. Email Management

**Skills:**
- Monitor Gmail inbox for new messages
- Parse and categorize incoming emails
- Identify high-priority and urgent messages
- Draft responses for approval
- Organize emails with labels
- Search and retrieve historical emails

**MCP Tools:**
```
- send_email(to, subject, body, attachments)
- read_emails(limit, from, subject, unreadOnly)
- search_emails(query, limit)
- mark_email_read(emailId)
- list_labels()
- apply_label(emailId, label)
```

**Vault Integration:**
- Incoming emails → `vault/Needs_Action/`
- Processed emails → `vault/Done/`
- Outgoing drafts → `vault/Pending_Approval/`

---

### 2. WhatsApp Monitoring

**Skills:**
- Monitor WhatsApp Web for new messages
- Detect unread messages in chats
- Parse message content and metadata
- Identify urgent communications

**Features:**
- Playwright-based browser automation
- Session persistence for continuous monitoring
- Configurable poll intervals

**Vault Integration:**
- New messages → `vault/Needs_Action/`

---

### 3. File System Watching

**Skills:**
- Monitor specified directories for file changes
- Detect new, modified, and deleted files
- Identify important documents (invoices, contracts, etc.)
- Calculate file hashes for integrity

**Watched Events:**
- File created
- File modified
- File deleted
- File moved

**Important File Types:**
- Documents: `.pdf`, `.doc`, `.docx`
- Spreadsheets: `.xls`, `.xlsx`, `.csv`
- Presentations: `.ppt`, `.pptx`
- Text: `.txt`, `.md`, `.json`, `.xml`

---

### 4. Financial Management

**Skills:**
- Track income and expenses
- Monitor invoices and payments
- Detect overdue payments
- Generate financial summaries
- Integrate with Stripe for payment processing

**MCP Integration:**
- Odoo ERP integration for accounting
- Manual entry support via JSON files

**Vault Integration:**
- Transactions → `vault/Accounting/`
- Pending approvals → `vault/Pending_Approval/`

---

### 5. Social Media Management

**Skills:**
- Create posts for multiple platforms
- Schedule posts for optimal timing
- Manage draft + approval workflow
- Track engagement metrics
- Identify trending topics

**Supported Platforms:**
- Twitter/X
- Facebook
- Instagram
- LinkedIn

**MCP Tools:**
```
- social_create_post(platforms, content, media, scheduleTime)
- social_approve_post(postId)
- social_reject_post(postId, reason)
- social_list_drafts(platform, status)
- social_publish_now(platforms, content, media)
- social_get_analytics(platform, postId, days)
- social_schedule_post(postId, scheduleTime)
- social_get_trending(platform, category)
```

**Workflow:**
1. Create draft → `vault/Pending_Approval/`
2. Human approval → `vault/Approved/`
3. Publish → `vault/Social/`
4. Rejection → `vault/Rejected/`

---

### 6. Browser Automation

**Skills:**
- Navigate web pages
- Fill forms and submit data
- Extract information from websites
- Take screenshots
- Execute JavaScript

**MCP Tools:**
```
- browser_navigate(url, waitForLoad)
- browser_screenshot(selector, fullPage, name)
- browser_click(selector, doubleClick)
- browser_fill(selector, value, clear)
- browser_extract(selector, attribute, all)
- browser_evaluate(script)
- browser_wait(milliseconds, selector, condition)
- browser_scroll(selector, direction, amount)
- browser_new_tab(url)
- browser_close_tab(tabIndex)
- browser_list_tabs()
```

---

### 7. Odoo ERP Integration

**Skills:**
- Search and read records
- Create new records
- Update existing records
- Delete records
- Execute model methods
- Get dashboard data for various modules

**Supported Modules:**
- Sales
- CRM
- Inventory
- Accounting
- Projects
- HR

**MCP Tools:**
```
- odoo_search(model, domain, limit, offset, fields, orderBy)
- odoo_read(model, id, fields)
- odoo_create(model, values)
- odoo_write(model, id, values)
- odoo_delete(model, id)
- odoo_execute(model, method, args, kwargs)
- odoo_get_fields(model, attributes)
- odoo_search_read(model, domain, fields, limit)
- odoo_dashboard(module, period)
```

---

### 8. Ralph Wiggum Loop Pattern

**Description:**
The Ralph Wiggum Loop is an autonomous multi-step task completion pattern that:
1. Breaks complex tasks into simple, executable steps
2. Executes steps sequentially with error handling
3. Automatically retries failed steps
4. Escalates blocked tasks for human intervention
5. Learns from completed tasks for optimization

**Step Types:**
- `read_file` - Read file contents
- `write_file` - Write to a file
- `move_file` - Move files between locations
- `send_email` - Send email (via approval)
- `create_social_post` - Create social media post
- `execute_command` - Run shell commands
- `api_call` - Make HTTP API requests
- `wait` - Pause execution
- `condition` - Evaluate conditions
- `loop` - Repeat steps

**Task Lifecycle:**
```
pending → in_progress → completed
                      → failed (escalated)
```

---

### 9. CEO Briefing Generation

**Skills:**
- Generate weekly executive reports
- Aggregate data from all sources
- Calculate key performance metrics
- Provide actionable recommendations

**Report Sections:**
1. Executive Summary
2. Email Communications
3. Financial Overview
4. Social Media Performance
5. Task Completion Status
6. System Health

**Schedule:**
- Auto-generates every Monday at 8:00 AM
- Available on-demand via dashboard

**Output Formats:**
- JSON: `vault/Reports/briefing_YYYY_wNN.json`
- Markdown: `vault/Reports/briefing_YYYY_wNN.md`

---

### 10. System Health Monitoring

**Skills:**
- Monitor all component health
- Track resource usage (CPU, memory, disk)
- Detect and alert on issues
- Automatic process recovery
- Generate health reports

**Watchdog Features:**
- Component health checks
- Port monitoring
- Process monitoring
- Threshold-based alerts
- Alert acknowledgment and resolution

**Alert Severity Levels:**
- Info
- Warning
- Error
- Critical

---

## Vault Structure

```
vault/
├── Needs_Action/          # Items requiring attention
│   ├── email_*.json       # New emails
│   ├── whatsapp_*.json    # New messages
│   ├── file_*.json        # File events
│   └── escalated_*.json   # Failed tasks
├── Plans/                 # Active tasks
│   └── task_*.json        # Ralph Wiggum tasks
├── Done/                  # Completed items
│   ├── task_*.json        # Completed tasks
│   └── email_*.json       # Processed emails
├── Pending_Approval/      # Awaiting approval
│   ├── email_*.json       # Outgoing emails
│   └── social_*.json      # Social posts
├── Approved/              # Approved items
│   └── social_*.json      # Ready to publish
├── Rejected/              # Rejected items
│   └── social_*.json      # Rejected posts
├── Accounting/            # Financial records
│   ├── transaction_*.json
│   └── summaries/
├── Reports/               # Generated reports
│   ├── health_*.json      # Health reports
│   └── briefing_*.json    # CEO briefings
├── Social/                # Published social posts
│   └── post_*.json
└── Logs/                  # System logs
    ├── *.log
    └── *.jsonl
```

---

## Configuration

### Environment Variables

See `.env.example` for all available configuration options.

### MCP Configuration

See `mcp.json` for server and watcher configurations.

---

## Error Handling & Recovery

### Graceful Degradation

- If Gmail API fails → Fall back to IMAP
- If Odoo unavailable → Return mock data
- If process crashes → Auto-restart with backoff
- If task fails → Retry with exponential backoff

### Error Recovery

1. **Process Crash:** Watchdog detects and restarts
2. **Task Failure:** Ralph Wiggum retries up to max_retries
3. **API Error:** Fallback to alternative method
4. **Data Corruption:** Validate and skip invalid entries

---

## Security Considerations

- API keys stored in environment variables
- Credentials never logged
- Session data stored locally with proper permissions
- Audit logging for all actions
- Approval workflow for sensitive operations

---

## Extensibility

### Adding New Watchers

1. Create watcher script in `watchers/`
2. Add configuration to `mcp.json`
3. Register with Orchestrator

### Adding New MCP Servers

1. Create server in `mcp-servers/`
2. Define tools with input schemas
3. Add to `mcp.json` configuration

### Adding New Task Types

1. Add handler in `RalphWiggumLoop._get_handler()`
2. Implement step execution logic
3. Document in SKILL.md

---

## Version Information

- **Tier:** Gold
- **Version:** 1.0.0
- **Last Updated:** 2026-02-28
