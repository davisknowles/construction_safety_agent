"""
Database connection and session management
"""
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from contextlib import contextmanager
from typing import Generator
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create SQLAlchemy engine
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # Verify connections before use
    pool_recycle=300,    # Recycle connections every 5 minutes
    echo=settings.DEBUG, # Log SQL queries in debug mode
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Metadata for migrations
metadata = MetaData()

def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting database session
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database sessions
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        logger.error(f"Database transaction error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def create_tables():
    """
    Create all database tables
    """
    from app.models.database import Base
    
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise

def drop_tables():
    """
    Drop all database tables (use with caution!)
    """
    from app.models.database import Base
    
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error(f"Failed to drop database tables: {e}")
        raise

def check_connection() -> bool:
    """
    Check if database connection is working
    """
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

class DatabaseManager:
    """
    Database management utilities
    """
    
    @staticmethod
    def init_db():
        """
        Initialize database with tables and initial data
        """
        try:
            # Create tables
            create_tables()
            
            # Add initial data if needed
            DatabaseManager._create_initial_data()
            
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    @staticmethod
    def _create_initial_data():
        """
        Create initial data for the database
        """
        from app.models.database import TrainingCourse, User
        
        with get_db_context() as db:
            # Check if initial data already exists
            if db.query(TrainingCourse).first():
                logger.info("Initial data already exists, skipping creation")
                return
            
            # Create default training courses
            default_courses = [
                TrainingCourse(
                    course_code="SAFETY-001",
                    course_name="Basic Safety Orientation",
                    description="General workplace safety orientation for all employees",
                    duration_hours=4.0,
                    certification_type="Basic Safety",
                    validity_months=12,
                    is_mandatory=True
                ),
                TrainingCourse(
                    course_code="SAFETY-002", 
                    course_name="Equipment Safety Training",
                    description="Safe operation of machinery and equipment",
                    duration_hours=8.0,
                    certification_type="Equipment Safety",
                    validity_months=24,
                    is_mandatory=True,
                    department_specific="Manufacturing"
                ),
                TrainingCourse(
                    course_code="SAFETY-003",
                    course_name="Emergency Response Procedures",
                    description="Emergency evacuation and response protocols",
                    duration_hours=2.0,
                    certification_type="Emergency Response",
                    validity_months=12,
                    is_mandatory=True
                ),
                TrainingCourse(
                    course_code="SAFETY-004",
                    course_name="Hazardous Materials Handling",
                    description="Safe handling and disposal of hazardous materials",
                    duration_hours=6.0,
                    certification_type="HAZMAT",
                    validity_months=36,
                    is_mandatory=False,
                    department_specific="Maintenance"
                ),
                TrainingCourse(
                    course_code="SAFETY-005",
                    course_name="First Aid & CPR",
                    description="Basic first aid and CPR certification training",
                    duration_hours=8.0,
                    certification_type="First Aid/CPR",
                    validity_months=24,
                    is_mandatory=False
                )
            ]
            
            for course in default_courses:
                db.add(course)
            
            # Create system admin user
            admin_user = User(
                user_id="system_admin",
                email="admin@safety-agent.local",
                full_name="System Administrator", 
                department="IT",
                role="admin",
                is_active=True
            )
            db.add(admin_user)
            
            db.commit()
            logger.info(f"Created {len(default_courses)} default training courses and admin user")
    
    @staticmethod
    def reset_db():
        """
        Reset database (drop and recreate all tables)
        """
        logger.warning("Resetting database - all data will be lost!")
        drop_tables()
        DatabaseManager.init_db()
    
    @staticmethod
    def get_db_stats() -> dict:
        """
        Get database statistics
        """
        from app.models.database import (
            SafetyIncident, Employee, TrainingRecord, 
            SafetyAudit, DocumentStore, QueryHistory
        )
        
        with get_db_context() as db:
            stats = {
                "incidents": db.query(SafetyIncident).count(),
                "employees": db.query(Employee).count(), 
                "training_records": db.query(TrainingRecord).count(),
                "audits": db.query(SafetyAudit).count(),
                "documents": db.query(DocumentStore).count(),
                "queries": db.query(QueryHistory).count()
            }
        
        return stats