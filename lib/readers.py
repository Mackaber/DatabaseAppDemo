from datetime import datetime
from typing import List, Optional

from sqlalchemy import asc as sa_asc, desc as sa_desc, or_
from sqlalchemy.orm import Session, joinedload

from .models import Customer, Order, Product, Coupon

# ── Sort-column maps ──────────────────────────────────────────────────────────

_CUSTOMER_SORT = {
    "ID": Customer.id,
    "Name": Customer.name,
    "Email": Customer.email,
}

_PRODUCT_SORT = {
    "ID": Product.id,
    "Name": Product.name,
    "Price ($)": Product.price,
}

_ORDER_SORT = {
    "ID": Order.id,
    "Customer": Customer.name,
    "Product": Product.name,
    "Price ($)": Product.price,
    "Quantity": Order.quantity,
    "Date": Order.date,
}

# ── Simple get-all / get-by-id (unchanged) ────────────────────────────────────

def get_all_coupons(session: Session) -> List[Coupon]:
    return session.query(Coupon).all()

def get_all_customers(session: Session) -> List[Customer]:
    return session.query(Customer).all()


def get_customer_by_id(session: Session, customer_id: int) -> Optional[Customer]:
    return session.get(Customer, customer_id)


def get_all_products(session: Session) -> List[Product]:
    return session.query(Product).all()


def get_product_by_id(session: Session, product_id: int) -> Optional[Product]:
    return session.get(Product, product_id)


def get_all_orders(session: Session) -> List[Order]:
    return session.query(Order).options(joinedload(Order.customer), joinedload(Order.product)).all()


def get_order_by_id(session: Session, order_id: int) -> Optional[Order]:
    return session.query(Order).filter(Order.id == order_id).options(joinedload(Order.customer), joinedload(Order.product)).first()


def get_orders_by_customer(session: Session, customer_id: int) -> List[Order]:
    return session.query(Order).filter(Order.customer_id == customer_id).options(joinedload(Order.customer), joinedload(Order.product)).all()


# ── Filtered / sorted queries ─────────────────────────────────────────────────

def query_customers(
    session: Session,
    search: str = "",
    sort_by: str = "ID",
    ascending: bool = True,
) -> List[Customer]:
    """Return customers filtered by *search* (name or email) and sorted."""
    q = session.query(Customer)
    if search:
        term = f"%{search}%"
        q = q.filter(or_(Customer.name.ilike(term), Customer.email.ilike(term)))
    col = _CUSTOMER_SORT.get(sort_by, Customer.id)
    q = q.order_by(sa_asc(col) if ascending else sa_desc(col))
    return q.all()


def query_products(
    session: Session,
    search: str = "",
    sort_by: str = "ID",
    ascending: bool = True,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
) -> List[Product]:
    """Return products filtered by *search* (name) and price range, then sorted."""
    q = session.query(Product)
    if search:
        q = q.filter(Product.name.ilike(f"%{search}%"))
    if price_min is not None:
        q = q.filter(Product.price >= price_min)
    if price_max is not None:
        q = q.filter(Product.price <= price_max)
    col = _PRODUCT_SORT.get(sort_by, Product.id)
    q = q.order_by(sa_asc(col) if ascending else sa_desc(col))
    return q.all()


def query_orders(
    session: Session,
    search: str = "",
    sort_by: str = "Date",
    ascending: bool = True,
    customer_name: Optional[str] = None,
    product_name: Optional[str] = None,
    date_start: Optional[datetime] = None,
    date_end: Optional[datetime] = None,
) -> List[Order]:
    """Return orders with optional search, dropdown filters, date range, and sort.
    
    Eagerly loads customer and product relationships to avoid DetachedInstanceError
    when the session is closed.
    """
    q = session.query(Order).join(Order.customer).join(Order.product)
    q = q.options(joinedload(Order.customer), joinedload(Order.product))
    if search:
        term = f"%{search}%"
        q = q.filter(or_(Customer.name.ilike(term), Product.name.ilike(term)))
    if customer_name:
        q = q.filter(Customer.name == customer_name)
    if product_name:
        q = q.filter(Product.name == product_name)
    if date_start is not None:
        q = q.filter(Order.date >= date_start)
    if date_end is not None:
        q = q.filter(Order.date <= date_end)
    col = _ORDER_SORT.get(sort_by, Order.date)
    q = q.order_by(sa_asc(col) if ascending else sa_desc(col))
    return q.all()
