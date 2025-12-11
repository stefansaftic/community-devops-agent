#!/usr/bin/env python3
"""
List Agent Spaces Example for AWS DevOps Agent Control Plane Service.

This script demonstrates how to list agent spaces using the community-aidevops service.
Agent spaces are containers for organizing AI-powered development operations, service
associations, and operator applications.
"""

import boto3
import devopsagent_api
from datetime import datetime
from devopsagent_api.exceptions import DevOpsAgentError
from botocore.exceptions import EndpointConnectionError
import argparse
import sys


def format_timestamp(timestamp_str):
    """Format ISO timestamp for display."""
    if not timestamp_str or timestamp_str == 'N/A':
        return 'N/A'

    try:
        # Handle different timestamp formats
        if isinstance(timestamp_str, str):
            # Remove 'Z' suffix and add UTC offset
            timestamp_str = timestamp_str.replace('Z', '+00:00')
            dt = datetime.fromisoformat(timestamp_str)
            return dt.strftime('%Y-%m-%d %H:%M:%S UTC')
        elif isinstance(timestamp_str, datetime):
            return timestamp_str.strftime('%Y-%m-%d %H:%M:%S UTC')
        else:
            return str(timestamp_str)
    except (ValueError, AttributeError, TypeError):
        return str(timestamp_str)


def display_agent_space(space):
    """Display formatted agent space information."""
    print(f"\n📁 Agent Space: {space.get('name', 'Unnamed')}")
    print(f"   ID: {space.get('agentSpaceId', 'N/A')}")
    print(f"   Created: {format_timestamp(space.get('createdAt', 'N/A'))}")
    print(f"   Updated: {format_timestamp(space.get('updatedAt', 'N/A'))}")

    if space.get('description'):
        print(f"   Description: {space['description']}")

    if space.get('encryptionKeyId'):
        print(f"   Encryption Key: {space['encryptionKeyId']}")


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="List Agent Spaces using AWS DevOps Agent Control Plane Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python list_agent_spaces.py
  python list_agent_spaces.py --profile my-profile
  python list_agent_spaces.py --profile dev --region us-west-2
  python list_agent_spaces.py --try-api-call  # Actually call AWS API
        """
    )

    parser.add_argument(
        '--profile',
        help='AWS profile name to use (default: default profile)'
    )

    parser.add_argument(
        '--region',
        default='us-east-1',
        help='AWS region to use (default: us-east-1)'
    )

    parser.add_argument(
        '--try-api-call',
        action='store_true',
        help='Actually attempt the list_agent_spaces API call (requires valid AWS credentials and permissions)'
    )

    return parser.parse_args()


def main():
    """Demonstrate listing agent spaces using the AWS DevOps Agent Control Plane service."""

    # Parse command line arguments
    args = parse_args()

    print("🤖 AWS DevOps Agent Control Plane - List Agent Spaces Example")
    print("=" * 70)
    print(f"📍 Region: {args.region}")
    if args.profile:
        print(f"👤 Profile: {args.profile}")
    else:
        print("👤 Profile: default")

    # Check service registration
    print("\n1. Service Registration Check")
    print("-" * 35)
    try:
        # Import to trigger service registration
        import devopsagent_api

        # Check if community-aidevops is available
        session = boto3.Session()
        available_services = session.get_available_services()

        if 'community-aidevops' in available_services:
            print("✅ community-aidevops service is registered and available")
        else:
            print("❌ community-aidevops service not found in available services")
            print("Available services:", [s for s in available_services if 'community' in s])
            return

    except Exception as e:
        print(f"❌ Service registration check failed: {e}")
        return

    # Create client
    print("\n2. Creating AWS DevOps Agent Control Plane Client")
    print("-" * 50)

    # Create session first to validate credentials
    try:
        if args.profile:
            session = boto3.Session(profile_name=args.profile)
            print(f"✅ Session created with profile '{args.profile}'")
        else:
            session = boto3.Session()
            print("✅ Session created with default credentials")

        # Validate credentials by checking if we can get caller identity
        sts_client = session.client('sts', region_name=args.region)
        try:
            identity = sts_client.get_caller_identity()
            account_id = identity.get('Account')
            user_arn = identity.get('Arn')
            print(f"✅ Credentials validated - Account: {account_id}")
            print(f"   User/Role: {user_arn.split('/')[-1] if '/' in user_arn else user_arn.split(':')[-1]}")

            # Check if credentials might be expired (basic check)
            # Note: This is a simple check, real expiration detection requires token inspection
            print("   ✅ Credentials appear to be valid")

        except Exception as cred_error:
            print(f"⚠️  Credential validation failed: {cred_error}")
            print("   This may indicate expired or invalid credentials")
            print("   Try refreshing your AWS credentials or checking your profile configuration")
            return

    except Exception as e:
        print(f"❌ Failed to create session: {e}")
        if "could not be found" in str(e).lower():
            print(f"   Profile '{args.profile}' not found. Check your AWS credentials file.")
            print("   Available profiles can be listed with: aws configure list-profiles")
        elif "unable to locate credentials" in str(e).lower():
            print("   No AWS credentials found. Configure credentials using:")
            print("   • aws configure (for default profile)")
            print("   • aws configure --profile <name> (for named profile)")
        return

    # Create the community-aidevops client
    try:
        client = session.client('community-aidevops', region_name=args.region)
        print(f"✅ community-aidevops client created successfully")
        print(f"   Service: {client.meta.service_model.service_name}")
        print(f"   API Version: {client.meta.service_model.api_version}")
        print(f"   Region: {args.region}")

    except Exception as e:
        print(f"❌ Failed to create community-aidevops client: {e}")
        return

    # Show alternative credential methods
    print("\n🔑 Other credential methods:")
    print("   • Environment variables: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY")
    print("   • AWS credentials file: ~/.aws/credentials")
    print("   • IAM roles (when running on EC2)")
    print("   • AWS CLI configuration")
    print(f"   • Command line: --profile <name> --region <region>")

    # List available operations
    print("\n3. Available Operations in AWS DevOps Agent Control Plane")
    print("-" * 55)
    operations = client.meta.service_model.operation_names
    print(f"Total operations available: {len(operations)}")

    # Group operations by category
    agent_space_ops = [op for op in operations if 'AgentSpace' in op]
    association_ops = [op for op in operations if 'Association' in op]
    service_ops = [op for op in operations if 'Service' in op and 'Association' not in op]
    operator_ops = [op for op in operations if 'Operator' in op]

    print(f"• Agent Space operations: {len(agent_space_ops)}")
    print(f"• Association operations: {len(association_ops)}")
    print(f"• Service operations: {len(service_ops)}")
    print(f"• Operator operations: {len(operator_ops)}")

    # Demonstrate ListAgentSpaces operation
    print("\n4. Listing Agent Spaces")
    print("-" * 25)
    try:
        # Call ListAgentSpaces with pagination support
        paginator = client.get_paginator('list_agent_spaces')
        print("✅ Paginator created successfully for list_agent_spaces")
        print("   Pagination configured with input_token: nextToken, output_token: nextToken")
        print("   Limit key: maxResults, Result key: agentSpaces")

        # Note: Actual API call would require AWS credentials
        print("\n📋 Note: To actually list agent spaces, you would call:")
        print("   page_iterator = paginator.paginate(PaginationConfig={'MaxItems': 50, 'PageSize': 10})")
        print("   for page in page_iterator:")
        print("       for space in page['agentSpaces']:")
        print("           print(space['name'])")

    except Exception as e:
        print(f"❌ Error setting up paginator: {e}")
        print(f"   Error type: {type(e).__name__}")

    # Attempt actual API call if requested
    if args.try_api_call:
        print("\n5. Attempting Actual API Call")
        print("-" * 32)
        try:
            print("📞 Calling list_agent_spaces()...")
            response = client.list_agent_spaces(maxResults=10)

            agent_spaces = response.get('agentSpaces', [])
            next_token = response.get('nextToken')

            print(f"✅ API call successful! Found {len(agent_spaces)} agent spaces")

            if agent_spaces:
                print("\n📋 Agent Spaces:")
                for space in agent_spaces:
                    display_agent_space(space)
            else:
                print("\n📭 No agent spaces found in this account/region")
                print("   Agent spaces are containers for organizing AI-powered development operations.")

            if next_token:
                print(f"\n📄 Next page token available: {next_token[:20]}...")

        except client.exceptions.AccessDeniedException as e:
            print(f"🔒 Access denied: {e}")
            print("   You don't have permission to list agent spaces.")
            print("   Required IAM permission: aidevops:ListAgentSpaces")
        except client.exceptions.ThrottlingException as e:
            print(f"⏱️  Request throttled: {e}")
            print("   Too many requests. Please wait and try again.")
        except client.exceptions.InternalServerException as e:
            print(f"🔧 AWS service error: {e}")
            print("   There was an internal error in the AWS service.")
        except EndpointConnectionError as e:
            print(f"🌐 Endpoint connection error: {e}")
            print("   Could not connect to the service endpoint.")
            print(f"   Endpoint being used: {client._endpoint.host}")
            print("   This may indicate:")
            print("   • The service is not available in this region")
            print("   • The service is not yet publicly available")
            print("   • Network connectivity issues")
            print("   • Service endpoint configuration issues")
            print("\n   💡 Try a different region:")
            print("   python examples/list_agent_spaces.py --region us-west-2 --try-api-call")
            print("   python examples/list_agent_spaces.py --region eu-west-1 --try-api-call")
        except Exception as e:
            print(f"❌ API call failed: {e}")
            print(f"   Error type: {type(e).__name__}")

            # Additional diagnostic information
            print("\n🔍 Diagnostic information:")
            print(f"   Client region: {client.meta.region_name}")
            print(f"   Service name: {client.meta.service_model.service_name}")
            print(f"   API version: {client.meta.service_model.api_version}")
            print(f"   Endpoint URL: {client._endpoint.host}")
            print(f"   Operation called: list_agent_spaces")

            # Try to get more details about the request
            try:
                import botocore.awsrequest
                print(f"   Request method: {client._endpoint._send_request.__name__ if hasattr(client._endpoint, '_send_request') else 'Unknown'}")
            except:
                pass
    else:
        # Demonstrate direct API call (without pagination)
        print("\n5. Direct API Call Example")
        print("-" * 30)
        print("📋 Direct API call signature:")
        print("   response = client.list_agent_spaces(")
        print("       maxResults=5,  # Optional: limit results")
        print("       nextToken='...'  # Optional: for pagination")
        print("   )")
        print()
        print("📤 Response structure:")
        print("   {")
        print("       'agentSpaces': [")
        print("           {")
        print("               'agentSpaceId': 'string',")
        print("               'name': 'string',")
        print("               'description': 'string',  # Optional")
        print("               'createdAt': 'timestamp',")
        print("               'updatedAt': 'timestamp',")
        print("               'encryptionKeyId': 'string'  # Optional")
        print("           }")
        print("       ],")
        print("       'nextToken': 'string'  # Optional, for pagination")
        print("   }")
        print()
        print("⚠️  Note: Actual API calls require AWS credentials and appropriate IAM permissions")
        print("💡 Use --try-api-call flag to attempt the actual API call")

    # Show operation details
    print("\n6. ListAgentSpaces Operation Details")
    print("-" * 40)
    try:
        operation_model = client.meta.service_model.operation_model('ListAgentSpaces')
        input_shape = operation_model.input_shape

        print("📝 Input parameters:")
        if input_shape and input_shape.members:
            for param_name, param_shape in input_shape.members.items():
                required = param_name in (input_shape.required_members or [])
                param_type = param_shape.type_name
                print(f"   • {param_name} ({param_type}) {'[Required]' if required else '[Optional]'}")

        output_shape = operation_model.output_shape
        print("\n📤 Output structure:")
        if output_shape and output_shape.members:
            for param_name, param_shape in output_shape.members.items():
                param_type = param_shape.type_name
                print(f"   • {param_name} ({param_type})")

    except Exception as e:
        print(f"❌ Error getting operation details: {e}")

    # Usage examples
    print("\n7. Usage Examples")
    print("-" * 18)
    print("🔧 Basic usage:")
    print("   client = boto3.client('community-aidevops', region_name='us-east-1')")
    print("   response = client.list_agent_spaces()")
    print()
    print("🔧 With pagination:")
    print("   paginator = client.get_paginator('list_agent_spaces')")
    print("   for page in paginator.paginate():")
    print("       for space in page['agentSpaces']:")
    print("           print(space['name'])")
    print()
    print("🔧 With error handling:")
    print("   try:")
    print("       response = client.list_agent_spaces()")
    print("   except client.exceptions.AccessDeniedException:")
    print("       print('Insufficient permissions')")
    print("   except client.exceptions.ThrottlingException:")
    print("       print('Rate limited, try again later')")

    print("\n🎉 Agent spaces listing example complete!")
    print("\n💡 Next steps:")
    print("• Create an agent space: client.create_agent_space(name='my-space')")
    print("• Get specific space: client.get_agent_space(agentSpaceId='...')")
    print("• Associate services: client.associate_service(agentSpaceId='...', serviceId='...')")


if __name__ == "__main__":
    main()
