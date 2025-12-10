#!/usr/bin/env python3
"""
Test script for discovering chat-supporting execution IDs.

This script tests the execution discovery logic without creating new investigations.
"""

import os
import boto3
from botocore.exceptions import ClientError
from config import get_config

# Import TimedAgentMonitor from the demo script
import sys
sys.path.append(os.path.dirname(__file__))
from interactive_monitoring_timed_demo import TimedAgentMonitor


def test_execution_discovery():
    """Test finding chat-supporting executions."""

    # Get configuration
    config = get_config()
    config.print_configuration()

    # Configuration
    agent_space_id = config.agent_space_id or os.getenv('AGENT_SPACE_ID')
    user_id = config.user_id
    region = config.region

    print("🔍 Testing Execution Discovery")
    print("=" * 50)
    print(f"Agent Space ID: {agent_space_id}")
    print(f"User ID: {user_id}")
    print(f"Region: {region}")
    print()

    # Create boto3 client
    client = boto3.client('community-devops-agent', region_name=region)

    # Create monitor
    monitor = TimedAgentMonitor(client, agent_space_id, user_id)

    # Test 1: Try with a dummy task_id (this should fail gracefully)
    print("Test 1: Finding executions for a dummy task ID")
    dummy_task_id = "dummy-task-id"
    execution_id = monitor.get_execution_id(dummy_task_id)
    if execution_id:
        print(f"✅ Found execution: {execution_id}")
    else:
        print("❌ No execution found for dummy task")

    print()

    # Test 2: Try to find executions across all tasks (if API allows)
    print("Test 2: Finding chat-supporting executions across all tasks")
    print("❌ API Limitation: list_executions requires a taskId parameter")
    print("   Cannot discover executions without knowing a valid taskId first")
    print()

    # Test 3: List existing tasks and try the first one
    print("Test 3: Listing existing tasks and trying the first one")
    try:
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            limit=10
        )

        tasks = response.get('tasks', [])
        print(f"Found {len(tasks)} existing tasks")

        if tasks:
            first_task = tasks[0]
            task_id = first_task['taskId']
            task_type = first_task.get('taskType', 'unknown')
            status = first_task.get('status', 'unknown')

            print(f"Using first task: {task_id}")
            print(f"  Type: {task_type}")
            print(f"  Status: {status}")

            execution_id = monitor.get_execution_id(task_id)
            if execution_id:
                print(f"✅ Found chat-supporting execution: {execution_id}")
                return execution_id
            else:
                print("❌ No chat-supporting execution found for first task")
        else:
            print("❌ No existing tasks found")

    except ClientError as e:
        print(f"❌ Error listing tasks: {e}")

    return None


if __name__ == '__main__':
    execution_id = test_execution_discovery()
    if execution_id:
        print(f"\n🎉 Success! Chat-supporting execution ID: {execution_id}")
        print("You can use this execution ID for testing chat messages.")
    else:
        print("\n💥 Test failed - no chat-supporting executions found.")
