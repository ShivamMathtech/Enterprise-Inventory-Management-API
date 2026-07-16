from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select,func,and_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import *
from app.schemas.common import *
from app.core.deps import current_user,require_roles
from app.services import balance,available,move,audit,number

router=APIRouter(prefix='/inventory',tags=['Inventory'])

@router.get('/balances',response_model=list[BalanceOut])
def balances(warehouse_id:str|None=None,product_id:str|None=None,low_stock:bool=False,db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(InventoryBalance)
    if warehouse_id: stmt=stmt.where(InventoryBalance.warehouse_id==warehouse_id)
    if product_id: stmt=stmt.where(InventoryBalance.product_id==product_id)
    rows=db.scalars(stmt).all(); out=[]
    for b in rows:
        p=db.get(Product,b.product_id)
        if low_stock and available(b)>p.reorder_point: continue
        out.append(BalanceOut(warehouse_id=b.warehouse_id,product_id=b.product_id,on_hand=b.on_hand,reserved=b.reserved,damaged=b.damaged,available=available(b)))
    return out

@router.post('/adjustments',response_model=MovementOut,status_code=201)
def adjustment(data:AdjustmentIn,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.stock_controller,Role.warehouse_manager))):
    if not db.get(Warehouse,data.warehouse_id) or not db.get(Product,data.product_id): raise HTTPException(404,'Warehouse or product not found')
    m=move(db,warehouse_id=data.warehouse_id,product_id=data.product_id,qty=data.quantity_delta,movement_type=MovementType.adjustment,user_id=u.id,note=data.note,unit_cost=data.unit_cost,lot_number=data.lot_number,expiry_date=data.expiry_date)
    audit(db,u.id,'adjust_stock','inventory',m.id,{'quantity_delta':data.quantity_delta}); db.commit(); db.refresh(m); return m

@router.get('/movements',response_model=list[MovementOut])
def movements(warehouse_id:str|None=None,product_id:str|None=None,reference_id:str|None=None,limit:int=Query(100,le=500),db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(StockMovement)
    if warehouse_id: stmt=stmt.where(StockMovement.warehouse_id==warehouse_id)
    if product_id: stmt=stmt.where(StockMovement.product_id==product_id)
    if reference_id: stmt=stmt.where(StockMovement.reference_id==reference_id)
    return db.scalars(stmt.order_by(StockMovement.created_at.desc()).limit(limit)).all()

@router.post('/reservations',status_code=201)
def reserve(data:ReservationCreate,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.sales_operator,Role.warehouse_manager))):
    b=balance(db,data.warehouse_id,data.product_id,lock=True)
    if available(b)<data.quantity: raise HTTPException(409,'Insufficient available stock')
    r=StockReservation(reservation_number=number('RSV'),warehouse_id=data.warehouse_id,product_id=data.product_id,quantity=data.quantity,external_reference=data.external_reference,expires_at=data.expires_at,created_by=u.id)
    db.add(r); db.flush(); move(db,warehouse_id=data.warehouse_id,product_id=data.product_id,reserved_delta=data.quantity,movement_type=MovementType.reservation,user_id=u.id,reference_type='reservation',reference_id=r.id)
    audit(db,u.id,'reserve','reservation',r.id); db.commit(); return {'id':r.id,'reservation_number':r.reservation_number,'status':r.status,'quantity':r.quantity}

@router.post('/reservations/{reservation_id}/release')
def release(reservation_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.sales_operator,Role.warehouse_manager))):
    r=db.get(StockReservation,reservation_id)
    if not r: raise HTTPException(404,'Reservation not found')
    if r.status!=ReservationStatus.active: raise HTTPException(409,'Reservation is not active')
    move(db,warehouse_id=r.warehouse_id,product_id=r.product_id,reserved_delta=-r.quantity,movement_type=MovementType.release,user_id=u.id,reference_type='reservation',reference_id=r.id)
    r.status=ReservationStatus.released; audit(db,u.id,'release','reservation',r.id); db.commit(); return {'message':'Reservation released'}

@router.post('/reservations/{reservation_id}/fulfill')
def fulfill(reservation_id:str,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager,Role.sales_operator,Role.warehouse_manager))):
    r=db.get(StockReservation,reservation_id)
    if not r: raise HTTPException(404,'Reservation not found')
    if r.status!=ReservationStatus.active: raise HTTPException(409,'Reservation is not active')
    move(db,warehouse_id=r.warehouse_id,product_id=r.product_id,qty=-r.quantity,reserved_delta=-r.quantity,movement_type=MovementType.issue,user_id=u.id,reference_type='reservation',reference_id=r.id)
    r.status=ReservationStatus.fulfilled; audit(db,u.id,'fulfill','reservation',r.id); db.commit(); return {'message':'Reservation fulfilled'}
