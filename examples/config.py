#!/usr/bin/env python3
"""
Configuration utilities for DevOps Agent API examples.

This module provides centralized configuration management for examples,
including environment variable handling, service metadata discovery,
and sensible defaults.
"""

import os
import boto3
import devopsagent_api
from typing import Dict, List, Optional, Any


class ExampleConfig:
    """Configuration manager for examples."""

    def __init__(self):
        """Initialize configuration with environment variables and defaults."""
        self._region = os.getenv('AWS_REGION', 'us-east-1')
        self._agent_space_id = os.getenv('AGENT_SPACE_ID')
        self._user_id = os.getenv('USER_ID', 'example-user')
        self._poll_interval = int(os.getenv('POLL_INTERVAL', '2'))
        self._default_limit = int(os.getenv('DEFAULT_LIMIT', '10'))
        self._timeout_seconds = int(os.getenv('TIMEOUT_SECONDS', '60'))
        self._max_checks = int(os.getenv('MAX_CHECKS', '10'))

        # Cached service metadata
        self._waiters = None
        self._paginators = None
        self._operations = None

    @property
    def region(self) -> str:
        """Get AWS region."""
        return self._region

    @property
    def agent_space_id(self) -> Optional[str]:
        """Get agent space ID."""
        return self._agent_space_id

    @property
    def user_id(self) -> str:
        """Get user ID."""
        return self._user_id

    @property
    def poll_interval(self) -> int:
        """Get polling interval in seconds."""
        return self._poll_interval

    @property
    def default_limit(self) -> int:
        """Get default pagination limit."""
        return self._default_limit

    @property
    def timeout_seconds(self) -> int:
        """Get default timeout in seconds."""
        return self._timeout_seconds

    @property
    def max_checks(self) -> int:
        """Get maximum number of status checks."""
        return self._max_checks

    def get_client(self) -> boto3.client:
        """Create and return a configured boto3 client."""
        return boto3.client('community-devops-agent', region_name=self.region)

    def get_available_waiters(self) -> List[str]:
        """Get list of available waiters from service metadata."""
        if self._waiters is None:
            try:
                client = self.get_client()
                # Try to get waiter names by attempting to create them
                potential_waiters = [
                    'task_completed', 'task_failed', 'task_started',
                    'execution_completed', 'execution_failed'
                ]
                available = []
                for waiter_name in potential_waiters:
                    try:
                        client.get_waiter(waiter_name)
                        available.append(waiter_name)
                    except Exception:
                        continue
                self._waiters = available
            except Exception:
                # Fallback to known waiters
                self._waiters = ['task_completed', 'task_failed', 'task_started']

        return self._waiters

    def get_available_paginators(self) -> List[str]:
        """Get list of available paginators from service metadata."""
        if self._paginators is None:
            try:
                client = self.get_client()
                potential_paginators = [
                    'list_tasks', 'list_executions', 'get_journal_records',
                    'list_goals', 'list_recommendations'
                ]
                available = []
                for paginator_name in potential_paginators:
                    try:
                        client.get_paginator(paginator_name)
                        available.append(paginator_name)
                    except Exception:
                        continue
                self._paginators = available
            except Exception:
                # Fallback to known paginators
                self._paginators = ['list_tasks', 'list_executions', 'get_journal_records']

        return self._paginators

    def get_operations_by_category(self) -> Dict[str, List[str]]:
        """Get operations grouped by category."""
        if self._operations is None:
            try:
                client = self.get_client()
                operations = client.meta.service_model.operation_names

                # Group operations by category
                task_ops = [op for op in operations if 'task' in op.lower()]
                journal_ops = [op for op in operations if any(x in op.lower() for x in ['journal', 'execution'])]
                goal_ops = [op for op in operations if any(x in op.lower() for x in ['goal', 'recommendation'])]
                other_ops = [op for op in operations if op not in task_ops + journal_ops + goal_ops]

                self._operations = {
                    'Task Management': sorted(task_ops),
                    'Journal & Execution': sorted(journal_ops),
                    'Goals & Recommendations': sorted(goal_ops),
                    'Topology & Support': sorted(other_ops)
                }
            except Exception:
                # Fallback to known operations
                self._operations = {
                    'Task Management': ['CreateTask', 'GetTask', 'ListTasks', 'UpdateTask'],
                    'Journal & Execution': ['GetJournalRecords', 'ListExecutions'],
                    'Goals & Recommendations': ['ListGoals', 'ListRecommendations', 'GetRecommendation', 'UpdateRecommendation'],
                    'Topology & Support': ['QueryTopology', 'GetSupportLevel', 'CreateSupportChat', 'EndSupportChat']
                }

        return self._operations

    def validate_configuration(self) -> List[str]:
        """Validate current configuration and return any issues."""
        issues = []

        if not self.agent_space_id:
            issues.append("AGENT_SPACE_ID environment variable not set (required for most operations)")

        if not devopsagent_api.is_service_registered():
            issues.append("Service registration failed - check dependencies")

        return issues

    def print_configuration(self):
        """Print current configuration for debugging."""
        print("🔧 Example Configuration")
        print("-" * 30)
        print(f"AWS Region: {self.region}")
        print(f"Agent Space ID: {self.agent_space_id or 'Not set'}")
        print(f"User ID: {self.user_id}")
        print(f"Poll Interval: {self.poll_interval}s")
        print(f"Default Limit: {self.default_limit}")
        print(f"Timeout: {self.timeout_seconds}s")
        print(f"Max Checks: {self.max_checks}")

        issues = self.validate_configuration()
        if issues:
            print("\n⚠️  Configuration Issues:")
            for issue in issues:
                print(f"  • {issue}")
        else:
            print("\n✅ Configuration looks good")


# Global configuration instance
config = ExampleConfig()


def get_config() -> ExampleConfig:
    """Get the global configuration instance."""
    return config
