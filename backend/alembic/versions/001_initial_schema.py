"""Initial database schema with all safety data models

Revision ID: 001_initial_schema
Revises: 
Create Date: 2024-10-28 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types
    severity_enum = sa.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='severityenum')
    status_enum = sa.Enum('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', name='statusenum') 
    query_type_enum = sa.Enum('CONVERSATIONAL', 'ANALYTICAL', 'HYBRID', name='querytypeenum')

    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=True),
        sa.Column('role', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_id', 'users', ['id'], unique=False)
    op.create_index('ix_users_user_id', 'users', ['user_id'], unique=True)
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # Create employees table
    op.create_table('employees',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.String(length=50), nullable=False),
        sa.Column('employee_name', sa.String(length=255), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('job_title', sa.String(length=150), nullable=True),
        sa.Column('hire_date', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_employees_id', 'employees', ['id'], unique=False)
    op.create_index('ix_employees_employee_id', 'employees', ['employee_id'], unique=True)
    op.create_index('ix_employees_department', 'employees', ['department'], unique=False)

    # Create training_courses table
    op.create_table('training_courses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('course_code', sa.String(length=50), nullable=True),
        sa.Column('course_name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('duration_hours', sa.Float(), nullable=False),
        sa.Column('certification_type', sa.String(length=100), nullable=True),
        sa.Column('validity_months', sa.Integer(), nullable=True),
        sa.Column('is_mandatory', sa.Boolean(), nullable=True),
        sa.Column('department_specific', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_training_courses_id', 'training_courses', ['id'], unique=False)
    op.create_index('ix_training_courses_course_code', 'training_courses', ['course_code'], unique=True)

    # Create safety_incidents table
    op.create_table('safety_incidents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('incident_id', sa.String(length=50), nullable=False),
        sa.Column('reported_date', sa.DateTime(), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('incident_type', sa.String(length=100), nullable=False),
        sa.Column('severity', severity_enum, nullable=False),
        sa.Column('status', status_enum, nullable=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('resolution_notes', sa.Text(), nullable=True),
        sa.Column('assignee_id', sa.Integer(), nullable=True),
        sa.Column('resolution_time_hours', sa.Float(), nullable=True),
        sa.Column('employees_affected', sa.Integer(), nullable=True),
        sa.Column('cost_impact', sa.Float(), nullable=True),
        sa.Column('location', sa.String(length=255), nullable=True),
        sa.Column('smartsheet_row_id', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['assignee_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_safety_incidents_id', 'safety_incidents', ['id'], unique=False)
    op.create_index('ix_safety_incidents_incident_id', 'safety_incidents', ['incident_id'], unique=True)
    op.create_index('ix_safety_incidents_reported_date', 'safety_incidents', ['reported_date'], unique=False)
    op.create_index('ix_safety_incidents_department', 'safety_incidents', ['department'], unique=False)
    op.create_index('ix_safety_incidents_severity', 'safety_incidents', ['severity'], unique=False)
    op.create_index('ix_safety_incidents_status', 'safety_incidents', ['status'], unique=False)
    op.create_index('ix_safety_incidents_assignee_id', 'safety_incidents', ['assignee_id'], unique=False)

    # Create training_records table
    op.create_table('training_records',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('course_id', sa.Integer(), nullable=False),
        sa.Column('completion_date', sa.DateTime(), nullable=False),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('instructor', sa.String(length=255), nullable=True),
        sa.Column('location', sa.String(length=255), nullable=True),
        sa.Column('certification_issued', sa.Boolean(), nullable=True),
        sa.Column('certification_number', sa.String(length=100), nullable=True),
        sa.Column('expiry_date', sa.DateTime(), nullable=True),
        sa.Column('smartsheet_row_id', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['course_id'], ['training_courses.id'], ),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_training_records_id', 'training_records', ['id'], unique=False)
    op.create_index('ix_training_records_employee_id', 'training_records', ['employee_id'], unique=False)
    op.create_index('ix_training_records_course_id', 'training_records', ['course_id'], unique=False)
    op.create_index('ix_training_records_completion_date', 'training_records', ['completion_date'], unique=False)
    op.create_index('ix_training_records_expiry_date', 'training_records', ['expiry_date'], unique=False)

    # Create safety_audits table
    op.create_table('safety_audits',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('audit_id', sa.String(length=50), nullable=False),
        sa.Column('audit_date', sa.DateTime(), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('auditor', sa.String(length=255), nullable=False),
        sa.Column('audit_type', sa.String(length=100), nullable=True),
        sa.Column('compliance_score', sa.Float(), nullable=False),
        sa.Column('max_possible_score', sa.Float(), nullable=True),
        sa.Column('scope', sa.Text(), nullable=True),
        sa.Column('findings', sa.Text(), nullable=False),
        sa.Column('action_items', sa.Text(), nullable=False),
        sa.Column('recommendations', sa.Text(), nullable=True),
        sa.Column('followup_date', sa.DateTime(), nullable=True),
        sa.Column('followup_completed', sa.Boolean(), nullable=True),
        sa.Column('followup_notes', sa.Text(), nullable=True),
        sa.Column('smartsheet_row_id', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_safety_audits_id', 'safety_audits', ['id'], unique=False)
    op.create_index('ix_safety_audits_audit_id', 'safety_audits', ['audit_id'], unique=True)
    op.create_index('ix_safety_audits_audit_date', 'safety_audits', ['audit_date'], unique=False)
    op.create_index('ix_safety_audits_department', 'safety_audits', ['department'], unique=False)
    op.create_index('ix_safety_audits_followup_date', 'safety_audits', ['followup_date'], unique=False)

    # Create document_store table
    op.create_table('document_store',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('document_type', sa.String(length=100), nullable=True),
        sa.Column('source', sa.String(length=255), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=True),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('version', sa.String(length=20), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_document_store_id', 'document_store', ['id'], unique=False)
    op.create_index('ix_document_store_document_id', 'document_store', ['document_id'], unique=True)
    op.create_index('ix_document_store_document_type', 'document_store', ['document_type'], unique=False)
    op.create_index('ix_document_store_department', 'document_store', ['department'], unique=False)

    # Create document_chunks table
    op.create_table('document_chunks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('chunk_id', sa.String(length=100), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('vector_id', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['document_store.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_document_chunks_id', 'document_chunks', ['id'], unique=False)
    op.create_index('ix_document_chunks_chunk_id', 'document_chunks', ['chunk_id'], unique=True)
    op.create_index('ix_document_chunks_document_id', 'document_chunks', ['document_id'], unique=False)
    op.create_index('ix_document_chunks_vector_id', 'document_chunks', ['vector_id'], unique=True)

    # Create query_history table
    op.create_table('query_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.String(length=100), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('query', sa.Text(), nullable=False),
        sa.Column('query_type', query_type_enum, nullable=False),
        sa.Column('engine_used', sa.String(length=50), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('processing_time', sa.Float(), nullable=True),
        sa.Column('result_count', sa.Integer(), nullable=True),
        sa.Column('user_rating', sa.Integer(), nullable=True),
        sa.Column('user_feedback', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_query_history_session_id', 'query_history', ['session_id'], unique=False)
    op.create_index('ix_query_history_user_id', 'query_history', ['user_id'], unique=False)
    op.create_index('ix_query_history_query_type', 'query_history', ['query_type'], unique=False)
    op.create_index('ix_query_history_created_at', 'query_history', ['created_at'], unique=False)

    # Create sync_logs table
    op.create_table('sync_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('sync_type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('records_processed', sa.Integer(), nullable=True),
        sa.Column('records_created', sa.Integer(), nullable=True),
        sa.Column('records_updated', sa.Integer(), nullable=True),
        sa.Column('records_failed', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_details', sa.JSON(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sync_logs_source', 'sync_logs', ['source'], unique=False)
    op.create_index('ix_sync_logs_status', 'sync_logs', ['status'], unique=False)
    op.create_index('ix_sync_logs_started_at', 'sync_logs', ['started_at'], unique=False)

    # Create incident_training_relations table
    op.create_table('incident_training_relations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('incident_id', sa.Integer(), nullable=False),
        sa.Column('training_course_id', sa.Integer(), nullable=False),
        sa.Column('relation_type', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['incident_id'], ['safety_incidents.id'], ),
        sa.ForeignKeyConstraint(['training_course_id'], ['training_courses.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create system_metrics table
    op.create_table('system_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('metric_name', sa.String(length=100), nullable=False),
        sa.Column('metric_value', sa.Float(), nullable=False),
        sa.Column('metric_unit', sa.String(length=20), nullable=True),
        sa.Column('source', sa.String(length=100), nullable=True),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('recorded_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_system_metrics_metric_name', 'system_metrics', ['metric_name'], unique=False)
    op.create_index('ix_system_metrics_recorded_at', 'system_metrics', ['recorded_at'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('system_metrics')
    op.drop_table('incident_training_relations')
    op.drop_table('sync_logs')
    op.drop_table('query_history')
    op.drop_table('document_chunks')
    op.drop_table('document_store')
    op.drop_table('safety_audits')
    op.drop_table('training_records')
    op.drop_table('safety_incidents')
    op.drop_table('training_courses')
    op.drop_table('employees')
    op.drop_table('users')
    
    # Drop enum types
    op.execute('DROP TYPE IF EXISTS querytypeenum')
    op.execute('DROP TYPE IF EXISTS statusenum')
    op.execute('DROP TYPE IF EXISTS severityenum')