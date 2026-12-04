"""Modèle de la table orders."""
from decimal import Decimal

from sqlalchemy import Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    number_of_items: Mapped[int] = mapped_column(Integer, nullable=False)
    # Numeric(10, 2) = montant exact à 2 décimales.
    # On n'utilise jamais un float pour de l'argent : 0.1 + 0.2 != 0.3 en float.
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    def __repr__(self):
        return (
            f"<Order id={self.id} user_id={self.user_id} "
            f"items={self.number_of_items} total={self.total_amount}>"
        )
