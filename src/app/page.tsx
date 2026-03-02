"use client";

import React, { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { 
  Activity, 
  Mail, 
  DollarSign, 
  Share2, 
  CheckCircle2, 
  AlertTriangle, 
  TrendingUp, 
  TrendingDown,
  Clock,
  FileText,
  Users,
  BarChart3,
  RefreshCw,
  Bell,
  Settings,
  Menu
} from "lucide-react";

// Types
interface HealthStatus {
  component: string;
  status: "healthy" | "degraded" | "unhealthy" | "unknown";
  last_check: string;
}

interface EmailData {
  id: string;
  subject: string;
  sender: string;
  date: string;
  priority: string;
  processed: boolean;
}

interface FinancialData {
  id: string;
  type: string;
  amount: number;
  currency: string;
  description: string;
  status: string;
  date: string;
}

interface SocialPost {
  id: string;
  platforms: string[];
  content: string;
  status: string;
  publishedAt: string;
}

interface Task {
  id: string;
  description: string;
  status: string;
  priority: string;
  created_at: string;
}

// Mock data for demonstration
const mockHealthStatus: HealthStatus[] = [
  { component: "orchestrator", status: "healthy", last_check: new Date().toISOString() },
  { component: "gmail_watcher", status: "healthy", last_check: new Date().toISOString() },
  { component: "filesystem_watcher", status: "healthy", last_check: new Date().toISOString() },
  { component: "finance_watcher", status: "degraded", last_check: new Date().toISOString() },
  { component: "email-mcp", status: "healthy", last_check: new Date().toISOString() },
  { component: "social-mcp", status: "healthy", last_check: new Date().toISOString() },
];

const mockEmails: EmailData[] = [
  { id: "1", subject: "Q4 Budget Review Meeting", sender: "finance@company.com", date: "2024-02-28T10:00:00Z", priority: "high", processed: false },
  { id: "2", subject: "Project Update - Website Redesign", sender: "team@company.com", date: "2024-02-28T09:30:00Z", priority: "normal", processed: false },
  { id: "3", subject: "Invoice #2024-001 Payment Confirmation", sender: "billing@vendor.com", date: "2024-02-28T08:15:00Z", priority: "normal", processed: true },
  { id: "4", subject: "Weekly Team Standup Notes", sender: "hr@company.com", date: "2024-02-27T16:00:00Z", priority: "low", processed: true },
  { id: "5", subject: "URGENT: Server Maintenance Required", sender: "it@company.com", date: "2024-02-27T14:30:00Z", priority: "high", processed: false },
];

const mockTransactions: FinancialData[] = [
  { id: "1", type: "income", amount: 15000, currency: "USD", description: "Client Payment - ABC Corp", status: "completed", date: "2024-02-28" },
  { id: "2", type: "expense", amount: 2500, currency: "USD", description: "Software Licenses", status: "completed", date: "2024-02-27" },
  { id: "3", type: "invoice", amount: 8500, currency: "USD", description: "Consulting Services - XYZ Inc", status: "pending", date: "2024-02-26" },
  { id: "4", type: "expense", amount: 450, currency: "USD", description: "Office Supplies", status: "completed", date: "2024-02-25" },
  { id: "5", type: "income", amount: 5200, currency: "USD", description: "Product Sales", status: "completed", date: "2024-02-24" },
];

const mockPosts: SocialPost[] = [
  { id: "1", platforms: ["twitter", "linkedin"], content: "Excited to announce our Q4 results! Revenue up 25%...", status: "published", publishedAt: "2024-02-28T12:00:00Z" },
  { id: "2", platforms: ["facebook", "instagram"], content: "Behind the scenes at our team building event...", status: "published", publishedAt: "2024-02-27T15:00:00Z" },
  { id: "3", platforms: ["twitter", "linkedin", "facebook"], content: "New product launch coming soon! Stay tuned...", status: "scheduled", publishedAt: "2024-03-01T10:00:00Z" },
  { id: "4", platforms: ["linkedin"], content: "We're hiring! Join our growing team...", status: "pending_approval", publishedAt: "" },
];

const mockTasks: Task[] = [
  { id: "1", description: "Process incoming invoices", status: "completed", priority: "high", created_at: "2024-02-28T08:00:00Z" },
  { id: "2", description: "Send weekly newsletter", status: "in_progress", priority: "normal", created_at: "2024-02-28T09:00:00Z" },
  { id: "3", description: "Review pending approvals", status: "pending", priority: "high", created_at: "2024-02-28T10:00:00Z" },
  { id: "4", description: "Generate monthly report", status: "pending", priority: "normal", created_at: "2024-02-27T14:00:00Z" },
];

// Status badge component
function StatusBadge({ status }: { status: string }) {
  const variants: Record<string, "default" | "secondary" | "destructive" | "outline" | "success" | "warning"> = {
    healthy: "success",
    degraded: "warning",
    unhealthy: "destructive",
    completed: "success",
    pending: "secondary",
    in_progress: "default",
    published: "success",
    pending_approval: "warning",
    scheduled: "default",
    high: "destructive",
    normal: "default",
    low: "secondary",
  };

  return <Badge variant={variants[status] || "outline"}>{status.replace(/_/g, " ")}</Badge>;
}

// Metric card component
function MetricCard({ 
  title, 
  value, 
  change, 
  icon: Icon,
  trend 
}: { 
  title: string; 
  value: string | number; 
  change?: string; 
  icon: React.ElementType;
  trend?: "up" | "down" | "neutral";
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <Icon className="h-4 w-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {change && (
          <div className="flex items-center text-xs text-muted-foreground">
            {trend === "up" && <TrendingUp className="h-3 w-3 text-green-500 mr-1" />}
            {trend === "down" && <TrendingDown className="h-3 w-3 text-red-500 mr-1" />}
            {change}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function Dashboard() {
  const [healthStatus, setHealthStatus] = useState<HealthStatus[]>(mockHealthStatus);
  const [emails, setEmails] = useState<EmailData[]>(mockEmails);
  const [transactions, setTransactions] = useState<FinancialData[]>(mockTransactions);
  const [posts, setPosts] = useState<SocialPost[]>(mockPosts);
  const [tasks, setTasks] = useState<Task[]>(mockTasks);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());
  const [isLoading, setIsLoading] = useState(false);

  // Calculate metrics
  const healthyComponents = healthStatus.filter(h => h.status === "healthy").length;
  const totalComponents = healthStatus.length;
  const healthPercentage = Math.round((healthyComponents / totalComponents) * 100);

  const unreadEmails = emails.filter(e => !e.processed).length;
  const highPriorityEmails = emails.filter(e => e.priority === "high" && !e.processed).length;

  const totalIncome = transactions
    .filter(t => t.type === "income" && t.status === "completed")
    .reduce((sum, t) => sum + t.amount, 0);
  const totalExpenses = transactions
    .filter(t => t.type === "expense" && t.status === "completed")
    .reduce((sum, t) => sum + t.amount, 0);
  const netBalance = totalIncome - totalExpenses;

  const completedTasks = tasks.filter(t => t.status === "completed").length;
  const taskCompletionRate = Math.round((completedTasks / tasks.length) * 100);

  // Refresh data
  const refreshData = async () => {
    setIsLoading(true);
    // In production, fetch from API
    await new Promise(resolve => setTimeout(resolve, 1000));
    setLastUpdated(new Date());
    setIsLoading(false);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-14 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <Activity className="h-6 w-6 text-primary" />
            <span className="font-bold text-lg">Personal AI Employee</span>
            <Badge variant="outline" className="ml-2">Gold Tier</Badge>
          </div>
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={refreshData} disabled={isLoading}>
              <RefreshCw className={`h-4 w-4 ${isLoading ? "animate-spin" : ""}`} />
            </Button>
            <Button variant="ghost" size="icon">
              <Bell className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon">
              <Settings className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container px-4 py-6 space-y-6">
        {/* Last Updated */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-muted-foreground">
              Real-time monitoring and management of your AI employee
            </p>
          </div>
          <div className="text-sm text-muted-foreground flex items-center gap-2">
            <Clock className="h-4 w-4" />
            Last updated: {lastUpdated.toLocaleTimeString()}
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <MetricCard
            title="System Health"
            value={`${healthPercentage}%`}
            change={`${healthyComponents}/${totalComponents} healthy`}
            icon={Activity}
            trend={healthPercentage >= 80 ? "up" : "down"}
          />
          <MetricCard
            title="Unread Emails"
            value={unreadEmails}
            change={`${highPriorityEmails} high priority`}
            icon={Mail}
            trend={unreadEmails > 10 ? "down" : "up"}
          />
          <MetricCard
            title="Net Balance"
            value={`$${netBalance.toLocaleString()}`}
            change="This week"
            icon={DollarSign}
            trend={netBalance >= 0 ? "up" : "down"}
          />
          <MetricCard
            title="Task Completion"
            value={`${taskCompletionRate}%`}
            change={`${completedTasks}/${tasks.length} completed`}
            icon={CheckCircle2}
            trend={taskCompletionRate >= 80 ? "up" : "down"}
          />
        </div>

        {/* Main Tabs */}
        <Tabs defaultValue="overview" className="space-y-4">
          <TabsList className="grid w-full grid-cols-5">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="emails">Emails</TabsTrigger>
            <TabsTrigger value="finance">Finance</TabsTrigger>
            <TabsTrigger value="social">Social</TabsTrigger>
            <TabsTrigger value="tasks">Tasks</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {/* System Health */}
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Activity className="h-5 w-5" />
                    System Health
                  </CardTitle>
                  <CardDescription>Real-time status of all components</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium">Overall Health</span>
                      <span className="text-sm text-muted-foreground">{healthPercentage}%</span>
                    </div>
                    <Progress value={healthPercentage} className="h-2" />
                    <div className="grid gap-2">
                      {healthStatus.map((component) => (
                        <div key={component.component} className="flex items-center justify-between py-2 border-b last:border-0">
                          <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full ${
                              component.status === "healthy" ? "bg-green-500" :
                              component.status === "degraded" ? "bg-yellow-500" : "bg-red-500"
                            }`} />
                            <span className="text-sm">{component.component}</span>
                          </div>
                          <StatusBadge status={component.status} />
                        </div>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Quick Actions */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Quick Actions
                  </CardTitle>
                  <CardDescription>Common tasks and actions</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  <Button className="w-full justify-start" variant="outline">
                    <Mail className="h-4 w-4 mr-2" />
                    Check New Emails
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <DollarSign className="h-4 w-4 mr-2" />
                    Generate Financial Report
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Share2 className="h-4 w-4 mr-2" />
                    Create Social Post
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <BarChart3 className="h-4 w-4 mr-2" />
                    View CEO Briefing
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Users className="h-4 w-4 mr-2" />
                    Manage Approvals
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Recent Activity */}
            <Card>
              <CardHeader>
                <CardTitle>Recent Activity</CardTitle>
                <CardDescription>Latest actions and events</CardDescription>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Time</TableHead>
                      <TableHead>Component</TableHead>
                      <TableHead>Activity</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    <TableRow>
                      <TableCell className="text-muted-foreground">10:30 AM</TableCell>
                      <TableCell>Gmail Watcher</TableCell>
                      <TableCell>Processed 5 new emails</TableCell>
                      <TableCell><StatusBadge status="completed" /></TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground">10:15 AM</TableCell>
                      <TableCell>Finance Watcher</TableCell>
                      <TableCell>Detected new transaction</TableCell>
                      <TableCell><StatusBadge status="completed" /></TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground">09:45 AM</TableCell>
                      <TableCell>Social MCP</TableCell>
                      <TableCell>Published post to Twitter</TableCell>
                      <TableCell><StatusBadge status="published" /></TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="text-muted-foreground">09:30 AM</TableCell>
                      <TableCell>Orchestrator</TableCell>
                      <TableCell>Task completed: Process invoices</TableCell>
                      <TableCell><StatusBadge status="completed" /></TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Emails Tab */}
          <TabsContent value="emails" className="space-y-4">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Mail className="h-5 w-5" />
                      Email Inbox
                    </CardTitle>
                    <CardDescription>
                      {unreadEmails} unread, {highPriorityEmails} high priority
                    </CardDescription>
                  </div>
                  <Button>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Priority</TableHead>
                      <TableHead>Subject</TableHead>
                      <TableHead>Sender</TableHead>
                      <TableHead>Date</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {emails.map((email) => (
                      <TableRow key={email.id}>
                        <TableCell>
                          <Badge variant={email.priority === "high" ? "destructive" : "secondary"}>
                            {email.priority}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-medium">{email.subject}</TableCell>
                        <TableCell>{email.sender}</TableCell>
                        <TableCell className="text-muted-foreground">
                          {new Date(email.date).toLocaleDateString()}
                        </TableCell>
                        <TableCell>
                          <StatusBadge status={email.processed ? "completed" : "pending"} />
                        </TableCell>
                        <TableCell>
                          <Button variant="ghost" size="sm">View</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Finance Tab */}
          <TabsContent value="finance" className="space-y-4">
            <div className="grid gap-4 md:grid-cols-3">
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm font-medium">Total Income</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-green-600">
                    ${totalIncome.toLocaleString()}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm font-medium">Total Expenses</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-red-600">
                    ${totalExpenses.toLocaleString()}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm font-medium">Net Balance</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className={`text-2xl font-bold ${netBalance >= 0 ? "text-green-600" : "text-red-600"}`}>
                    ${netBalance.toLocaleString()}
                  </div>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Transactions
                </CardTitle>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Type</TableHead>
                      <TableHead>Description</TableHead>
                      <TableHead>Amount</TableHead>
                      <TableHead>Date</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {transactions.map((tx) => (
                      <TableRow key={tx.id}>
                        <TableCell>
                          <Badge variant={tx.type === "income" ? "success" : tx.type === "expense" ? "destructive" : "default"}>
                            {tx.type}
                          </Badge>
                        </TableCell>
                        <TableCell>{tx.description}</TableCell>
                        <TableCell className="font-medium">
                          ${tx.amount.toLocaleString()} {tx.currency}
                        </TableCell>
                        <TableCell className="text-muted-foreground">{tx.date}</TableCell>
                        <TableCell>
                          <StatusBadge status={tx.status} />
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Social Tab */}
          <TabsContent value="social" className="space-y-4">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Share2 className="h-5 w-5" />
                      Social Media Posts
                    </CardTitle>
                    <CardDescription>
                      Manage and schedule social media content
                    </CardDescription>
                  </div>
                  <Button>Create Post</Button>
                </div>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Platforms</TableHead>
                      <TableHead>Content</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Published</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {posts.map((post) => (
                      <TableRow key={post.id}>
                        <TableCell>
                          <div className="flex gap-1">
                            {post.platforms.map((platform) => (
                              <Badge key={platform} variant="outline" className="text-xs">
                                {platform}
                              </Badge>
                            ))}
                          </div>
                        </TableCell>
                        <TableCell className="max-w-md truncate">
                          {post.content}
                        </TableCell>
                        <TableCell>
                          <StatusBadge status={post.status} />
                        </TableCell>
                        <TableCell className="text-muted-foreground">
                          {post.publishedAt ? new Date(post.publishedAt).toLocaleDateString() : "-"}
                        </TableCell>
                        <TableCell>
                          <div className="flex gap-2">
                            <Button variant="ghost" size="sm">Edit</Button>
                            {post.status === "pending_approval" && (
                              <>
                                <Button variant="default" size="sm">Approve</Button>
                                <Button variant="destructive" size="sm">Reject</Button>
                              </>
                            )}
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Tasks Tab */}
          <TabsContent value="tasks" className="space-y-4">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <CheckCircle2 className="h-5 w-5" />
                      Task Management
                    </CardTitle>
                    <CardDescription>
                      {completedTasks}/{tasks.length} tasks completed ({taskCompletionRate}%)
                    </CardDescription>
                  </div>
                  <Progress value={taskCompletionRate} className="w-32 h-2" />
                </div>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Priority</TableHead>
                      <TableHead>Description</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Created</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {tasks.map((task) => (
                      <TableRow key={task.id}>
                        <TableCell>
                          <Badge variant={task.priority === "high" ? "destructive" : task.priority === "normal" ? "default" : "secondary"}>
                            {task.priority}
                          </Badge>
                        </TableCell>
                        <TableCell>{task.description}</TableCell>
                        <TableCell>
                          <StatusBadge status={task.status} />
                        </TableCell>
                        <TableCell className="text-muted-foreground">
                          {new Date(task.created_at).toLocaleDateString()}
                        </TableCell>
                        <TableCell>
                          <Button variant="ghost" size="sm">View</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
