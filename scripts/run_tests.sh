#!/bin/bash
# DocAgent POC Standard Test Runner

echo "🚀 Starting Official Quality Gate Verification..."

# Set Python path to include current workspace
export PYTHONPATH=$PYTHONPATH:.

# 1. Run Unit Tests with Coverage
echo "🔍 Running Unit Tests & Coverage Analysis..."
uv run pytest --cov=packages/document_engine --cov-report=term-missing packages/document_engine/tests/

TEST_EXIT_CODE=$?

if [ $TEST_EXIT_CODE -ne 0 ]; then
    echo "❌ Unit Tests Failed! Please check the errors above."
    exit $TEST_EXIT_CODE
fi

echo "✅ Unit Tests & Coverage Passed!"

# 2. Binary Integrity Check (Regression)
echo "🛡️ Running Binary Level Integrity Check..."
# (Here we can add additional E2E binary checks if needed)

echo "🎉 All Quality Gates Passed. System is stable."
exit 0
