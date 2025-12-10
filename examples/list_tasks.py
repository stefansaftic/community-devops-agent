#!/usr/bin/env python3
"""
Task listing examples for the Community DevOps Agent API.

This script demonstrates how to list and filter tasks using the boto3 integration,
including pagination, sorting, and various filter combinations.
"""

import os
import sys
import boto3
import devopsagent_api
from devopsagent_api.models import TaskStatus, TaskType, TaskPriority, SortField, SortOrder
from devopsagent_api.exceptions import DevOpsAgentError
from datetime import datetime, timedelta
from config import get_config


def get_agent_space_id():
    """Get agent space ID from environment or prompt user."""
    agent_space_id = os.getenv('AGENT_SPACE_ID')
    if not agent_space_id:
        print("❌ AGENT_SPACE_ID environment variable not set")
        print("   Please set it with: export AGENT_SPACE_ID=your-agent-space-uuid")
        print("   Or run: AGENT_SPACE_ID=your-uuid python examples/list_tasks.py")
        sys.exit(1)
    return agent_space_id


def list_all_tasks(client, agent_space_id):
    """Demonstrate basic task listing without filters."""
    print("\n📋 Basic Task Listing")
    print("-" * 30)

    try:
        response = client.list_tasks(agentSpaceId=agent_space_id)

        tasks = response.get('tasks', [])
        print(f"Found {len(tasks)} tasks")

        if tasks:
            for i, task in enumerate(tasks[:5], 1):  # Show first 5
                print(f"{i}. {task['title'][:50]}... ({task['status']})")
            if len(tasks) > 5:
                print(f"   ... and {len(tasks) - 5} more tasks")
        else:
            print("   No tasks found in this agent space")

        return tasks

    except DevOpsAgentError as e:
        print(f"❌ API Error: {e}")
        return []
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return []


def list_tasks_with_filters(client, agent_space_id):
    """Demonstrate task listing with various filters."""
    print("\n🔍 Task Listing with Filters")
    print("-" * 35)

    # Filter for completed investigation tasks
    print("\n1. Completed Investigation Tasks")
    try:
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            filter={
                'taskType': ['INVESTIGATION'],
                'status': ['COMPLETED']
            },
            limit=10
        )
        tasks = response.get('tasks', [])
        print(f"   Found {len(tasks)} completed investigation tasks")
        for task in tasks:
            print(f"   • {task['title'][:40]}... (Priority: {task['priority']})")

    except DevOpsAgentError as e:
        print(f"   ❌ Filter error: {e}")

    # Filter for high-priority tasks
    print("\n2. High Priority Tasks")
    try:
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            filter={
                'priority': ['HIGH']  # Single item list
            },
            limit=5
        )
        tasks = response.get('tasks', [])
        print(f"   Found {len(tasks)} high-priority tasks")
        for task in tasks:
            print(f"   • {task['title'][:40]}... ({task['priority']}, {task['status']})")

    except DevOpsAgentError as e:
        print(f"   ❌ Filter error: {e}")

    # Filter by date range (last 7 days)
    print("\n3. Recently Created Tasks (Last 7 Days)")
    try:
        seven_days_ago = (datetime.utcnow() - timedelta(days=7)).isoformat() + 'Z'
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            filter={
                'createdAfter': seven_days_ago
            },
            sortField='CREATED_AT',
            order='DESC'
        )
        tasks = response.get('tasks', [])
        print(f"   Found {len(tasks)} tasks created in the last 7 days")
        for task in tasks[:3]:
            created = datetime.fromisoformat(task['createdAt'].replace('Z', '+00:00'))
            print(f"   • {task['title'][:35]}... (Created: {created.strftime('%Y-%m-%d %H:%M')})")

    except DevOpsAgentError as e:
        print(f"   ❌ Date filter error: {e}")


def demonstrate_pagination(client, agent_space_id):
    """Demonstrate automatic pagination using boto3 paginators."""
    print("\n📄 Pagination Examples")
    print("-" * 25)

    # Manual pagination
    print("\n1. Manual Pagination")
    try:
        page_size = 3
        next_token = None
        total_tasks = 0

        while True:
            response = client.list_tasks(
                agentSpaceId=agent_space_id,
                limit=page_size,
                nextToken=next_token
            )

            tasks = response.get('tasks', [])
            print(f"   Page with {len(tasks)} tasks (total so far: {total_tasks + len(tasks)})")

            if tasks:
                for task in tasks:
                    print(f"     • {task['title'][:30]}...")

            total_tasks += len(tasks)
            next_token = response.get('next_token')

            if not next_token or total_tasks >= 9:  # Limit for demo
                break

        print(f"   Total tasks retrieved: {total_tasks}")

    except DevOpsAgentError as e:
        print(f"   ❌ Manual pagination error: {e}")

    # Automatic pagination with boto3 paginator
    print("\n2. Automatic Pagination (Paginator)")
    try:
        paginator = client.get_paginator('list_tasks')
        page_iterator = paginator.paginate(
            agentSpaceId=agent_space_id,
            PaginationConfig={
                'MaxItems': 10,  # Total items to retrieve
                'PageSize': 2    # Items per page
            }
        )

        total_retrieved = 0
        page_count = 0

        for page in page_iterator:
            page_count += 1
            tasks = page.get('tasks', [])
            total_retrieved += len(tasks)
            print(f"   Page {page_count}: {len(tasks)} tasks")

        print(f"   Total tasks retrieved with paginator: {total_retrieved}")

    except DevOpsAgentError as e:
        print(f"   ❌ Paginator error: {e}")


def demonstrate_sorting(client, agent_space_id):
    """Demonstrate different sorting options."""
    print("\n🔀 Sorting Examples")
    print("-" * 20)

    sort_options = [
        ('CREATED_AT', 'DESC', 'Newest First'),
        ('CREATED_AT', 'ASC', 'Oldest First'),
        ('UPDATED_AT', 'DESC', 'Recently Updated'),
        ('PRIORITY', 'DESC', 'Highest Priority First'),
    ]

    for sort_field, order, description in sort_options:
        try:
            response = client.list_tasks(
                agentSpaceId=agent_space_id,
                sortField=sort_field,
                order=order,
                limit=3
            )

            tasks = response.get('tasks', [])
            print(f"\n{sort_field} {order} ({description}):")
            for i, task in enumerate(tasks, 1):
                if sort_field == 'PRIORITY':
                    key_value = task['priority']
                elif sort_field == 'CREATED_AT':
                    key_value = task['createdAt'][:10]  # Date part only
                elif sort_field == 'UPDATED_AT':
                    key_value = task['updatedAt'][:10]
                else:
                    key_value = "N/A"

                print(f"   {i}. [{key_value}] {task['title'][:30]}...")

        except DevOpsAgentError as e:
            print(f"   ❌ Sorting error for {sort_field} {order}: {e}")


def demonstrate_error_handling(client, agent_space_id):
    """Demonstrate error handling patterns."""
    print("\n🚨 Error Handling Examples")
    print("-" * 28)

    # Invalid agent space ID
    print("\n1. Invalid Agent Space ID")
    try:
        response = client.list_tasks(agentSpaceId="invalid-uuid")
        print("   ❌ Should have failed with invalid UUID")
    except DevOpsAgentError as e:
        print(f"   ✅ Correctly caught error: {type(e).__name__}")
        print(f"      Message: {str(e)[:60]}...")

    # Invalid filter values
    print("\n2. Invalid Filter Values")
    try:
        response = client.list_tasks(
            agentSpaceId=agent_space_id,
            filter={
                'status': ['INVALID_STATUS']
            }
        )
        print("   ❌ Should have failed with invalid status")
    except DevOpsAgentError as e:
        print(f"   ✅ Correctly caught validation error: {type(e).__name__}")

    # Network/permission errors would be caught here in real usage
    print("\n3. Network/Permission Error Simulation")
    print("   (In real usage, these would be caught automatically)")
    print("   • ThrottlingException: Rate limiting")
    print("   • UnauthorizedException: Invalid credentials")
    print("   • ResourceNotFoundException: Agent space not found")


def performance_comparison(client, agent_space_id):
    """Compare performance of different querying approaches."""
    print("\n⚡ Performance Comparison")
    print("-" * 27)

    import time

    # Get all tasks first
    try:
        start_time = time.time()
        all_response = client.list_tasks(agentSpaceId=agent_space_id)
        all_tasks = all_response.get('tasks', [])
        fetch_time = time.time() - start_time

        print(f"   Fetch all tasks: {fetch_time:.2f}s ({len(all_tasks)} tasks)")

        # Simulate client-side filtering
        start_time = time.time()
        completed_tasks = [t for t in all_tasks if t['status'] == 'COMPLETED']
        client_filter_time = time.time() - start_time

        print(f"   Client-side filter: {client_filter_time:.2f}s ({len(completed_tasks)} tasks)")

        # Server-side filtering
        start_time = time.time()
        server_response = client.list_tasks(
            agentSpaceId=agent_space_id,
            filter={'status': ['COMPLETED']}
        )
        server_tasks = server_response.get('tasks', [])
        server_filter_time = time.time() - start_time

        print(f"   Server-side filter: {server_filter_time:.2f}s ({len(server_tasks)} tasks)")
        print(f"   Results match: {len(completed_tasks) == len(server_tasks)}")

    except DevOpsAgentError as e:
        print(f"   ❌ Performance test error: {e}")


def main():
    """Main demonstration function."""
    print("📋 Community DevOps Agent API - Task Listing Examples")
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

    # Create client with direct AWS SigV4 authentication
    try:
        # Create a session with explicit credentials
        session = boto3.Session(
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            aws_session_token=os.getenv('AWS_SESSION_TOKEN'),
            region_name=config.region
        )

        # Create boto3 client with explicit session for direct AWS SigV4 authentication
        client = session.client('community-devops-agent')
        print("✅ Client created successfully with direct AWS SigV4 authentication")
    except Exception as e:
        print(f"❌ Failed to create client: {e}")
        return

    # Run demonstrations
    list_all_tasks(client, agent_space_id)
    list_tasks_with_filters(client, agent_space_id)
    demonstrate_pagination(client, agent_space_id)
    demonstrate_sorting(client, agent_space_id)
    demonstrate_error_handling(client, agent_space_id)
    performance_comparison(client, agent_space_id)

    print("\n🎉 Task listing demonstration complete!")
    print("\n💡 Key Takeaways:")
    print("• Use filters to reduce data transfer and improve performance")
    print("• Prefer server-side filtering over client-side when possible")
    print("• Use pagination for large result sets")
    print("• Sort by priority for urgent task identification")
    print("• Handle errors gracefully in production code")

    print("\n📖 Next: Run 'python examples/get_task.py' to learn about individual task operations")


if __name__ == "__main__":
    main()
