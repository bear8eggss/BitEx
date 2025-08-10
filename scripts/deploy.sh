#!/bin/bash

# BitEx Deployment Script
# This script handles the deployment of BitEx to production environment

set -e  # Exit on any error

# Configuration
PROJECT_NAME="BitEx"
DOCKER_COMPOSE_FILE="docker-compose.yml"
BACKUP_DIR="/backups/bitex"
LOG_FILE="/var/log/bitex-deploy.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}" | tee -a $LOG_FILE
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}" | tee -a $LOG_FILE
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}" | tee -a $LOG_FILE
    exit 1
}

# Check if required files exist
check_requirements() {
    log "Checking deployment requirements..."
    
    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        error "Docker compose file not found: $DOCKER_COMPOSE_FILE"
    fi
    
    if [ ! -f ".env" ]; then
        error "Environment file not found. Please create .env from .env.example"
    fi
    
    # Check if Docker is running
    if ! docker info > /dev/null 2>&1; then
        error "Docker is not running or accessible"
    fi
    
    log "Requirements check passed"
}

# Create backup of current deployment
backup_current_deployment() {
    log "Creating backup of current deployment..."
    
    mkdir -p $BACKUP_DIR
    BACKUP_NAME="bitex-backup-$(date +%Y%m%d-%H%M%S)"
    
    # Backup database
    if docker-compose ps db | grep -q "Up"; then
        log "Backing up database..."
        docker-compose exec -T db pg_dump -U bitex bitex > "$BACKUP_DIR/$BACKUP_NAME-db.sql"
    fi
    
    # Backup media files
    if [ -d "media" ]; then
        log "Backing up media files..."
        tar -czf "$BACKUP_DIR/$BACKUP_NAME-media.tar.gz" media/
    fi
    
    log "Backup completed: $BACKUP_NAME"
}

# Pull latest code
pull_latest_code() {
    log "Pulling latest code..."
    
    if [ -d ".git" ]; then
        git fetch origin
        git pull origin main
        log "Code updated from git"
    else
        warn "Not a git repository, skipping code pull"
    fi
}

# Build and deploy
deploy() {
    log "Starting deployment..."
    
    # Stop existing services
    log "Stopping existing services..."
    docker-compose down
    
    # Build new images
    log "Building Docker images..."
    docker-compose build --no-cache
    
    # Start services
    log "Starting services..."
    docker-compose up -d
    
    # Wait for services to be ready
    log "Waiting for services to start..."
    sleep 30
    
    # Run migrations
    log "Running database migrations..."
    docker-compose exec web python manage.py migrate
    
    # Collect static files
    log "Collecting static files..."
    docker-compose exec web python manage.py collectstatic --noinput
    
    # Create superuser if needed
    log "Checking for superuser..."
    docker-compose exec web python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser('admin', 'admin@bitex.com', 'admin123')
    print('Superuser created: admin/admin123')
"
    
    log "Deployment completed successfully"
}

# Health check
health_check() {
    log "Performing health check..."
    
    # Check if web service is running
    if ! curl -f http://localhost:8000/ > /dev/null 2>&1; then
        error "Web service health check failed"
    fi
    
    # Check if Celery worker is running
    if ! docker-compose exec celery_worker celery -A config inspect ping > /dev/null 2>&1; then
        error "Celery worker health check failed"
    fi
    
    # Check Redis connection
    if ! docker-compose exec redis redis-cli ping > /dev/null 2>&1; then
        error "Redis health check failed"
    fi
    
    log "All health checks passed"
}

# Cleanup old images and containers
cleanup() {
    log "Cleaning up old Docker resources..."
    
    # Remove unused images
    docker image prune -f
    
    # Remove unused volumes (be careful with this)
    # docker volume prune -f
    
    log "Cleanup completed"
}

# Rollback function
rollback() {
    warn "Rolling back to previous deployment..."
    
    # Stop current deployment
    docker-compose down
    
    # Restore database from latest backup
    LATEST_BACKUP=$(ls -t $BACKUP_DIR/*-db.sql 2>/dev/null | head -n1)
    if [ -n "$LATEST_BACKUP" ]; then
        log "Restoring database from $LATEST_BACKUP"
        docker-compose up -d db
        sleep 10
        docker-compose exec -T db psql -U bitex -d bitex < "$LATEST_BACKUP"
    fi
    
    # Start services
    docker-compose up -d
    
    log "Rollback completed"
}

# Show usage
usage() {
    echo "Usage: $0 {deploy|rollback|health-check|cleanup|backup}"
    echo ""
    echo "Commands:"
    echo "  deploy      - Full deployment (backup, pull, build, deploy)"
    echo "  rollback    - Rollback to previous deployment"
    echo "  health-check - Check service health"
    echo "  cleanup     - Clean up old Docker resources"
    echo "  backup      - Create backup only"
    echo ""
    exit 1
}

# Main script logic
case "$1" in
    deploy)
        check_requirements
        backup_current_deployment
        pull_latest_code
        deploy
        health_check
        cleanup
        log "$PROJECT_NAME deployment completed successfully!"
        ;;
    rollback)
        rollback
        ;;
    health-check)
        health_check
        ;;
    cleanup)
        cleanup
        ;;
    backup)
        backup_current_deployment
        ;;
    *)
        usage
        ;;
esac

exit 0