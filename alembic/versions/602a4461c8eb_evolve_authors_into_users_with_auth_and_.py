"""evolve authors into users with auth and rbac

Revision ID: 602a4461c8eb
Revises: 7839f42807b9
Create Date: 2026-12-17 15:56:58.220193

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '602a4461c8eb'
down_revision: Union[str, Sequence[str], None] = '7839f42807b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('job_title', sa.String(length=100), nullable=True),
        sa.Column('role', sa.Enum('author', 'reader', name='user_role'), server_default='reader', nullable=False),
        sa.Column('status', sa.Enum('pending', 'approved', 'rejected', name='user_status'), server_default='pending', nullable=False),
        sa.Column('post_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('token_version', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_role'), 'users', ['role'], unique=False)
    op.create_index(op.f('ix_users_status'), 'users', ['status'], unique=False)

    # Drop FK on posts BEFORE dropping authors
    op.drop_constraint('posts_author_id_fkey', 'posts', type_='foreignkey')
    op.create_foreign_key(
        'posts_author_id_fkey',
        'posts',
        'users',
        ['author_id'],
        ['id'],
        ondelete='RESTRICT',
    )
    op.drop_table('authors')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table(
        'authors',
        sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
        sa.Column('name', sa.VARCHAR(length=100), autoincrement=False, nullable=False),
        sa.Column('role', sa.VARCHAR(length=100), autoincrement=False, nullable=False),
        sa.Column('post_count', sa.INTEGER(), server_default=sa.text('0'), autoincrement=False, nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('authors_pkey')),
    )
    op.drop_constraint('posts_author_id_fkey', 'posts', type_='foreignkey')
    op.create_foreign_key(
        'posts_author_id_fkey',
        'posts',
        'authors',
        ['author_id'],
        ['id'],
        ondelete='RESTRICT',
    )
    op.drop_index(op.f('ix_users_status'), table_name='users')
    op.drop_index(op.f('ix_users_role'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')

    sa.Enum(name='user_role').drop(op.get_bind(), checkfirst=True)
    sa.Enum(name='user_status').drop(op.get_bind(), checkfirst=True)