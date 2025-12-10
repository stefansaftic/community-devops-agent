Getting Started
===============

The Community DevOps Agent API provides native boto3 integration for AWS DevOps Agent operations. This guide will help you get up and running quickly.

Overview
--------

This library registers ``community-devops-agent`` as a custom boto3 service, allowing you to use familiar AWS SDK patterns for DevOps Agent operations. No special authentication or complex setup is required - just use your standard AWS credentials.

Prerequisites
-------------

- Python 3.8 or later
- AWS credentials configured (via AWS CLI, environment variables, or IAM roles)
- Access to AWS DevOps Agent service

Basic Usage
-----------

Import the library and use standard boto3 patterns:

.. code-block:: python

   import devopsagent_api  # Registers the service
   import boto3

   # Create a client using standard boto3 patterns
   client = boto3.client('community-devops-agent', region_name='us-east-1')

   # List tasks with filtering
   response = client.list_tasks(
       agentSpaceId='your-agent-space-uuid',
       filter={'status': ['IN_PROGRESS', 'PENDING_START']}
   )

   for task in response['tasks']:
       print(f"Task: {task['title']} - Status: {task['status']}")

Using Configuration Module (Recommended)
-----------------------------------------

For more advanced usage with environment variable support and validation:

.. code-block:: python

   import devopsagent_api  # Registers the service
   from examples.config import get_config

   # Get configuration with environment variable support
   config = get_config()

   # Create configured client
   client = config.get_client()

   # List tasks using configured settings
   response = client.list_tasks(
       agentSpaceId=config.agent_space_id,
       filter={'status': ['IN_PROGRESS', 'PENDING_START']}
   )

   for task in response['tasks']:
       print(f"Task: {task['title']} - Status: {task['status']}")

Core Features
-------------

**Native boto3 Integration**
   - Standard boto3 client creation: ``boto3.client('community-devops-agent')``
   - Automatic pagination with ``client.get_paginator()``
   - Waiters for long-running operations: ``client.get_waiter()``
   - Built-in retry logic and error handling

**Complete API Coverage**
   - **Task Management**: Create, list, get, and update tasks
   - **Goal Management**: Automated workflow management
   - **Recommendation Engine**: AI-generated improvement suggestions
   - **Journal API**: Execution history and investigation records
   - **Topology API**: GraphQL infrastructure discovery
   - **Support Integration**: AWS Support case management

**Type Safety & Validation**
   - Full Pydantic model validation
   - Type hints throughout the codebase
   - IDE autocomplete support
   - Runtime data validation

Next Steps
----------

- :doc:`installation` - How to install the library
- :doc:`configuration` - Configuration options and environment variables
- :doc:`examples` - Complete usage examples
- :doc:`api_reference` - Detailed API documentation
