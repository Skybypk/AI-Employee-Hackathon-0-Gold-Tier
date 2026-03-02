/**
 * Browser MCP Server - Provides browser automation capabilities via Model Context Protocol
 * Part of Personal AI Employee - Gold Tier
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from '@modelcontextprotocol/sdk/types.js';

// Tool definitions
const navigateTool: Tool = {
  name: 'browser_navigate',
  description: 'Navigate to a URL in the browser',
  inputSchema: {
    type: 'object',
    properties: {
      url: {
        type: 'string',
        description: 'URL to navigate to',
      },
      waitForLoad: {
        type: 'boolean',
        description: 'Wait for page to fully load',
        default: true,
      },
    },
    required: ['url'],
  },
};

const screenshotTool: Tool = {
  name: 'browser_screenshot',
  description: 'Take a screenshot of the current page or a specific element',
  inputSchema: {
    type: 'object',
    properties: {
      selector: {
        type: 'string',
        description: 'CSS selector for element to screenshot (optional)',
      },
      fullPage: {
        type: 'boolean',
        description: 'Capture full page height',
        default: false,
      },
      name: {
        type: 'string',
        description: 'Name for the screenshot file',
      },
    },
  },
};

const clickTool: Tool = {
  name: 'browser_click',
  description: 'Click on an element',
  inputSchema: {
    type: 'object',
    properties: {
      selector: {
        type: 'string',
        description: 'CSS selector for element to click',
      },
      doubleClick: {
        type: 'boolean',
        description: 'Perform double click',
        default: false,
      },
    },
    required: ['selector'],
  },
};

const fillTool: Tool = {
  name: 'browser_fill',
  description: 'Fill text into an input field',
  inputSchema: {
    type: 'object',
    properties: {
      selector: {
        type: 'string',
        description: 'CSS selector for input field',
      },
      value: {
        type: 'string',
        description: 'Text to fill',
      },
      clear: {
        type: 'boolean',
        description: 'Clear field before filling',
        default: true,
      },
    },
    required: ['selector', 'value'],
  },
};

const extractTool: Tool = {
  name: 'browser_extract',
  description: 'Extract data from the page using CSS selectors',
  inputSchema: {
    type: 'object',
    properties: {
      selector: {
        type: 'string',
        description: 'CSS selector for elements to extract',
      },
      attribute: {
        type: 'string',
        description: 'Attribute to extract (text, href, src, etc.)',
        default: 'text',
      },
      all: {
        type: 'boolean',
        description: 'Extract all matching elements',
        default: true,
      },
    },
    required: ['selector'],
  },
};

const evaluateTool: Tool = {
  name: 'browser_evaluate',
  description: 'Execute JavaScript in the browser context',
  inputSchema: {
    type: 'object',
    properties: {
      script: {
        type: 'string',
        description: 'JavaScript code to execute',
      },
    },
    required: ['script'],
  },
};

const waitTool: Tool = {
  name: 'browser_wait',
  description: 'Wait for a condition or time duration',
  inputSchema: {
    type: 'object',
    properties: {
      milliseconds: {
        type: 'number',
        description: 'Time to wait in milliseconds',
      },
      selector: {
        type: 'string',
        description: 'Wait for element to appear',
      },
      condition: {
        type: 'string',
        description: 'JavaScript condition to wait for',
      },
    },
  },
};

const scrollTool: Tool = {
  name: 'browser_scroll',
  description: 'Scroll the page or an element',
  inputSchema: {
    type: 'object',
    properties: {
      selector: {
        type: 'string',
        description: 'CSS selector for element to scroll (optional)',
      },
      direction: {
        type: 'string',
        enum: ['up', 'down', 'left', 'right'],
        description: 'Scroll direction',
        default: 'down',
      },
      amount: {
        type: 'number',
        description: 'Scroll amount in pixels',
        default: 500,
      },
    },
  },
};

const newTabTool: Tool = {
  name: 'browser_new_tab',
  description: 'Open a new browser tab',
  inputSchema: {
    type: 'object',
    properties: {
      url: {
        type: 'string',
        description: 'URL to open in new tab',
      },
    },
  },
};

const closeTabTool: Tool = {
  name: 'browser_close_tab',
  description: 'Close the current or specified tab',
  inputSchema: {
    type: 'object',
    properties: {
      tabIndex: {
        type: 'number',
        description: 'Index of tab to close (default: current)',
      },
    },
  },
};

const listTabsTool: Tool = {
  name: 'browser_list_tabs',
  description: 'List all open browser tabs',
  inputSchema: {
    type: 'object',
    properties: {},
  },
};

// Browser session manager
class BrowserSession {
  private playwright: any;
  private browser: any;
  private context: any;
  private page: any;
  private screenshots: Map<string, string> = new Map();

  async initialize() {
    try {
      const { chromium } = await import('playwright');
      this.playwright = await chromium.launch({
        headless: process.env.BROWSER_HEADLESS !== 'false',
        args: [
          '--no-sandbox',
          '--disable-setuid-sandbox',
          '--disable-dev-shm-usage',
          '--disable-accelerated-2d-canvas',
          '--disable-gpu',
          '--window-size=1920,1080',
        ],
      });

      this.context = await this.playwright.newContext({
        viewport: { width: 1920, height: 1080 },
        userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      });

      this.page = await this.context.newPage();
      console.error('[Browser MCP] Browser initialized successfully');
    } catch (error) {
      console.error('[Browser MCP] Failed to initialize browser:', error);
      throw error;
    }
  }

  async navigate(url: string, waitForLoad = true) {
    await this.page.goto(url, { 
      waitUntil: waitForLoad ? 'networkidle' : 'domcontentloaded',
      timeout: 30000 
    });
    return { url: this.page.url(), title: await this.page.title() };
  }

  async screenshot(options: { selector?: string; fullPage?: boolean; name?: string } = {}) {
    const name = options.name || `screenshot_${Date.now()}`;
    
    const screenshotOptions: any = {
      type: 'png',
      fullPage: options.fullPage || false,
    };

    let buffer: Buffer;
    
    if (options.selector) {
      const element = await this.page.$(options.selector);
      if (!element) {
        throw new Error(`Element not found: ${options.selector}`);
      }
      buffer = await element.screenshot(screenshotOptions);
    } else {
      buffer = await this.page.screenshot(screenshotOptions);
    }

    // Save to vault
    const fs = await import('fs');
    const path = await import('path');
    const vaultPath = path.join(process.cwd(), 'vault', 'Social');
    
    if (!fs.existsSync(vaultPath)) {
      fs.mkdirSync(vaultPath, { recursive: true });
    }

    const filename = `${name}.png`;
    const filepath = path.join(vaultPath, filename);
    fs.writeFileSync(filepath, buffer);

    this.screenshots.set(name, filepath);

    return {
      name,
      filepath,
      size: buffer.length,
      base64: buffer.toString('base64').substring(0, 100) + '...',
    };
  }

  async click(selector: string, doubleClick = false) {
    const element = await this.page.$(selector);
    if (!element) {
      throw new Error(`Element not found: ${selector}`);
    }
    
    if (doubleClick) {
      await element.dblclick();
    } else {
      await element.click();
    }
    
    return { success: true, selector };
  }

  async fill(selector: string, value: string, clear = true) {
    if (clear) {
      await this.page.$eval(selector, (el: any) => el.value = '');
    }
    await this.page.fill(selector, value);
    return { success: true, selector, value };
  }

  async extract(selector: string, attribute = 'text', all = true) {
    if (all) {
      const results = await this.page.$$eval(selector, (elements: any[], attr: string) => {
        return elements.map((el: any) => {
          if (attr === 'text') return el.textContent?.trim() || '';
          if (attr === 'html') return el.innerHTML;
          return el.getAttribute(attr) || '';
        });
      }, attribute);
      return { results, count: results.length };
    } else {
      const result = await this.page.$eval(selector, (el: any, attr: string) => {
        if (attr === 'text') return el.textContent?.trim() || '';
        if (attr === 'html') return el.innerHTML;
        return el.getAttribute(attr) || '';
      }, attribute);
      return { result };
    }
  }

  async evaluate(script: string) {
    const result = await this.page.evaluate(script);
    return { result };
  }

  async wait(options: { milliseconds?: number; selector?: string; condition?: string } = {}) {
    if (options.milliseconds) {
      await this.page.waitForTimeout(options.milliseconds);
    } else if (options.selector) {
      await this.page.waitForSelector(options.selector, { timeout: 10000 });
    } else if (options.condition) {
      await this.page.waitForFunction(options.condition, null, { timeout: 10000 });
    }
    return { success: true };
  }

  async scroll(options: { selector?: string; direction?: string; amount?: number } = {}) {
    const direction = options.direction || 'down';
    const amount = options.amount || 500;

    if (options.selector) {
      await this.page.$eval(options.selector, (el: any, dir: string, amt: number) => {
        if (dir === 'down') el.scrollTop += amt;
        else if (dir === 'up') el.scrollTop -= amt;
        else if (dir === 'right') el.scrollLeft += amt;
        else if (dir === 'left') el.scrollLeft -= amt;
      }, direction, amount);
    } else {
      await this.page.evaluate((dir: string, amt: number) => {
        if (dir === 'down') window.scrollBy(0, amt);
        else if (dir === 'up') window.scrollBy(0, -amt);
        else if (dir === 'right') window.scrollBy(amt, 0);
        else if (dir === 'left') window.scrollBy(-amt, 0);
      }, direction, amount);
    }

    return { success: true, direction, amount };
  }

  async newTab(url?: string) {
    const newPage = await this.context.newPage();
    if (url) {
      await newPage.goto(url);
    }
    this.page = newPage;
    return { success: true, url: url || 'about:blank' };
  }

  async closeTab(tabIndex?: number) {
    await this.page.close();
    const pages = this.context.pages();
    if (pages.length > 0) {
      this.page = pages[tabIndex !== undefined ? tabIndex : pages.length - 1];
    }
    return { success: true };
  }

  async listTabs() {
    const pages = this.context.pages();
    const tabs = await Promise.all(
      pages.map(async (page: any, index: number) => ({
        index,
        url: page.url(),
        title: await page.title(),
        active: page === this.page,
      }))
    );
    return { tabs, count: tabs.length };
  }

  async getPage() {
    return this.page;
  }

  async close() {
    if (this.browser) {
      await this.browser.close();
    } else if (this.playwright) {
      await this.playwright.stop?.();
    }
  }
}

// Server implementation
class BrowserMCPServer {
  private server: Server;
  private session: BrowserSession;

  constructor() {
    this.server = new Server(
      {
        name: 'browser-mcp',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.session = new BrowserSession();
    this.setupToolHandlers();
    this.setupErrorHandling();
  }

  private setupToolHandlers() {
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: [
        navigateTool,
        screenshotTool,
        clickTool,
        fillTool,
        extractTool,
        evaluateTool,
        waitTool,
        scrollTool,
        newTabTool,
        closeTabTool,
        listTabsTool,
      ],
    }));

    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        // Ensure browser is initialized
        if (!this.session.getPage()) {
          await this.session.initialize();
        }

        switch (name) {
          case 'browser_navigate':
            return await this.navigate(args as any);
          case 'browser_screenshot':
            return await this.screenshot(args as any);
          case 'browser_click':
            return await this.click(args as any);
          case 'browser_fill':
            return await this.fill(args as any);
          case 'browser_extract':
            return await this.extract(args as any);
          case 'browser_evaluate':
            return await this.evaluate(args as any);
          case 'browser_wait':
            return await this.wait(args as any);
          case 'browser_scroll':
            return await this.scroll(args as any);
          case 'browser_new_tab':
            return await this.newTab(args as any);
          case 'browser_close_tab':
            return await this.closeTab(args as any);
          case 'browser_list_tabs':
            return await this.listTabs();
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
      console.error('[Browser MCP] Error:', error);
    };

    process.on('SIGINT', async () => {
      await this.shutdown();
      process.exit(0);
    });
  }

  private async navigate(args: { url: string; waitForLoad?: boolean }) {
    const result = await this.session.navigate(args.url, args.waitForLoad);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async screenshot(args: { selector?: string; fullPage?: boolean; name?: string }) {
    const result = await this.session.screenshot(args);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async click(args: { selector: string; doubleClick?: boolean }) {
    const result = await this.session.click(args.selector, args.doubleClick);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async fill(args: { selector: string; value: string; clear?: boolean }) {
    const result = await this.session.fill(args.selector, args.value, args.clear);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async extract(args: { selector: string; attribute?: string; all?: boolean }) {
    const result = await this.session.extract(args.selector, args.attribute, args.all);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async evaluate(args: { script: string }) {
    const result = await this.session.evaluate(args.script);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async wait(args: { milliseconds?: number; selector?: string; condition?: string }) {
    const result = await this.session.wait(args);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async scroll(args: { selector?: string; direction?: string; amount?: number }) {
    const result = await this.session.scroll(args);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async newTab(args: { url?: string }) {
    const result = await this.session.newTab(args.url);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async closeTab(args: { tabIndex?: number }) {
    const result = await this.session.closeTab(args.tabIndex);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async listTabs() {
    const result = await this.session.listTabs();
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('[Browser MCP] Server running on stdio');
  }

  async shutdown() {
    await this.session.close();
    await this.server.close();
  }
}

// Main entry point
const server = new BrowserMCPServer();
server.run();
