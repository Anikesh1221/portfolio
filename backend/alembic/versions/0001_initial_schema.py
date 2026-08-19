"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-16

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable UUID extension
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # Create audit_event enum manually.
    # create_type=False prevents SQLAlchemy from trying
    # to create the enum a second time.
    audit_event = postgresql.ENUM(
        "LOGIN",
        "LOGIN_FAILED",
        "LOGOUT",
        "PROJECT_CREATED",
        "PROJECT_UPDATED",
        "PROJECT_DELETED",
        name="audit_event",
        create_type=False,
    )

    op.execute("""
        CREATE TYPE audit_event AS ENUM (
            'LOGIN',
            'LOGIN_FAILED',
            'LOGOUT',
            'PROJECT_CREATED',
            'PROJECT_UPDATED',
            'PROJECT_DELETED'
        )
        """)

    # Admin users table
    op.create_table(
        "admin_users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
        ),
        sa.Column(
            "username",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column(
            "email",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column(
            "password_hash",
            sa.String(length=255),
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "username",
            name="uq_admin_users_username",
        ),
        sa.UniqueConstraint(
            "email",
            name="uq_admin_users_email",
        ),
    )

    op.create_index(
        "ix_admin_users_username",
        "admin_users",
        ["username"],
    )

    op.create_index(
        "ix_admin_users_email",
        "admin_users",
        ["email"],
    )

    # Projects table
    op.create_table(
        "projects",
        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "title",
            sa.String(length=200),
            nullable=False,
        ),
        sa.Column(
            "description",
            sa.Text(),
            nullable=False,
        ),
        sa.Column(
            "image_url",
            sa.String(length=2048),
            nullable=True,
        ),
        sa.Column(
            "technologies",
            postgresql.ARRAY(sa.String(length=64)),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "github_url",
            sa.String(length=2048),
            nullable=True,
        ),
        sa.Column(
            "live_demo_url",
            sa.String(length=2048),
            nullable=True,
        ),
        sa.Column(
            "featured",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_projects_featured",
        "projects",
        ["featured"],
    )

    # Audit logs table
    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "event",
            audit_event,
            nullable=False,
        ),
        sa.Column(
            "admin_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "admin_users.id",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "project_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "detail",
            sa.String(length=255),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_audit_logs_admin_user_id",
        "audit_logs",
        ["admin_user_id"],
    )


def downgrade() -> None:
    # Remove audit logs
    op.drop_index(
        "ix_audit_logs_admin_user_id",
        table_name="audit_logs",
    )

    op.drop_table("audit_logs")

    # Remove projects
    op.drop_index(
        "ix_projects_featured",
        table_name="projects",
    )

    op.drop_table("projects")

    # Remove admin users
    op.drop_index(
        "ix_admin_users_email",
        table_name="admin_users",
    )

    op.drop_index(
        "ix_admin_users_username",
        table_name="admin_users",
    )

    op.drop_table("admin_users")

    # Remove enum type
    op.execute("DROP TYPE IF EXISTS audit_event")
