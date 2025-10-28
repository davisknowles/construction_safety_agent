# Safety Agent - RAG + Analytics Hybrid System

A sophisticated hybrid system combining Retrieval-Augmented Generation (RAG) with advanced analytics for processing Smartsheet safety data.

## Architecture Overview

This system intelligently routes queries between two specialized engines:
- **RAG Engine**: Handles conversational queries using semantic search
- **Analytics Engine**: Processes structured data queries with precise calculations

## Key Features

- 🔍 **Hybrid Query Processing**: Automatic routing between conversational and analytical queries
- 📊 **Real-time Analytics**: Live data processing from Smartsheet APIs
- 🤖 **Conversational AI**: Natural language interface for complex data exploration
- 🔄 **Live Synchronization**: Real-time updates from Smartsheet data sources
- 📈 **Interactive Dashboard**: Modern React-based interface with visualizations
- 🚀 **High Performance**: Async processing with intelligent caching

## Project Structure

```
safety_agent/
├── backend/                 # FastAPI backend services
│   ├── app/
│   │   ├── api/            # API routes and endpoints
│   │   ├── core/           # Core configuration and utilities
│   │   ├── services/       # Business logic services
│   │   └── models/         # Data models and schemas
├── frontend/               # React TypeScript frontend
│   └── src/
│       ├── components/     # UI components
│       └── services/       # API client services
├── data/                   # Data storage and processing
├── config/                 # Configuration files
├── tests/                  # Test suites
├── docs/                   # Documentation
└── scripts/                # Utility scripts
```

## Quick Start

1. **Backend Setup**:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

2. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   npm start
   ```

3. **Docker Deployment**:
   ```bash
   docker-compose up -d
   ```

## Technology Stack

- **Backend**: FastAPI, LangChain, ChromaDB, PostgreSQL, Redis
- **Frontend**: React, TypeScript, Material-UI, Chart.js
- **Data Processing**: Pandas, Polars, NumPy
- **Infrastructure**: Docker, PostgreSQL, Redis
- **APIs**: Smartsheet API, OpenAI API

## Query Examples

**Conversational Queries (RAG)**:
- "What were the main safety concerns raised in Q3?"
- "Summarize the incident reports from the manufacturing department"
- "What recommendations were made for improving workplace safety?"

**Analytical Queries (Analytics)**:
- "Calculate the average incident resolution time by department"
- "Show monthly safety metrics trends for the past year"
- "What's the correlation between training hours and incident rates?"

## Configuration

See `config/` directory for environment-specific settings and API configurations.

## Documentation

Detailed documentation is available in the `docs/` directory covering:
- API Reference
- Architecture Guidelines
- Deployment Instructions
- Query Processing Logic