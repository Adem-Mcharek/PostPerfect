# LinkedIn Post Generator - Deployment Guide

## Prerequisites

- Docker and Docker Compose installed
- Azure OpenAI service configured
- Environment variables configured

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd linkedin-post-generator
   ```

2. **Configure environment variables**
   ```bash
   cp deployment/.env.template .env
   # Edit .env with your actual values
   ```

3. **Build and run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Verify deployment**
   ```bash
   curl http://localhost:5000/health
   ```

## Environment Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key for sessions | `your-secret-key-here` |
| `AZURE_ENDPOINT` | Azure OpenAI endpoint URL | `https://your-resource.openai.azure.com/` |
| `AZURE_API_KEY` | Azure OpenAI API key | `your-api-key` |
| `AZURE_MODEL_NAME` | Deployed model name | `gpt-4` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_ENV` | Flask environment | `production` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `MAX_FILE_SIZE` | Max upload size in bytes | `16777216` (16MB) |
| `SCRAPING_INTERVAL` | Scraping interval in seconds | `3600` (1 hour) |
| `CACHE_TTL` | Cache TTL in seconds | `3600` (1 hour) |

## Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

### Using Docker directly

```bash
# Build image
docker build -t linkedin-post-generator .

# Run container
docker run -d \
  --name linkedin-post-generator \
  -p 5000:5000 \
  --env-file .env \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/chroma_db:/app/chroma_db \
  linkedin-post-generator
```

## Production Considerations

### Security
- Use strong, unique SECRET_KEY
- Secure Azure API keys
- Enable HTTPS in production
- Configure firewall rules

### Performance
- Monitor memory usage for vector database
- Configure Redis for caching
- Set appropriate file size limits
- Monitor Azure API rate limits

### Monitoring
- Health check endpoint: `/health`
- Application logs in `/app/logs`
- Monitor disk space for uploads and database

### Backup
- Backup vector database: `chroma_db/`
- Backup uploaded files: `uploads/`
- Backup configuration files

## Troubleshooting

### Common Issues

1. **Container fails to start**
   - Check environment variables
   - Verify Azure credentials
   - Check port availability

2. **File upload issues**
   - Verify upload directory permissions
   - Check file size limits
   - Ensure disk space available

3. **Vector database issues**
   - Check ChromaDB directory permissions
   - Verify embedding model availability
   - Monitor memory usage

### Health Checks

```bash
# Application health
curl http://localhost:5000/health

# Redis health
docker-compose exec redis redis-cli ping

# Container status
docker-compose ps
```

### Logs

```bash
# Application logs
docker-compose logs linkedin-post-generator

# All services logs
docker-compose logs

# Follow logs
docker-compose logs -f
```

## Scaling

For production scaling:

1. **Load Balancer**: Use nginx or cloud load balancer
2. **Database**: Consider external vector database
3. **Cache**: Use external Redis cluster
4. **Storage**: Use cloud storage for files
5. **Monitoring**: Implement comprehensive monitoring

## Updates

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker-compose up -d --build

# Verify update
curl http://localhost:5000/health
```