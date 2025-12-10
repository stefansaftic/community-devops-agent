#!/usr/bin/env python3
"""
PyPI Publishing Script for devopsagent-api

This script builds and publishes the package to PyPI.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    """Run a command and return True if successful."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main publishing workflow."""
    print("🚀 Publishing devopsagent-api to PyPI")
    print("=" * 50)

    # Check if we're in the right directory
    if not Path("pyproject.toml").exists():
        print("❌ Error: pyproject.toml not found. Run this script from the project root.")
        sys.exit(1)

    # Clean previous builds
    if Path("dist").exists():
        print("🧹 Cleaning previous builds...")
        import shutil
        shutil.rmtree("dist")

    # Install build dependencies
    if not run_command("pip install build twine", "Installing build tools"):
        sys.exit(1)

    # Build the package
    if not run_command("python -m build", "Building package"):
        sys.exit(1)

    # Check what was built
    dist_files = list(Path("dist").glob("*"))
    if not dist_files:
        print("❌ Error: No distribution files found in dist/")
        sys.exit(1)

    print(f"📦 Built files: {[f.name for f in dist_files]}")

    # Ask user which repository to upload to
    while True:
        choice = input("\n📤 Upload to:\n1. TestPyPI (test.pypi.org)\n2. Production PyPI (pypi.org)\n3. Cancel\nChoose (1-3): ").strip()

        if choice == "1":
            repo = "testpypi"
            repo_url = "https://test.pypi.org/"
            break
        elif choice == "2":
            repo = "pypi"
            repo_url = "https://pypi.org/"
            break
        elif choice == "3":
            print("❌ Publishing cancelled")
            sys.exit(0)
        else:
            print("❌ Invalid choice. Please enter 1, 2, or 3.")

    # Confirm upload
    confirm = input(f"\n⚠️  About to upload to {repo_url}\nContinue? (y/N): ").strip().lower()
    if confirm not in ["y", "yes"]:
        print("❌ Publishing cancelled")
        sys.exit(0)

    # Upload to PyPI
    cmd = f"twine upload --repository {repo} dist/*"
    if run_command(cmd, f"Uploading to {repo}"):
        print(f"\n🎉 Success! Package uploaded to {repo_url}")
        if repo == "testpypi":
            print("🧪 Test your package: pip install --index-url https://test.pypi.org/simple/ devopsagent-api")
        else:
            print("📦 Install your package: pip install devopsagent-api")
    else:
        print("\n❌ Upload failed!")
        if repo == "testpypi":
            print("\n🔧 Troubleshooting for TestPyPI:")
            print("1. Check your API token is valid: https://test.pypi.org/manage/account/#api-tokens")
            print("2. Make sure you have 'Upload permissions' for the token")
            print("3. Try regenerating the token if it's expired")
            print("4. Verify you're using the correct TestPyPI token (different from production PyPI)")
        else:
            print("\n🔧 Troubleshooting for PyPI:")
            print("1. Check your API token is valid: https://pypi.org/manage/account/#api-tokens")
            print("2. Make sure you have 'Upload permissions' for the token")
            print("3. Try regenerating the token if it's expired")
        print("\n💡 To update your API token:")
        print("1. Go to https://pypi.org/manage/account/#api-tokens (or test.pypi.org for TestPyPI)")
        print("2. Generate a new token with 'Upload permissions'")
        print("3. Update the password field in ~/.pypirc with the new token")
        sys.exit(1)

if __name__ == "__main__":
    main()
