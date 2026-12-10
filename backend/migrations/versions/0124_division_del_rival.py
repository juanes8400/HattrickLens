"""La serie de cada equipo en sus partidos de Copa (2026-12-10).

El Historial de Copa enseña la división del rival bajo su nombre. Se guarda
en el partido, no en el equipo: es la serie que tenía AL JUGARLO. Las filas
de antes quedan vacías y la sincronización rellena las de esta temporada.

Revision ID: 0124
Revises: 0123
"""

import sqlalchemy as sa
from alembic import op

revision = "0124"
down_revision = "0123"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("matches") as batch_op:
        batch_op.add_column(sa.Column("home_series_name", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("away_series_name", sa.String(32), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("matches") as batch_op:
        batch_op.drop_column("away_series_name")
        batch_op.drop_column("home_series_name")
