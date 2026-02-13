"""add_canvas_states_table

Revision ID: a1b40e5bd31b
Revises: 
Create Date: 2026-02-03 08:46:07.450057

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b40e5bd31b'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'canvas_states',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('nodes_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('edges_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('viewport_json', sa.Text(), nullable=True, server_default='{}'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id')
    )
    op.create_index(op.f('ix_canvas_states_id'), 'canvas_states', ['id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_canvas_states_id'), table_name='canvas_states')
    op.drop_table('canvas_states')
