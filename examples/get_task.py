#!/usr/bin/env python3
"""
Individual task operations examples for the Community DevOps Agent API.

This script demonstrates how to retrieve, monitor, and update individual tasks
using the boto3 integration, including waiters and status monitoring.
"""

import os
import sys
import time
import boto3
import devopsagent_api
from devopsagent_api.models import TaskStatus, TaskPriority
from devopsagent_api.exceptions import DevOpsAgentError
from datetime import datetime
from config import get_config


def get_agent_space_id():
    """Get agent space ID from environment or prompt user."""
    agent_space_id = os.getenv('AGENT_SPACE_ID')
    if not agent_space_id:
        print("❌ AGENT_SPACE_ID environment variable not set")
        print("   Please set it with: export AGENT_SPACE_ID=your-agent-space-uuid")
        print("   Or run: AGENT_SPACE_ID=your-uuid python examples/get_task.py")
        sys.exit(1)
    return agent_space_id


def get_task_by_id(client, agent_space_id, task_id, config):
    """Retrieve a specific task by ID."""
    print(f"\n🔍 Getting Task: {task_id[:8]}...")
    print("-" * 40)

    try:
        response = client.get_task(
            agentSpaceId=agent_space_id,
            taskId=task_id
        )

        task = response.get('task', {})
        if task:
            print("✅ Task retrieved successfully")
            print(f"   Title: {task['title']}")
            print(f"   Status: {task['status']}")
            print(f"   Priority: {task['priority']}")
            print(f"   Type: {task['taskType']}")
            print(f"   Created: {task['createdAt'][:19].replace('T', ' ')}")
            print(f"   Updated: {task['updatedAt'][:19].replace('T', ' ')}")

            # Show description (truncated)
            desc = task.get('description', '')
            if desc:
                print(f"   Description: {desc[:100]}{'...' if len(desc) > 100 else ''}")

            # Show ALL available fields
            print("\n📊 Complete Task Data Fields:")
            print("-" * 40)
            for key, value in task.items():
                if key == 'description' and len(str(value)) > 100:
                    print(f"   {key}: {str(value)[:100]}...")
                else:
                    print(f"   {key}: {value}")

            return task
        else:
            print("❌ Task not found or empty response")
            return None

    except DevOpsAgentError as e:
        print(f"❌ Failed to get task: {e}")
        return None


def monitor_task_status(client, agent_space_id, task_id, config, max_checks=None):
    """Monitor a task's status changes over time."""
    print(f"\n👀 Monitoring Task Status: {task_id[:8]}...")
    print("-" * 45)

    if max_checks is None:
        max_checks = config.max_checks

    previous_status = None

    for check in range(max_checks):
        try:
            response = client.get_task(
                agentSpaceId=agent_space_id,
                taskId=task_id
            )

            task = response.get('task', {})
            if task:
                current_status = task['status']
                updated_at = task['updatedAt'][:19].replace('T', ' ')

                if current_status != previous_status:
                    print(f"   Check {check + 1}: Status = {current_status} (at {updated_at})")
                    previous_status = current_status

                    # Check if task is in a final state
                    if current_status in ['COMPLETED', 'FAILED', 'CANCELLED', 'TIMED_OUT']:
                        print(f"   ✅ Task reached final status: {current_status}")
                        return task
                else:
                    print(f"   Check {check + 1}: Status unchanged = {current_status}")

            else:
                print(f"   Check {check + 1}: Task not found")
                return None

        except DevOpsAgentError as e:
            print(f"   Check {check + 1}: Error - {e}")
            if "ResourceNotFoundException" in str(e):
                return None

        # Wait before next check (except on last iteration)
        if check < max_checks - 1:
            print("   Waiting 2 seconds...")
            time.sleep(2)

    print(f"   ⏰ Monitoring complete after {max_checks} checks")
    return task if 'task' in locals() else None


def update_task_status(client, agent_space_id, task_id, new_status, reason="Updated via API example"):
    """Update a task's status."""
    print(f"\n📝 Updating Task Status: {task_id[:8]}...")
    print("-" * 42)

    # Validate status
    valid_statuses = [s.value for s in TaskStatus]
    if new_status not in valid_statuses:
        print(f"❌ Invalid status '{new_status}'. Valid options: {', '.join(valid_statuses)}")
        return None

    try:
        response = client.update_task(
            agentSpaceId=agent_space_id,
            taskId=task_id,
            taskStatus=new_status
        )

        updated_task = response.get('task', {})
        if updated_task:
            print("✅ Task status updated successfully")
            print(f"   New Status: {updated_task['status']}")
            print(f"   Updated At: {updated_task['updatedAt'][:19].replace('T', ' ')}")
            return updated_task
        else:
            print("❌ Update failed - no task data returned")
            return None

    except DevOpsAgentError as e:
        print(f"❌ Failed to update task: {e}")
        return None


def initiate_mitigation_plan(client, agent_space_id, task_id, current_version, reason="HUMAN_APPROVE_MITIGATION"):
    """
    Initiate a mitigation plan for a task.

    This function updates the task status to PENDING_START and sets the appropriate
    metadata to trigger mitigation plan initiation, matching the behavior of the
    provided cURL command.

    Args:
        client: boto3 client for community-devops-agent
        agent_space_id: Agent space UUID
        task_id: Task UUID
        current_version: Current version of the task for optimistic concurrency
        reason: Reason for mitigation initiation (default: HUMAN_APPROVE_MITIGATION)

    Returns:
        Updated task dict or None if failed
    """
    print(f"\n🛡️  Initiating Mitigation Plan: {task_id[:8]}...")
    print("-" * 50)

    try:
        response = client.update_task(
            agentSpaceId=agent_space_id,
            taskId=task_id,
            taskStatus="PENDING_START",
            currentVersion=current_version,
            metadata={"queueingReason": reason}
        )

        updated_task = response.get('task', {})
        if updated_task:
            print("✅ Mitigation plan initiated successfully")
            print(f"   Task Status: {updated_task['status']}")
            print(f"   Queueing Reason: {updated_task.get('metadata', {}).get('queueingReason', 'N/A')}")
            print(f"   Updated At: {updated_task['updatedAt'][:19].replace('T', ' ')}")
            return updated_task
        else:
            print("❌ Mitigation initiation failed - no task data returned")
            return None

    except DevOpsAgentError as e:
        print(f"❌ Failed to initiate mitigation: {e}")
        return None


def demonstrate_waiters(client, agent_space_id, task_id):
    """Demonstrate waiter functionality for task monitoring."""
    print(f"\n⏳ Demonstrating Waiters for Task: {task_id[:8]}...")
    print("-" * 50)

    waiter_types = [
        ('task_completed', 'Task Completion'),
        ('task_failed', 'Task Failure'),
        ('task_started', 'Task Started')
    ]

    for waiter_name, description in waiter_types:
        print(f"\n{description} ({waiter_name}):")

        try:
            waiter = client.get_waiter(waiter_name)
            print(f"   Waiter available: {waiter_name}")

            # Show waiter configuration
            config = waiter.config
            print(f"   Max attempts: {config.get('max_attempts', 'N/A')}")
            print(f"   Delay: {config.get('delay', 'N/A')} seconds")

            # Note: We don't actually wait here as it would block the demo
            # In real usage: waiter.wait(agent_space_id=agent_space_id, task_id=task_id)

        except Exception as e:
            print(f"   Waiter not available: {e}")


def demonstrate_error_handling(client, agent_space_id):
    """Demonstrate error handling for task operations."""
    print("\n🚨 Error Handling Examples")
    print("-" * 30)

    # Try to get a non-existent task
    print("\n1. Non-existent Task ID")
    fake_task_id = "00000000-0000-0000-0000-000000000000"
    try:
        response = client.get_task(
            agentSpaceId=agent_space_id,
            taskId=fake_task_id
        )
        print("   ❌ Should have failed with ResourceNotFoundException")
    except Exception as e:
        print(f"   ✅ Correctly caught error: {type(e).__name__}")
        if "ResourceNotFoundException" in str(e) or "not found" in str(e).lower():
            print("   ✅ Error indicates task not found")

    # Try to update with invalid status
    print("\n2. Invalid Status Update")
    # First get a real task ID to attempt update
    try:
        list_response = client.list_tasks(agentSpaceId=agent_space_id, limit=1)
        tasks = list_response.get('tasks', [])
        if tasks:
            real_task_id = tasks[0]['taskId']
            try:
                client.update_task(
                    agentSpaceId=agent_space_id,
                    taskId=real_task_id,
                    taskStatus="INVALID_STATUS"
                )
                print("   ❌ Should have failed with validation error")
            except DevOpsAgentError as e:
                print(f"   ✅ Correctly caught validation error: {type(e).__name__}")
        else:
            print("   ⚠️  No tasks available to test with")
    except DevOpsAgentError as e:
        print(f"   ❌ Unexpected error during setup: {e}")

    # Invalid agent space ID
    print("\n3. Invalid Agent Space ID")
    try:
        response = client.get_task(
            agentSpaceId="invalid-uuid",
            taskId=fake_task_id
        )
        print("   ❌ Should have failed with validation error")
    except DevOpsAgentError as e:
        print(f"   ✅ Correctly caught error: {type(e).__name__}")


def interactive_task_selection(client, agent_space_id):
    """Allow user to select a task interactively for demonstration."""
    print("\n🎯 Task Selection for Demonstration")
    print("-" * 38)

    try:
        # Get recent tasks
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            limit=5,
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
            print(f"   {i}. {task['title'][:40]}... ({task['status']}) - {created.strftime('%Y-%m-%d %H:%M')}")

        # For demo purposes, use the first task
        selected_task = tasks[0]
        print(f"\n📌 Using task: {selected_task['title'][:40]}... (ID: {selected_task['taskId'][:8]}...)")
        return selected_task['taskId']

    except DevOpsAgentError as e:
        print(f"❌ Failed to list tasks: {e}")
        return None


def main():
    """Main demonstration function."""
    print("🔍 Community DevOps Agent API - Individual Task Operations")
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

    # Select a task for demonstration
    task_id = interactive_task_selection(client, agent_space_id)
    if not task_id:
        print("\n❌ Cannot continue without a task to work with")
        return

    # Demonstrate operations
    task = get_task_by_id(client, agent_space_id, task_id, config)
    if task:
        # Only demonstrate status updates if task is not already completed
        if task['status'] not in ['COMPLETED', 'FAILED', 'CANCELLED']:
            # Note: In real usage, be careful about status updates
            print("\n⚠️  Note: Status updates are commented out to avoid modifying real tasks")
            print("   Uncomment the following lines to test status updates:")
            print("   # update_task_status(client, agent_space_id, task_id, 'IN_PROGRESS')")
            print("   # initiate_mitigation_plan(client, agent_space_id, task_id, task['version'])")
        else:
            print(f"\n📋 Task is already in final status: {task['status']}")

    # Demonstrate monitoring (safe to run)
    monitor_task_status(client, agent_space_id, task_id, config, max_checks=3)

    # Demonstrate waiters
    demonstrate_waiters(client, agent_space_id, task_id)

    # Demonstrate error handling
    demonstrate_error_handling(client, agent_space_id)

    print("\n🎉 Individual task operations demonstration complete!")
    print("\n💡 Key Takeaways:")
    print("• Use GetTask to retrieve complete task information")
    print("• Monitor task progress with periodic status checks")
    print("• Use waiters for event-driven task completion waiting")
    print("• Update task status to reflect progress or resolution")
    print("• Handle ResourceNotFoundException for missing tasks")
    print("• Validate status values before updates")

    print("\n📖 Next Steps:")
    print("• Run 'python examples/query_journal.py' for execution tracking")
    print("• Run 'python examples/topology_discovery.py' for infrastructure discovery")
    print("• Check examples/README.md for more usage patterns")


if __name__ == "__main__":
    main()
