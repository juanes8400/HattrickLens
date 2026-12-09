"""La Dimensión económica en las lecturas de clase (2026-12-09).

Para que Cambios y Alertas digan quién cambió de grupo económico entre dos
sincronizaciones, como con las otras tres clasificaciones de la app. Las
lecturas de antes quedan vacías: un vacío no es un cambio.

Revision ID: 0123
Revises: 0122
"""

import sqlalchemy as sa
from alembic import op

revision = "0123"
down_revision = "0122"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("player_class_readings") as batch_op:
        batch_op.add_column(sa.Column("economica", sa.String(16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("player_class_readings") as batch_op:
        batch_op.drop_column("economica")
