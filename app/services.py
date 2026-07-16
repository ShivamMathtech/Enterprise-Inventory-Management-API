from __future__ import annotations
import json, secrets
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.entities import *


def audit(db:Session, actor_id:str|None, action:str, entity_type:str, entity_id:str|None=None, details:dict|None=None):
    db.add(AuditLog(actor_id=actor_id,action=action,entity_type=entity_type,entity_id=entity_id,details=json.dumps(details or {},default=str)))

def balance(db:Session, warehouse_id:str, product_id:str, lock:bool=False) -> InventoryBalance:
    stmt=select(InventoryBalance).where(InventoryBalance.warehouse_id==warehouse_id,InventoryBalance.product_id==product_id)
    if lock: stmt=stmt.with_for_update()
    row=db.scalar(stmt)
    if not row:
        row=InventoryBalance(warehouse_id=warehouse_id,product_id=product_id)
        db.add(row); db.flush()
    return row

def available(b:InventoryBalance): return b.on_hand-b.reserved-b.damaged

def move(db:Session, *, warehouse_id:str, product_id:str, qty:int=0, reserved_delta:int=0, movement_type:MovementType, user_id:str, reference_type:str|None=None, reference_id:str|None=None, unit_cost=None, note=None, lot_number=None, expiry_date=None):
    b=balance(db,warehouse_id,product_id,lock=True)
    if b.on_hand+qty < 0: raise HTTPException(409,'Insufficient on-hand stock')
    if b.reserved+reserved_delta < 0: raise HTTPException(409,'Reserved stock cannot become negative')
    if b.reserved+reserved_delta > b.on_hand+qty-b.damaged: raise HTTPException(409,'Insufficient available stock')
    b.on_hand+=qty; b.reserved+=reserved_delta
    m=StockMovement(warehouse_id=warehouse_id,product_id=product_id,movement_type=movement_type,quantity_delta=qty,reserved_delta=reserved_delta,reference_type=reference_type,reference_id=reference_id,unit_cost=unit_cost,note=note,lot_number=lot_number,expiry_date=expiry_date,created_by=user_id)
    db.add(m); db.flush(); return m

def number(prefix:str): return f'{prefix}-{datetime.now(timezone.utc):%Y%m%d}-{secrets.token_hex(3).upper()}'

def recalc_po(db:Session,po:PurchaseOrder):
    items=db.scalars(select(PurchaseOrderItem).where(PurchaseOrderItem.purchase_order_id==po.id)).all()
    subtotal=sum(Decimal(i.ordered_quantity)*i.unit_cost for i in items)
    tax=sum(Decimal(i.ordered_quantity)*i.unit_cost*i.tax_rate/Decimal(100) for i in items)
    po.subtotal=subtotal; po.tax_amount=tax; po.total_amount=subtotal+tax
