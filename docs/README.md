# Deployment Scripts and Configuration

This directory contains all the necessary files and scripts for deploying the LinkedIn Post Generator application.

## Files Overview

### Configuration Files
- **`.env.template`** - Template for environment variables
- **`DEPLOYMENT.md`** - Comprehensive deployment guide

### Docker Files
- **`Dockerfile`** - Container configuration (in project root)
- **`docker-compose.yml`** - Multi-service orchestration (in project root)
- **`.dockerignore`** - Files to exclude from Docker build (in project root)

### Database Scripts
- **`init_database.py`** - Initialize database and directories
- **`migrate_database.py`** - Handle database migrations and upgrades

### Verification Scripts
- **`verify_deployment.py`** - Comprehensive deployment verification
- **`health_check.py`** - Standalone health check utility

### Deployment Scripts
- **`deploy.sh`** - Full deployment script for Linux/macOS
- **`deploy.ps1`** - Full deployment script for Windows PowerShell

## Quick Start

### Linux/macOS
```bash
# Make script executable
chmod +x deployment/deploy.sh

# Run full deployment
./deployment/deploy.sh

# Or run specific actions
./deployment/deploy.sh verify
./deployment/deploy.sh health
```

### Windows PowerShell
```powershell
# Run full deployment
.\deployment\deploy.ps1

# Or run specific actions
.\deployment\deploy.ps1 -Action verify
.\deployment\deploy.ps1 -Action health
```

## Manual Deployment Steps

If you prefer to run the deployment manually:

1. **Setup Environment**
   ```bash
   cp deployment/.env.template .env
   # Edit .env with your configuration
   ```

2. **Initialize Database**
   ```bash
   python deployment/init_database.py
   ```

3. **Run Migrations**
   ```bash
   python deployment/migrate_database.py
   ```

4. **Start Services**
   ```bash
   docker-compose up -d
   ```

5. **Verify Deployment**
   ```bash
   python deployment/verify_deployment.py
   ```

## Health Monitoring

### Automated Health Check
```bash
# JSON output (default)
python deployment/health_check.py

# Text output
HEALTH_CHECK_FORMAT=text python deployment/health_check.py

# Custom URL and timeout
HEALTH_CHECK_URL=http://your-server:5000 HEALTH_CHECK_TIMEOUT=30 python deployment/health_check.py
```

### Manual Health Check
```bash
curl http://localhost:5000/health
```

## Environment Variables

### Required Variables
- `SECRET_KEY` - Flask secret key
- `AZURE_ENDPOINT` - Azure OpenAI endpoint
- `AZURE_API_KEY` - Azure OpenAI API key
- `AZURE_MODEL_NAME` - Deployed model name

### Optional Variables
- `FLASK_ENV` - Flask environment (default: production)
- `LOG_LEVEL` - Logging level (default: INFO)
- `MAX_FILE_SIZE` - Max upload size in bytes (default: 16MB)
- `SCRAPING_INTERVAL` - Scraping interval in seconds (default: 3600)
- `CACHE_TTL` - Cache TTL in seconds (default: 3600)

## Troubleshooting

### Common Issues

1. **Environment file missing**
   ```bash
   cp deployment/.env.template .env
   # Edit .env with your values
   ```

2. **Docker not running**
   ```bash
   # Start Docker service
   sudo systemctl start docker  # Linux
   # Or start Docker Desktop on Windows/macOS
   ```

3. **Port already in use**
   ```bash
   # Check what's using port 5000
   lsof -i :5000  # Linux/macOS
   netstat -ano | findstr :5000  # Windows
   
   # Stop conflicting service or change port in docker-compose.yml
   ```

4. **Database initialization fails**
   ```bash
   # Check logs
   python deployment/init_database.py
   
   # Ensure directories exist and are writable
   mkdir -p uploads chroma_db reports output logs
   ```

### Logs and Debugging

```bash
# View application logs
docker-compose logs linkedin-post-generator

# View all service logs
docker-compose logs

# Follow logs in real-time
docker-compose logs -f

# Check container status
docker-compose ps

# Access container shell
docker-compose exec linkedin-post-generator bash
```

### Performance Monitoring

```bash
# Check resource usage
docker stats

# Monitor disk space
df -h

# Check memory usage
free -h  # Linux
```

## Security Considerations

1. **Environment Variables**
   - Never commit `.env` files to version control
   - Use strong, unique secret keys
   - Rotate API keys regularly

2. **Network Security**
   - Use HTTPS in production
   - Configure firewall rules
   - Limit access to necessary ports only

3. **Container Security**
   - Keep base images updated
   - Scan for vulnerabilities
   - Use non-root user in containers

## Backup and Recovery

### Backup Important Data
```bash
# Backup vector database
tar -czf backup_$(date +%Y%m%d).tar.gz chroma_db/

# Backup uploaded files
tar -czf uploads_backup_$(date +%Y%m%d).tar.gz uploads/

# Backup configuration
cp .env .env.backup
```

### Recovery
```bash
# Restore vector database
tar -xzf backup_YYYYMMDD.tar.gz

# Restore uploaded files
tar -xzf uploads_backup_YYYYMMDD.tar.gz

# Restart services
docker-compose restart
```

## Production Deployment

For production environments:

1. **Use external databases** - Consider managed vector databases
2. **Implement load balancing** - Use nginx or cloud load balancers
3. **Set up monitoring** - Use Prometheus, Grafana, or cloud monitoring
4. **Configure logging** - Centralized logging with ELK stack or cloud logging
5. **Implement CI/CD** - Automated testing and deployment pipelines
6. **Security hardening** - Regular security audits and updates

## Support

For deployment issues:
1. Check the logs first
2. Run the verification script
3. Review the troubleshooting section
4. Check the main project documentation