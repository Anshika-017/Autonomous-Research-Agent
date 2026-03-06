#!/bin/bash
# OpenClaw Setup Script
set -e

echo "🦞 OpenClaw Setup"
echo "=================="

# 1. Backend
echo ""
echo "📦 Installing Python dependencies..."
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
echo "🎭 Installing Playwright browsers..."
playwright install chromium
cp .env.example .env
echo "⚠️  Edit backend/.env and add your OPENAI_API_KEY and TAVILY_API_KEY"
deactivate
cd ..

# 2. Frontend
echo ""
echo "📦 Installing Node dependencies..."
cd frontend
npm install
cd ..

# 3. Neo4j via Docker
echo ""
echo "🐳 Starting Neo4j..."
docker run -d \
  --name openclaw-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/openclaw123 \
  neo4j:5 || echo "Neo4j container may already exist, skipping..."

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit backend/.env with your API keys"
echo "  2. cd backend && source venv/bin/activate && uvicorn api.main:app --reload"
echo "  3. cd frontend && npm run dev"
echo "  4. Open http://localhost:5173"
