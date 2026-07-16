from decimal import Decimal
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import *
from app.schemas.common import *
from app.core.deps import require_roles,current_user
from app.services import number,recalc_po,move,audit

router=APIRouter(prefix='/purchase-orders',tags=['Purchase Orders'])

def po_dict(db,po):
    items=db.scalars(select(PurchaseOrderItem).where(PurchaseOrderItem.purchase_order_id==po.id)).all()
    return {'id':po.id,'po_number':po.po_number,'supplier_id':po.supplier_id,'warehouse_id':po.warehouse_id,'status':po.status,'expected_date':po.expected_date,'subtotal':po.subtotal,'tax_amount':po.tax_amount,'total_amount':po.total_amount,'items':[{'product_id':i.product_id,'ordered_quantity':i.ordered_quantity,'received_quantity':i.received_quantity,'unit_cost':i.unit_cost,'tax_rate':i.tax_rate} for i in items]}

@router.post('',status_code=201)
def create(data:POCreate,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.procurement_officer,Role.inventory_manager))):
    if not db.get(Supplier,data.supplier_id) or not db.get(Warehouse,data.warehouse_id): raise HTTPException(404,'Supplier or warehouse not found')
    po=PurchaseOrder(po_number=number('PO'),supplier_id=data.supplier_id,warehouse_id=data.warehouse_id,expected_date=data.expected_date,notes=data.notes,created_by=u.id)
    db.add(po); db.flush()
    for item in data.items:
        if not db.get(Product,item.product_id): raise HTTPException(404,'Product not found')
        db.add(PurchaseOrderItem(purchase_order_id=po.id,**item.model_dump()))
    db.flush(); recalc_po(db,po); audit(db,u.id,'create','purchase_order',po.id); db.commit(); return po_dict(db,po)
@router.get('')
def list_pos(status:POStatus|None=None,db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(PurchaseOrder)
    if status: stmt=stmt.where(PurchaseOrder.status==status)
    return [po_dict(db,x) for x in db.scalars(stmt.order_by(PurchaseOrder.created_at.desc())).all()]
@router.get('/{po_id}')
def get_po(po_id:str,db:Session=Depends(get_db),u:User=Depends(current_user)):
    po=db.get(PurchaseOrder,po_id)
    if not po: raise HTTPException(404,'Purchase order not found')
    return po_dict(db,po)
@router.post('/{po_id}/submit')
def submit(po_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.procurement_officer,Role.inventory_manager,Role.super_admin))):
    po=db.get(PurchaseOrder,po_id)
    if not po or po.status!=POStatus.draft: raise HTTPException(409,'Only draft purchase orders can be submitted')
    po.status=POStatus.submitted; audit(db,u.id,'submit','purchase_order',po.id); db.commit(); return {'status':po.status}
@router.post('/{po_id}/approve')
def approve(po_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    po=db.get(PurchaseOrder,po_id)
    if not po or po.status!=POStatus.submitted: raise HTTPException(409,'Purchase order must be submitted')
    po.status=POStatus.approved; po.approved_by=u.id; audit(db,u.id,'approve','purchase_order',po.id); db.commit(); return {'status':po.status}
@router.post('/{po_id}/receive')
def receive(po_id:str,data:POReceive,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.warehouse_manager,Role.stock_controller,Role.inventory_manager))):
    po=db.get(PurchaseOrder,po_id)
    if not po or po.status not in (POStatus.approved,POStatus.partially_received): raise HTTPException(409,'Purchase order is not receivable')
    items={x.product_id:x for x in db.scalars(select(PurchaseOrderItem).where(PurchaseOrderItem.purchase_order_id==po.id)).all()}
    for received in data.items:
        item=items.get(received.product_id)
        if not item: raise HTTPException(422,'Product is not part of purchase order')
        if item.received_quantity+received.quantity>item.ordered_quantity: raise HTTPException(409,'Received quantity exceeds ordered quantity')
        item.received_quantity+=received.quantity
        move(db,warehouse_id=po.warehouse_id,product_id=item.product_id,qty=received.quantity,movement_type=MovementType.receipt,user_id=u.id,reference_type='purchase_order',reference_id=po.id,unit_cost=item.unit_cost,lot_number=received.lot_number,expiry_date=received.expiry_date)
    po.status=POStatus.received if all(x.received_quantity==x.ordered_quantity for x in items.values()) else POStatus.partially_received
    audit(db,u.id,'receive','purchase_order',po.id); db.commit(); return po_dict(db,po)
