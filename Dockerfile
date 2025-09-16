# Dockerfile for AI Demo Environment
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create necessary directories
RUN mkdir -p sample_documents chroma_db

# Expose ports
EXPOSE 5000 11434

# Create startup script
RUN echo '#!/bin/bash\n\
echo "🚀 Starting AI Demo Environment..."\n\
echo "================================"\n\
\n\
# Start Ollama in background\n\
ollama serve &\n\
OLLAMA_PID=$!\n\
\n\
# Wait for Ollama to start\n\
echo "⏳ Waiting for Ollama to start..."\n\
sleep 10\n\
\n\
# Pull required model\n\
echo "📥 Pulling LLM model..."\n\
ollama pull llama3.2:3b\n\
\n\
# Start Flask application\n\
echo "🌐 Starting web interface..."\n\
python flask_demo_server.py &\n\
FLASK_PID=$!\n\
\n\
echo "✅ Demo ready!"\n\
echo "🔗 Open: http://localhost:5000"\n\
echo "================================"\n\
\n\
# Keep container running\n\
wait $FLASK_PID\n\
' > /app/start_demo.sh && chmod +x /app/start_demo.sh

CMD ["/app/start_demo.sh"]
