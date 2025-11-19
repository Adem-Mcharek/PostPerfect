#!/bin/bash

# LinkedIn Post Generator Deployment Script
# This script handles the complete deployment process

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_DIR/.env"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi
    
    # Check environment file
    if [ ! -f "$ENV_FILE" ]; then
        log_warn "Environment file not found. Creating from template..."
        cp "$SCRIPT_DIR/.env.template" "$ENV_FILE"
        log_warn "Please edit $ENV_FILE with your configuration before continuing"
        exit 1
    fi
    
    log_info "Prerequisites check passed"
}

initialize_database() {
    log_info "Initializing database..."
    cd "$PROJECT_DIR"
    python3 "$SCRIPT_DIR/init_database.py"
    if [ $? -eq 0 ]; then
        log_info "Database initialization completed"
    else
        log_error "Database initialization failed"
        exit 1
    fi
}

run_migrations() {
    log_info "Running database migrations..."
    cd "$PROJECT_DIR"
    python3 "$SCRIPT_DIR/migrate_database.py"
    if [ $? -eq 0 ]; then
        log_info "Database migrations completed"
    else
        log_error "Database migrations failed"
        exit 1
    fi
}

build_and_start() {
    log_info "Building and starting services..."
    cd "$PROJECT_DIR"
    
    # Build the application
    docker-compose build
    
    # Start services
    docker-compose up -d
    
    log_info "Services started"
}

verify_deployment() {
    log_info "Verifying deployment..."
    cd "$PROJECT_DIR"
    
    # Wait a bit for services to start
    sleep 10
    
    # Run verification script
    python3 "$SCRIPT_DIR/verify_deployment.py"
    if [ $? -eq 0 ]; then
        log_info "Deployment verification passed"
    else
        log_error "Deployment verification failed"
        log_info "Checking service logs..."
        docker-compose logs --tail=50
        exit 1
    fi
}

show_status() {
    log_info "Deployment Status:"
    echo "===================="
    docker-compose ps
    echo ""
    log_info "Application URL: http://localhost:5000"
    log_info "Health Check: http://localhost:5000/health"
    echo ""
    log_info "To view logs: docker-compose logs -f"
    log_info "To stop services: docker-compose down"
}

# Main deployment process
main() {
    log_info "Starting LinkedIn Post Generator deployment..."
    
    check_prerequisites
    initialize_database
    run_migrations
    build_and_start
    verify_deployment
    show_status
    
    log_info "🎉 Deployment completed successfully!"
}

# Handle command line arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "verify")
        verify_deployment
        ;;
    "init")
        initialize_database
        ;;
    "migrate")
        run_migrations
        ;;
    "health")
        python3 "$SCRIPT_DIR/health_check.py"
        ;;
    *)
        echo "Usage: $0 [deploy|verify|init|migrate|health]"
        echo "  deploy  - Full deployment (default)"
        echo "  verify  - Verify existing deployment"
        echo "  init    - Initialize database only"
        echo "  migrate - Run migrations only"
        echo "  health  - Run health check"
        exit 1
        ;;
esac