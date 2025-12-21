# Test Templates

This directory contains reusable test templates for common testing patterns in Quant-Flow.

## Available Templates

### 1. test_calculator_template.py
Template for testing calculator/indicator modules.

**Use for:**
- Technical indicator calculators
- Multi-timeframe calculators
- Statistical analyzers
- Any data transformation modules

**Includes:**
- Unit tests for normal, edge, and error cases
- Performance tests
- Integration tests with database and cache

### 2. test_api_endpoint_template.py
Template for testing FastAPI endpoints.

**Use for:**
- REST API endpoints
- Authentication/authorization
- Request validation
- Rate limiting

**Includes:**
- GET/POST endpoint tests
- Authentication tests
- Validation error tests
- Pagination tests
- Integration tests with database and cache

### 3. test_celery_task_template.py
Template for testing Celery background tasks.

**Use for:**
- Asynchronous tasks
- Scheduled tasks (Celery Beat)
- Task chains and workflows

**Includes:**
- Success and error handling tests
- Retry logic tests
- Idempotency tests
- Timeout tests
- Integration tests with database and external APIs

## How to Use Templates

### Step 1: Copy the Template
```bash
cp tests/templates/test_calculator_template.py tests/unit/test_my_feature.py
```

### Step 2: Replace TODOs
Search for `# TODO:` comments and replace with actual implementation:

```python
# TODO: Import your calculator module
# from src.fast_track.calculators.my_calculator import MyCalculator

# Replace with:
from src.fast_track.calculators.rsi_calculator import RSICalculator
```

### Step 3: Customize Tests
- Add feature-specific tests
- Remove tests that don't apply
- Adjust assertions for your use case

### Step 4: Run Tests
```bash
# Run your new tests
pytest tests/unit/test_my_feature.py -v

# Run with coverage
pytest tests/unit/test_my_feature.py --cov=src.fast_track.calculators.rsi_calculator
```

## Example: Creating Calculator Tests

**1. Copy template:**
```bash
cp tests/templates/test_calculator_template.py tests/unit/test_rsi_calculator.py
```

**2. Edit imports:**
```python
from src.fast_track.calculators.rsi_calculator import RSICalculator
```

**3. Update fixture:**
```python
@pytest.fixture
def calculator(self):
    return RSICalculator(period=14)
```

**4. Implement tests:**
```python
def test_calculate_normal_case(self, calculator, sample_data):
    result = calculator.calculate(sample_data)
    assert result is not None
    assert all(0 <= val <= 100 for val in result if val is not None)
```

**5. Run tests:**
```bash
pytest tests/unit/test_rsi_calculator.py -v
```

## Test Organization

```
tests/
├── templates/                  # This directory - reusable templates
│   ├── test_calculator_template.py
│   ├── test_api_endpoint_template.py
│   ├── test_celery_task_template.py
│   └── README.md
│
├── unit/                       # Unit tests (copy templates here)
│   ├── test_rsi_calculator.py
│   ├── test_macd_calculator.py
│   └── ...
│
├── integration/                # Integration tests
│   ├── test_signal_pipeline.py
│   └── ...
│
└── performance/                # Performance tests
    ├── test_batch_analysis.py
    └── ...
```

## Best Practices

### 1. Test Naming
- Use descriptive names: `test_calculate_with_missing_values`
- Follow pattern: `test_<action>_<scenario>_<expected_result>`

### 2. Test Structure (AAA Pattern)
```python
def test_something(self):
    # Arrange - set up test data
    data = create_test_data()

    # Act - perform the action
    result = function_under_test(data)

    # Assert - verify the result
    assert result == expected_value
```

### 3. Use Fixtures
```python
# Good - use fixtures
def test_with_fixture(self, sample_stock_data):
    result = calculator.calculate(sample_stock_data)

# Bad - create data in each test
def test_without_fixture(self):
    data = [...]  # Duplicated setup
    result = calculator.calculate(data)
```

### 4. Test One Thing
```python
# Good - focused test
def test_rsi_above_70_is_overbought(self):
    assert is_overbought(rsi=75) is True

# Bad - testing multiple things
def test_rsi_levels(self):
    assert is_overbought(rsi=75) is True
    assert is_oversold(rsi=25) is True
    assert is_neutral(rsi=50) is True
```

### 5. Use Markers
```python
@pytest.mark.unit
def test_unit_logic(self):
    pass

@pytest.mark.integration
def test_with_database(self):
    pass

@pytest.mark.slow
def test_expensive_operation(self):
    pass
```

## Running Tests by Category

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Run specific template-based tests
pytest tests/unit/test_*_calculator.py
```

## Coverage Requirements

- **Minimum coverage:** 80% for new code
- **Critical path:** 100% coverage for signal generation logic
- **Edge cases:** Always test boundary conditions

```bash
# Check coverage
pytest --cov=src --cov-report=html --cov-report=term

# View HTML report
open htmlcov/index.html
```

## Common Test Patterns

### Testing with Mock Data
```python
from unittest.mock import patch, Mock

def test_with_mock(self):
    with patch("src.module.external_call") as mock_call:
        mock_call.return_value = "mocked value"
        result = function_that_calls_external()
        assert result == "mocked value"
```

### Testing Exceptions
```python
def test_raises_error(self):
    with pytest.raises(ValueError, match="Invalid input"):
        function_that_should_raise("bad input")
```

### Parametrized Tests
```python
@pytest.mark.parametrize("input,expected", [
    (0, "low"),
    (50, "medium"),
    (100, "high"),
])
def test_multiple_cases(input, expected):
    assert categorize(input) == expected
```

### Async Tests
```python
@pytest.mark.asyncio
async def test_async_function(self):
    result = await async_function()
    assert result is not None
```

## Template Customization Tips

1. **Add domain-specific fixtures** - Create fixtures for your specific use case
2. **Add validation helpers** - Create assertion helpers for complex validations
3. **Mock external dependencies** - Use mocks for external APIs, LLMs, databases
4. **Test error paths** - Don't just test happy paths
5. **Performance benchmarks** - Use `@pytest.mark.performance` for slow tests

## Getting Help

- Review [tests/conftest.py](../conftest.py) for available fixtures
- Check [tests/fixtures/README.md](../fixtures/README.md) for sample data
- See existing tests in `tests/unit/` and `tests/integration/` for examples
- Read [AGENT.md](../../AGENT.md) for testing guidelines

---

**Remember:** Good tests are fast, isolated, repeatable, and self-validating!
