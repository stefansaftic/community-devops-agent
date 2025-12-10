#!/usr/bin/env python3
"""
Journal Records Timeline - Fetch and display journal records from all executions.

This script allows interactive selection of a task, retrieves all executions for that task,
fetches journal records from each execution, and displays them in a chronological timeline.
"""

import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any
import boto3
import devopsagent_api
from devopsagent_api.models import JournalRecord, Execution, parse_journal_content
from devopsagent_api.exceptions import DevOpsAgentError
from config import get_config


def get_agent_space_id():
    """Get agent space ID from environment or prompt user."""
    agent_space_id = os.getenv('AGENT_SPACE_ID')
    if not agent_space_id:
        print("❌ AGENT_SPACE_ID environment variable not set")
        print("   Please set it with: export AGENT_SPACE_ID=your-agent-space-uuid")
        print("   Or run: AGENT_SPACE_ID=your-uuid python examples/journal_timeline.py")
        sys.exit(1)
    return agent_space_id


def list_executions_for_task(client, agent_space_id: str, task_id: str) -> List[Execution]:
    """List all executions for a specific task."""
    print(f"\n🔍 Listing executions for task: {task_id[:8]}...")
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


def get_detailed_content(record: JournalRecord) -> str:
    """Extract detailed content from journal record for rich display."""
    try:
        record_type = record.get('recordType', 'unknown')
        data = json.loads(record['content'])

        if record_type == 'message':
            role = data.get('role', 'unknown')
            content_blocks = data.get('content', [])
            user_ref = data.get('user_reference')

            result = f"Role: {role}\n"
            if user_ref:
                result += f"User Reference: {user_ref}\n"

            result += "Content:\n"
            if content_blocks and isinstance(content_blocks, list):
                has_content = False
                for i, block in enumerate(content_blocks):
                    if isinstance(block, dict) and 'text' in block and block['text'].strip():
                        result += f"  [{i+1}] {block['text']}\n"
                        has_content = True
                    elif isinstance(block, str) and block.strip():
                        result += f"  [{i+1}] {block}\n"
                        has_content = True

                if not has_content:
                    # If no text content, show the full JSON structure
                    result += "  (JSON payload):\n"
                    result += json.dumps(data, indent=4) + "\n"
            else:
                # No content blocks, show full JSON
                result += "  (JSON payload):\n"
                result += json.dumps(data, indent=4) + "\n"

            return result.rstrip()

        else:
            # For non-message records, show structured data
            result = ""
            for key, value in data.items():
                if key == 'content' and isinstance(value, list):
                    result += f"{key}:\n"
                    for i, item in enumerate(value):
                        result += f"  [{i+1}] {item}\n"
                elif isinstance(value, (dict, list)):
                    result += f"{key}:\n{json.dumps(value, indent=4)}\n"
                else:
                    result += f"{key}: {value}\n"
            return result.rstrip()

    except Exception as e:
        # Fallback to raw JSON with formatting
        try:
            data = json.loads(record['content'])
            return json.dumps(data, indent=2)
        except:
            return record['content']


def display_detailed_timeline(all_records: List[Dict[str, Any]]):
    """Display journal records in a detailed, multi-line format."""
    if not all_records:
        print("❌ No journal records found")
        return

    print(f"\n📜 Detailed Journal Records Timeline ({len(all_records)} total records)")
    print("=" * 120)

    for i, record in enumerate(all_records, 1):
        timestamp = format_timestamp(record['createdAt'])
        execution_id = record['executionId']
        record_type = record['recordType']
        record_id = record.get('recordId', 'N/A')
        agent_space_id = record.get('agentSpaceId', 'N/A')

        # Compact header with all IDs
        print(f"\n{'='*110}")
        print(f"📝 Record {i:2d} | {timestamp}")
        print(f"🔗 ID: {record_id} | 🏢 Space: {agent_space_id} | ⚙️ Exec: {execution_id}")
        print(f"📋 Type: {record_type}")
        print(f"{'='*110}")

        # Display detailed content
        detailed_content = get_detailed_content(record)
        print("📄 Content:")
        # Split content into lines and indent
        for line in detailed_content.split('\n'):
            if line.strip():  # Only print non-empty lines
                print(f"   {line}")

        print()

    print("=" * 120)


def interactive_task_selection(client, agent_space_id):
    """Allow user to select a task interactively for journal timeline."""
    print("\n🎯 Task Selection for Journal Timeline")
    print("-" * 42)

    try:
        # Get recent tasks
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            limit=10,
            sortField='CREATED_AT',
            order='DESC'
        )

        tasks = response.get('tasks', [])
        if not tasks:
            print("❌ No tasks found in this agent space")
            print("   Please create some tasks first, or check your agent space ID")
            return None

        print("Available tasks (recently created):")
        for i, task in enumerate(tasks, 1):
            created = datetime.fromisoformat(task['createdAt'].replace('Z', '+00:00'))
            print(f"   {i}. {task['title'][:50]}... ({task['status']}, {task['taskType']}) - {created.strftime('%Y-%m-%d %H:%M')}")

        # Let user choose
        while True:
            try:
                choice = input(f"\nSelect a task (1-{len(tasks)}) or press Enter for the most recent: ").strip()
                if not choice:
                    selected_task = tasks[0]
                    print(f"📌 Using most recent task: {selected_task['title'][:40]}...")
                    break
                else:
                    choice_idx = int(choice) - 1
                    if 0 <= choice_idx < len(tasks):
                        selected_task = tasks[choice_idx]
                        print(f"📌 Selected task: {selected_task['title'][:40]}...")
                        break
                    else:
                        print(f"❌ Invalid choice. Please enter 1-{len(tasks)} or press Enter.")
            except ValueError:
                print("❌ Invalid input. Please enter a number or press Enter.")

        return selected_task['taskId']

    except DevOpsAgentError as e:
        print(f"❌ Failed to list tasks: {e}")
        return None


def main():
    """Main function to fetch and display journal timeline."""
    print("📜 Community DevOps Agent API - Journal Records Timeline")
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

    # Select a task interactively
    task_id = interactive_task_selection(client, agent_space_id)
    if not task_id:
        print("\n❌ Cannot continue without a task to work with")
        return

    print(f"Fetching journal timeline for selected task...")

    # Step 1: List all executions for the task
    executions = list_executions_for_task(client, agent_space_id, task_id)

    if not executions:
        print("❌ No executions found for this task")
        return

    # Step 2: Fetch journal records for each execution
    print("\n📝 Fetching journal records for all executions...")
    print("-" * 55)

    all_records = []
    for i, execution in enumerate(executions, 1):
        exec_id = execution['executionId']
        print(f"   [{i}/{len(executions)}] Processing execution: {exec_id[:8]}...")

        records = fetch_journal_records_for_execution(client, agent_space_id, exec_id)

        # Add execution ID to each record for timeline context
        for record in records:
            record_with_exec = dict(record)
            record_with_exec['executionId'] = exec_id
            all_records.append(record_with_exec)

        print(f"      Found {len(records)} journal records")

    # Step 3: Sort all records chronologically
    print(f"\n🔄 Sorting {len(all_records)} total records chronologically...")
    all_records.sort(key=lambda x: x['createdAt'])

    # Step 4: Display detailed timeline
    display_detailed_timeline(all_records)

    print("\n🎉 Journal timeline generation complete!")
    print(f"\n💡 Summary:")
    print(f"• Task ID: {task_id}")
    print(f"• Total executions: {len(executions)}")
    print(f"• Total journal records: {len(all_records)}")

    if executions:
        print(f"• Execution IDs: {', '.join([e['executionId'][:8] + '...' for e in executions])}")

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
