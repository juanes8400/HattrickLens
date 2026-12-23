"""Las tarjetas de cada jugador, en cada lectura (2026-12-22).

players.xml traía `Cards` desde siempre y se tiraba. Se guarda para la
pestaña Bajas: quién está sancionado y quién está a una amarilla. Las filas de
antes quedan en NULL: no se sabe, y no se inventa un cero.

Revision ID: 0126
Revises: 0125
"""

import sqlalchemy as sa
from alembic import op

revision = "0126"
down_revision = "0125"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("player_snapshots") as batch_op:
        batch_op.add_column(sa.Column("cards", sa.SmallInteger(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("player_snapshots") as batch_op:
        batch_op.drop_column("cards")
