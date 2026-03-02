/**
 * Email MCP Server - Provides email capabilities via Model Context Protocol
 * Part of Personal AI Employee - Gold Tier
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from '@modelcontextprotocol/sdk/types.js';
import { createServer } from 'http';
import { parse } from 'url';

// Tool definitions
const sendEmailTool: Tool = {
  name: 'send_email',
  description: 'Send an email to specified recipients',
  inputSchema: {
    type: 'object',
    properties: {
      to: {
        type: 'array',
        items: { type: 'string' },
        description: 'Recipient email addresses',
      },
      cc: {
        type: 'array',
        items: { type: 'string' },
        description: 'CC recipient email addresses',
      },
      subject: {
        type: 'string',
        description: 'Email subject',
      },
      body: {
        type: 'string',
        description: 'Email body (plain text or HTML)',
      },
      isHtml: {
        type: 'boolean',
        description: 'Whether the body is HTML',
        default: false,
      },
      attachments: {
        type: 'array',
        items: { type: 'string' },
        description: 'Paths to attachment files',
      },
    },
    required: ['to', 'subject', 'body'],
  },
};

const readEmailsTool: Tool = {
  name: 'read_emails',
  description: 'Read emails from inbox with optional filters',
  inputSchema: {
    type: 'object',
    properties: {
      limit: {
        type: 'number',
        description: 'Maximum number of emails to retrieve',
        default: 10,
      },
      from: {
        type: 'string',
        description: 'Filter by sender',
      },
      subject: {
        type: 'string',
        description: 'Filter by subject keyword',
      },
      since: {
        type: 'string',
        description: 'Filter by date (ISO format)',
      },
      unreadOnly: {
        type: 'boolean',
        description: 'Only return unread emails',
        default: false,
      },
    },
  },
};

const searchEmailsTool: Tool = {
  name: 'search_emails',
  description: 'Search emails by query string',
  inputSchema: {
    type: 'object',
    properties: {
      query: {
        type: 'string',
        description: 'Search query (Gmail search syntax)',
      },
      limit: {
        type: 'number',
        description: 'Maximum results',
        default: 20,
      },
    },
    required: ['query'],
  },
};

const markAsReadTool: Tool = {
  name: 'mark_email_read',
  description: 'Mark an email as read',
  inputSchema: {
    type: 'object',
    properties: {
      emailId: {
        type: 'string',
        description: 'Email ID to mark as read',
      },
    },
    required: ['emailId'],
  },
};

const listLabelsTool: Tool = {
  name: 'list_labels',
  description: 'List all email labels/folders',
  inputSchema: {
    type: 'object',
    properties: {},
  },
};

const applyLabelTool: Tool = {
  name: 'apply_label',
  description: 'Apply a label to an email',
  inputSchema: {
    type: 'object',
    properties: {
      emailId: {
        type: 'string',
        description: 'Email ID',
      },
      label: {
        type: 'string',
        description: 'Label name to apply',
      },
    },
    required: ['emailId', 'label'],
  },
};

// Server implementation
class EmailMCPServer {
  private server: Server;
  private httpServer?: ReturnType<typeof createServer>;

  constructor() {
    this.server = new Server(
      {
        name: 'email-mcp',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.setupToolHandlers();
    this.setupErrorHandling();
  }

  private setupToolHandlers() {
    // List available tools
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: [
        sendEmailTool,
        readEmailsTool,
        searchEmailsTool,
        markAsReadTool,
        listLabelsTool,
        applyLabelTool,
      ],
    }));

    // Handle tool calls
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        switch (name) {
          case 'send_email':
            return await this.sendEmail(args as any);
          case 'read_emails':
            return await this.readEmails(args as any);
          case 'search_emails':
            return await this.searchEmails(args as any);
          case 'mark_email_read':
            return await this.markAsRead(args as any);
          case 'list_labels':
            return await this.listLabels();
          case 'apply_label':
            return await this.applyLabel(args as any);
          default:
            throw new Error(`Unknown tool: ${name}`);
        }
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'Unknown error';
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify({ error: errorMessage }),
            },
          ],
          isError: true,
        };
      }
    });
  }

  private setupErrorHandling() {
    this.server.onerror = (error) => {
      console.error('[Email MCP] Error:', error);
    };

    process.on('SIGINT', async () => {
      await this.shutdown();
      process.exit(0);
    });
  }

  private async sendEmail(args: {
    to: string[];
    cc?: string[];
    subject: string;
    body: string;
    isHtml?: boolean;
    attachments?: string[];
  }): Promise<any> {
    // Implementation using Gmail API or SMTP
    // For now, save to vault for processing by the orchestrator
    const fs = await import('fs');
    const path = await import('path');

    const vaultPath = path.join(process.cwd(), 'vault', 'Pending_Approval');
    
    // Ensure directory exists
    if (!fs.existsSync(vaultPath)) {
      fs.mkdirSync(vaultPath, { recursive: true });
    }

    const emailData = {
      type: 'outgoing_email',
      ...args,
      status: 'pending_approval',
      createdAt: new Date().toISOString(),
    };

    const filename = `email_${Date.now()}.json`;
    const filepath = path.join(vaultPath, filename);
    
    fs.writeFileSync(filepath, JSON.stringify(emailData, null, 2));

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            success: true,
            message: 'Email queued for sending',
            filepath,
            status: 'pending_approval',
          }),
        },
      ],
    };
  }

  private async readEmails(args: {
    limit?: number;
    from?: string;
    subject?: string;
    since?: string;
    unreadOnly?: boolean;
  }): Promise<any> {
    // Read from vault/Needs_Action for emails that need processing
    const fs = await import('fs');
    const path = await import('path');

    const vaultPath = path.join(process.cwd(), 'vault', 'Needs_Action');
    const emails: any[] = [];

    if (fs.existsSync(vaultPath)) {
      const files = fs.readdirSync(vaultPath);
      
      for (const file of files.slice(0, args.limit || 10)) {
        if (file.startsWith('email_') && file.endsWith('.json')) {
          try {
            const content = fs.readFileSync(path.join(vaultPath, file), 'utf-8');
            const email = JSON.parse(content);
            
            // Apply filters
            if (args.from && !email.sender?.includes(args.from)) continue;
            if (args.subject && !email.subject?.toLowerCase().includes(args.subject.toLowerCase())) continue;
            if (args.unreadOnly && email.processed) continue;
            
            emails.push(email);
          } catch (e) {
            // Skip invalid files
          }
        }
      }
    }

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ emails, count: emails.length }),
        },
      ],
    };
  }

  private async searchEmails(args: { query: string; limit?: number }): Promise<any> {
    const fs = await import('fs');
    const path = await import('path');

    const vaultPath = path.join(process.cwd(), 'vault', 'Needs_Action');
    const results: any[] = [];
    const query = args.query.toLowerCase();

    if (fs.existsSync(vaultPath)) {
      const files = fs.readdirSync(vaultPath);
      
      for (const file of files.slice(0, args.limit || 20)) {
        if (file.endsWith('.json')) {
          try {
            const content = fs.readFileSync(path.join(vaultPath, file), 'utf-8');
            const email = JSON.parse(content);
            
            // Simple search in subject, sender, and body
            const searchText = `${email.subject} ${email.sender} ${email.body}`.toLowerCase();
            if (searchText.includes(query)) {
              results.push(email);
            }
          } catch (e) {
            // Skip invalid files
          }
        }
      }
    }

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ results, count: results.length, query: args.query }),
        },
      ],
    };
  }

  private async markAsRead(args: { emailId: string }): Promise<any> {
    const fs = await import('fs');
    const path = await import('path');

    const vaultPath = path.join(process.cwd(), 'vault', 'Needs_Action');
    
    // Find and update the email
    if (fs.existsSync(vaultPath)) {
      const files = fs.readdirSync(vaultPath);
      
      for (const file of files) {
        if (file.includes(args.emailId)) {
          const filepath = path.join(vaultPath, file);
          const content = JSON.parse(fs.readFileSync(filepath, 'utf-8'));
          content.processed = true;
          fs.writeFileSync(filepath, JSON.stringify(content, null, 2));
          
          return {
            content: [
              {
                type: 'text',
                text: JSON.stringify({ success: true, emailId: args.emailId }),
              },
            ],
          };
        }
      }
    }

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ success: false, error: 'Email not found' }),
        },
      ],
    };
  }

  private async listLabels(): Promise<any> {
    // Return standard Gmail labels
    const labels = [
      'INBOX',
      'SENT',
      'DRAFT',
      'SPAM',
      'TRASH',
      'IMPORTANT',
      'STARRED',
      'UNREAD',
    ];

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ labels }),
        },
      ],
    };
  }

  private async applyLabel(args: { emailId: string; label: string }): Promise<any> {
    const fs = await import('fs');
    const path = await import('path');

    const vaultPath = path.join(process.cwd(), 'vault', 'Needs_Action');
    
    if (fs.existsSync(vaultPath)) {
      const files = fs.readdirSync(vaultPath);
      
      for (const file of files) {
        if (file.includes(args.emailId)) {
          const filepath = path.join(vaultPath, file);
          const content = JSON.parse(fs.readFileSync(filepath, 'utf-8'));
          
          if (!content.labels) {
            content.labels = [];
          }
          if (!content.labels.includes(args.label)) {
            content.labels.push(args.label);
          }
          
          fs.writeFileSync(filepath, JSON.stringify(content, null, 2));
          
          return {
            content: [
              {
                type: 'text',
                text: JSON.stringify({ success: true, emailId: args.emailId, label: args.label }),
              },
            ],
          };
        }
      }
    }

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ success: false, error: 'Email not found' }),
        },
      ],
    };
  }

  async run() {
    // Use stdio transport for MCP
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('[Email MCP] Server running on stdio');
  }

  async startHTTP(port: number = 3001) {
    // Optional HTTP server for testing
    this.httpServer = createServer((req, res) => {
      const parsedUrl = parse(req.url || '', true);
      
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ 
        service: 'email-mcp', 
        status: 'running',
        timestamp: new Date().toISOString() 
      }));
    });

    this.httpServer.listen(port, () => {
      console.log(`[Email MCP] HTTP server running on port ${port}`);
    });
  }

  async shutdown() {
    if (this.httpServer) {
      await new Promise<void>((resolve) => {
        this.httpServer?.close(() => resolve());
      });
    }
    await this.server.close();
  }
}

// Main entry point
const server = new EmailMCPServer();

if (process.argv.includes('--http')) {
  const port = parseInt(process.argv[process.argv.indexOf('--http') + 1]) || 3001;
  server.startHTTP(port);
} else {
  server.run();
}
