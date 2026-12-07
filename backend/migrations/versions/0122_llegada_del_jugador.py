"""La fecha de llegada al club de cada jugador (`ArrivalDate` de `players.xml`).

2026-12-07, caso Ireneo Rodríguez. Un canterano no tiene compra, así que no
tenía fecha de llegada, y sin ella «Precio de venta vs costo» decía que no se
sabía cuándo llegó. Hattrick la manda en la plantilla y se tiraba al leerla.

Revision ID: 0122
Revises: 0121
"""

import sqlalchemy as sa
from alembic import op

revision = "0122"
down_revision = "0121"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("players") as batch_op:
        batch_op.add_column(sa.Column("arrived_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("players") as batch_op:
        batch_op.drop_column("arrived_at")
