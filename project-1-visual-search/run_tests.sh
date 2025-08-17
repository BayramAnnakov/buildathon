#!/bin/bash

# Visual Memory Search - Test Runner Script
# Runs all tests with coverage and generates reports

echo "========================================="
echo "Visual Memory Search - Test Suite Runner"
echo "========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing test dependencies..."
pip install -q -r requirements.txt
pip install -q -r requirements-test.txt

# Create test results directory
mkdir -p test-results

echo ""
echo "Running tests..."
echo "-----------------------------------------"

# Run specific test suites based on argument
if [ "$1" == "unit" ]; then
    echo "Running UNIT tests only..."
    pytest tests/unit -v -m unit --cov=visual_memory --cov-report=html:test-results/coverage-unit --cov-report=term
elif [ "$1" == "integration" ]; then
    echo "Running INTEGRATION tests only..."
    pytest tests/integration -v -m integration --cov=visual_memory --cov-report=html:test-results/coverage-integration --cov-report=term
elif [ "$1" == "e2e" ]; then
    echo "Running END-TO-END tests only..."
    pytest tests/e2e -v -m e2e --cov=visual_memory --cov-report=html:test-results/coverage-e2e --cov-report=term
elif [ "$1" == "quick" ]; then
    echo "Running quick tests (excluding slow tests)..."
    pytest -v -m "not slow" --cov=visual_memory --cov-report=html:test-results/coverage-quick --cov-report=term
else
    echo "Running ALL tests..."
    pytest -v --cov=visual_memory --cov-report=html:test-results/coverage --cov-report=term --cov-report=xml:test-results/coverage.xml
fi

# Check test results
if [ $? -eq 0 ]; then
    echo ""
    echo "========================================="
    echo "✅ All tests passed successfully!"
    echo "========================================="
else
    echo ""
    echo "========================================="
    echo "❌ Some tests failed. Check output above."
    echo "========================================="
    exit 1
fi

# Generate test report
echo ""
echo "Generating test report..."
pytest --html=test-results/report.html --self-contained-html 2>/dev/null

echo ""
echo "Test Results:"
echo "- Coverage Report: test-results/coverage/index.html"
echo "- Test Report: test-results/report.html"
echo ""

# Display test statistics
echo "Test Statistics:"
echo "-----------------------------------------"
pytest --co -q | tail -1

echo ""
echo "Coverage Summary:"
echo "-----------------------------------------"
coverage report -m --skip-covered | grep TOTAL || echo "No coverage data available"

echo ""
echo "========================================="
echo "Test run completed!"
echo "========================================="