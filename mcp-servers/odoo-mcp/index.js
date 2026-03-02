/**
 * Odoo MCP Server - Provides Odoo ERP integration via Model Context Protocol
 * Part of Personal AI Employee - Gold Tier
 * 
 * Supports: JSON-RPC communication with Odoo Community/Enterprise
 * Features: CRM, Sales, Invoicing, Inventory, Projects, HR
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from '@modelcontextprotocol/sdk/types.js';

// Tool definitions
const searchRecordsTool: Tool = {
  name: 'odoo_search',
  description: 'Search records in Odoo by model and domain',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name (e.g., res.partner, sale.order)',
      },
      domain: {
        type: 'array',
        description: 'Search domain filters',
        items: {},
      },
      limit: {
        type: 'number',
        description: 'Maximum records to return',
        default: 80,
      },
      offset: {
        type: 'number',
        description: 'Records to skip',
        default: 0,
      },
      fields: {
        type: 'array',
        items: { type: 'string' },
        description: 'Fields to return',
      },
      orderBy: {
        type: 'string',
        description: 'Order by field (prefix with - for desc)',
      },
    },
    required: ['model'],
  },
};

const readRecordTool: Tool = {
  name: 'odoo_read',
  description: 'Read a specific record by ID',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      id: {
        type: 'number',
        description: 'Record ID',
      },
      fields: {
        type: 'array',
        items: { type: 'string' },
        description: 'Fields to return',
      },
    },
    required: ['model', 'id'],
  },
};

const createRecordTool: Tool = {
  name: 'odoo_create',
  description: 'Create a new record in Odoo',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      values: {
        type: 'object',
        description: 'Field values for the new record',
      },
    },
    required: ['model', 'values'],
  },
};

const writeRecordTool: Tool = {
  name: 'odoo_write',
  description: 'Update an existing record in Odoo',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      id: {
        type: 'number',
        description: 'Record ID',
      },
      values: {
        type: 'object',
        description: 'Field values to update',
      },
    },
    required: ['model', 'id', 'values'],
  },
};

const deleteRecordTool: Tool = {
  name: 'odoo_delete',
  description: 'Delete a record from Odoo',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      id: {
        type: 'number',
        description: 'Record ID or array of IDs',
      },
    },
    required: ['model', 'id'],
  },
};

const executeMethodTool: Tool = {
  name: 'odoo_execute',
  description: 'Execute a model method in Odoo',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      method: {
        type: 'string',
        description: 'Method name to execute',
      },
      args: {
        type: 'array',
        description: 'Positional arguments',
        items: {},
      },
      kwargs: {
        type: 'object',
        description: 'Keyword arguments',
      },
    },
    required: ['model', 'method'],
  },
};

const getFieldsTool: Tool = {
  name: 'odoo_get_fields',
  description: 'Get field definitions for a model',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      attributes: {
        type: 'array',
        items: { type: 'string' },
        description: 'Field attributes to return',
      },
    },
    required: ['model'],
  },
};

const searchReadTool: Tool = {
  name: 'odoo_search_read',
  description: 'Search and read records in one call',
  inputSchema: {
    type: 'object',
    properties: {
      model: {
        type: 'string',
        description: 'Odoo model name',
      },
      domain: {
        type: 'array',
        description: 'Search domain',
        items: {},
      },
      fields: {
        type: 'array',
        items: { type: 'string' },
        description: 'Fields to return',
      },
      limit: {
        type: 'number',
        description: 'Maximum records',
        default: 80,
      },
    },
    required: ['model'],
  },
};

const getDashboardDataTool: Tool = {
  name: 'odoo_dashboard',
  description: 'Get dashboard data for various Odoo modules',
  inputSchema: {
    type: 'object',
    properties: {
      module: {
        type: 'string',
        enum: ['sales', 'crm', 'inventory', 'accounting', 'projects', 'hr'],
        description: 'Module to get dashboard for',
      },
      period: {
        type: 'string',
        enum: ['today', 'week', 'month', 'quarter', 'year'],
        description: 'Time period',
        default: 'month',
      },
    },
    required: ['module'],
  },
};

// Odoo JSON-RPC Client
class OdooClient {
  private url: string;
  private db: string;
  private username: string;
  private password: string;
  private uid: number | null = null;

  constructor(config: { url: string; db: string; username: string; password: string }) {
    this.url = config.url.replace(/\/$/, ''); // Remove trailing slash
    this.db = config.db;
    this.username = config.username;
    this.password = config.password;
  }

  async authenticate(): Promise<number> {
    if (this.uid) {
      return this.uid;
    }

    const response = await this.jsonRpc('/web/session/authenticate', {
      db: this.db,
      login: this.username,
      password: this.password,
    });

    if (response.result && response.result.uid) {
      this.uid = response.result.uid;
      return this.uid;
    }

    throw new Error('Authentication failed: ' + JSON.stringify(response));
  }

  async jsonRpc(endpoint: string, params: any): Promise<any> {
    const url = `${this.url}${endpoint}`;
    
    const body = {
      jsonrpc: '2.0',
      method: 'call',
      params: params,
      id: Math.floor(Math.random() * 1000000),
    };

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
      });

      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      const data = await response.json();
      
      if (data.error) {
        throw new Error(data.error.message || 'Odoo RPC error');
      }

      return data;
    } catch (error) {
      console.error('[Odoo MCP] RPC error:', error);
      throw error;
    }
  }

  async search(
    model: string,
    domain: any[] = [],
    options: {
      limit?: number;
      offset?: number;
      order?: string;
      fields?: string[];
    } = {}
  ): Promise<any[]> {
    await this.authenticate();

    const params: any = {
      model,
      domain,
      limit: options.limit || 80,
      offset: options.offset || 0,
    };

    if (options.order) {
      params.order = options.order;
    }

    const response = await this.jsonRpc('/web/dataset/search', params);
    return response.result || [];
  }

  async searchRead(
    model: string,
    domain: any[] = [],
    options: {
      fields?: string[];
      limit?: number;
    } = {}
  ): Promise<any[]> {
    await this.authenticate();

    const params: any = {
      model,
      domain,
      limit: options.limit || 80,
    };

    if (options.fields) {
      params.fields = options.fields;
    }

    const response = await this.jsonRpc('/web/dataset/search_read', params);
    return response.result?.records || [];
  }

  async read(model: string, id: number, fields?: string[]): Promise<any> {
    await this.authenticate();

    const params: any = {
      model,
      ids: [id],
    };

    if (fields) {
      params.fields = fields;
    }

    const response = await this.jsonRpc('/web/dataset/read', params);
    
    if (response.result && response.result.length > 0) {
      return response.result[0];
    }

    return null;
  }

  async create(model: string, values: any): Promise<number> {
    await this.authenticate();

    const response = await this.jsonRpc('/web/dataset/create', {
      model,
      values,
    });

    return response.result;
  }

  async write(model: string, id: number, values: any): Promise<boolean> {
    await this.authenticate();

    const response = await this.jsonRpc('/web/dataset/write', {
      model,
      ids: [id],
      values,
    });

    return response.result;
  }

  async delete(model: string, id: number | number[]): Promise<boolean> {
    await this.authenticate();

    const ids = Array.isArray(id) ? id : [id];

    const response = await this.jsonRpc('/web/dataset/unlink', {
      model,
      ids,
    });

    return response.result;
  }

  async execute(
    model: string,
    method: string,
    args: any[] = [],
    kwargs: any = {}
  ): Promise<any> {
    await this.authenticate();

    const response = await this.jsonRpc('/web/dataset/call_kw', {
      model,
      method,
      args,
      kwargs,
    });

    return response.result;
  }

  async getFields(model: string, attributes?: string[]): Promise<any> {
    await this.authenticate();

    const response = await this.jsonRpc('/web/dataset/fields_get', {
      model,
      attributes: attributes || ['string', 'type', 'relation', 'required', 'readonly'],
    });

    return response.result || {};
  }

  async getDashboardData(module: string, period: string): Promise<any> {
    await this.authenticate();

    const now = new Date();
    let startDate = new Date();

    switch (period) {
      case 'today':
        startDate.setHours(0, 0, 0, 0);
        break;
      case 'week':
        startDate.setDate(now.getDate() - 7);
        break;
      case 'month':
        startDate.setDate(1);
        break;
      case 'quarter':
        startDate.setMonth(now.getMonth() - 3);
        break;
      case 'year':
        startDate.setFullYear(now.getFullYear() - 1);
        break;
    }

    const dateFilter = [
      ['date', '>=', startDate.toISOString().split('T')[0]],
      ['date', '<=', now.toISOString().split('T')[0]],
    ];

    switch (module) {
      case 'sales':
        return this.getSalesDashboard(dateFilter);
      case 'crm':
        return this.getCRMDashboard(dateFilter);
      case 'inventory':
        return this.getInventoryDashboard();
      case 'accounting':
        return this.getAccountingDashboard(dateFilter);
      case 'projects':
        return this.getProjectsDashboard(dateFilter);
      case 'hr':
        return this.getHRDashboard();
      default:
        throw new Error(`Unknown module: ${module}`);
    }
  }

  private async getSalesDashboard(dateFilter: any[]): Promise<any> {
    try {
      const orders = await this.searchRead('sale.order', dateFilter, {
        fields: ['name', 'amount_total', 'state', 'partner_id', 'date_order'],
      });

      const total = orders.reduce((sum: number, o: any) => sum + (o.amount_total || 0), 0);
      const confirmed = orders.filter((o: any) => o.state === 'sale').length;
      const drafts = orders.filter((o: any) => o.state === 'draft').length;

      return {
        module: 'sales',
        totalRevenue: total,
        orderCount: orders.length,
        confirmedOrders: confirmed,
        draftOrders: drafts,
        recentOrders: orders.slice(0, 10),
      };
    } catch (error) {
      return { module: 'sales', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }

  private async getCRMDashboard(dateFilter: any[]): Promise<any> {
    try {
      const leads = await this.searchRead('crm.lead', dateFilter, {
        fields: ['name', 'partner_id', 'stage_id', 'probability', 'expected_revenue'],
      });

      const opportunities = await this.searchRead('crm.lead', [
        ...dateFilter,
        ['type', '=', 'opportunity'],
      ]);

      const totalExpected = opportunities.reduce(
        (sum: number, o: any) => sum + (o.expected_revenue || 0),
        0
      );

      return {
        module: 'crm',
        leadCount: leads.length,
        opportunityCount: opportunities.length,
        totalExpectedRevenue: totalExpected,
        recentLeads: leads.slice(0, 10),
      };
    } catch (error) {
      return { module: 'crm', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }

  private async getInventoryDashboard(): Promise<any> {
    try {
      const products = await this.searchRead('product.product', [], {
        fields: ['name', 'qty_available', 'virtual_available', 'list_price'],
        limit: 50,
      });

      const lowStock = products.filter((p: any) => (p.qty_available || 0) < 10);

      return {
        module: 'inventory',
        totalProducts: products.length,
        lowStockProducts: lowStock.length,
        lowStockItems: lowStock.slice(0, 10),
      };
    } catch (error) {
      return { module: 'inventory', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }

  private async getAccountingDashboard(dateFilter: any[]): Promise<any> {
    try {
      const invoices = await this.searchRead('account.move', [
        ...dateFilter,
        ['move_type', 'in', ['out_invoice', 'in_invoice']],
      ], {
        fields: ['name', 'partner_id', 'amount_total', 'state', 'invoice_date'],
      });

      const customerInvoices = invoices.filter((i: any) => i.move_type === 'out_invoice');
      const vendorBills = invoices.filter((i: any) => i.move_type === 'in_invoice');

      const totalReceivable = customerInvoices
        .filter((i: any) => i.state === 'posted')
        .reduce((sum: number, i: any) => sum + (i.amount_total || 0), 0);

      const totalPayable = vendorBills
        .filter((i: any) => i.state === 'posted')
        .reduce((sum: number, i: any) => sum + (i.amount_total || 0), 0);

      return {
        module: 'accounting',
        totalInvoiced: totalReceivable,
        totalBilled: totalPayable,
        invoiceCount: customerInvoices.length,
        billCount: vendorBills.length,
        recentInvoices: customerInvoices.slice(0, 10),
      };
    } catch (error) {
      return { module: 'accounting', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }

  private async getProjectsDashboard(dateFilter: any[]): Promise<any> {
    try {
      const projects = await this.searchRead('project.project', [], {
        fields: ['name', 'partner_id', 'user_id', 'date_start', 'date'],
      });

      const tasks = await this.searchRead('project.task', dateFilter, {
        fields: ['name', 'project_id', 'user_ids', 'stage_id', 'date_deadline'],
      });

      const completed = tasks.filter((t: any) => t.stage_id && t.stage_id[1] === 'done').length;
      const inProgress = tasks.length - completed;

      return {
        module: 'projects',
        projectCount: projects.length,
        taskCount: tasks.length,
        completedTasks: completed,
        inProgressTasks: inProgress,
        recentTasks: tasks.slice(0, 10),
      };
    } catch (error) {
      return { module: 'projects', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }

  private async getHRDashboard(): Promise<any> {
    try {
      const employees = await this.searchRead('hr.employee', [], {
        fields: ['name', 'department_id', 'job_id', 'work_email'],
        limit: 50,
      });

      const departments = await this.searchRead('hr.department', [], {
        fields: ['name', 'manager_id', 'member_count'],
      });

      return {
        module: 'hr',
        employeeCount: employees.length,
        departmentCount: departments.length,
        departments: departments,
      };
    } catch (error) {
      return { module: 'hr', error: error instanceof Error ? error.message : 'Failed to fetch' };
    }
  }
}

// Server implementation
class OdooMCPServer {
  private server: Server;
  private client: OdooClient | null = null;

  constructor() {
    this.server = new Server(
      {
        name: 'odoo-mcp',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.initializeClient();
    this.setupToolHandlers();
    this.setupErrorHandling();
  }

  private initializeClient() {
    const url = process.env.ODOO_URL;
    const db = process.env.ODOO_DB;
    const username = process.env.ODOO_USERNAME;
    const password = process.env.ODOO_PASSWORD;

    if (url && db && username && password) {
      this.client = new OdooClient({ url, db, username, password });
      console.error('[Odoo MCP] Client initialized');
    } else {
      console.error('[Odoo MCP] Missing configuration, running in mock mode');
    }
  }

  private setupErrorHandling() {
    this.server.onerror = (error) => {
      console.error('[Odoo MCP] Error:', error);
    };

    process.on('SIGINT', async () => {
      await this.shutdown();
      process.exit(0);
    });
  }

  private setupToolHandlers() {
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: [
        searchRecordsTool,
        readRecordTool,
        createRecordTool,
        writeRecordTool,
        deleteRecordTool,
        executeMethodTool,
        getFieldsTool,
        searchReadTool,
        getDashboardDataTool,
      ],
    }));

    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        switch (name) {
          case 'odoo_search':
            return await this.search(args as any);
          case 'odoo_read':
            return await this.read(args as any);
          case 'odoo_create':
            return await this.create(args as any);
          case 'odoo_write':
            return await this.write(args as any);
          case 'odoo_delete':
            return await this.delete(args as any);
          case 'odoo_execute':
            return await this.execute(args as any);
          case 'odoo_get_fields':
            return await this.getFields(args as any);
          case 'odoo_search_read':
            return await this.searchRead(args as any);
          case 'odoo_dashboard':
            return await this.getDashboard(args as any);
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

  private async search(args: {
    model: string;
    domain?: any[];
    limit?: number;
    offset?: number;
    fields?: string[];
    orderBy?: string;
  }) {
    if (!this.client) {
      return this.mockResponse('search', args);
    }

    const results = await this.client.search(args.model, args.domain || [], {
      limit: args.limit,
      offset: args.offset,
      order: args.orderBy,
      fields: args.fields,
    });

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ results, count: results.length }),
        },
      ],
    };
  }

  private async read(args: { model: string; id: number; fields?: string[] }) {
    if (!this.client) {
      return this.mockResponse('read', args);
    }

    const record = await this.client.read(args.model, args.id, args.fields);

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ record }),
        },
      ],
    };
  }

  private async create(args: { model: string; values: any }) {
    if (!this.client) {
      return this.mockResponse('create', args);
    }

    const id = await this.client.create(args.model, args.values);

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ success: true, id }),
        },
      ],
    };
  }

  private async write(args: { model: string; id: number; values: any }) {
    if (!this.client) {
      return this.mockResponse('write', args);
    }

    const success = await this.client.write(args.model, args.id, args.values);

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ success }),
        },
      ],
    };
  }

  private async delete(args: { model: string; id: number | number[] }) {
    if (!this.client) {
      return this.mockResponse('delete', args);
    }

    const success = await this.client.delete(args.model, args.id);

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ success }),
        },
      ],
    };
  }

  private async execute(args: { model: string; method: string; args?: any[]; kwargs?: any }) {
    if (!this.client) {
      return this.mockResponse('execute', args);
    }

    const result = await this.client.execute(args.model, args.method, args.args || [], args.kwargs || {});

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ result }),
        },
      ],
    };
  }

  private async getFields(args: { model: string; attributes?: string[] }) {
    if (!this.client) {
      return this.mockResponse('getFields', args);
    }

    const fields = await this.client.getFields(args.model, args.attributes);

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ fields }),
        },
      ],
    };
  }

  private async searchRead(args: { model: string; domain?: any[]; fields?: string[]; limit?: number }) {
    if (!this.client) {
      return this.mockResponse('searchRead', args);
    }

    const records = await this.client.searchRead(args.model, args.domain || [], {
      fields: args.fields,
      limit: args.limit,
    });

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ records, count: records.length }),
        },
      ],
    };
  }

  private async getDashboard(args: { module: string; period?: string }) {
    if (!this.client) {
      return this.mockResponse('dashboard', args);
    }

    const data = await this.client.getDashboardData(args.module, args.period || 'month');

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(data),
        },
      ],
    };
  }

  private mockResponse(operation: string, args: any) {
    // Return mock data when Odoo is not configured
    console.error('[Odoo MCP] Returning mock data for:', operation);

    const mockData: any = {
      mock: true,
      operation,
      message: 'Odoo not configured. Set ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD',
      args,
    };

    if (operation === 'dashboard') {
      mockData.sampleData = {
        sales: { totalRevenue: 0, orderCount: 0, mock: true },
        crm: { leadCount: 0, opportunityCount: 0, mock: true },
        inventory: { totalProducts: 0, lowStockProducts: 0, mock: true },
      };
    }

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(mockData),
        },
      ],
    };
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('[Odoo MCP] Server running on stdio');
  }

  async shutdown() {
    await this.server.close();
  }
}

// Main entry point
const server = new OdooMCPServer();
server.run();
