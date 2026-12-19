"""Los Parámetros de Juveniles, en la cuenta (2026-12-19).

Vivían en cada navegador: en otro dispositivo volvían a los originales. Van en
la fila del usuario, y no en una tabla aparte, para que borrar la cuenta se los
lleve sin que nadie tenga que acordarse.

Revision ID: 0125
Revises: 0124
"""

import sqlalchemy as sa
from alembic import op

revision = "0125"
down_revision = "0124"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("youth_params", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("youth_params")
