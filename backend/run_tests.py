#!/usr/bin/env python3
"""
Test runner script for backend tests.
"""
import subprocess
import sys
import os

def run_command(command, description):
    """Run a command and handle errors."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print(f"{'='*60}")
    
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"❌ Error in {description}")
        print(f"STDOUT: {result.stdout}")
        print(f"STDERR: {result.stderr}")
        return False
    else:
        print(f"✅ {description} completed successfully")
        if result.stdout:
            print(result.stdout)
        return True

def main():
    """Run all backend tests."""
    print("🧪 Running Backend Tests")
    print("=" * 60)
    
    # Change to backend directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Install test dependencies
    if not run_command("pip install -r requirements-test.txt", "Installing test dependencies"):
        sys.exit(1)
    
    # Run unit tests
    if not run_command("pytest tests/test_cache_service.py -v", "Cache Service Unit Tests"):
        sys.exit(1)
    
    if not run_command("pytest tests/test_sql_service.py -v", "SQL Service Unit Tests"):
        sys.exit(1)
    
    if not run_command("pytest tests/test_agent_service.py -v", "Agent Service Unit Tests"):
        sys.exit(1)
    
    # Run integration tests
    if not run_command("pytest tests/test_api_integration.py -v", "API Integration Tests"):
        sys.exit(1)
    
    # Run all tests with coverage
    if not run_command("pytest tests/ --cov=app --cov-report=html", "All Tests with Coverage"):
        sys.exit(1)
    
    print("\n🎉 All tests passed successfully!")
    print("📊 Coverage report generated in htmlcov/index.html")

if __name__ == "__main__":
    main()
