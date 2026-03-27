from typing import List, Optional

from sqlalchemy.orm import Session

from .models import Customer, Order, Product


# ── Customers ─────────────────────────────────────────────────────────────────

def get_all_customers(session: Session) -> List[Customer]:
    return session.query(Customer).all()


def get_customer_by_id(session: Session, customer_id: int) -> Optional[Customer]:
    return session.get(Customer, customer_id)


# ── Products ──────────────────────────────────────────────────────────────────

def get_all_products(session: Session) -> List[Product]:
    return session.query(Product).all()


def get_product_by_id(session: Session, product_id: int) -> Optional[Product]:
    return session.get(Product, product_id)


# ── Orders ────────────────────────────────────────────────────────────────────

def get_all_orders(session: Session) -> List[Order]:
    return session.query(Order).all()


def get_order_by_id(session: Session, order_id: int) -> Optional[Order]:
    return session.get(Order, order_id)


def get_orders_by_customer(session: Session, customer_id: int) -> List[Order]:
    return session.query(Order).filter(Order.customer_id == customer_id).all()
