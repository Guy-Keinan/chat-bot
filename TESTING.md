# Testing Guide

This document describes the testing strategy and how to run tests for the RAG + Agents Chatbot project.

## 🧪 Test Structure

### Backend Tests
- **Unit Tests**: Individual service testing
- **Integration Tests**: API endpoint testing
- **Cache Tests**: SQL cache functionality
- **Agent Tests**: Query classification and routing

### Frontend Tests
- **Component Tests**: React component testing
- **Integration Tests**: API communication testing
- **E2E Tests**: Full user flow testing

## 🚀 Running Tests

### Backend Tests

#### Install Dependencies
```bash
cd backend
pip install -r requirements-test.txt
```

#### Run All Tests
```bash
python run_tests.py
```

#### Run Specific Test Categories
```bash
# Unit tests only
pytest tests/test_cache_service.py -v
pytest tests/test_sql_service.py -v
pytest tests/test_agent_service.py -v

# Integration tests only
pytest tests/test_api_integration.py -v

# All tests with coverage
pytest tests/ --cov=app --cov-report=html
```

### Frontend Tests

#### Install Dependencies
```bash
cd frontend
npm install
```

#### Run All Tests
```bash
npm run test
```

#### Run Tests with Coverage
```bash
npm run test:coverage
```

#### Run Tests in Watch Mode
```bash
npm run test:watch
```

## 📊 Test Coverage

### Backend Coverage
- **Target**: 90%+ code coverage
- **Report**: `backend/htmlcov/index.html`
- **Key Areas**:
  - Cache service: 100%
  - SQL service: 95%+
  - Agent service: 90%+
  - API endpoints: 85%+

### Frontend Coverage
- **Target**: 80%+ code coverage
- **Report**: `frontend/coverage/index.html`
- **Key Areas**:
  - Components: 90%+
  - API integration: 80%+
  - User interactions: 85%+

## 🧪 Test Categories

### Unit Tests
- **Purpose**: Test individual functions and methods
- **Scope**: Single service/component
- **Speed**: Fast (< 1s per test)
- **Dependencies**: Mocked

### Integration Tests
- **Purpose**: Test service interactions
- **Scope**: Multiple services/components
- **Speed**: Medium (1-5s per test)
- **Dependencies**: Real database (test DB)

### E2E Tests
- **Purpose**: Test complete user flows
- **Scope**: Full application
- **Speed**: Slow (5-30s per test)
- **Dependencies**: Full application stack

## 🔧 Test Configuration

### Backend (pytest.ini)
```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
addopts = -v --tb=short --cov=app
```

### Frontend (jest.config.js)
```javascript
module.exports = {
  testEnvironment: 'jsdom',
  setupFilesAfterEnv: ['<rootDir>/src/tests/setup.ts'],
  collectCoverageFrom: ['src/**/*.{js,jsx,ts,tsx}']
};
```

## 📝 Writing Tests

### Backend Test Example
```python
def test_cache_hit():
    """Test cache hit scenario."""
    cache = SQLCacheService()
    data = {"success": True, "results": []}
    
    cache.set("test query", data)
    result = cache.get("test query")
    
    assert result is not None
    assert result["success"] is True
```

### Frontend Test Example
```typescript
it('renders user message correctly', () => {
  const message = {
    role: 'user' as const,
    content: 'What is the tire pressure?',
    sources: []
  };

  renderWithTheme(<ChatMessage {...message} />);

  expect(screen.getByText('What is the tire pressure?')).toBeInTheDocument();
});
```

## 🐛 Debugging Tests

### Backend Debugging
```bash
# Run with verbose output
pytest tests/test_cache_service.py -v -s

# Run specific test
pytest tests/test_cache_service.py::TestSQLCacheService::test_cache_hit -v

# Run with debugger
pytest tests/test_cache_service.py --pdb
```

### Frontend Debugging
```bash
# Run with verbose output
npm run test -- --verbose

# Run specific test file
npm run test -- ChatMessage.test.tsx

# Run in watch mode for debugging
npm run test:watch
```

## 📈 Continuous Integration

### GitHub Actions (Recommended)
```yaml
name: Tests
on: [push, pull_request]
jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.11
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install -r requirements-test.txt
      - name: Run tests
        run: |
          cd backend
          pytest tests/ --cov=app --cov-report=xml
```

## 🎯 Best Practices

### Test Naming
- Use descriptive test names
- Follow pattern: `test_<function>_<scenario>_<expected_result>`
- Example: `test_cache_get_miss_returns_none`

### Test Structure
- **Arrange**: Set up test data
- **Act**: Execute the function
- **Assert**: Verify the result

### Mocking
- Mock external dependencies
- Use realistic test data
- Test both success and failure scenarios

### Coverage
- Aim for high coverage but focus on critical paths
- Don't test implementation details
- Test user-facing behavior

## 🚨 Common Issues

### Backend Issues
- **Database conflicts**: Use test database
- **Import errors**: Check PYTHONPATH
- **Mock issues**: Verify mock setup

### Frontend Issues
- **Component not rendering**: Check theme provider
- **API mocking**: Verify fetch mock setup
- **Async issues**: Use waitFor for async operations

## 📚 Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [Jest Documentation](https://jestjs.io/docs/getting-started)
- [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
