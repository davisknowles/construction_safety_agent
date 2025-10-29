#!/usr/bin/env python3
"""
Database management CLI script
Usage: python manage_db.py [command]
"""
import asyncio
import sys
import argparse
from pathlib import Path

# Add the project root to sys.path so we can import our modules
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.core.database import DatabaseManager, check_connection
from app.core.config import settings
from app.core.logging import setup_logging, logger

def init_db():
    """Initialize the database with tables and initial data"""
    logger.info("Initializing database...")
    try:
        if not check_connection():
            logger.error("Cannot connect to database. Check your configuration.")
            return False
        
        DatabaseManager.init_db()
        logger.info("Database initialization completed successfully")
        return True
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False

def reset_db():
    """Reset the database (WARNING: This will delete all data!)"""
    logger.warning("Resetting database - ALL DATA WILL BE LOST!")
    
    # Ask for confirmation
    confirm = input("Are you sure you want to reset the database? Type 'yes' to confirm: ")
    if confirm.lower() != 'yes':
        logger.info("Database reset cancelled")
        return False
    
    try:
        DatabaseManager.reset_db()
        logger.info("Database reset completed successfully")
        return True
    except Exception as e:
        logger.error(f"Database reset failed: {e}")
        return False

def check_db():
    """Check database connection and status"""
    logger.info("Checking database connection...")
    
    if check_connection():
        logger.info("✅ Database connection successful")
        
        # Get database stats
        try:
            stats = DatabaseManager.get_db_stats()
            logger.info("Database statistics:")
            for table, count in stats.items():
                logger.info(f"  {table}: {count} records")
        except Exception as e:
            logger.warning(f"Could not retrieve database stats: {e}")
        
        return True
    else:
        logger.error("❌ Database connection failed")
        return False

def create_sample_data():
    """Create sample data for development/testing"""
    logger.info("Creating sample data...")
    
    try:
        from app.services.database_service import IncidentService, TrainingService, AuditService
        from app.core.database import get_db_context
        from app.models.database import SeverityEnum, StatusEnum
        from datetime import datetime, timedelta
        import random
        
        with get_db_context() as db:
            # Create sample employees
            employees_data = [
                {"employee_id": "EMP001", "employee_name": "John Smith", "department": "Manufacturing", "job_title": "Machine Operator"},
                {"employee_id": "EMP002", "employee_name": "Sarah Johnson", "department": "Safety", "job_title": "Safety Coordinator"},
                {"employee_id": "EMP003", "employee_name": "Mike Davis", "department": "Maintenance", "job_title": "Maintenance Technician"},
                {"employee_id": "EMP004", "employee_name": "Lisa Brown", "department": "Quality", "job_title": "Quality Inspector"},
                {"employee_id": "EMP005", "employee_name": "David Wilson", "department": "Operations", "job_title": "Operations Manager"},
            ]
            
            for emp_data in employees_data:
                try:
                    TrainingService.create_employee(db, emp_data)
                except:
                    pass  # Employee might already exist
            
            # Create sample incidents
            incidents_data = [
                {
                    "incident_id": "INC-2024-001",
                    "reported_date": datetime.now() - timedelta(days=30),
                    "department": "Manufacturing", 
                    "incident_type": "Equipment Malfunction",
                    "severity": SeverityEnum.MEDIUM,
                    "status": StatusEnum.RESOLVED,
                    "description": "Conveyor belt stopped unexpectedly during production",
                    "resolution_notes": "Replaced worn belt and updated maintenance schedule",
                    "resolution_time_hours": 4.5
                },
                {
                    "incident_id": "INC-2024-002", 
                    "reported_date": datetime.now() - timedelta(days=15),
                    "department": "Maintenance",
                    "incident_type": "Near Miss",
                    "severity": SeverityEnum.LOW,
                    "status": StatusEnum.CLOSED,
                    "description": "Worker almost slipped on wet floor in maintenance area",
                    "resolution_notes": "Added additional warning signs and improved drainage",
                    "resolution_time_hours": 1.0
                },
                {
                    "incident_id": "INC-2024-003",
                    "reported_date": datetime.now() - timedelta(days=7), 
                    "department": "Manufacturing",
                    "incident_type": "Minor Injury",
                    "severity": SeverityEnum.HIGH,
                    "status": StatusEnum.IN_PROGRESS,
                    "description": "Worker cut finger on sharp edge of metal component",
                    "resolution_time_hours": None
                },
                {
                    "incident_id": "INC-2024-004",
                    "reported_date": datetime.now() - timedelta(days=2),
                    "department": "Quality",
                    "incident_type": "Safety Violation", 
                    "severity": SeverityEnum.MEDIUM,
                    "status": StatusEnum.OPEN,
                    "description": "Employee not wearing required safety glasses in inspection area"
                }
            ]
            
            for incident_data in incidents_data:
                try:
                    IncidentService.create_incident(db, incident_data)
                except:
                    pass  # Incident might already exist
            
            # Create sample audits
            audits_data = [
                {
                    "audit_id": "AUD-2024-Q1",
                    "audit_date": datetime.now() - timedelta(days=90),
                    "department": "Manufacturing",
                    "auditor": "External Auditor - SafetyCorp",
                    "audit_type": "External",
                    "compliance_score": 87.5,
                    "findings": "Overall good safety practices. Some areas for improvement in documentation.",
                    "action_items": "1. Update safety procedure documentation\n2. Increase frequency of safety training",
                    "followup_date": datetime.now() + timedelta(days=30)
                },
                {
                    "audit_id": "AUD-2024-Q2", 
                    "audit_date": datetime.now() - timedelta(days=45),
                    "department": "Maintenance",
                    "auditor": "Internal - Sarah Johnson",
                    "audit_type": "Internal",
                    "compliance_score": 92.0,
                    "findings": "Excellent adherence to lockout/tagout procedures.",
                    "action_items": "Continue current practices. Minor improvements in tool organization.",
                    "followup_completed": True
                }
            ]
            
            for audit_data in audits_data:
                try:
                    AuditService.create_audit(db, audit_data)
                except:
                    pass  # Audit might already exist
        
        logger.info("Sample data created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create sample data: {e}")
        return False

def run_migrations():
    """Run database migrations using Alembic"""
    logger.info("Running database migrations...")
    import subprocess
    
    try:
        # Run Alembic migrations
        result = subprocess.run([
            sys.executable, "-m", "alembic", "upgrade", "head"
        ], cwd=project_root, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info("Migrations completed successfully")
            if result.stdout:
                logger.info(f"Alembic output: {result.stdout}")
            return True
        else:
            logger.error(f"Migration failed: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to run migrations: {e}")
        return False

def main():
    """Main CLI function"""
    # Setup logging
    setup_logging()
    
    parser = argparse.ArgumentParser(description="Database management for Safety Agent")
    parser.add_argument("command", choices=[
        "init", "reset", "check", "migrate", "sample-data"
    ], help="Command to execute")
    
    args = parser.parse_args()
    
    logger.info(f"Executing command: {args.command}")
    logger.info(f"Database URL: {settings.database_url}")
    
    success = False
    
    if args.command == "init":
        success = init_db()
    elif args.command == "reset":
        success = reset_db()
    elif args.command == "check":
        success = check_db()
    elif args.command == "migrate":
        success = run_migrations()
    elif args.command == "sample-data":
        success = create_sample_data()
    
    if success:
        logger.info(f"Command '{args.command}' completed successfully")
        sys.exit(0)
    else:
        logger.error(f"Command '{args.command}' failed")
        sys.exit(1)

if __name__ == "__main__":
    main()