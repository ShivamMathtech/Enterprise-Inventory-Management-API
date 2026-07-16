from __future__ import annotations
import enum
import uuid
from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy import String, Boolean, DateTime, Date, ForeignKey, Numeric, Integer, Text, Enum, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def uid() -> str:
    return str(uuid.uuid4())

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class Role(str, enum.Enum):
    super_admin='super_admin'
    inventory_manager='inventory_manager'
    warehouse_manager='warehouse_manager'
    procurement_officer='procurement_officer'
    stock_controller='stock_controller'
    auditor='auditor'
    sales_operator='sales_operator'
    viewer='viewer'

class MovementType(str, enum.Enum):
    opening='opening'; receipt='receipt'; transfer_out='transfer_out'; transfer_in='transfer_in'; reservation='reservation'; release='release'; issue='issue'; adjustment='adjustment'; return_in='return_in'; damage='damage'; count_variance='count_variance'

class POStatus(str, enum.Enum):
    draft='draft'; submitted='submitted'; approved='approved'; partially_received='partially_received'; received='received'; cancelled='cancelled'

class TransferStatus(str, enum.Enum):
    draft='draft'; approved='approved'; in_transit='in_transit'; received='received'; cancelled='cancelled'

class CountStatus(str, enum.Enum):
    draft='draft'; counting='counting'; submitted='submitted'; approved='approved'; cancelled='cancelled'

class ReservationStatus(str, enum.Enum):
    active='active'; fulfilled='fulfilled'; released='released'; expired='expired'

class User(Base):
    __tablename__='users'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str]=mapped_column(String(320), unique=True, index=True)
    full_name: Mapped[str]=mapped_column(String(150))
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[Role]=mapped_column(Enum(Role), default=Role.viewer, index=True)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    failed_login_attempts: Mapped[int]=mapped_column(Integer, default=0)
    locked_until: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class RefreshToken(Base):
    __tablename__='refresh_tokens'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str]=mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_hash: Mapped[str]=mapped_column(String(64), unique=True, index=True)
    family_id: Mapped[str]=mapped_column(String(36), index=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_hash: Mapped[str|None]=mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class Warehouse(Base):
    __tablename__='warehouses'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    code: Mapped[str]=mapped_column(String(30), unique=True, index=True)
    name: Mapped[str]=mapped_column(String(120))
    address: Mapped[str]=mapped_column(Text)
    city: Mapped[str]=mapped_column(String(80), index=True)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class Supplier(Base):
    __tablename__='suppliers'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    code: Mapped[str]=mapped_column(String(30), unique=True, index=True)
    name: Mapped[str]=mapped_column(String(160), index=True)
    email: Mapped[str|None]=mapped_column(String(320), nullable=True)
    phone: Mapped[str|None]=mapped_column(String(40), nullable=True)
    tax_id: Mapped[str|None]=mapped_column(String(80), nullable=True)
    payment_terms_days: Mapped[int]=mapped_column(Integer, default=30)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class Category(Base):
    __tablename__='categories'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str]=mapped_column(String(100), unique=True, index=True)
    description: Mapped[str|None]=mapped_column(Text, nullable=True)

class Product(Base):
    __tablename__='products'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    sku: Mapped[str]=mapped_column(String(80), unique=True, index=True)
    barcode: Mapped[str|None]=mapped_column(String(80), unique=True, nullable=True)
    name: Mapped[str]=mapped_column(String(180), index=True)
    description: Mapped[str|None]=mapped_column(Text, nullable=True)
    category_id: Mapped[str]=mapped_column(ForeignKey('categories.id'))
    unit: Mapped[str]=mapped_column(String(30), default='pcs')
    cost_price: Mapped[Decimal]=mapped_column(Numeric(14,2), default=0)
    sale_price: Mapped[Decimal]=mapped_column(Numeric(14,2), default=0)
    reorder_point: Mapped[int]=mapped_column(Integer, default=10)
    reorder_quantity: Mapped[int]=mapped_column(Integer, default=50)
    track_lot: Mapped[bool]=mapped_column(Boolean, default=False)
    track_expiry: Mapped[bool]=mapped_column(Boolean, default=False)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class InventoryBalance(Base):
    __tablename__='inventory_balances'
    __table_args__=(UniqueConstraint('warehouse_id','product_id',name='uq_balance_wh_product'),)
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id', ondelete='CASCADE'), index=True)
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id', ondelete='CASCADE'), index=True)
    on_hand: Mapped[int]=mapped_column(Integer, default=0)
    reserved: Mapped[int]=mapped_column(Integer, default=0)
    damaged: Mapped[int]=mapped_column(Integer, default=0)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class StockMovement(Base):
    __tablename__='stock_movements'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'), index=True)
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id'), index=True)
    movement_type: Mapped[MovementType]=mapped_column(Enum(MovementType), index=True)
    quantity_delta: Mapped[int]=mapped_column(Integer)
    reserved_delta: Mapped[int]=mapped_column(Integer, default=0)
    reference_type: Mapped[str|None]=mapped_column(String(50), nullable=True)
    reference_id: Mapped[str|None]=mapped_column(String(36), nullable=True, index=True)
    unit_cost: Mapped[Decimal|None]=mapped_column(Numeric(14,2), nullable=True)
    lot_number: Mapped[str|None]=mapped_column(String(100), nullable=True)
    expiry_date: Mapped[date|None]=mapped_column(Date, nullable=True)
    note: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_by: Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow, index=True)

class PurchaseOrder(Base):
    __tablename__='purchase_orders'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    po_number: Mapped[str]=mapped_column(String(40), unique=True, index=True)
    supplier_id: Mapped[str]=mapped_column(ForeignKey('suppliers.id'))
    warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    status: Mapped[POStatus]=mapped_column(Enum(POStatus), default=POStatus.draft, index=True)
    expected_date: Mapped[date|None]=mapped_column(Date, nullable=True)
    notes: Mapped[str|None]=mapped_column(Text, nullable=True)
    subtotal: Mapped[Decimal]=mapped_column(Numeric(14,2), default=0)
    tax_amount: Mapped[Decimal]=mapped_column(Numeric(14,2), default=0)
    total_amount: Mapped[Decimal]=mapped_column(Numeric(14,2), default=0)
    created_by: Mapped[str]=mapped_column(ForeignKey('users.id'))
    approved_by: Mapped[str|None]=mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class PurchaseOrderItem(Base):
    __tablename__='purchase_order_items'
    __table_args__=(UniqueConstraint('purchase_order_id','product_id',name='uq_po_product'),)
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    purchase_order_id: Mapped[str]=mapped_column(ForeignKey('purchase_orders.id', ondelete='CASCADE'), index=True)
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id'))
    ordered_quantity: Mapped[int]=mapped_column(Integer)
    received_quantity: Mapped[int]=mapped_column(Integer, default=0)
    unit_cost: Mapped[Decimal]=mapped_column(Numeric(14,2))
    tax_rate: Mapped[Decimal]=mapped_column(Numeric(5,2), default=0)

class StockTransfer(Base):
    __tablename__='stock_transfers'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    transfer_number: Mapped[str]=mapped_column(String(40), unique=True, index=True)
    source_warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    destination_warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    status: Mapped[TransferStatus]=mapped_column(Enum(TransferStatus), default=TransferStatus.draft, index=True)
    notes: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_by: Mapped[str]=mapped_column(ForeignKey('users.id'))
    approved_by: Mapped[str|None]=mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class StockTransferItem(Base):
    __tablename__='stock_transfer_items'
    __table_args__=(UniqueConstraint('transfer_id','product_id',name='uq_transfer_product'),)
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    transfer_id: Mapped[str]=mapped_column(ForeignKey('stock_transfers.id', ondelete='CASCADE'), index=True)
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id'))
    quantity: Mapped[int]=mapped_column(Integer)
    received_quantity: Mapped[int]=mapped_column(Integer, default=0)

class StockReservation(Base):
    __tablename__='stock_reservations'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    reservation_number: Mapped[str]=mapped_column(String(50), unique=True, index=True)
    warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id'))
    quantity: Mapped[int]=mapped_column(Integer)
    status: Mapped[ReservationStatus]=mapped_column(Enum(ReservationStatus), default=ReservationStatus.active, index=True)
    external_reference: Mapped[str|None]=mapped_column(String(100), nullable=True, index=True)
    expires_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class CycleCount(Base):
    __tablename__='cycle_counts'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    count_number: Mapped[str]=mapped_column(String(50), unique=True, index=True)
    warehouse_id: Mapped[str]=mapped_column(ForeignKey('warehouses.id'))
    status: Mapped[CountStatus]=mapped_column(Enum(CountStatus), default=CountStatus.draft, index=True)
    scheduled_date: Mapped[date]=mapped_column(Date)
    notes: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_by: Mapped[str]=mapped_column(ForeignKey('users.id'))
    approved_by: Mapped[str|None]=mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class CycleCountItem(Base):
    __tablename__='cycle_count_items'
    __table_args__=(UniqueConstraint('cycle_count_id','product_id',name='uq_count_product'),)
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    cycle_count_id: Mapped[str]=mapped_column(ForeignKey('cycle_counts.id', ondelete='CASCADE'), index=True)
    product_id: Mapped[str]=mapped_column(ForeignKey('products.id'))
    system_quantity: Mapped[int]=mapped_column(Integer)
    counted_quantity: Mapped[int|None]=mapped_column(Integer, nullable=True)
    variance: Mapped[int]=mapped_column(Integer, default=0)

class Alert(Base):
    __tablename__='alerts'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    alert_type: Mapped[str]=mapped_column(String(50), index=True)
    severity: Mapped[str]=mapped_column(String(20), default='warning', index=True)
    title: Mapped[str]=mapped_column(String(200))
    message: Mapped[str]=mapped_column(Text)
    warehouse_id: Mapped[str|None]=mapped_column(ForeignKey('warehouses.id'), nullable=True)
    product_id: Mapped[str|None]=mapped_column(ForeignKey('products.id'), nullable=True)
    is_resolved: Mapped[bool]=mapped_column(Boolean, default=False, index=True)
    resolved_by: Mapped[str|None]=mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow)

class AuditLog(Base):
    __tablename__='audit_logs'
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str|None]=mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    action: Mapped[str]=mapped_column(String(100), index=True)
    entity_type: Mapped[str]=mapped_column(String(60), index=True)
    entity_id: Mapped[str|None]=mapped_column(String(36), nullable=True)
    details: Mapped[str|None]=mapped_column(Text, nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=utcnow, index=True)

Index('ix_movements_product_warehouse_time', StockMovement.product_id, StockMovement.warehouse_id, StockMovement.created_at)
