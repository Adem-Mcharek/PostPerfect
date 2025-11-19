"""
Test runner for end-to-end integration tests.

Provides utilities to run comprehensive end-to-end tests with proper setup,
teardown, and reporting for the LinkedIn Post Generator application.
"""

import sys
import os
import pytest
import argparse
import time
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def run_upload_workflow_tests():
    """Run file upload and processing workflow tests."""
    print("🔄 Running upload workflow tests...")
    return pytest.main([
        "tests/e2e/test_upload_workflow.py",
        "-v",
        "--tb=short"
    ])


def run_generation_workflow_tests():
    """Run post generation pipeline tests."""
    print("🤖 Running generation workflow tests...")
    return pytest.main([
        "tests/e2e/test_generation_workflow.py", 
        "-v",
        "--tb=short"
    ])


def run_scraping_workflow_tests():
    """Run scraping and vector database integration tests."""
    print("🕷️ Running scraping workflow tests...")
    return pytest.main([
        "tests/e2e/test_scraping_workflow.py",
        "-v", 
        "--tb=short"
    ])


def run_performance_tests():
    """Run performance tests."""
    print("⚡ Running performance tests...")
    return pytest.main([
        "tests/e2e/test_performance.py",
        "-v",
        "--tb=short",
        "-m", "performance"
    ])


def run_all_e2e_tests():
    """Run all end-to-end tests."""
    print("🚀 Running all end-to-end tests...")
    return pytest.main([
        "tests/e2e/",
        "-v",
        "--tb=short",
        "--maxfail=5"
    ])


def run_e2e_tests_with_coverage():
    """Run end-to-end tests with coverage reporting."""
    print("📊 Running end-to-end tests with coverage...")
    return pytest.main([
        "tests/e2e/",
        "-v",
        "--tb=short",
        "--cov=services",
        "--cov=integrations", 
        "--cov=app",
        "--cov-report=html:htmlcov/e2e",
        "--cov-report=term-missing"
    ])


def run_e2e_tests_parallel():
    """Run end-to-end tests in parallel."""
    print("⚡ Running end-to-end tests in parallel...")
    return pytest.main([
        "tests/e2e/",
        "-v",
        "--tb=short",
        "-n", "auto"  # Requires pytest-xdist
    ])


def generate_test_report():
    """Generate comprehensive test report."""
    print("📋 Generating comprehensive test report...")
    return pytest.main([
        "tests/e2e/",
        "-v",
        "--tb=short",
        "--html=reports/e2e_test_report.html",
        "--self-contained-html",
        "--junitxml=reports/e2e_junit.xml"
    ])


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description="Run end-to-end tests for LinkedIn Post Generator")
    parser.add_argument(
        "--test-type",
        choices=["upload", "generation", "scraping", "performance", "all", "coverage", "parallel", "report"],
        default="all",
        help="Type of tests to run"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose output"
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop on first failure"
    )
    
    args = parser.parse_args()
    
    # Create reports directory if it doesn't exist
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("🧪 LinkedIn Post Generator - End-to-End Tests")
    print("=" * 60)
    print(f"Project Root: {project_root}")
    print(f"Test Type: {args.test_type}")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    start_time = time.time()
    
    # Run selected test type
    if args.test_type == "upload":
        exit_code = run_upload_workflow_tests()
    elif args.test_type == "generation":
        exit_code = run_generation_workflow_tests()
    elif args.test_type == "scraping":
        exit_code = run_scraping_workflow_tests()
    elif args.test_type == "performance":
        exit_code = run_performance_tests()
    elif args.test_type == "coverage":
        exit_code = run_e2e_tests_with_coverage()
    elif args.test_type == "parallel":
        exit_code = run_e2e_tests_parallel()
    elif args.test_type == "report":
        exit_code = generate_test_report()
    else:  # all
        exit_code = run_all_e2e_tests()
    
    end_time = time.time()
    duration = end_time - start_time
    
    print("=" * 60)
    print(f"⏱️  Total execution time: {duration:.2f} seconds")
    
    if exit_code == 0:
        print("✅ All tests passed successfully!")
    else:
        print("❌ Some tests failed. Check the output above for details.")
    
    print("=" * 60)
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())