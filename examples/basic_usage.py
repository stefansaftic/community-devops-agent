#!/usr/bin/env python3
"""
Basic usage examples for the Community DevOps Agent API.

This script demonstrates fundamental usage patterns for the boto3 integration,
including service registration, client creation, and basic operations.
"""

import boto3
import devopsagent_api
from devopsagent_api.exceptions import DevOpsAgentError
from config import get_config


def main():
    """Demonstrate basic usage of the DevOps Agent API."""

    print("🤖 Community DevOps Agent API - Basic Usage Examples")
    print("=" * 60)

    # Get configuration
    config = get_config()
    config.print_configuration()

    # Check service registration status
    print("\n1. Service Registration Status")
    print("-" * 30)
    if devopsagent_api.is_service_registered():
        print("✅ Service successfully registered with boto3")
    else:
        print("❌ Service registration failed")
        print("   This may be due to missing dependencies or configuration issues")
        return

    # Create a client
    print("\n2. Client Creation")
    print("-" * 30)
    try:
        # Basic client creation using config
        client = config.get_client()
        print("✅ Client created successfully")
        print(f"   Service name: {client.meta.service_model.service_name}")
        print(f"   API version: {client.meta.service_model.api_version}")
        print(f"   Endpoint: {client._endpoint.host}")

    except Exception as e:
        print(f"❌ Failed to create client: {e}")
        return

    # Demonstrate available operations
    print("\n3. Available Operations")
    print("-" * 30)
    operations_by_category = config.get_operations_by_category()
    total_ops = sum(len(ops) for ops in operations_by_category.values())
    print(f"Total operations available: {total_ops}")

    for category, operations in operations_by_category.items():
        print(f"\n{category}:")
        for op in operations:
            print(f"  • {op}")

    # Demonstrate paginators
    print("\n4. Available Paginators")
    print("-" * 30)
    try:
        available_paginators = config.get_available_paginators()
        print("Automatic pagination available for:")
        for name in available_paginators:
            try:
                paginator = client.get_paginator(name)
                print(f"  • {name} (page size: 50-1000)")
            except Exception:
                print(f"  • {name} (not available)")
    except Exception as e:
        print(f"❌ Error checking paginators: {e}")

    # Demonstrate waiters
    print("\n5. Available Waiters")
    print("-" * 30)
    try:
        available_waiters = config.get_available_waiters()
        print("Long-running operation waiters:")
        for name in available_waiters:
            try:
                waiter = client.get_waiter(name)
                print(f"  • {name} (polling with backoff)")
            except Exception:
                print(f"  • {name} (not available)")
    except Exception as e:
        print(f"❌ Error checking waiters: {e}")

    # Demonstrate configuration options
    print("\n6. Client Configuration Options")
    print("-" * 30)
    from botocore.config import Config

    # Example configurations
    configs = [
        ("Default", {}),
        ("With retries", {"retries": {"max_attempts": 5}}),
        ("With timeouts", {"connect_timeout": 10, "read_timeout": 30}),
        ("With retry mode", {"retries": {"mode": "adaptive"}}),
    ]

    for name, config_dict in configs:
        try:
            boto_config = Config(**config_dict)
            test_client = boto3.client(
                'community-devops-agent',
                region_name=config.region,
                config=boto_config
            )
            print(f"  • {name}: ✅ Configured successfully")
        except Exception as e:
            print(f"  • {name}: ❌ Configuration failed: {e}")

    # Demonstrate session usage
    print("\n7. Using boto3 Sessions")
    print("-" * 30)
    try:
        # Create a session (useful for credential management)
        session = boto3.Session(region_name=config.region)

        # Create client from session
        session_client = session.client('community-devops-agent')
        print("✅ Session-based client created successfully")
        print(f"   Region: {session.region_name}")
        print(f"   Profile: {session.profile_name or 'default'}")

    except Exception as e:
        print(f"❌ Session client creation failed: {e}")

    # Error handling demonstration
    print("\n8. Error Handling")
    print("-" * 30)
    print("The library provides comprehensive error handling:")
    print("• DevOpsAgentError: Base exception for API errors")
    print("• AuthenticationError: Credential and auth issues")
    print("• ValidationException: Invalid request parameters")
    print("• ResourceNotFoundException: Missing resources")
    print("• ThrottlingException: Rate limiting")
    print("• And more... (see devopsagent_api.exceptions)")

    # Demonstrate import patterns
    print("\n9. Import Patterns")
    print("-" * 30)
    print("Recommended import pattern:")
    print("  import devopsagent_api  # Registers service")
    print("  import boto3")
    print("  client = boto3.client('community-devops-agent')")
    print()
    print("For type hints and models:")
    print("  from devopsagent_api.models import Task, TaskStatus")
    print("  from devopsagent_api.exceptions import DevOpsAgentError")

    print("\n🎉 Basic usage demonstration complete!")
    print("\nNext steps:")
    print("• Run 'python examples/list_tasks.py' for task operations")
    print("• Check examples/README.md for detailed usage patterns")
    print("• See implementationPlan.md for development roadmap")


if __name__ == "__main__":
    main()
