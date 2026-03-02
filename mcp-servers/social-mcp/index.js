/**
 * Social Media MCP Server - Provides social media posting capabilities via Model Context Protocol
 * Part of Personal AI Employee - Gold Tier
 * 
 * Supports: Facebook, Instagram, Twitter/X, LinkedIn
 * Features: Draft + Approval workflow, Scheduling, Analytics
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from '@modelcontextprotocol/sdk/types.js';

// Tool definitions
const createPostTool: Tool = {
  name: 'social_create_post',
  description: 'Create a new social media post (saved as draft)',
  inputSchema: {
    type: 'object',
    properties: {
      platforms: {
        type: 'array',
        items: { type: 'string', enum: ['facebook', 'instagram', 'twitter', 'linkedin'] },
        description: 'Target platforms',
      },
      content: {
        type: 'string',
        description: 'Post content/text',
      },
      media: {
        type: 'array',
        items: { type: 'string' },
        description: 'Paths to media files (images, videos)',
      },
      scheduleTime: {
        type: 'string',
        description: 'ISO timestamp for scheduled posting',
      },
      hashtags: {
        type: 'array',
        items: { type: 'string' },
        description: 'Hashtags to include',
      },
      link: {
        type: 'string',
        description: 'URL to include in post',
      },
    },
    required: ['platforms', 'content'],
  },
};

const approvePostTool: Tool = {
  name: 'social_approve_post',
  description: 'Approve a draft post for publishing',
  inputSchema: {
    type: 'object',
    properties: {
      postId: {
        type: 'string',
        description: 'ID of the draft post',
      },
    },
    required: ['postId'],
  },
};

const rejectPostTool: Tool = {
  name: 'social_reject_post',
  description: 'Reject a draft post',
  inputSchema: {
    type: 'object',
    properties: {
      postId: {
        type: 'string',
        description: 'ID of the draft post',
      },
      reason: {
        type: 'string',
        description: 'Reason for rejection',
      },
    },
    required: ['postId'],
  },
};

const listDraftsTool: Tool = {
  name: 'social_list_drafts',
  description: 'List all draft posts',
  inputSchema: {
    type: 'object',
    properties: {
      platform: {
        type: 'string',
        description: 'Filter by platform',
      },
      status: {
        type: 'string',
        enum: ['draft', 'pending_approval', 'approved', 'scheduled', 'rejected'],
        description: 'Filter by status',
      },
    },
  },
};

const publishPostTool: Tool = {
  name: 'social_publish_now',
  description: 'Publish a post immediately',
  inputSchema: {
    type: 'object',
    properties: {
      platforms: {
        type: 'array',
        items: { type: 'string' },
        description: 'Target platforms',
      },
      content: {
        type: 'string',
        description: 'Post content',
      },
      media: {
        type: 'array',
        items: { type: 'string' },
        description: 'Media files',
      },
    },
    required: ['platforms', 'content'],
  },
};

const getAnalyticsTool: Tool = {
  name: 'social_get_analytics',
  description: 'Get analytics for published posts',
  inputSchema: {
    type: 'object',
    properties: {
      platform: {
        type: 'string',
        description: 'Platform to get analytics for',
      },
      postId: {
        type: 'string',
        description: 'Specific post ID',
      },
      days: {
        type: 'number',
        description: 'Number of days to look back',
        default: 7,
      },
    },
  },
};

const schedulePostTool: Tool = {
  name: 'social_schedule_post',
  description: 'Schedule an existing draft for later publishing',
  inputSchema: {
    type: 'object',
    properties: {
      postId: {
        type: 'string',
        description: 'ID of the draft post',
      },
      scheduleTime: {
        type: 'string',
        description: 'ISO timestamp for scheduled posting',
      },
    },
    required: ['postId', 'scheduleTime'],
  },
};

const deletePostTool: Tool = {
  name: 'social_delete_post',
  description: 'Delete a draft or published post',
  inputSchema: {
    type: 'object',
    properties: {
      postId: {
        type: 'string',
        description: 'ID of the post',
      },
      published: {
        type: 'boolean',
        description: 'Whether the post is published',
        default: false,
      },
    },
    required: ['postId'],
  },
};

const getTrendingTopicsTool: Tool = {
  name: 'social_get_trending',
  description: 'Get trending topics/hashtags for a platform',
  inputSchema: {
    type: 'object',
    properties: {
      platform: {
        type: 'string',
        description: 'Platform to get trending topics for',
      },
      category: {
        type: 'string',
        description: 'Category/topic area',
      },
    },
    required: ['platform'],
  },
};

// Post manager for handling drafts and approvals
class PostManager {
  private draftsPath: string;
  private approvedPath: string;
  private rejectedPath: string;
  private socialPath: string;

  constructor() {
    const path = require('path');
    const base = path.join(process.cwd(), 'vault');
    this.draftsPath = path.join(base, 'Pending_Approval');
    this.approvedPath = path.join(base, 'Approved');
    this.rejectedPath = path.join(base, 'Rejected');
    this.socialPath = path.join(base, 'Social');
    
    this.ensureDirectories();
  }

  private ensureDirectories() {
    const fs = require('fs');
    [this.draftsPath, this.approvedPath, this.rejectedPath, this.socialPath].forEach(dir => {
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
    });
  }

  generatePostId(): string {
    return `post_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  async createDraft(data: {
    platforms: string[];
    content: string;
    media?: string[];
    scheduleTime?: string;
    hashtags?: string[];
    link?: string;
  }): Promise<{ id: string; filepath: string }> {
    const fs = require('fs');
    const path = require('path');

    const postId = this.generatePostId();
    const draft = {
      id: postId,
      type: 'social_post',
      status: 'pending_approval',
      platforms: data.platforms,
      content: data.content,
      media: data.media || [],
      scheduleTime: data.scheduleTime,
      hashtags: data.hashtags || [],
      link: data.link,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      approvedAt: null,
      publishedAt: null,
      publishedResults: {},
    };

    const filename = `${postId}.json`;
    const filepath = path.join(this.draftsPath, filename);
    
    fs.writeFileSync(filepath, JSON.stringify(draft, null, 2));

    return { id: postId, filepath };
  }

  async getDraft(postId: string): Promise<any | null> {
    const fs = require('fs');
    const path = require('path');

    // Check drafts
    const draftPath = path.join(this.draftsPath, `${postId}.json`);
    if (fs.existsSync(draftPath)) {
      return JSON.parse(fs.readFileSync(draftPath, 'utf-8'));
    }

    // Check approved
    const approvedPath = path.join(this.approvedPath, `${postId}.json`);
    if (fs.existsSync(approvedPath)) {
      return JSON.parse(fs.readFileSync(approvedPath, 'utf-8'));
    }

    // Check rejected
    const rejectedPath = path.join(this.rejectedPath, `${postId}.json`);
    if (fs.existsSync(rejectedPath)) {
      return JSON.parse(fs.readFileSync(rejectedPath, 'utf-8'));
    }

    return null;
  }

  async listDrafts(filters?: { platform?: string; status?: string }): Promise<any[]> {
    const fs = require('fs');
    const path = require('path');
    const drafts: any[] = [];

    const directories = [this.draftsPath, this.approvedPath, this.rejectedPath];
    
    for (const dir of directories) {
      if (fs.existsSync(dir)) {
        const files = fs.readdirSync(dir);
        
        for (const file of files) {
          if (file.endsWith('.json')) {
            try {
              const content = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf-8'));
              
              if (content.type !== 'social_post') continue;
              
              // Apply filters
              if (filters?.platform && !content.platforms?.includes(filters.platform)) continue;
              if (filters?.status && content.status !== filters.status) continue;
              
              drafts.push(content);
            } catch (e) {
              // Skip invalid files
            }
          }
        }
      }
    }

    return drafts.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
  }

  async approvePost(postId: string): Promise<{ success: boolean; error?: string }> {
    const fs = require('fs');
    const path = require('path');

    const draftPath = path.join(this.draftsPath, `${postId}.json`);
    
    if (!fs.existsSync(draftPath)) {
      return { success: false, error: 'Draft not found' };
    }

    const draft = JSON.parse(fs.readFileSync(draftPath, 'utf-8'));
    draft.status = 'approved';
    draft.approvedAt = new Date().toISOString();
    draft.updatedAt = new Date().toISOString();

    // Move to approved folder
    const approvedFile = path.join(this.approvedPath, `${postId}.json`);
    fs.writeFileSync(approvedFile, JSON.stringify(draft, null, 2));
    fs.unlinkSync(draftPath);

    return { success: true };
  }

  async rejectPost(postId: string, reason?: string): Promise<{ success: boolean; error?: string }> {
    const fs = require('fs');
    const path = require('path');

    const draftPath = path.join(this.draftsPath, `${postId}.json`);
    
    if (!fs.existsSync(draftPath)) {
      return { success: false, error: 'Draft not found' };
    }

    const draft = JSON.parse(fs.readFileSync(draftPath, 'utf-8'));
    draft.status = 'rejected';
    draft.rejectionReason = reason;
    draft.rejectedAt = new Date().toISOString();
    draft.updatedAt = new Date().toISOString();

    // Move to rejected folder
    const rejectedFile = path.join(this.rejectedPath, `${postId}.json`);
    fs.writeFileSync(rejectedFile, JSON.stringify(draft, null, 2));
    fs.unlinkSync(draftPath);

    return { success: true };
  }

  async schedulePost(postId: string, scheduleTime: string): Promise<{ success: boolean; error?: string }> {
    const fs = require('fs');
    const path = require('path');

    // Check in approved first, then drafts
    let filePath = path.join(this.approvedPath, `${postId}.json`);
    let location = 'approved';
    
    if (!fs.existsSync(filePath)) {
      filePath = path.join(this.draftsPath, `${postId}.json`);
      location = 'drafts';
    }

    if (!fs.existsSync(filePath)) {
      return { success: false, error: 'Post not found' };
    }

    const post = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
    post.status = 'scheduled';
    post.scheduleTime = scheduleTime;
    post.updatedAt = new Date().toISOString();

    fs.writeFileSync(filePath, JSON.stringify(post, null, 2));

    return { success: true };
  }

  async deletePost(postId: string, published = false): Promise<{ success: boolean; error?: string }> {
    const fs = require('fs');
    const path = require('path');

    const directories = published 
      ? [this.socialPath]
      : [this.draftsPath, this.approvedPath, this.rejectedPath];

    for (const dir of directories) {
      const filePath = path.join(dir, `${postId}.json`);
      if (fs.existsSync(filePath)) {
        fs.unlinkSync(filePath);
        return { success: true };
      }
    }

    return { success: false, error: 'Post not found' };
  }

  async savePublishedResult(postId: string, results: Record<string, any>): Promise<void> {
    const fs = require('fs');
    const path = require('path');

    const filePath = path.join(this.approvedPath, `${postId}.json`);
    
    if (fs.existsSync(filePath)) {
      const post = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
      post.status = 'published';
      post.publishedAt = new Date().toISOString();
      post.publishedResults = results;
      post.updatedAt = new Date().toISOString();

      fs.writeFileSync(filePath, JSON.stringify(post, null, 2));

      // Also copy to social folder
      const socialFile = path.join(this.socialPath, `${postId}.json`);
      fs.writeFileSync(socialFile, JSON.stringify(post, null, 2));
    }
  }
}

// Social media publishers
class SocialPublisher {
  private postManager: PostManager;

  constructor() {
    this.postManager = new PostManager();
  }

  async publishToTwitter(content: string, media: string[]): Promise<any> {
    // Twitter/X publishing via API
    // For now, log and return mock response
    console.error('[Social MCP] Would publish to Twitter:', content);
    
    return {
      platform: 'twitter',
      success: true,
      postId: `tw_${Date.now()}`,
      url: `https://twitter.com/status/${Date.now()}`,
      mock: true,
    };
  }

  async publishToFacebook(content: string, media: string[]): Promise<any> {
    // Facebook publishing via Graph API
    console.error('[Social MCP] Would publish to Facebook:', content);
    
    return {
      platform: 'facebook',
      success: true,
      postId: `fb_${Date.now()}`,
      url: `https://facebook.com/posts/${Date.now()}`,
      mock: true,
    };
  }

  async publishToInstagram(content: string, media: string[]): Promise<any> {
    // Instagram publishing via Graph API
    console.error('[Social MCP] Would publish to Instagram:', content);
    
    return {
      platform: 'instagram',
      success: true,
      postId: `ig_${Date.now()}`,
      url: `https://instagram.com/p/${Date.now()}`,
      mock: true,
    };
  }

  async publishToLinkedIn(content: string, media: string[]): Promise<any> {
    // LinkedIn publishing via API
    console.error('[Social MCP] Would publish to LinkedIn:', content);
    
    return {
      platform: 'linkedin',
      success: true,
      postId: `li_${Date.now()}`,
      url: `https://linkedin.com/posts/${Date.now()}`,
      mock: true,
    };
  }

  async publish(postId: string): Promise<Record<string, any>> {
    const post = await this.postManager.getDraft(postId);
    
    if (!post) {
      throw new Error('Post not found');
    }

    if (post.status !== 'approved' && post.status !== 'scheduled') {
      throw new Error('Post must be approved before publishing');
    }

    const results: Record<string, any> = {};

    for (const platform of post.platforms) {
      try {
        let result;
        const content = this.formatContentForPlatform(post.content, platform, post.hashtags, post.link);
        
        switch (platform) {
          case 'twitter':
            result = await this.publishToTwitter(content, post.media || []);
            break;
          case 'facebook':
            result = await this.publishToFacebook(content, post.media || []);
            break;
          case 'instagram':
            result = await this.publishToInstagram(content, post.media || []);
            break;
          case 'linkedin':
            result = await this.publishToLinkedIn(content, post.media || []);
            break;
          default:
            result = { platform, success: false, error: 'Unknown platform' };
        }

        results[platform] = result;
      } catch (error) {
        results[platform] = {
          platform,
          success: false,
          error: error instanceof Error ? error.message : 'Unknown error',
        };
      }
    }

    await this.postManager.savePublishedResult(postId, results);
    return results;
  }

  private formatContentForPlatform(
    content: string, 
    platform: string, 
    hashtags?: string[], 
    link?: string
  ): string {
    let formatted = content;

    // Add hashtags
    if (hashtags && hashtags.length > 0) {
      const tagString = hashtags.map(h => h.startsWith('#') ? h : `#${h}`).join(' ');
      formatted += `\n\n${tagString}`;
    }

    // Add link
    if (link) {
      formatted += `\n\n${link}`;
    }

    // Platform-specific formatting
    switch (platform) {
      case 'twitter':
        // Twitter has 280 char limit
        if (formatted.length > 280) {
          formatted = formatted.substring(0, 277) + '...';
        }
        break;
      case 'linkedin':
        // LinkedIn prefers longer, professional content
        break;
      case 'instagram':
        // Instagram allows up to 2200 chars
        break;
      case 'facebook':
        // Facebook allows long posts
        break;
    }

    return formatted;
  }
}

// Server implementation
class SocialMCPServer {
  private server: Server;
  private postManager: PostManager;
  private publisher: SocialPublisher;

  constructor() {
    this.server = new Server(
      {
        name: 'social-mcp',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.postManager = new PostManager();
    this.publisher = new SocialPublisher();
    this.setupToolHandlers();
    this.setupErrorHandling();
  }

  private setupToolHandlers() {
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: [
        createPostTool,
        approvePostTool,
        rejectPostTool,
        listDraftsTool,
        publishPostTool,
        getAnalyticsTool,
        schedulePostTool,
        deletePostTool,
        getTrendingTopicsTool,
      ],
    }));

    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        switch (name) {
          case 'social_create_post':
            return await this.createPost(args as any);
          case 'social_approve_post':
            return await this.approvePost(args as any);
          case 'social_reject_post':
            return await this.rejectPost(args as any);
          case 'social_list_drafts':
            return await this.listDrafts(args as any);
          case 'social_publish_now':
            return await this.publishNow(args as any);
          case 'social_get_analytics':
            return await this.getAnalytics(args as any);
          case 'social_schedule_post':
            return await this.schedulePost(args as any);
          case 'social_delete_post':
            return await this.deletePost(args as any);
          case 'social_get_trending':
            return await this.getTrending(args as any);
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
      console.error('[Social MCP] Error:', error);
    };

    process.on('SIGINT', async () => {
      await this.shutdown();
      process.exit(0);
    });
  }

  private async createPost(args: {
    platforms: string[];
    content: string;
    media?: string[];
    scheduleTime?: string;
    hashtags?: string[];
    link?: string;
  }) {
    const result = await this.postManager.createDraft(args);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            success: true,
            message: 'Post created as draft',
            ...result,
          }),
        },
      ],
    };
  }

  private async approvePost(args: { postId: string }) {
    const result = await this.postManager.approvePost(args.postId);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async rejectPost(args: { postId: string; reason?: string }) {
    const result = await this.postManager.rejectPost(args.postId, args.reason);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async listDrafts(args: { platform?: string; status?: string }) {
    const drafts = await this.postManager.listDrafts(args);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({ drafts, count: drafts.length }),
        },
      ],
    };
  }

  private async publishNow(args: { platforms: string[]; content: string; media?: string[] }) {
    // Create a draft first, then publish immediately
    const draftResult = await this.postManager.createDraft({
      platforms: args.platforms,
      content: args.content,
      media: args.media,
    });

    // Approve automatically for immediate publish
    await this.postManager.approvePost(draftResult.id);
    
    // Publish
    const results = await this.publisher.publish(draftResult.id);
    
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            success: true,
            postId: draftResult.id,
            results,
          }),
        },
      ],
    };
  }

  private async getAnalytics(args: { platform?: string; postId?: string; days?: number }) {
    // Mock analytics - in production, fetch from platform APIs
    const analytics = {
      platform: args.platform || 'all',
      period: `${args.days || 7} days`,
      posts: [],
      summary: {
        totalPosts: 0,
        totalLikes: 0,
        totalShares: 0,
        totalComments: 0,
        totalReach: 0,
        totalImpressions: 0,
      },
    };

    // Read published posts and generate mock analytics
    const fs = require('fs');
    const path = require('path');
    const socialPath = path.join(process.cwd(), 'vault', 'Social');

    if (fs.existsSync(socialPath)) {
      const files = fs.readdirSync(socialPath);
      
      for (const file of files) {
        if (file.endsWith('.json')) {
          try {
            const post = JSON.parse(fs.readFileSync(path.join(socialPath, file), 'utf-8'));
            
            if (post.type === 'social_post' && post.status === 'published') {
              analytics.posts.push({
                id: post.id,
                platforms: post.platforms,
                publishedAt: post.publishedAt,
                content: post.content.substring(0, 100) + '...',
                mockMetrics: {
                  likes: Math.floor(Math.random() * 100),
                  shares: Math.floor(Math.random() * 20),
                  comments: Math.floor(Math.random() * 30),
                  reach: Math.floor(Math.random() * 1000),
                  impressions: Math.floor(Math.random() * 5000),
                },
              });

              analytics.summary.totalPosts++;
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
          text: JSON.stringify(analytics),
        },
      ],
    };
  }

  private async schedulePost(args: { postId: string; scheduleTime: string }) {
    const result = await this.postManager.schedulePost(args.postId, args.scheduleTime);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async deletePost(args: { postId: string; published?: boolean }) {
    const result = await this.postManager.deletePost(args.postId, args.published);
    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify(result),
        },
      ],
    };
  }

  private async getTrending(args: { platform: string; category?: string }) {
    // Mock trending topics - in production, fetch from platform APIs
    const trendingTopics = {
      twitter: ['#AI', '#Technology', '#Innovation', '#Startup', '#DigitalTransformation'],
      facebook: ['Technology News', 'Business Updates', 'Industry Insights'],
      instagram: ['#TechLife', '#Innovation', '#Startup', '#Business', '#Growth'],
      linkedin: ['Artificial Intelligence', 'Digital Transformation', 'Leadership', 'Innovation'],
    };

    const platform = args.platform.toLowerCase();
    const topics = trendingTopics[platform as keyof typeof trendingTopics] || [];

    return {
      content: [
        {
          type: 'text',
          text: JSON.stringify({
            platform: args.platform,
            category: args.category || 'general',
            trending: topics,
            generatedAt: new Date().toISOString(),
          }),
        },
      ],
    };
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('[Social MCP] Server running on stdio');
  }

  async shutdown() {
    await this.server.close();
  }
}

// Main entry point
const server = new SocialMCPServer();
server.run();
