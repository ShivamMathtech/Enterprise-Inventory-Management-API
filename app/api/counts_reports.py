from datetime import date,datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import *
from app.schemas.common import *
from app.core.deps import require_roles,current_user
from app.services import number,balance,move,audit,available

router=APIRouter(tags=['Cycle Counts and Reports'])

@router.post('/cycle-counts',status_code=201)
def create_count(data:CycleCountCreate,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.stock_controller,Role.auditor))):
    c=CycleCount(count_number=number('CNT'),warehouse_id=data.warehouse_id,scheduled_date=data.scheduled_date,notes=data.notes,created_by=u.id);db.add(c);db.flush()
    for pid in data.product_ids:
        b=balance(db,data.warehouse_id,pid)
        db.add(CycleCountItem(cycle_count_id=c.id,product_id=pid,system_quantity=b.on_hand))
    audit(db,u.id,'create','cycle_count',c.id);db.commit();return {'id':c.id,'count_number':c.count_number,'status':c.status}
@router.post('/cycle-counts/{count_id}/start')
def start(count_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.stock_controller,Role.inventory_manager,Role.super_admin))):
    c=db.get(CycleCount,count_id)
    if not c or c.status!=CountStatus.draft: raise HTTPException(409,'Count must be draft')
    c.status=CountStatus.counting;db.commit();return {'status':c.status}
@router.post('/cycle-counts/{count_id}/submit')
def submit(count_id:str,data:CountSubmit,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.stock_controller,Role.inventory_manager,Role.super_admin))):
    c=db.get(CycleCount,count_id)
    if not c or c.status!=CountStatus.counting: raise HTTPException(409,'Count must be active')
    items={i.product_id:i for i in db.scalars(select(CycleCountItem).where(CycleCountItem.cycle_count_id==c.id)).all()}
    for row in data.items:
        i=items.get(row.product_id)
        if not i: raise HTTPException(422,'Product not in cycle count')
        i.counted_quantity=row.counted_quantity;i.variance=row.counted_quantity-i.system_quantity
    if any(i.counted_quantity is None for i in items.values()): raise HTTPException(409,'All products must be counted')
    c.status=CountStatus.submitted;db.commit();return {'status':c.status,'variances':sum(1 for i in items.values() if i.variance)}
@router.post('/cycle-counts/{count_id}/approve')
def approve(count_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.auditor))):
    c=db.get(CycleCount,count_id)
    if not c or c.status!=CountStatus.submitted: raise HTTPException(409,'Count must be submitted')
    items=db.scalars(select(CycleCountItem).where(CycleCountItem.cycle_count_id==c.id)).all()
    for i in items:
        if i.variance: move(db,warehouse_id=c.warehouse_id,product_id=i.product_id,qty=i.variance,movement_type=MovementType.count_variance,user_id=u.id,reference_type='cycle_count',reference_id=c.id,note='Approved cycle-count variance')
    c.status=CountStatus.approved;c.approved_by=u.id;audit(db,u.id,'approve','cycle_count',c.id);db.commit();return {'status':c.status}

@router.get('/alerts',response_model=list[AlertOut])
def alerts(resolved:bool|None=None,db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(Alert)
    if resolved is not None: stmt=stmt.where(Alert.is_resolved==resolved)
    return db.scalars(stmt.order_by(Alert.created_at.desc())).all()
@router.post('/alerts/scan-low-stock')
def scan(db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.warehouse_manager))):
    created=0
    for b in db.scalars(select(InventoryBalance)).all():
        p=db.get(Product,b.product_id)
        if available(b)<=p.reorder_point:
            exists=db.scalar(select(Alert).where(Alert.alert_type=='low_stock',Alert.warehouse_id==b.warehouse_id,Alert.product_id==b.product_id,Alert.is_resolved.is_(False)))
            if not exists:
                db.add(Alert(alert_type='low_stock',severity='warning',title=f'Low stock: {p.sku}',message=f'Available quantity {available(b)} is at or below reorder point {p.reorder_point}.',warehouse_id=b.warehouse_id,product_id=b.product_id));created+=1
    db.commit();return {'alerts_created':created}
@router.post('/alerts/{alert_id}/resolve')
def resolve(alert_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.warehouse_manager))):
    a=db.get(Alert,alert_id)
    if not a: raise HTTPException(404,'Alert not found')
    a.is_resolved=True;a.resolved_by=u.id;db.commit();return {'message':'Alert resolved'}

@router.get('/reports/dashboard')
def dashboard(db:Session=Depends(get_db),u:User=Depends(current_user)):
    products=db.scalar(select(func.count(Product.id))) or 0
    warehouses=db.scalar(select(func.count(Warehouse.id))) or 0
    on_hand=db.scalar(select(func.coalesce(func.sum(InventoryBalance.on_hand),0))) or 0
    reserved=db.scalar(select(func.coalesce(func.sum(InventoryBalance.reserved),0))) or 0
    stock_value=db.scalar(select(func.coalesce(func.sum(InventoryBalance.on_hand*Product.cost_price),0)).join(Product,Product.id==InventoryBalance.product_id)) or 0
    open_pos=db.scalar(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.status.in_([POStatus.submitted,POStatus.approved,POStatus.partially_received]))) or 0
    active_transfers=db.scalar(select(func.count(StockTransfer.id)).where(StockTransfer.status.in_([TransferStatus.approved,TransferStatus.in_transit]))) or 0
    unresolved=db.scalar(select(func.count(Alert.id)).where(Alert.is_resolved.is_(False))) or 0
    return {'products':products,'warehouses':warehouses,'on_hand_units':on_hand,'reserved_units':reserved,'available_units':on_hand-reserved,'inventory_value':stock_value,'open_purchase_orders':open_pos,'active_transfers':active_transfers,'unresolved_alerts':unresolved}

@router.get('/reports/valuation')
def valuation(warehouse_id:str|None=None,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.auditor,Role.viewer))):
    stmt=select(InventoryBalance,Product).join(Product,Product.id==InventoryBalance.product_id)
    if warehouse_id: stmt=stmt.where(InventoryBalance.warehouse_id==warehouse_id)
    rows=[]; total=0
    for b,p in db.execute(stmt).all():
        value=b.on_hand*p.cost_price;total+=value
        rows.append({'warehouse_id':b.warehouse_id,'product_id':p.id,'sku':p.sku,'on_hand':b.on_hand,'unit_cost':p.cost_price,'value':value})
    return {'items':rows,'total_value':total}

@router.get('/audit-logs')
def audit_logs(limit:int=100,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.auditor))):
    rows=db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit,500))).all()
    return [{'id':x.id,'actor_id':x.actor_id,'action':x.action,'entity_type':x.entity_type,'entity_id':x.entity_id,'details':x.details,'created_at':x.created_at} for x in rows]
