# Setup and Installation Guide

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose (optional)
- PostgreSQL 15+ (if not using Docker)
- Redis 7+ (if not using Docker)

## Quick Start with Docker

1. **Clone and setup environment**:
   ```bash
   cd safety_agent
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Start all services**:
   ```bash
   docker-compose up -d
   ```

3. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## Manual Installation

### Backend Setup

1. **Create virtual environment**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup environment**:
   ```bash
   cp ../.env.example .env
   # Edit .env with your configuration
   ```

4. **Start the backend**:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### Frontend Setup

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Start development server**:
   ```bash
   npm run dev
   ```

### Database Setup

1. **PostgreSQL**:
   ```sql
   CREATE DATABASE safety_agent;
   CREATE USER safety_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE safety_agent TO safety_user;
   ```

2. **Redis**: Start Redis server on default port 6379

## Configuration

### Required Environment Variables

Create a `.env` file with the following:

```env
# OpenAI API (required for embeddings and chat)
OPENAI_API_KEY=your-openai-api-key

# Smartsheet API (required for data sync)
SMARTSHEET_ACCESS_TOKEN=your-smartsheet-token

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/safety_agent
REDIS_URL=redis://localhost:6379/0
```

### Optional Configuration

- `DEBUG=True` - Enable debug mode
- `LOG_LEVEL=INFO` - Set logging level
- `CHUNK_SIZE=1000` - Document chunk size for embeddings
- `SIMILARITY_THRESHOLD=0.7` - Minimum similarity for search results

## Usage Examples

### Query Processing

**Conversational queries**:
- "What were the main safety issues last quarter?"
- "Tell me about recent incidents in manufacturing"
- "What safety recommendations were made?"

**Analytical queries**:
- "Calculate average resolution time by department"
- "Show incident trends over the past 6 months"
- "What's the correlation between training and incidents?"

### API Usage

```python
import requests

# Process a hybrid query
response = requests.post('http://localhost:8000/api/v1/query/process', json={
    'query': 'What are the monthly incident trends and what caused them?',
    'context': {'department': 'manufacturing'}
})
```

### WebSocket for Real-time Updates

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/client123')
ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    console.log('Real-time update:', data)
}
```

## Troubleshooting

### Common Issues

1. **ChromaDB initialization fails**:
   - Ensure data directory exists: `mkdir -p data/chroma_db`
   - Check permissions on data directory

2. **Smartsheet sync fails**:
   - Verify access token is valid
   - Check network connectivity
   - Review sheet permissions

3. **OpenAI API errors**:
   - Verify API key is correct
   - Check API usage limits
   - Ensure sufficient credits

### Logs and Debugging

- Backend logs: Check console output or log files in structured JSON format
- Frontend logs: Open browser developer tools
- Database logs: Check PostgreSQL and Redis logs

### Performance Optimization

1. **Vector Search**:
   - Adjust `SIMILARITY_THRESHOLD` for better results
   - Tune `CHUNK_SIZE` and `CHUNK_OVERLAP` for documents

2. **Analytics**:
   - Enable caching: `ENABLE_ANALYTICS_CACHING=True`
   - Adjust cache TTL: `ANALYTICS_CACHE_TTL=3600`

3. **Database**:
   - Add indexes for frequently queried fields
   - Configure connection pooling

## Development

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Code Quality

```bash
# Backend formatting
black app/
isort app/
flake8 app/

# Frontend linting
npm run lint
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```