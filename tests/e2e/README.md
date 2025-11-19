# End-to-End Integration Tests

This directory contains comprehensive end-to-end integration tests for the LinkedIn Post Generator application. These tests validate complete user workflows and system integration across all components.

## Test Structure

### Test Files

- **`test_upload_workflow.py`** - Tests complete file upload and processing workflow
- **`test_generation_workflow.py`** - Tests full post generation pipeline including RAG and Azure integration
- **`test_scraping_workflow.py`** - Tests scraping and vector database integration
- **`test_performance.py`** - Performance tests for vector similarity search operations
- **`test_requirements_coverage.py`** - Validates all requirements are properly covered

### Supporting Files

- **`conftest.py`** - Test configuration and shared fixtures
- **`run_e2e_tests.py`** - Test runner script with various execution options
- **`README.md`** - This documentation file

## Running Tests

### Prerequisites

```bash
# Install test dependencies
pip install pytest pytest-cov pytest-html pytest-xdist

# Ensure all application dependencies are installed
pip install -r requirements.txt
```

### Basic Test Execution

```bash
# Run all end-to-end tests
python tests/e2e/run_e2e_tests.py

# Run specific test categories
python tests/e2e/run_e2e_tests.py --test-type upload
python tests/e2e/run_e2e_tests.py --test-type generation
python tests/e2e/run_e2e_tests.py --test-type scraping
python tests/e2e/run_e2e_tests.py --test-type performance
```

### Advanced Test Options

```bash
# Run tests with coverage reporting
python tests/e2e/run_e2e_tests.py --test-type coverage

# Run tests in parallel (requires pytest-xdist)
python tests/e2e/run_e2e_tests.py --test-type parallel

# Generate comprehensive HTML report
python tests/e2e/run_e2e_tests.py --test-type report
```

### Direct pytest Execution

```bash
# Run all e2e tests
pytest tests/e2e/ -v

# Run specific test file
pytest tests/e2e/test_upload_workflow.py -v

# Run performance tests only
pytest tests/e2e/ -v -m performance

# Run with coverage
pytest tests/e2e/ --cov=services --cov=integrations --cov=app --cov-report=html
```

## Test Categories

### 1. Upload Workflow Tests (`test_upload_workflow.py`)

Tests the complete file upload and processing pipeline:

- ✅ File upload via web interface
- ✅ File validation and error handling
- ✅ Content processing for RAG
- ✅ Vector database indexing
- ✅ File management operations
- ✅ Performance testing for large files

**Requirements Covered:** 1.1-1.5, 6.1, 6.4

### 2. Generation Workflow Tests (`test_generation_workflow.py`)

Tests the full post generation pipeline:

- ✅ RAG context retrieval
- ✅ Azure AI integration
- ✅ Post formatting and output
- ✅ Error handling and fallbacks
- ✅ Generation history tracking
- ✅ Post editing functionality

**Requirements Covered:** 2.1-2.5, 4.1-4.5

### 3. Scraping Workflow Tests (`test_scraping_workflow.py`)

Tests scraping and vector database integration:

- ✅ LinkedIn post scraping
- ✅ Content processing and metadata extraction
- ✅ Vector database integration
- ✅ Duplicate detection
- ✅ Scheduled scraping jobs
- ✅ Error handling and recovery

**Requirements Covered:** 3.1-3.5, 6.1-6.5

### 4. Performance Tests (`test_performance.py`)

Tests system performance under various conditions:

- ✅ Vector similarity search performance
- ✅ Concurrent operation handling
- ✅ Memory usage optimization
- ✅ Database connection performance
- ✅ Mixed workload performance
- ✅ Error handling performance impact

**Requirements Covered:** 6.3, 4.2

### 5. Requirements Coverage Tests (`test_requirements_coverage.py`)

Comprehensive validation of all requirements:

- ✅ All 6 main requirements categories
- ✅ 25+ individual acceptance criteria
- ✅ Complete workflow integration
- ✅ Error handling scenarios
- ✅ Security measures validation

**Requirements Covered:** 1.1-1.5, 2.1-2.5, 3.1-3.5, 4.1-4.5, 5.1-5.4, 6.1-6.5

## Test Configuration

### Environment Setup

Tests use the `E2ETestConfig` class which extends `TestConfig`:

```python
class E2ETestConfig(TestConfig):
    TESTING = True
    WTF_CSRF_ENABLED = False
    UPLOAD_FOLDER = tempfile.mkdtemp()
    VECTOR_DB_COLLECTION = "test_collection"
    ENABLE_SCHEDULED_SCRAPING = False
```

### Mocking Strategy

Tests use comprehensive mocking to isolate components:

- **Services**: Content Manager, Post Generator, Scraping Service
- **Integrations**: Azure AI Client, LinkedIn Scraper, Vector Database
- **External APIs**: All external calls are mocked for reliability

### Fixtures

Common fixtures available across all tests:

- `app` - Flask application instance
- `client` - Test client for HTTP requests
- `mock_services` - Comprehensive service mocking
- `sample_text_files` - Sample files for upload testing
- `sample_scraped_data` - Sample LinkedIn post data
- `performance_monitor` - Performance metrics tracking

## Performance Benchmarks

### Expected Performance Metrics

| Operation | Expected Time | Max Acceptable |
|-----------|---------------|----------------|
| File Upload (1MB) | < 2s | < 5s |
| Vector Search | < 50ms | < 100ms |
| Post Generation | < 1s | < 2s |
| Scraping (10 posts) | < 5s | < 10s |

### Memory Usage

- Memory increase during tests should be < 100MB
- No memory leaks during repeated operations
- Efficient cleanup after test completion

## Continuous Integration

### GitHub Actions Integration

```yaml
- name: Run E2E Tests
  run: |
    python tests/e2e/run_e2e_tests.py --test-type all
    python tests/e2e/run_e2e_tests.py --test-type performance
```

### Test Reports

Tests generate multiple report formats:

- **HTML Report**: `reports/e2e_test_report.html`
- **JUnit XML**: `reports/e2e_junit.xml`
- **Coverage Report**: `htmlcov/e2e/index.html`

## Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Ensure project root is in Python path
   export PYTHONPATH="${PYTHONPATH}:$(pwd)"
   ```

2. **Mock Service Issues**
   ```bash
   # Clear pytest cache
   pytest --cache-clear tests/e2e/
   ```

3. **Performance Test Failures**
   ```bash
   # Run performance tests in isolation
   pytest tests/e2e/test_performance.py -v -s
   ```

### Debug Mode

```bash
# Run tests with detailed output
pytest tests/e2e/ -v -s --tb=long

# Run single test with debugging
pytest tests/e2e/test_upload_workflow.py::TestUploadWorkflow::test_complete_upload_workflow_recommendation -v -s
```

## Contributing

### Adding New Tests

1. Follow the existing test structure and naming conventions
2. Use appropriate fixtures from `conftest.py`
3. Mock external dependencies properly
4. Include performance assertions where relevant
5. Update this README with new test descriptions

### Test Guidelines

- **Isolation**: Each test should be independent
- **Mocking**: Mock all external dependencies
- **Assertions**: Include meaningful assertions for all requirements
- **Performance**: Include timing assertions for critical operations
- **Documentation**: Document complex test scenarios

## Requirements Traceability

| Requirement | Test File | Test Method |
|-------------|-----------|-------------|
| 1.1 | test_upload_workflow.py | test_complete_upload_workflow_* |
| 1.2 | test_upload_workflow.py | test_upload_workflow_with_validation_error |
| 1.3 | test_upload_workflow.py | test_complete_upload_workflow_* |
| 1.4 | test_upload_workflow.py | test_file_listing_after_upload |
| 1.5 | test_upload_workflow.py | test_upload_workflow_with_processing_error |
| 2.1-2.5 | test_generation_workflow.py | test_complete_generation_workflow |
| 3.1-3.5 | test_scraping_workflow.py | test_complete_scraping_workflow |
| 4.1-4.5 | test_generation_workflow.py | test_generation_workflow_azure_integration |
| 5.1-5.4 | test_requirements_coverage.py | test_requirement_5_* |
| 6.1-6.5 | test_performance.py | test_vector_similarity_search_performance |

This comprehensive test suite ensures that all requirements are properly validated through realistic end-to-end scenarios.