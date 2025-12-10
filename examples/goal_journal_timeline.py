#!/usr/bin/env python3
"""
Goal Journal Timeline - Fetch and display journal records from all executions for goals.

This script retrieves all goals in an agent space, creates evaluation tasks for goals
that don't have associated tasks, fetches executions for those tasks, and displays
journal records in a chronological timeline organized by goal.
"""

import os
import sys
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import boto3
import devopsagent_api
from devopsagent_api.models import (
    Goal, GoalType, GoalStatus, Task, TaskType, TaskPriority,
    Execution, JournalRecord, parse_journal_content
)
from devopsagent_api.exceptions import DevOpsAgentError
from config import get_config


def get_agent_space_id():
    """Get agent space ID from environment or prompt user."""
    agent_space_id = os.getenv('AGENT_SPACE_ID')
    if not agent_space_id:
        print("❌ AGENT_SPACE_ID environment variable not set")
        print("   Please set it with: export AGENT_SPACE_ID=your-agent-space-uuid")
        print("   Or run: AGENT_SPACE_ID=your-uuid python examples/goal_journal_timeline.py")
        sys.exit(1)
    return agent_space_id


def list_goals_for_agent_space(client, agent_space_id: str) -> List[Goal]:
    """List all goals for an agent space."""
    print(f"\n🎯 Listing goals for agent space: {agent_space_id[:8]}...")
    print("-" * 55)

    goals = []
    next_token = None

    try:
        while True:
            # Build request parameters
            request_params = {
                'agentSpaceId': agent_space_id,
                'limit': 50  # Get up to 50 goals at a time
            }
            if next_token:
                request_params['nextToken'] = next_token

            response = client.list_goals(**request_params)

            batch = response.get('goals', [])
            goals.extend(batch)

            print(f"   Found {len(batch)} goals in this batch")

            next_token = response.get('nextToken')
            if not next_token:
                break

        print(f"✅ Total goals found: {len(goals)}")

        # Sort goals by creation time
        goals.sort(key=lambda x: x['createdAt'])

        return goals

    except DevOpsAgentError as e:
        print(f"❌ Failed to list goals: {e}")
        return []


def create_task_for_goal(client, agent_space_id: str, goal: Dict[str, Any]) -> Optional[str]:
    """
    Create an evaluation task for a goal that doesn't have an associated task.

    Returns the task_id of the created task, or None if creation failed.
    """
    goal_id = goal['goalId']
    goal_type = goal['goalType']
    goal_title = goal['title']

    print(f"\n📋 Creating evaluation task for goal: {goal_id[:8]}...")
    print("-" * 60)

    try:
        # Create task with goal information in description
        task_description = json.dumps({
            "goal_id": goal_id,
            "goalType": goal_type
        })

        response = client.create_task(
            agentSpaceId=agent_space_id,
            clientToken=str(uuid.uuid4()),  # For idempotency
            title=f"Evaluation task for Goal",
            description=task_description,
            taskType="EVALUATION",
            priority="LOW"
        )

        task = response.get('task', {})
        if task:
            task_id = task['taskId']
            print(f"✅ Created evaluation task: {task_id[:8]}")
            print(f"   Title: {task['title']}")
            print(f"   Status: {task['status']}")
            return task_id
        else:
            print("❌ Task creation failed - no task data returned")
            return None

    except DevOpsAgentError as e:
        print(f"❌ Failed to create task for goal {goal_id[:8]}: {e}")
        return None


def get_task_for_goal(client, agent_space_id: str, goal: Dict[str, Any]) -> Optional[Task]:
    """
    Get the task associated with a goal, creating one if necessary.

    Returns the task dict, or None if retrieval/creation failed.
    """
    goal_id = goal['goalId']
    last_task_id = goal.get('lastTaskId')

    if last_task_id:
        print(f"\n🔗 Goal {goal_id[:8]} has existing task: {last_task_id[:8]}")
        try:
            response = client.get_task(
                agentSpaceId=agent_space_id,
                taskId=last_task_id
            )
            task = response.get('task', {})
            if task:
                print(f"   ✅ Retrieved existing task (Status: {task['status']})")
                return task
            else:
                print("   ❌ Task not found, will create new one")
        except DevOpsAgentError as e:
            print(f"   ❌ Failed to get existing task: {e}")

    # No existing task or failed to retrieve, create new one
    task_id = create_task_for_goal(client, agent_space_id, goal)
    if task_id:
        try:
            response = client.get_task(
                agentSpaceId=agent_space_id,
                taskId=task_id
            )
            task = response.get('task', {})
            return task if task else None
        except DevOpsAgentError as e:
            print(f"❌ Failed to get newly created task: {e}")
            return None
    else:
        return None


def list_executions_for_task(client, agent_space_id: str, task_id: str) -> List[Execution]:
    """List all executions for a specific task."""
    print(f"\n🔄 Listing executions for task: {task_id[:8]}...")
    print("-" * 50)

    executions = []
    next_token = None

    try:
        while True:
            # Build request parameters
            request_params = {
                'agentSpaceId': agent_space_id,
                'taskId': task_id,
                'limit': 50  # Get up to 50 executions at a time
            }
            if next_token:
                request_params['nextToken'] = next_token

            response = client.list_executions(**request_params)

            batch = response.get('executions', [])
            executions.extend(batch)

            print(f"   Found {len(batch)} executions in this batch")

            next_token = response.get('nextToken')
            if not next_token:
                break

        print(f"✅ Total executions found: {len(executions)}")

        # Sort executions by creation time
        executions.sort(key=lambda x: x['createdAt'])

        return executions

    except DevOpsAgentError as e:
        print(f"❌ Failed to list executions: {e}")
        return []


def fetch_journal_records_for_execution(client, agent_space_id: str, execution_id: str) -> List[JournalRecord]:
    """Fetch all journal records for a specific execution."""
    records = []
    next_token = None

    try:
        while True:
            # Build request parameters
            request_params = {
                'agentSpaceId': agent_space_id,
                'executionId': execution_id,
                'limit': 100  # Get up to 100 records at a time
            }
            if next_token:
                request_params['nextToken'] = next_token

            response = client.get_journal_records(**request_params)

            batch = response.get('records', [])
            records.extend(batch)

            next_token = response.get('nextToken')
            if not next_token:
                break

        return records

    except DevOpsAgentError as e:
        print(f"   ❌ Failed to fetch records for execution {execution_id[:8]}: {e}")
        return []


def get_content_summary(record: JournalRecord) -> str:
    """Extract a meaningful summary from journal record content."""
    try:
        # Use the record type from the top level
        record_type = record.get('recordType', 'unknown')

        # Parse the content JSON
        data = json.loads(record['content'])

        if record_type == 'message':
            # Extract message content - content is a list of blocks
            content_blocks = data.get('content', [])
            role = data.get('role', 'unknown')
            if content_blocks and isinstance(content_blocks, list):
                for block in content_blocks:
                    if isinstance(block, dict) and 'text' in block:
                        text = block['text'][:60]
                        return f"[{role}] {text}"
                    elif isinstance(block, str):
                        return f"[{role}] {block[:60]}"
            # Try other possible message fields
            if 'text' in data:
                return f"[{role}] {data['text'][:60]}"
            elif 'message' in data:
                return f"[{role}] {data['message'][:60]}"
            return f"[{role}] Message"

        elif record_type == 'plan':
            return f"Plan: {data.get('title', 'Untitled plan')}"

        elif record_type == 'activity':
            return f"Activity: {data.get('title', 'Untitled activity')} ({data.get('status', 'unknown')})"

        elif record_type == 'observation':
            return f"Observation: {data.get('title', 'Untitled observation')}"

        elif record_type == 'symptom':
            return f"Symptom: {data.get('title', 'Untitled symptom')}"

        elif record_type == 'finding':
            return f"Finding: {data.get('title', 'Untitled finding')}"

        elif record_type == 'investigation_summary':
            return f"Investigation Summary: {data.get('title', 'Summary')}"

        elif record_type == 'mitigation_summary':
            return f"Mitigation Summary: {data.get('title', 'Summary')}"

        else:
            # Generic fallback - show key fields
            keys = list(data.keys())
            if 'title' in data:
                return f"{record_type}: {data['title']}"
            elif 'description' in data:
                return f"{record_type}: {data['description'][:50]}..."
            elif keys:
                return f"{record_type}: {keys[0]}={str(data[keys[0]])[:30]}..."
            else:
                return f"{record_type} record"

    except Exception as e:
        # Fallback: try to extract from raw JSON
        try:
            data = json.loads(record['content'])

            # Handle different record types based on content
            content_type = data.get('type', 'unknown')

            if content_type == 'message':
                content_blocks = data.get('content', [])
                role = data.get('role', 'unknown')
                if content_blocks and isinstance(content_blocks, list):
                    for block in content_blocks:
                        if isinstance(block, dict) and 'text' in block:
                            text = block['text'][:60]
                            return f"[{role}] {text}"
                return f"[{role}] Message"

            elif 'title' in data:
                return f"{content_type}: {data['title']}"
            elif 'description' in data:
                return f"{content_type}: {data['description'][:50]}..."
            else:
                return f"{content_type} record"

        except Exception as parse_error:
            # Last resort: show raw content
            raw_content = record['content'][:100] + "..." if len(record['content']) > 100 else record['content']
            return f"Raw: {raw_content}"


def format_timestamp(timestamp: float) -> str:
    """Format Unix timestamp to human-readable string."""
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def display_goal_journal_timeline(goal_data: Dict[str, Any]):
    """Display journal records organized by goal in a detailed timeline format."""
    if not goal_data:
        print("❌ No goal data found")
        return

    print(f"\n🎯 Goal Journal Timeline ({len(goal_data)} goals)")
    print("=" * 120)

    total_records = 0
    total_executions = 0

    for goal_info in goal_data:
        goal = goal_info['goal']
        task = goal_info.get('task')
        executions = goal_info.get('executions', [])
        records = goal_info.get('records', [])

        goal_id = goal['goalId']
        goal_title = goal['title']
        goal_type = goal['goalType']
        goal_status = goal['status']

        print(f"\n🎯 GOAL: {goal_title}")
        print(f"   ID: {goal_id} | Type: {goal_type} | Status: {goal_status}")
        print(f"   Task: {task['taskId'][:8] if task else 'None'} | Executions: {len(executions)} | Records: {len(records)}")
        print("-" * 110)

        if not records:
            print("   ℹ️  No journal records found for this goal")
            continue

        total_records += len(records)
        total_executions += len(executions)

        # Display records for this goal
        for i, record in enumerate(records, 1):
            timestamp = format_timestamp(record['createdAt'])
            execution_id = record['executionId']
            record_type = record['recordType']
            record_id = record.get('recordId', 'N/A')

            print(f"\n   📝 Record {i:2d} | {timestamp}")
            print(f"   🔗 ID: {record_id} | ⚙️ Exec: {execution_id}")
            print(f"   📋 Type: {record_type}")

            # Show content summary
            summary = get_content_summary(record)
            print(f"   💬 {summary}")

        print()

    print("=" * 120)
    print("📊 SUMMARY:")
    print(f"   Goals processed: {len(goal_data)}")
    print(f"   Total executions: {total_executions}")
    print(f"   Total journal records: {total_records}")


def interactive_goal_selection(client, agent_space_id):
    """Allow user to select goals interactively for demonstration."""
    print("\n🎯 Goal Selection for Journal Timeline")
    print("-" * 42)

    try:
        # Get recent goals
        response = client.list_goals(agentSpaceId=agent_space_id, limit=10)

        goals = response.get('goals', [])
        if not goals:
            print("❌ No goals found in this agent space")
            print("   Please create some goals first, or check your agent space ID")
            return []

        print("Available goals:")
        for i, goal in enumerate(goals, 1):
            created = datetime.fromisoformat(goal['createdAt'].replace('Z', '+00:00'))
            task_status = "Has Task" if goal.get('lastTaskId') else "No Task"
            print(f"   {i}. {goal['title'][:40]}... ({goal['goalType']}, {goal['status']}) - {task_status}")

        # For demo purposes, process all goals
        print(f"\n📌 Processing all {len(goals)} goals for journal timeline...")
        return goals

    except DevOpsAgentError as e:
        print(f"❌ Failed to list goals: {e}")
        return []


def main():
    """Main function to fetch and display goal journal timeline."""
    print("🎯 Community DevOps Agent API - Goal Journal Timeline")
    print("=" * 65)

    # Get configuration
    config = get_config()
    config.print_configuration()

    # Check service registration
    if not devopsagent_api.is_service_registered():
        print("❌ Service registration failed")
        return

    # Get agent space ID
    agent_space_id = config.agent_space_id or get_agent_space_id()
    print(f"Using agent space: {agent_space_id[:8]}...")

    # Create client
    try:
        client = config.get_client()
        print("✅ Client created successfully")
    except Exception as e:
        print(f"❌ Failed to create client: {e}")
        return

    # Step 1: List all goals
    goals = interactive_goal_selection(client, agent_space_id)
    if not goals:
        print("\n❌ Cannot continue without goals to work with")
        return

    # Step 2: Process each goal - get/create task, get executions, get journal records
    goal_data = []

    for i, goal in enumerate(goals, 1):
        goal_id = goal['goalId']
        goal_title = goal['title']

        print(f"\n{'='*80}")
        print(f"🎯 Processing Goal {i}/{len(goals)}: {goal_title[:50]}...")
        print(f"   Goal ID: {goal_id}")
        print(f"{'='*80}")

        # Get or create task for this goal
        task = get_task_for_goal(client, agent_space_id, goal)
        if not task:
            print(f"❌ Skipping goal {goal_id[:8]} - no task available")
            continue

        # Get executions for this task
        executions = list_executions_for_task(client, agent_space_id, task['taskId'])
        if not executions:
            print(f"ℹ️  No executions found for task {task['taskId'][:8]}")
            goal_data.append({
                'goal': goal,
                'task': task,
                'executions': [],
                'records': []
            })
            continue

        # Fetch journal records for each execution
        print(f"\n📝 Fetching journal records for {len(executions)} executions...")
        print("-" * 65)

        all_records = []
        for j, execution in enumerate(executions, 1):
            exec_id = execution['executionId']
            print(f"   [{j}/{len(executions)}] Processing execution: {exec_id[:8]}...")

            records = fetch_journal_records_for_execution(client, agent_space_id, exec_id)

            # Add execution ID to each record for timeline context
            for record in records:
                record_with_exec = dict(record)
                record_with_exec['executionId'] = exec_id
                all_records.append(record_with_exec)

            print(f"      Found {len(records)} journal records")

        # Sort all records for this goal chronologically
        all_records.sort(key=lambda x: x['createdAt'])

        goal_data.append({
            'goal': goal,
            'task': task,
            'executions': executions,
            'records': all_records
        })

        print(f"   ✅ Goal {goal_id[:8]} processed: {len(executions)} executions, {len(all_records)} records")

    # Step 3: Display comprehensive timeline
    display_goal_journal_timeline(goal_data)

    print("\n🎉 Goal journal timeline generation complete!")
    print("\n💡 Key Takeaways:")
    print("• Goals can have associated evaluation tasks via lastTaskId")
    print("• Tasks are automatically created for goals that need evaluation")
    print("• Journal records show the complete execution history for each goal")
    print("• Timeline provides chronological view of goal progress")
    print("• Different goal types (ONCALL_REPORT, CUSTOMER_DEFINED, PREDEFINED) have different workflows")

    print("\n📖 Record Types Legend:")
    print("• message: User/assistant interactions")
    print("• plan: Planned activities")
    print("• activity: Task execution steps")
    print("• observation: System observations")
    print("• symptom: Identified issues")
    print("• finding: Analysis results")
    print("• investigation_summary: Final summary")


if __name__ == "__main__":
    main()
