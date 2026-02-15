# Stage 1: Build React Frontend
FROM node:18-alpine as build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Python Backend
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies for PDF generation (if needed) and general build tools
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy Requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Backend Code
COPY . .

# Copy Built Frontend from Stage 1
COPY --from=build /app/frontend/dist /app/frontend/dist

# Create directories for uploads and outputs
RUN mkdir -p uploads outputs

# Expose Port
EXPOSE 7860

# Environment Variables
ENV PYTHONUNBUFFERED=1

# Command to run the application (using Uvicorn)
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "7860"]
