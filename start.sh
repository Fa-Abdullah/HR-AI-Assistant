#!/bin/bash
echo "🚀 Building and starting HR AI Assistant..."
docker-compose down
docker-compose build --no-cache
docker-compose up