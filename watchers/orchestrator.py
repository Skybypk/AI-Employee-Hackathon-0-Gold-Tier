"""
Orchestrator.py - Master Process Manager for Personal AI Employee
Gold Tier Implementation

Manages all watchers, MCP servers, and background processes.
Implements the Ralph Wiggum loop pattern for autonomous multi-step task completion.
"""

import os
import sys
import json
import time
import signal
import logging
import asyncio
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent.parent / 'vault' / 'Logs' / 'orchestrator.log')
    ]
)
logger = logging.getLogger('orchestrator')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
PLANS_PATH = VAULT_BASE / 'Plans'
DONE_PATH = VAULT_BASE / 'Done'
LOGS_PATH = VAULT_BASE / 'Logs'
PENDING_APPROVAL_PATH = VAULT_BASE / 'Pending_Approval'
APPROVED_PATH = VAULT_BASE / 'Approved'

# Ensure directories exist
for path in [VAULT_BASE, NEEDS_ACTION_PATH, PLANS_PATH, DONE_PATH, LOGS_PATH, PENDING_APPROVAL_PATH, APPROVED_PATH]:
    path.mkdir(parents=True, exist_ok=True)


@dataclass
class ProcessInfo:
    """Information about a managed process"""
    name: str
    pid: Optional[int]
    status: str  # 'running', 'stopped', 'crashed', 'starting'
    started_at: Optional[str]
    last_check: Optional[str]
    restart_count: int
    command: List[str]
    error: Optional[str] = None


@dataclass
class Task:
    """Represents a task in the Ralph Wiggum loop"""
    id: str
    description: str
    status: str  # 'pending', 'in_progress', 'completed', 'failed', 'blocked'
    priority: str  # 'low', 'normal', 'high', 'critical'
    created_at: str
    updated_at: str
    steps: List[Dict]
    current_step: int
    result: Optional[Any]
    error: Optional[str]
    retry_count: int
    max_retries: int


class RalphWiggumLoop:
    """
    Ralph Wiggum Loop Pattern Implementation
    
    This pattern enables autonomous multi-step task completion by:
    1. Breaking down complex tasks into simple steps
    2. Executing steps sequentially with error handling
    3. Automatically retrying failed steps
    4. Escalating blocked tasks for human intervention
    5. Learning from completed tasks for future optimization
    """
    
    def __init__(self, orchestrator: 'Orchestrator'):
        self.orchestrator = orchestrator
        self.tasks: Dict[str, Task] = {}
        self.task_queue: List[str] = []
        self.max_concurrent_tasks = int(os.getenv('MAX_CONCURRENT_TASKS', '3'))
        self.default_max_retries = int(os.getenv('TASK_MAX_RETRIES', '3'))
        self.step_delay = float(os.getenv('STEP_DELAY', '1.0'))
        
    def create_task(self, description: str, steps: List[Dict], priority: str = 'normal') -> str:
        """Create a new task in the loop"""
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(description)}"
        
        task = Task(
            id=task_id,
            description=description,
            status='pending',
            priority=priority,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            steps=steps,
            current_step=0,
            result=None,
            error=None,
            retry_count=0,
            max_retries=self.default_max_retries
        )
        
        self.tasks[task_id] = task
        self.task_queue.append(task_id)
        
        # Save task to vault
        self._save_task(task)
        
        logger.info(f"Created task: {task_id} - {description}")
        return task_id
    
    def _save_task(self, task: Task):
        """Save task to vault"""
        try:
            filepath = PLANS_PATH / f"{task.id}.json"
            with open(filepath, 'w') as f:
                json.dump(asdict(task), f, indent=2)
        except Exception as e:
            logger.error(f"Error saving task: {e}")
    
    def _update_task(self, task: Task):
        """Update task in vault"""
        task.updated_at = datetime.now().isoformat()
        self._save_task(task)
    
    async def process_task(self, task_id: str) -> bool:
        """Process a single task through all its steps"""
        task = self.tasks.get(task_id)
        if not task:
            logger.error(f"Task not found: {task_id}")
            return False
        
        task.status = 'in_progress'
        self._update_task(task)
        
        logger.info(f"Processing task: {task.description}")
        
        while task.current_step < len(task.steps):
            step = task.steps[task.current_step]
            
            try:
                logger.info(f"Executing step {task.current_step + 1}/{len(task.steps)}: {step.get('action', 'unknown')}")
                
                # Execute the step
                result = await self._execute_step(step, task)
                
                # Store step result
                if 'results' not in task.__dict__ or task.__dict__.get('results') is None:
                    task.__dict__['results'] = []
                task.__dict__['results'].append({
                    'step': task.current_step,
                    'action': step.get('action'),
                    'result': result,
                    'success': True
                })
                
                task.current_step += 1
                task.retry_count = 0  # Reset retry count on success
                self._update_task(task)
                
                # Delay between steps
                await asyncio.sleep(self.step_delay)
                
            except Exception as e:
                logger.error(f"Step failed: {e}")
                
                task.error = str(e)
                task.retry_count += 1
                
                if task.retry_count >= task.max_retries:
                    task.status = 'failed'
                    task.__dict__['error'] = f"Max retries exceeded at step {task.current_step}: {e}"
                    self._update_task(task)
                    
                    # Move to needs action for human intervention
                    self._escalate_task(task)
                    return False
                else:
                    # Retry the step
                    logger.info(f"Retrying step {task.current_step + 1} (attempt {task.retry_count}/{task.max_retries})")
                    await asyncio.sleep(self.step_delay * task.retry_count)  # Exponential backoff
                    continue
        
        # Task completed successfully
        task.status = 'completed'
        task.result = task.__dict__.get('results', [])
        self._update_task(task)
        
        # Move to done
        self._complete_task(task)
        
        logger.info(f"Task completed: {task.description}")
        return True
    
    async def _execute_step(self, step: Dict, task: Task) -> Any:
        """Execute a single step based on its action type"""
        action = step.get('action', '')
        params = step.get('params', {})
        
        # Get the appropriate handler
        handler = self._get_handler(action)
        
        if not handler:
            raise ValueError(f"Unknown action: {action}")
        
        return await handler(params, task)
    
    def _get_handler(self, action: str) -> Optional[Callable]:
        """Get the handler function for an action type"""
        handlers = {
            'read_file': self._handle_read_file,
            'write_file': self._handle_write_file,
            'move_file': self._handle_move_file,
            'send_email': self._handle_send_email,
            'create_social_post': self._handle_social_post,
            'execute_command': self._handle_execute_command,
            'api_call': self._handle_api_call,
            'wait': self._handle_wait,
            'condition': self._handle_condition,
            'loop': self._handle_loop,
        }
        return handlers.get(action)
    
    async def _handle_read_file(self, params: Dict, task: Task) -> Any:
        """Read a file"""
        filepath = Path(params.get('path', ''))
        if not filepath.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        with open(filepath, 'r') as f:
            return f.read()
    
    async def _handle_write_file(self, params: Dict, task: Task) -> Any:
        """Write to a file"""
        filepath = Path(params.get('path', ''))
        content = params.get('content', '')
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w') as f:
            f.write(content)
        
        return {'written': True, 'path': str(filepath)}
    
    async def _handle_move_file(self, params: Dict, task: Task) -> Any:
        """Move a file from source to destination"""
        src = Path(params.get('src', ''))
        dst = Path(params.get('dst', ''))
        
        if not src.exists():
            raise FileNotFoundError(f"Source not found: {src}")
        
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
        
        return {'moved': True, 'from': str(src), 'to': str(dst)}
    
    async def _handle_send_email(self, params: Dict, task: Task) -> Any:
        """Send an email (via MCP or direct)"""
        # Save to pending approval for now
        email_data = {
            'type': 'outgoing_email',
            'to': params.get('to', []),
            'subject': params.get('subject', ''),
            'body': params.get('body', ''),
            'task_id': task.id,
            'created_at': datetime.now().isoformat(),
        }
        
        filepath = PENDING_APPROVAL_PATH / f"email_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filepath, 'w') as f:
            json.dump(email_data, f, indent=2)
        
        return {'queued': True, 'path': str(filepath)}
    
    async def _handle_social_post(self, params: Dict, task: Task) -> Any:
        """Create a social media post"""
        post_data = {
            'type': 'social_post',
            'platforms': params.get('platforms', []),
            'content': params.get('content', ''),
            'media': params.get('media', []),
            'task_id': task.id,
            'created_at': datetime.now().isoformat(),
        }
        
        filepath = PENDING_APPROVAL_PATH / f"social_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filepath, 'w') as f:
            json.dump(post_data, f, indent=2)
        
        return {'queued': True, 'path': str(filepath)}
    
    async def _handle_execute_command(self, params: Dict, task: Task) -> Any:
        """Execute a shell command"""
        command = params.get('command', '')
        timeout = params.get('timeout', 30)
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
        except subprocess.TimeoutExpired:
            raise TimeoutError(f"Command timed out after {timeout}s")
    
    async def _handle_api_call(self, params: Dict, task: Task) -> Any:
        """Make an API call"""
        import aiohttp
        
        url = params.get('url', '')
        method = params.get('method', 'GET')
        headers = params.get('headers', {})
        body = params.get('body')
        
        async with aiohttp.ClientSession() as session:
            async with session.request(method, url, headers=headers, json=body) as response:
                return {
                    'status': response.status,
                    'data': await response.json() if response.content_type == 'application/json' else await response.text()
                }
    
    async def _handle_wait(self, params: Dict, task: Task) -> Any:
        """Wait for a specified duration"""
        seconds = params.get('seconds', 1)
        await asyncio.sleep(seconds)
        return {'waited': seconds}
    
    async def _handle_condition(self, params: Dict, task: Task) -> Any:
        """Evaluate a condition"""
        # Simple condition evaluation
        condition = params.get('condition', '')
        # This would need a proper expression evaluator in production
        return {'result': bool(condition)}
    
    async def _handle_loop(self, params: Dict, task: Task) -> Any:
        """Execute a loop of steps"""
        iterations = params.get('iterations', 1)
        steps = params.get('steps', [])
        results = []
        
        for i in range(iterations):
            for step in steps:
                result = await self._execute_step(step, task)
                results.append(result)
        
        return {'iterations': iterations, 'results': results}
    
    def _escalate_task(self, task: Task):
        """Escalate a failed task for human intervention"""
        escalation = {
            'task': asdict(task),
            'escalated_at': datetime.now().isoformat(),
            'reason': 'max_retries_exceeded'
        }
        
        filepath = NEEDS_ACTION_PATH / f"escalated_{task.id}.json"
        with open(filepath, 'w') as f:
            json.dump(escalation, f, indent=2)
        
        logger.warning(f"Task escalated for human intervention: {task.id}")
    
    def _complete_task(self, task: Task):
        """Move completed task to done"""
        # Copy to done folder
        src = PLANS_PATH / f"{task.id}.json"
        dst = DONE_PATH / f"{task.id}.json"
        
        if src.exists():
            with open(src, 'r') as f:
                content = f.read()
            with open(dst, 'w') as f:
                f.write(content)
    
    async def run_loop(self):
        """Run the main processing loop"""
        logger.info("Starting Ralph Wiggum Loop")
        
        while True:
            try:
                # Process tasks from queue
                if self.task_queue:
                    task_id = self.task_queue.pop(0)
                    await self.process_task(task_id)
                else:
                    # No tasks, wait
                    await asyncio.sleep(1)
                    
            except KeyboardInterrupt:
                logger.info("Ralph Wiggum Loop stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in loop: {e}")
                await asyncio.sleep(1)


class Orchestrator:
    """Master Process Manager for Personal AI Employee"""
    
    def __init__(self):
        self.processes: Dict[str, ProcessInfo] = {}
        self.running = False
        self.ralph_loop = RalphWiggumLoop(self)
        self.executor = ThreadPoolExecutor(max_workers=10)
        
        # Watcher configurations
        self.watchers = {
            'gmail_watcher': {
                'command': [sys.executable, str(Path(__file__).parent / 'watchers' / 'gmail_watcher.py')],
                'enabled': os.getenv('ENABLE_GMAIL_WATCHER', 'true').lower() == 'true',
                'restart_delay': 5,
            },
            'whatsapp_watcher': {
                'command': [sys.executable, str(Path(__file__).parent / 'watchers' / 'whatsapp_watcher.py')],
                'enabled': os.getenv('ENABLE_WHATSAPP_WATCHER', 'false').lower() == 'true',
                'restart_delay': 5,
            },
            'filesystem_watcher': {
                'command': [sys.executable, str(Path(__file__).parent / 'watchers' / 'filesystem_watcher.py')],
                'enabled': os.getenv('ENABLE_FILESYSTEM_WATCHER', 'true').lower() == 'true',
                'restart_delay': 5,
            },
            'finance_watcher': {
                'command': [sys.executable, str(Path(__file__).parent / 'watchers' / 'finance_watcher.py')],
                'enabled': os.getenv('ENABLE_FINANCE_WATCHER', 'true').lower() == 'true',
                'restart_delay': 5,
            },
        }
        
        # MCP server configurations
        self.mcp_servers = {
            'email-mcp': {
                'command': ['node', str(Path(__file__).parent / 'mcp-servers' / 'email-mcp' / 'index.js')],
                'enabled': os.getenv('ENABLE_EMAIL_MCP', 'true').lower() == 'true',
            },
            'browser-mcp': {
                'command': ['node', str(Path(__file__).parent / 'mcp-servers' / 'browser-mcp' / 'index.js')],
                'enabled': os.getenv('ENABLE_BROWSER_MCP', 'true').lower() == 'true',
            },
            'social-mcp': {
                'command': ['node', str(Path(__file__).parent / 'mcp-servers' / 'social-mcp' / 'index.js')],
                'enabled': os.getenv('ENABLE_SOCIAL_MCP', 'true').lower() == 'true',
            },
            'odoo-mcp': {
                'command': ['node', str(Path(__file__).parent / 'mcp-servers' / 'odoo-mcp' / 'index.js')],
                'enabled': os.getenv('ENABLE_ODOO_MCP', 'false').lower() == 'true',
            },
        }
        
        self.process_handles: Dict[str, subprocess.Popen] = {}
        
    def _log_activity(self, activity: str, details: Dict):
        """Log orchestrator activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'component': 'orchestrator',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"orchestrator_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    def start_process(self, name: str, command: List[str]) -> bool:
        """Start a managed process"""
        try:
            # Check if already running
            if name in self.process_handles and self.process_handles[name].poll() is None:
                logger.info(f"Process {name} is already running")
                return True
            
            # Start the process
            handle = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(Path(__file__).parent.parent)
            )
            
            self.process_handles[name] = handle
            
            self.processes[name] = ProcessInfo(
                name=name,
                pid=handle.pid,
                status='running',
                started_at=datetime.now().isoformat(),
                last_check=datetime.now().isoformat(),
                restart_count=0,
                command=command
            )
            
            logger.info(f"Started process: {name} (PID: {handle.pid})")
            self._log_activity('process_started', {'name': name, 'pid': handle.pid})
            
            return True
            
        except Exception as e:
            logger.error(f"Error starting process {name}: {e}")
            self._log_activity('process_start_error', {'name': name, 'error': str(e)})
            
            if name in self.processes:
                self.processes[name].status = 'crashed'
                self.processes[name].error = str(e)
            
            return False
    
    def stop_process(self, name: str) -> bool:
        """Stop a managed process"""
        try:
            if name not in self.process_handles:
                logger.warning(f"Process {name} not found")
                return False
            
            handle = self.process_handles[name]
            
            if handle.poll() is None:
                handle.terminate()
                try:
                    handle.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    handle.kill()
            
            del self.process_handles[name]
            
            if name in self.processes:
                self.processes[name].status = 'stopped'
            
            logger.info(f"Stopped process: {name}")
            self._log_activity('process_stopped', {'name': name})
            
            return True
            
        except Exception as e:
            logger.error(f"Error stopping process {name}: {e}")
            return False
    
    def restart_process(self, name: str) -> bool:
        """Restart a managed process"""
        try:
            self.stop_process(name)
            time.sleep(1)
            
            if name in self.processes:
                self.processes[name].restart_count += 1
            
            return self.start_process(
                name,
                self.processes[name].command if name in self.processes else []
            )
            
        except Exception as e:
            logger.error(f"Error restarting process {name}: {e}")
            return False
    
    def check_process_health(self, name: str) -> str:
        """Check health of a process"""
        if name not in self.process_handles:
            return 'not_running'
        
        handle = self.process_handles[name]
        
        if handle.poll() is None:
            return 'healthy'
        else:
            return 'crashed'
    
    def start_all_watchers(self):
        """Start all enabled watchers"""
        for name, config in self.watchers.items():
            if config['enabled']:
                self.start_process(name, config['command'])
            else:
                logger.info(f"Watcher {name} is disabled")
    
    def start_all_mcp_servers(self):
        """Start all enabled MCP servers"""
        for name, config in self.mcp_servers.items():
            if config['enabled']:
                self.start_process(name, config['command'])
            else:
                logger.info(f"MCP server {name} is disabled")
    
    def stop_all(self):
        """Stop all managed processes"""
        logger.info("Stopping all processes...")
        
        for name in list(self.process_handles.keys()):
            self.stop_process(name)
        
        self.executor.shutdown(wait=False)
        self.running = False
        
        logger.info("All processes stopped")
    
    def process_vault_items(self):
        """Process items in the vault that need action"""
        try:
            # Process pending approvals
            for item_file in PENDING_APPROVAL_PATH.glob('*.json'):
                try:
                    with open(item_file, 'r') as f:
                        item = json.load(f)
                    
                    # Auto-approve based on rules (configurable)
                    auto_approve = os.getenv('AUTO_APPROVE_LOW_PRIORITY', 'false').lower() == 'true'
                    
                    if auto_approve and item.get('priority') == 'low':
                        # Move to approved
                        dst = APPROVED_PATH / item_file.name
                        item_file.rename(dst)
                        logger.info(f"Auto-approved: {item_file.name}")
                    
                except Exception as e:
                    logger.error(f"Error processing vault item: {e}")
                    
        except Exception as e:
            logger.error(f"Error processing vault: {e}")
    
    async def run_async(self):
        """Run the orchestrator async loop"""
        self.running = True
        logger.info("Starting Orchestrator...")
        
        # Start all enabled processes
        self.start_all_watchers()
        self.start_all_mcp_servers()
        
        # Health check interval
        health_check_interval = int(os.getenv('HEALTH_CHECK_INTERVAL', '30'))
        vault_process_interval = int(os.getenv('VAULT_PROCESS_INTERVAL', '10'))
        
        last_health_check = time.time()
        last_vault_process = time.time()
        
        try:
            while self.running:
                current_time = time.time()
                
                # Health check
                if current_time - last_health_check >= health_check_interval:
                    self._health_check()
                    last_health_check = current_time
                
                # Process vault
                if current_time - last_vault_process >= vault_process_interval:
                    self.process_vault_items()
                    last_vault_process = current_time
                
                # Process Ralph Wiggum tasks
                if self.ralph_loop.task_queue:
                    task_id = self.ralph_loop.task_queue[0]
                    asyncio.create_task(self.ralph_loop.process_task(task_id))
                
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Orchestrator stopped by user")
        finally:
            self.stop_all()
    
    def _health_check(self):
        """Perform health check on all processes"""
        for name in list(self.process_handles.keys()):
            health = self.check_process_health(name)
            
            if health == 'crashed':
                logger.warning(f"Process {name} crashed, attempting restart...")
                self._log_activity('process_crashed', {'name': name})
                
                # Restart with delay
                config = self.watchers.get(name) or self.mcp_servers.get(name)
                if config:
                    time.sleep(config.get('restart_delay', 5))
                    self.restart_process(name)
            
            # Update last check time
            if name in self.processes:
                self.processes[name].last_check = datetime.now().isoformat()
    
    def get_status(self) -> Dict:
        """Get orchestrator status"""
        return {
            'running': self.running,
            'processes': {
                name: asdict(info) if isinstance(info, ProcessInfo) else info
                for name, info in self.processes.items()
            },
            'watchers': {
                name: {**config, 'running': name in self.process_handles}
                for name, config in self.watchers.items()
            },
            'mcp_servers': {
                name: {**config, 'running': name in self.process_handles}
                for name, config in self.mcp_servers.items()
            },
            'ralph_loop_tasks': len(self.ralph_loop.tasks),
            'timestamp': datetime.now().isoformat()
        }
    
    def create_task(self, description: str, steps: List[Dict], priority: str = 'normal') -> str:
        """Create a new task in the Ralph Wiggum loop"""
        return self.ralph_loop.create_task(description, steps, priority)


def main():
    """Main entry point"""
    orchestrator = Orchestrator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--status':
            print(json.dumps(orchestrator.get_status(), indent=2))
            return
        elif sys.argv[1] == '--task':
            # Create a test task
            task_id = orchestrator.create_task(
                description="Test task",
                steps=[
                    {'action': 'write_file', 'params': {'path': 'vault/Logs/test.txt', 'content': 'Hello'}},
                    {'action': 'wait', 'params': {'seconds': 1}},
                    {'action': 'read_file', 'params': {'path': 'vault/Logs/test.txt'}},
                ],
                priority='normal'
            )
            print(f"Created task: {task_id}")
            return
    
    # Run async
    try:
        asyncio.run(orchestrator.run_async())
    except KeyboardInterrupt:
        logger.info("Orchestrator shutdown complete")


if __name__ == '__main__':
    main()
