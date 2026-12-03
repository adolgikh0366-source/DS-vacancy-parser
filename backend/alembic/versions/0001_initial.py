"""initial schema per TZ section 5.4

Revision ID: 0001
Revises:
Create Date: 2025-01-01

"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(255)),
        sa.Column("source", sa.String(50)),
        sa.Column("name", sa.String(500)),
        sa.Column("industry", sa.String(255)),
        sa.Column("size", sa.String(50)),
        sa.Column("rating", sa.Numeric(3, 2)),
        sa.Column("url", sa.String(1000)),
        sa.Column("contact_info", sa.JSON()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "vacancies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(255), unique=True),
        sa.Column("source", sa.String(50)),
        sa.Column("title", sa.String(500)),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id")),
        sa.Column("description", sa.Text()),
        sa.Column("salary_from", sa.Integer()),
        sa.Column("salary_to", sa.Integer()),
        sa.Column("currency", sa.String(10)),
        sa.Column("location", sa.String(255)),
        sa.Column("work_format", sa.String(50)),
        sa.Column("experience", sa.String(50)),
        sa.Column("published_at", sa.DateTime()),
        sa.Column("url", sa.String(1000)),
        sa.Column("status", sa.String(50), server_default="new"),
        sa.Column("score_total", sa.Numeric(5, 2), server_default="0"),
        sa.Column("score_employer_rating", sa.Numeric(5, 2), server_default="0"),
        sa.Column("score_skill_match", sa.Numeric(5, 2), server_default="0"),
        sa.Column("score_location", sa.Numeric(5, 2), server_default="0"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(255)),
        sa.Column("source", sa.String(50)),
        sa.Column("name", sa.String(500)),
        sa.Column("rating", sa.Numeric(3, 2)),
        sa.Column("orders_count", sa.Integer()),
        sa.Column("url", sa.String(1000)),
        sa.Column("contact_info", sa.JSON()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "freelance_orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(255), unique=True),
        sa.Column("source", sa.String(50)),
        sa.Column("title", sa.String(500)),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id")),
        sa.Column("description", sa.Text()),
        sa.Column("budget_from", sa.Integer()),
        sa.Column("budget_to", sa.Integer()),
        sa.Column("currency", sa.String(10)),
        sa.Column("deadline", sa.Date()),
        sa.Column("category", sa.String(100)),
        sa.Column("url", sa.String(1000)),
        sa.Column("status", sa.String(50), server_default="new"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "resumes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("variant_name", sa.String(50)),
        sa.Column("content", sa.Text()),
        sa.Column("file_path", sa.String(500)),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vacancy_id", sa.Integer(), sa.ForeignKey("vacancies.id")),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("freelance_orders.id")),
        sa.Column("resume_variant", sa.String(50)),
        sa.Column("sent_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("status", sa.String(50), server_default="sent"),
        sa.Column("response_at", sa.DateTime()),
        sa.Column("response_text", sa.Text()),
    )
    op.create_table(
        "analytics_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_date", sa.Date()),
        sa.Column("period_start", sa.Date()),
        sa.Column("period_end", sa.Date()),
        sa.Column("data", sa.JSON()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("applications.id")),
        sa.Column("event_id", sa.String(255)),
        sa.Column("summary", sa.String(500)),
        sa.Column("start_time", sa.DateTime()),
        sa.Column("end_time", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), unique=True),
        sa.Column("value", sa.JSON()),
    )


def downgrade() -> None:
    for table in (
        "settings",
        "calendar_events",
        "analytics_reports",
        "applications",
        "resumes",
        "freelance_orders",
        "customers",
        "vacancies",
        "companies",
    ):
        op.drop_table(table)
