# DevOps Agent API Examples

This directory contains comprehensive examples demonstrating how to use the Community DevOps Agent API boto3 integration.

## 📋 Examples Overview

| Example | Description | Demonstrates |
|---------|-------------|--------------|
| [`basic_usage.py`](./basic_usage.py) | **Start here** - Service registration, client creation, available operations | Core boto3 integration, service discovery, configuration options |
| [`list_agent_spaces.py`](./list_agent_spaces.py) | 🎉 **NEW** - AWS DevOps Agent Control Plane agent spaces | Agent space management, credential validation, endpoint troubleshooting |
| [`list_tasks.py`](./list_tasks.py) | ✅ **Task listing with filtering, sorting, and pagination** | Task operations, filtering, automatic pagination, performance comparison |
| [`get_task.py`](./get_task.py) | ✅ **Individual task retrieval, monitoring, and updates** | Task details, status monitoring, waiters, status updates |
| [`query_journal.py`](./query_journal.py) | Journal record queries and execution tracking | Journal API, execution listing, content parsing |
| [`topology_discovery.py`](./topology_discovery.py) | GraphQL topology queries for infrastructure discovery | Topology API, GraphQL operations, resource relationships |
| [`complete_workflow.py`](./complete_workflow.py) | End-to-end investigation workflow | Complete workflow integration, multiple API operations |
| [`knowledgebase_management.py`](./knowledgebase_management.py) | ✅ **Knowledgebase CRUD operations** | Create/manage runbooks, guides, documentation with lifecycle management |

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+** installed
2. **AWS credentials configured** (one of):
   - AWS CLI configured: `aws configure`
   - Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
   - IAM role (if running on EC2/ECS/Lambda)
   - AWS credentials file: `~/.aws/credentials`

3. **Install the library**:
   ```bash
   # From project root
   pip install -e .

   # Or install in development mode
   pip install -e ".[dev]"
   ```

### Running Examples

```bash
# Make sure you're in the project root directory
cd /path/to/devopsagent-api

# Run basic usage example (start here)
python examples/basic_usage.py

# Run task operations example
python examples/list_tasks.py

# Run with custom agent space ID
AGENT_SPACE_ID=your-agent-space-uuid python examples/list_tasks.py
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AGENT_SPACE_ID` | Your DevOps Agent space UUID | None (required for API calls) |
| `AWS_REGION` | AWS region for API calls | `us-east-1` |
| `AWS_PROFILE` | AWS CLI profile to use | Default profile |
| `USER_ID` | User ID for chat messages | `example-user` |
| `POLL_INTERVAL` | Polling interval in seconds | `2` |
| `DEFAULT_LIMIT` | Default pagination limit | `10` |
| `TIMEOUT_SECONDS` | Default timeout in seconds | `60` |
| `MAX_CHECKS` | Maximum number of status checks | `10` |

### AWS Credentials Setup

**Option 1: AWS CLI**
```bash
aws configure
# Enter your AWS Access Key ID, Secret Access Key, and default region
```

**Option 2: Environment Variables**
```bash
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_REGION=us-east-1
```

**Option 3: AWS Credentials File**
```bash
# ~/.aws/credentials
[default]
aws_access_key_id = your-access-key
aws_secret_access_key = your-secret-key

# ~/.aws/config
[default]
region = us-east-1
```

### Configuration Module

All examples now use a centralized configuration module (`config.py`) that provides:

- **Dynamic service discovery**: Automatically detects available waiters, paginators, and operations
- **Environment variable support**: All configuration values can be overridden via environment variables
- **Validation**: Checks for required settings and service registration
- **Consistent defaults**: Sensible defaults for all configuration options

**Key features:**
- Region configuration from `AWS_REGION` (default: `us-east-1`)
- Agent space ID from `AGENT_SPACE_ID` (required for most operations)
- Configurable polling intervals, timeouts, and limits
- Automatic service metadata discovery
- Configuration validation and helpful error messages

**Usage in examples:**
```python
from config import get_config

config = get_config()
config.print_configuration()  # Shows current settings

client = config.get_client()  # Creates configured boto3 client
```

## 📖 Example Details

### basic_usage.py - Service Registration & Discovery

**What it demonstrates:**
- Service registration status checking
- boto3 client creation patterns
- Available operations discovery
- Paginator and waiter availability
- Client configuration options
- Session-based usage
- Error handling overview

**Key takeaways:**
- Import `devopsagent_api` before using boto3
- Service name: `'community-devops-agent'`
- All standard boto3 features work (paginators, waiters, config)

### list_agent_spaces.py - AWS DevOps Agent Control Plane

**What it demonstrates:**
- AWS DevOps Agent Control Plane service integration (`community-aidevops`)
- Agent space listing and management operations
- Comprehensive credential validation and troubleshooting
- Endpoint connection error diagnosis and resolution
- Multiple AWS authentication methods (profiles, regions)
- Service-specific error handling and recovery suggestions

**Key features:**
- **Dual Service Support**: Demonstrates both `community-devops-agent` and `community-aidevops` services
- **Credential Validation**: Uses STS to validate AWS credentials before API calls
- **Endpoint Troubleshooting**: Detailed diagnostics for connection issues
- **Profile Support**: Command-line profile and region selection
- **Error Recovery**: Specific guidance for different error types

**Usage:**
```bash
# Basic usage with default credentials
python examples/list_agent_spaces.py

# With specific AWS profile
python examples/list_agent_spaces.py --profile my-profile

# With different region
python examples/list_agent_spaces.py --region us-west-2

# Actually perform API call (requires valid credentials)
python examples/list_agent_spaces.py --try-api-call
```

**What it covers:**
- Service registration for multiple services
- Client creation patterns for different services
- Credential validation using AWS STS
- Comprehensive error handling (AccessDenied, Throttling, EndpointConnectionError)
- Agent space data formatting and display
- Troubleshooting guidance for common issues

**Key takeaways:**
- Two separate services: `community-devops-agent` (tasks) and `community-aidevops` (agent spaces)
- Always validate credentials before troubleshooting API issues
- Endpoint URLs are critical - wrong endpoint = connection failure
- Use `--try-api-call` flag to actually test API connectivity

### list_tasks.py - Task Management

**What it demonstrates:**
- Task listing with filtering and sorting
- Automatic pagination with boto3 paginators
- Task status filtering
- Priority-based sorting
- Error handling for API calls

**Usage:**
```bash
# List all tasks
python examples/list_tasks.py

# List with custom agent space
AGENT_SPACE_ID=your-uuid python examples/list_tasks.py
```

### get_task.py - Individual Task Operations

**What it demonstrates:**
- Retrieving specific task details
- Task status monitoring
- Task updates (status changes)
- Waiter usage for task completion
- Error handling for missing resources

### query_journal.py - Journal & Execution Tracking

**What it demonstrates:**
- Execution listing for tasks
- Journal record queries with filtering
- Content parsing for different record types
- Pagination for large result sets
- Structured data extraction

### topology_discovery.py - Infrastructure Discovery

**What it demonstrates:**
- GraphQL query construction
- Topology data retrieval
- Resource relationship mapping
- Node and edge processing
- Complex query variables

### complete_workflow.py - End-to-End Workflow

**What it demonstrates:**
- Complete investigation workflow
- Combining multiple API operations
- Error handling and recovery
- Progress tracking
- Report generation

### knowledgebase_management.py - Knowledgebase Management

**What it demonstrates:**
- Complete CRUD operations for knowledge items
- Creating runbooks and troubleshooting guides
- Content management with markdown support
- Lifecycle status management (DRAFT → PUBLISHED → ARCHIVED)
- Advanced filtering and searching
- Interactive management interface
- Specialized helper methods for common knowledge types

**Usage:**
```bash
# Interactive mode
python examples/knowledgebase_management.py

# Demo mode (creates sample content)
python examples/knowledgebase_management.py --demo
```

**Key features:**
- **Runbook Creation**: Structured operational procedures with prerequisites and steps
- **Troubleshooting Guides**: Problem diagnosis with multiple solution approaches
- **Content Types**: Support for markdown, text, and custom content formats
- **Lifecycle Management**: Draft, review, published, archived, and deprecated states
- **Advanced Filtering**: By type, status, date ranges, and custom properties
- **Statistics**: Knowledgebase analytics and reporting

## 🛠️ Development Setup

### Running Examples in Development

```bash
# Install in development mode
pip install -e ".[dev]"

# Run examples with verbose logging
PYTHONPATH=. python -c "import logging; logging.basicConfig(level=logging.DEBUG)" examples/basic_usage.py

# Run specific example
python examples/basic_usage.py
```

### Testing Examples

```bash
# Run all examples (requires valid AWS credentials)
for example in examples/*.py; do
    echo "Running $example..."
    python "$example" || echo "Failed: $example"
done
```

### Modifying Examples

Each example is self-contained and well-documented. To modify:

1. Update the example file
2. Test with valid AWS credentials
3. Update this README if needed
4. Ensure error handling covers edge cases

## 🔍 Troubleshooting

### Common Issues

**"Service registration failed"**
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Ensure you're importing `devopsagent_api` before using boto3

**"No AWS credentials found"**
- Run `aws configure` to set up credentials
- Check environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
- Verify IAM permissions for DevOps Agent API

**"ResourceNotFoundException"**
- Verify `AGENT_SPACE_ID` is correct
- Check that the agent space exists and is accessible
- Ensure your AWS account has DevOps Agent enabled

**"ThrottlingException"**
- API calls are rate limited
- Implement exponential backoff
- Reduce request frequency

**"UnauthorizedException"**
- Check AWS credentials are valid and not expired
- Verify IAM permissions include DevOps Agent access
- Ensure correct region is being used

### Debug Mode

Enable debug logging for troubleshooting:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

import devopsagent_api
import boto3

client = boto3.client('community-devops-agent', region_name='us-east-1')
```

### Getting Help

- Check the main [README.md](../README.md) for installation instructions
- Open an issue on GitHub for bugs or feature requests

## 📊 Example Output

### Basic Usage Example Output
```
🤖 Community DevOps Agent API - Basic Usage Examples
============================================================

1. Service Registration Status
------------------------------
✅ Service successfully registered with boto3

2. Client Creation
------------------------------
✅ Client created successfully
   Service name: community-devops-agent
   API version: 2025-12-09
   Endpoint: https://dp.aidevops.us-east-1.api.aws

3. Available Operations
------------------------------
Total operations available: 14

Task Management:
  • CreateTask
  • GetTask
  • ListTasks
  • UpdateTask

Journal & Execution:
  • GetJournalRecords
  • ListExecutions

Goals & Recommendations:
  • ListGoals
  • ListRecommendations
  • GetRecommendation
  • UpdateRecommendation

Topology & Support:
  • QueryTopology
  • GetSupportLevel
  • CreateSupportChat
  • EndSupportChat

[... continues with paginators, waiters, configuration options ...]
```

## 🎯 Learning Path

1. **Start**: Run `basic_usage.py` to understand the library basics
2. **Agent Spaces**: Try `list_agent_spaces.py` for AWS DevOps Agent Control Plane operations
3. **Tasks**: Use `list_tasks.py` and `get_task.py` for task operations
4. **Investigation**: Try `query_journal.py` for execution tracking
5. **Infrastructure**: Explore `topology_discovery.py` for resource discovery
6. **Knowledge**: Learn `knowledgebase_management.py` for documentation and runbooks
7. **Workflow**: Study `complete_workflow.py` for end-to-end usage

## 🤝 Contributing

When adding new examples:

1. Follow the existing code style and patterns
2. Include comprehensive error handling
3. Add docstrings and comments
4. Update this README with the new example
5. Test with valid AWS credentials
6. Ensure cross-platform compatibility

---

**Note**: These examples require valid AWS credentials and access to the DevOps Agent API. Some operations may not be available depending on your AWS account configuration and permissions.
