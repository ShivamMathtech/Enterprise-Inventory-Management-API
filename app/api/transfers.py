from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import *
from app.schemas.common import *
from app.core.deps import require_roles,current_user
from app.services import number,balance,available,move,audit

router=APIRouter(prefix='/transfers',tags=['Stock Transfers'])

def out(db,t):
    items=db.scalars(select(StockTransferItem).where(StockTransferItem.transfer_id==t.id)).all()
    return {'id':t.id,'transfer_number':t.transfer_number,'source_warehouse_id':t.source_warehouse_id,'destination_warehouse_id':t.destination_warehouse_id,'status':t.status,'items':[{'product_id':i.product_id,'quantity':i.quantity,'received_quantity':i.received_quantity} for i in items]}
@router.post('',status_code=201)
def create(data:TransferCreate,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.warehouse_manager))):
    if data.source_warehouse_id==data.destination_warehouse_id: raise HTTPException(422,'Warehouses must differ')
    if not db.get(Warehouse,data.source_warehouse_id) or not db.get(Warehouse,data.destination_warehouse_id): raise HTTPException(404,'Warehouse not found')
    t=StockTransfer(transfer_number=number('TRF'),source_warehouse_id=data.source_warehouse_id,destination_warehouse_id=data.destination_warehouse_id,notes=data.notes,created_by=u.id); db.add(t); db.flush()
    for item in data.items:
        if available(balance(db,data.source_warehouse_id,item.product_id))<item.quantity: raise HTTPException(409,'Insufficient stock for transfer')
        db.add(StockTransferItem(transfer_id=t.id,**item.model_dump()))
    audit(db,u.id,'create','transfer',t.id); db.commit(); return out(db,t)
@router.get('')
def list_transfers(db:Session=Depends(get_db),u:User=Depends(current_user)): return [out(db,t) for t in db.scalars(select(StockTransfer).order_by(StockTransfer.created_at.desc())).all()]
@router.post('/{transfer_id}/approve')
def approve(transfer_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    t=db.get(StockTransfer,transfer_id)
    if not t or t.status!=TransferStatus.draft: raise HTTPException(409,'Transfer must be draft')
    t.status=TransferStatus.approved;t.approved_by=u.id;db.commit();return {'status':t.status}
@router.post('/{transfer_id}/dispatch')
def dispatch(transfer_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.warehouse_manager,Role.stock_controller,Role.inventory_manager))):
    t=db.get(StockTransfer,transfer_id)
    if not t or t.status!=TransferStatus.approved: raise HTTPException(409,'Transfer must be approved')
    items=db.scalars(select(StockTransferItem).where(StockTransferItem.transfer_id==t.id)).all()
    for i in items: move(db,warehouse_id=t.source_warehouse_id,product_id=i.product_id,qty=-i.quantity,movement_type=MovementType.transfer_out,user_id=u.id,reference_type='transfer',reference_id=t.id)
    t.status=TransferStatus.in_transit;audit(db,u.id,'dispatch','transfer',t.id);db.commit();return out(db,t)
@router.post('/{transfer_id}/receive')
def receive(transfer_id:str,data:TransferReceive,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.warehouse_manager,Role.stock_controller,Role.inventory_manager))):
    t=db.get(StockTransfer,transfer_id)
    if not t or t.status!=TransferStatus.in_transit: raise HTTPException(409,'Transfer must be in transit')
    items={i.product_id:i for i in db.scalars(select(StockTransferItem).where(StockTransferItem.transfer_id==t.id)).all()}
    for r in data.items:
        i=items.get(r.product_id)
        if not i or r.quantity+i.received_quantity>i.quantity: raise HTTPException(409,'Invalid received quantity')
        i.received_quantity+=r.quantity
        move(db,warehouse_id=t.destination_warehouse_id,product_id=i.product_id,qty=r.quantity,movement_type=MovementType.transfer_in,user_id=u.id,reference_type='transfer',reference_id=t.id)
    if all(i.received_quantity==i.quantity for i in items.values()): t.status=TransferStatus.received
    audit(db,u.id,'receive','transfer',t.id);db.commit();return out(db,t)
