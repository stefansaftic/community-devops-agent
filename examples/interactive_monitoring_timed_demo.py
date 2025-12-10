#!/usr/bin/env python3
"""
Timed Interactive Agent Monitoring Demo

This example demonstrates monitoring with timed intervention messages:
1. Full JSON parsing of all record types
2. Rich formatted output with all details
3. Configurable verbosity levels
4. Support for all record types (message, activity, observation, etc.)
5. Timed intervention messages at specific intervals

The script shows EVERYTHING - all records, parsed JSON, metadata, etc.
"""

import devopsagent_api
import boto3
from botocore.exceptions import ClientError, WaiterError
import time
from datetime import datetime
import os
import json
from typing import Dict, List, Any, Optional, Tuple
from config import get_config


class TimedAgentMonitor:
    """Monitor an active agent investigation with timed intervention messages."""

    def __init__(self, client, agent_space_id, user_id='interactive-user',
                 show_json=False, show_thinking=True, verbose=True):
        self.client = client
        self.agent_space_id = agent_space_id
        self.user_id = user_id
        self.seen_record_ids = set()
        self.record_count = 0
        self.message_count = 0
        self.interventions_sent = set()  # Track which interventions have been sent

        # Display options
        self.show_json = show_json
        self.show_thinking = show_thinking
        self.verbose = verbose

        # Record type emojis
        self.type_emojis = {
            'message': '💬',
            'activity': '⚙️',
            'observation': '👁️',
            'symptom': '⚠️',
            'finding': '🔍',
            'plan': '📋',
            'investigation_summary': '📊'
        }

    def create_task(self, title, description):
        """Create a new investigation task."""
        print("\n" + "="*80)
        print("CREATING INVESTIGATION TASK")
        print("="*80)

        try:
            response = self.client.create_task(
                agentSpaceId=self.agent_space_id,
                title=title,
                description=description,
                taskType='INVESTIGATION',
                priority='HIGH'
            )

            task = response['task']
            task_id = task['taskId']

            print(f"✓ Task created successfully!")
            print(f"  Task ID: {task_id}")
            print(f"  Title: {title}")
            print(f"  Status: {task['status']}")
            print(f"  Priority: {task['priority']}")

            return task_id

        except ClientError as e:
            print(f"✗ Error creating task: {e}")
            return None

    def wait_for_task_start(self, task_id, timeout=60):
        """Wait for task to start using waiter."""
        print(f"\n{'─'*80}")
        print("WAITING FOR AGENT TO START")
        print(f"{'─'*80}")

        try:
            waiter = self.client.get_waiter('task_started')

            print(f"⏳ Waiting for task to start (timeout: {timeout}s)...")

            waiter.wait(
                agentSpaceId=self.agent_space_id,
                taskId=task_id,
                WaiterConfig={
                    'Delay': 2,
                    'MaxAttempts': timeout // 2
                }
            )

            print(f"✓ Agent has started working on the task!")
            return True

        except WaiterError as e:
            print(f"✗ Timeout waiting for task to start: {e}")
            return False
        except ClientError as e:
            print(f"✗ Error: {e}")
            return False

    def get_execution_id_from_chat(self, task_id):
        """Get the execution ID by sending a chat message to the task."""
        try:
            print(f"  Getting execution ID by sending initial chat message to task {task_id}")

            # Send an initial chat message to create/get the chat execution
            # Note: executionId is not required for the first message
            response = self.client.send_chat_message(
                agentSpaceId=self.agent_space_id,
                taskId=task_id,
                userId=self.user_id
            )

            # Extract execution ID from response (should be at top level)
            execution_id = response.get('executionId')
            if execution_id:
                print(f"  ✓ Got execution ID from chat response: {execution_id}")
                return execution_id

            # Fallback: check if it's in the messages
            messages = response.get('messages', [])
            print(f"  ⚠️ No executionId at top level, checking messages: {messages}")

            print(f"  ✗ No execution ID found in chat response")
            print(f"    Full response: {response}")
            return None

        except ClientError as e:
            print(f"✗ Error sending initial chat message: {e}")
            return None

    def send_message(self, task_id, execution_id, message, intervention_id=None):
        """Send a chat message to the agent."""
        try:
            # Debug: show the request parameters
            print(f"\n🔍 DEBUG - SendChatMessage Request:")
            print(f"   agentSpaceId: {self.agent_space_id}")
            print(f"   taskId: {task_id}")
            print(f"   executionId: {execution_id}")
            print(f"   content: {message}")
            print(f"   userId: {self.user_id}")
            print()

            response = self.client.send_chat_message(
                agentSpaceId=self.agent_space_id,
                taskId=task_id,
                executionId=execution_id,
                content=message,
                userId=self.user_id
            )

            intervention_label = f" (#{intervention_id + 1})" if intervention_id is not None else ""
            print(f"\n{'┌'+'─'*78+'┐'}")
            print(f"│ 💬 TIMED USER INTERVENTION{intervention_label}{' '*(58-len(intervention_label))}│")
            print(f"│{' '*78}│")
            print(f"│ Message: {message[:64]:<64}│")
            if len(message) > 64:
                print(f"│          {message[64:]:<64}│")
            print(f"│ Message ID: {response['messages'][0]['messageId']:<59}│")
            print(f"└{'─'*78}┘\n")

            if intervention_id is not None:
                self.interventions_sent.add(intervention_id)
            return True

        except ClientError as e:
            print(f"\n✗ Error sending message: {e}\n")
            return False

    def fetch_new_records(self, execution_id):
        """Fetch new journal records (all types)."""
        try:
            response = self.client.get_journal_records(
                agentSpaceId=self.agent_space_id,
                executionId=execution_id,
                order='ASC',
                limit=100
            )

            records = response.get('records', [])

            # Filter out records we've already seen
            new_records = [
                r for r in records
                if r['recordId'] not in self.seen_record_ids
            ]

            # Mark as seen
            for record in new_records:
                self.seen_record_ids.add(record['recordId'])

            return new_records

        except ClientError as e:
            # Silently handle errors during polling
            return []

    def parse_message_content(self, content_str: str) -> Optional[Dict]:
        """Parse JSON message content."""
        try:
            return json.loads(content_str)
        except (json.JSONDecodeError, TypeError):
            return None

    def extract_text_from_content(self, content_data: Dict) -> List[str]:
        """Extract readable text from parsed message content."""
        texts = []

        if not isinstance(content_data, dict):
            return texts

        # Extract from content array
        content_array = content_data.get('content', [])
        if isinstance(content_array, list):
            for item in content_array:
                if isinstance(item, dict):
                    # Text content
                    if 'text' in item:
                        texts.append(('text', item['text']))

                    # Thinking content
                    if 'thinking' in item and self.show_thinking:
                        texts.append(('thinking', item['thinking']))

                    # Tool use
                    if 'toolUse' in item:
                        tool_use = item['toolUse']
                        tool_name = tool_use.get('name', 'unknown')
                        texts.append(('tool_use', f"Tool: {tool_name}"))

                    # Tool result
                    if 'toolResult' in item:
                        tool_result = item['toolResult']
                        tool_id = tool_result.get('toolUseId', 'unknown')
                        texts.append(('tool_result', f"Tool Result: {tool_id}"))

        return texts

    def format_timestamp(self, timestamp: str) -> str:
        """Format timestamp for display."""
        if not timestamp or timestamp == 'N/A':
            return 'N/A'

        try:
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            return dt.strftime('%H:%M:%S')
        except:
            return timestamp

    def display_record(self, record: Dict):
        """Display a journal record with full parsing."""
        self.record_count += 1

        record_id = record.get('recordId', 'unknown')
        record_type = record.get('recordType', 'unknown')
        timestamp = self.format_timestamp(record.get('timestamp', 'N/A'))
        content = record.get('content', '')

        emoji = self.type_emojis.get(record_type, '📄')

        # Header
        print(f"\n{'┌'+'─'*78+'┐'}")
        print(f"│ {emoji} RECORD #{self.record_count} - {record_type.upper():<60} │")
        print(f"│ Time: {timestamp:<71} │")
        print(f"│ ID: {record_id[:72]:<72} │")
        print(f"├{'─'*78}┤")

        # Parse content if it's a message
        if record_type == 'message':
            self.message_count += 1
            parsed = self.parse_message_content(content)

            if parsed:
                # Show role
                role = parsed.get('role', 'unknown')
                print(f"│ Role: {role:<72} │")

                # Extract and display text content
                texts = self.extract_text_from_content(parsed)

                if texts:
                    print(f"├{'─'*78}┤")
                    for content_type, text in texts:
                        # Format content type
                        type_label = content_type.replace('_', ' ').title()
                        print(f"│ [{type_label}]:{' '*(70-len(type_label))} │")

                        # Word wrap text
                        words = text.split()
                        line = ""
                        for word in words:
                            if len(line) + len(word) + 1 <= 74:
                                line += (word + " ")
                            else:
                                print(f"│ {line:<76} │")
                                line = word + " "
                        if line:
                            print(f"│ {line:<76} │")

                # Show raw JSON if requested
                if self.show_json:
                    print(f"├{'─'*78}┤")
                    print(f"│ [Raw JSON]:{' '*66} │")
                    json_str = json.dumps(parsed, indent=2)
                    for line in json_str.split('\n')[:10]:  # Limit to 10 lines
                        print(f"│ {line[:76]:<76} │")
                    if len(json_str.split('\n')) > 10:
                        print(f"│ ... (truncated){' '*62} │")
            else:
                # Show raw content if not parseable
                print(f"│ Content: {content[:68]:<68} │")
                if len(content) > 68:
                    print(f"│ ... (truncated){' '*62} │")
        else:
            # Non-message records
            print(f"│ Content: {content[:68]:<68} │")
            if len(content) > 68:
                remaining = content[68:]
                while remaining:
                    chunk = remaining[:76]
                    print(f"│ {chunk:<76} │")
                    remaining = remaining[76:]

        print(f"└{'─'*78}┘")

    def check_task_status(self, task_id):
        """Check if task is completed."""
        try:
            response = self.client.get_task(
                agentSpaceId=self.agent_space_id,
                taskId=task_id
            )

            task = response['task']
            status = task['status']

            return status in ['COMPLETED', 'FAILED', 'CANCELED', 'CANCELLED']

        except ClientError:
            return False

    def monitor_task(self, task_id, execution_id, timed_interventions: List[Tuple[float, str]],
                     poll_interval=2, max_duration=300):
        """Monitor task execution with timed intervention messages."""
        print(f"\n{'='*80}")
        print("MONITORING AGENT ACTIVITY (TIMED INTERVENTIONS)")
        print(f"{'='*80}")
        print(f"📊 Configuration:")
        print(f"   • Poll interval: {poll_interval}s")
        print(f"   • Max duration: {max_duration}s")
        print(f"   • Timed interventions: {len(timed_interventions)}")
        for i, (delay, msg) in enumerate(timed_interventions, 1):
            print(f"     {i}. After {delay}s: '{msg[:50]}{'...' if len(msg) > 50 else ''}'")
        print(f"   • Show JSON: {self.show_json}")
        print(f"   • Show thinking: {self.show_thinking}")
        print(f"   • Verbose: {self.verbose}")
        print(f"{'─'*80}")

        start_time = time.time()

        while True:
            # Check if we've exceeded max duration
            elapsed = time.time() - start_time
            if elapsed > max_duration:
                print(f"\n⏱️  Max duration ({max_duration}s) reached. Stopping monitor.")
                break

            # Send timed intervention messages (only once per intervention)
            for intervention_id, (delay_seconds, message) in enumerate(timed_interventions):
                if (elapsed >= delay_seconds and
                    intervention_id not in self.interventions_sent):
                    self.send_message(task_id, execution_id, message, intervention_id)
                    self.interventions_sent.add(intervention_id)

            # Fetch new records
            new_records = self.fetch_new_records(execution_id)

            # Display new records
            for record in new_records:
                self.display_record(record)

            # Check if task is completed (but don't exit - continue for timed interventions)
            task_completed = self.check_task_status(task_id)
            if task_completed and not hasattr(self, '_task_completion_logged'):
                print(f"\n{'─'*80}")
                print("✅ TASK COMPLETED")
                print(f"{'─'*80}")
                self._task_completion_logged = True

            # Wait before next poll
            time.sleep(poll_interval)

        # Final summary
        duration = time.time() - start_time
        interventions_completed = len(self.interventions_sent)
        print(f"\n{'='*80}")
        print("MONITORING SUMMARY")
        print(f"{'='*80}")
        print(f"📊 Statistics:")
        print(f"   • Total records: {self.record_count}")
        print(f"   • Message records: {self.message_count}")
        print(f"   • Interventions sent: {interventions_completed}/{len(timed_interventions)}")
        print(f"   • Duration: {duration:.1f}s")
        print(f"{'='*80}\n")


def main():
    """Run the timed interactive monitoring demo."""

    # Get configuration
    config = get_config()
    config.print_configuration()

    # Configuration - can be overridden with environment variables
    agent_space_id = config.agent_space_id or os.getenv('AGENT_SPACE_ID')
    user_id = config.user_id
    region = config.region
    create_new_investigation = os.getenv('CREATE_NEW_INVESTIGATION', 'false').lower() == 'true'

    # Timed interventions: (delay_seconds, message)
    timed_interventions = [
        (2.0, "Please investigate the high memory usage issue on our production servers"),
        (6.0, "The issue started around 3 PM today and affects multiple EC2 instances in us-east-1"),
        (10.0, "Customers are reporting slow response times, please prioritize this investigation")
    ]

    # Monitoring configuration
    poll_interval = 1  # Poll every 1 second
    max_duration = 15  # Stop after 10 seconds for demo

    # Display options
    show_json = os.getenv('SHOW_JSON', 'false').lower() == 'true'
    show_thinking = os.getenv('SHOW_THINKING', 'true').lower() == 'true'
    verbose = os.getenv('VERBOSE', 'true').lower() == 'true'

    print("\n" + "="*80)
    print(" "*20 + "TIMED AGENT MONITORING DEMO")
    print(" "*15 + "(Creating new investigation)")
    print("="*80)
    print(f"Agent Space ID: {agent_space_id}")
    print(f"User ID: {user_id}")
    print()

    # Create boto3 client
    client = boto3.client('community-devops-agent', region_name=region)

    # Create monitor
    monitor = TimedAgentMonitor(
        client, agent_space_id, user_id,
        show_json=show_json,
        show_thinking=show_thinking,
        verbose=verbose
    )

    if create_new_investigation:
        print("Creating new investigation task...")
        title = "High Memory Usage Investigation"
        description = "Investigate high memory usage on production servers affecting customer experience"
        task_id = monitor.create_task(title, description)

        if not task_id:
            print("Failed to create investigation task")
            return

        # Wait for task to start
        if not monitor.wait_for_task_start(task_id):
            print("Failed to wait for task to start")
            return
    else:
        # Find existing task to use for monitoring
        print("Finding existing task for monitoring...")
        try:
            response = client.list_tasks(
                agentSpaceId=agent_space_id,
                limit=10
            )

            tasks = response.get('tasks', [])
            if not tasks:
                print("No existing tasks found. Creating a new investigation task...")
                # Fallback: create new task if no existing ones
                title = "Timed Interactive Demo"
                description = "Demonstration with timed intervention messages"
                task_id = monitor.create_task(title, description)

                if not task_id:
                    print("Failed to create investigation task")
                    return

                # Wait for task to start
                if not monitor.wait_for_task_start(task_id):
                    print("Failed to wait for task to start")
                    return
            else:
                # Use the first existing task
                first_task = tasks[0]
                task_id = first_task['taskId']
                task_type = first_task.get('taskType', 'unknown')
                status = first_task.get('status', 'unknown')

                print(f"Using existing task: {task_id}")
                print(f"  Type: {task_type}")
                print(f"  Status: {status}")

        except ClientError as e:
            print(f"Error listing tasks: {e}")
            print("Creating a new investigation task as fallback...")
            # Fallback: create new task if listing fails
            title = "Timed Interactive Demo"
            description = "Demonstration with timed intervention messages"
            task_id = monitor.create_task(title, description)

            if not task_id:
                print("Failed to create investigation task")
                return

            # Wait for task to start
            if not monitor.wait_for_task_start(task_id):
                print("Failed to wait for task to start")
                return

    # Get execution ID by sending initial chat message
    execution_id = monitor.get_execution_id_from_chat(task_id)

    if not execution_id:
        print("Failed to get execution ID from chat")
        return

    # Monitor task with timed interventions
    monitor.monitor_task(
        task_id=task_id,
        execution_id=execution_id,
        timed_interventions=timed_interventions,
        poll_interval=poll_interval,
        max_duration=max_duration
    )

    print("✨ Timed monitoring demo completed!")
    print(f"   Task ID: {task_id}")
    print(f"   Execution ID: {execution_id}")
    print(f"   Total records displayed: {monitor.record_count}")
    print(f"   Message records: {monitor.message_count}")
    print(f"   Interventions sent: {len(monitor.interventions_sent)}/{len(timed_interventions)}\n")


if __name__ == '__main__':
    main()
