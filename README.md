# Noma Extension Evaluation Tool

A comprehensive workflow evaluation tool designed for Noma Extension, providing automated testing and multi-dimensional assessment of task orchestration success, accuracy, efficiency, and user intent understanding.

## Features

### Core Evaluation Dimensions
- **Success Rate**: Completion rate, partial completion, failure rate, timeout rate
- **Accuracy**: Intent matching, tool selection accuracy, parameter accuracy, output quality
- **Efficiency**: Execution time, tool call count, redundant operations, response time
- **Intent Understanding**: Intent recognition accuracy, ambiguity handling, context understanding
- **Reliability**: Error recovery rate, retry success rate, stability score

### Key Capabilities
- ✅ Automated test execution
- ✅ Multi-dimensional metrics calculation
- ✅ Visual evaluation dashboard
- ✅ Historical data comparison
- ✅ Detailed test report generation
- ✅ Custom test case support

## Quick Start

### 1. Install Dependencies

```bash
make install
```

Or manually:
```bash
pip install -r requirements.txt
```

### 2. Configure Connection

Edit `config/config.yaml`:

```yaml
noma_backend_url: "http://localhost:8000"
noma_extension_id: "your-extension-id"
timeout: 60000
```

### 3. Run Evaluation

```bash
# Run all tests
make test-all

# Run specific category
make test-basic
make test-complex
make test-error
make test-intent

# Run single test
python backend/run_test.py --test-id test_001
```

### 4. Start Dashboard

```bash
# Start API service
make start-api

# Start dashboard (in new terminal)
make start-dashboard

# Or start both at once
make start-all
```

Access the dashboard at http://localhost:3001


## Common Commands

| Command | Description |
|---------|-------------|
| `make install` | Install all dependencies |
| `make test-all` | Run all tests |
| `make test-basic` | Run basic operation tests |
| `make test-complex` | Run complex workflow tests |
| `make evaluate` | Run full evaluation and generate report |
| `make start-api` | Start API service |
| `make start-dashboard` | Start dashboard |
| `make start-all` | Start both API and dashboard |
| `make show-report` | Display latest evaluation report |
| `make clean` | Clean temporary files |

## Custom Test Cases

Create `test_cases/custom/my_test.json`:

```json
{
  "id": "custom_001",
  "name": "My Test Case",
  "category": "complex_workflow",
  "description": "Test description",
  "user_intent": "User input instruction",
  "expected_workflow": [
    {"action": "navigate", "params": {"url": "https://example.com"}},
    {"action": "click", "params": {"selector": "#button"}}
  ],
  "expected_outcome": {
    "success": true,
    "maxDuration": 30000
  },
  "validation_rules": [
    {"type": "contains", "field": "output.content", "value": "Expected text"}
  ]
}
```

Run custom test:
```bash
python backend/run_test.py --test-file test_cases/custom/my_test.json
```

## API Endpoints

The evaluation tool provides REST API for external calls:

```bash
# Health check
GET /health

# Run tests
POST /api/evaluate/run
Body: {"test_ids": ["test_001", "test_002"]}

# Get test results
GET /api/evaluate/results/{execution_id}

# Get all test cases
GET /api/evaluate/test-cases

# Get history
GET /api/evaluate/history?limit=10

# Get statistics
GET /api/evaluate/stats
```

## Evaluation Reports

After running tests, the following files are generated in `results/`:

- `report_YYYYMMDD_HHMMSS.json`: Detailed JSON report
- `report_YYYYMMDD_HHMMSS.html`: Visual HTML report
- `summary.json`: Latest evaluation summary

## Configuration

### Adjust Evaluation Weights

Edit `config/config.yaml`:

```yaml
weights:
  dimension:
    success: 0.3
    accuracy: 0.3
    efficiency: 0.2
    reliability: 0.2
```

### Configure Alert Thresholds

```yaml
thresholds:
  min_success_rate: 0.8
  max_avg_execution_time: 30000
  max_error_rate: 0.1
  min_intent_match: 85
```

## Development

### Development Mode

```bash
# Backend development mode (hot reload)
make dev-api

# Frontend development mode
make dev-dashboard
```

### Run Unit Tests

```bash
make unit-test
```

## Requirements

- Python 3.13
- Noma Extension backend service running
- Chrome browser (for actual execution)

## Documentation

- **Quick Start**: See `QUICKSTART.md` for 5-minute setup guide

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

**Note**: This tool is designed specifically for Noma Extension and requires the main project to be running.
