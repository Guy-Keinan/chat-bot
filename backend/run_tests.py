#!/usr/bin/env python3
"""
Test runner script for V2 Backend
Provides different test execution options with coverage reporting
"""
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"🔧 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=False)
        print(f"✅ {description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        return False


def install_test_dependencies():
    """Install test dependencies"""
    return run_command(
        "pip install -r requirements-test.txt",
        "Installing test dependencies"
    )


def run_all_tests():
    """Run all tests with coverage"""
    return run_command(
        "pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing --cov-fail-under=85",
        "Running all tests with coverage"
    )


def run_unit_tests():
    """Run unit tests only"""
    return run_command(
        "pytest tests/test_agents_comprehensive.py tests/test_google_gemini_integration.py -v -m 'not integration'",
        "Running unit tests"
    )


def run_integration_tests():
    """Run integration tests only"""
    return run_command(
        "pytest tests/test_api_v2.py tests/test_chat_service_v2.py tests/test_mcp_nhtsa_integration.py tests/test_integration_full.py -v -m integration",
        "Running integration tests"
    )


def run_agent_tests():
    """Run agent tests only"""
    return run_command(
        "pytest tests/test_agents_comprehensive.py -v -m agent",
        "Running agent tests"
    )


def run_api_tests():
    """Run API tests only"""
    return run_command(
        "pytest tests/test_api_v2.py -v -m api",
        "Running API tests"
    )


def run_mcp_tests():
    """Run MCP tests only"""
    return run_command(
        "pytest tests/test_mcp_nhtsa_integration.py -v -m mcp",
        "Running MCP tests"
    )


def run_gemini_tests():
    """Run Google Gemini tests only"""
    return run_command(
        "pytest tests/test_google_gemini_integration.py -v -m gemini",
        "Running Google Gemini tests"
    )


def run_coverage_report():
    """Generate coverage report"""
    return run_command(
        "pytest tests/ --cov=app --cov-report=html --cov-report=term-missing --quiet",
        "Generating coverage report"
    )


def run_specific_test(test_file):
    """Run a specific test file"""
    return run_command(
        f"pytest {test_file} -v",
        f"Running specific test: {test_file}"
    )


def run_fast_tests():
    """Run fast tests only (skip slow tests)"""
    return run_command(
        "pytest tests/ -v -m 'not slow' --cov=app --cov-report=term-missing",
        "Running fast tests only"
    )


def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="V2 Backend Test Runner")
    parser.add_argument(
        "test_type",
        choices=[
            "all", "unit", "integration", "agents", "api", "mcp", "gemini",
            "coverage", "fast", "install"
        ],
        help="Type of tests to run"
    )
    parser.add_argument(
        "--file",
        help="Run specific test file"
    )
    parser.add_argument(
        "--install-deps",
        action="store_true",
        help="Install test dependencies before running tests"
    )
    
    args = parser.parse_args()
    
    print("🧪 V2 Backend Test Runner")
    print("=" * 60)
    
    # Install dependencies if requested
    if args.install_deps:
        if not install_test_dependencies():
            sys.exit(1)
    
    # Run specific test file
    if args.file:
        if not run_specific_test(args.file):
            sys.exit(1)
        return
    
    # Run tests based on type
    success = False
    
    if args.test_type == "all":
        success = run_all_tests()
    elif args.test_type == "unit":
        success = run_unit_tests()
    elif args.test_type == "integration":
        success = run_integration_tests()
    elif args.test_type == "agents":
        success = run_agent_tests()
    elif args.test_type == "api":
        success = run_api_tests()
    elif args.test_type == "mcp":
        success = run_mcp_tests()
    elif args.test_type == "gemini":
        success = run_gemini_tests()
    elif args.test_type == "coverage":
        success = run_coverage_report()
    elif args.test_type == "fast":
        success = run_fast_tests()
    elif args.test_type == "install":
        success = install_test_dependencies()
    
    if success:
        print(f"\n🎉 All {args.test_type} tests completed successfully!")
        
        # Show coverage report location
        if args.test_type in ["all", "coverage"]:
            print("\n📊 Coverage report generated:")
            print("   HTML report: htmlcov/index.html")
            print("   Terminal report: See output above")
    else:
        print(f"\n❌ {args.test_type} tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()