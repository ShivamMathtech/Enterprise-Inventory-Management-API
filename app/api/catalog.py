from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select,or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import *
from app.schemas.common import *
from app.core.deps import current_user,require_roles
from app.services import audit

router=APIRouter(tags=['Catalog'])

@router.post('/warehouses',response_model=WarehouseOut,status_code=201)
def create_warehouse(data:WarehouseIn,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    if db.scalar(select(Warehouse).where(Warehouse.code==data.code.upper())): raise HTTPException(409,'Warehouse code exists')
    obj=Warehouse(code=data.code.upper(),**data.model_dump(exclude={'code'})); db.add(obj); db.flush(); audit(db,u.id,'create','warehouse',obj.id); db.commit(); db.refresh(obj); return obj
@router.get('/warehouses',response_model=list[WarehouseOut])
def warehouses(db:Session=Depends(get_db),u:User=Depends(current_user)): return db.scalars(select(Warehouse).order_by(Warehouse.name)).all()
@router.patch('/warehouses/{warehouse_id}/status',response_model=WarehouseOut)
def warehouse_status(warehouse_id:str,is_active:bool,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    obj=db.get(Warehouse,warehouse_id)
    if not obj: raise HTTPException(404,'Warehouse not found')
    obj.is_active=is_active; audit(db,u.id,'status','warehouse',obj.id,{'is_active':is_active}); db.commit(); db.refresh(obj); return obj

@router.post('/suppliers',response_model=SupplierOut,status_code=201)
def create_supplier(data:SupplierIn,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.procurement_officer,Role.inventory_manager))):
    if db.scalar(select(Supplier).where(Supplier.code==data.code.upper())): raise HTTPException(409,'Supplier code exists')
    obj=Supplier(code=data.code.upper(),**data.model_dump(exclude={'code'})); db.add(obj); db.flush(); audit(db,u.id,'create','supplier',obj.id); db.commit(); db.refresh(obj); return obj
@router.get('/suppliers',response_model=list[SupplierOut])
def suppliers(q:str|None=None,db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(Supplier)
    if q: stmt=stmt.where(or_(Supplier.name.ilike(f'%{q}%'),Supplier.code.ilike(f'%{q}%')))
    return db.scalars(stmt.order_by(Supplier.name)).all()

@router.post('/categories',response_model=CategoryOut,status_code=201)
def create_category(data:CategoryIn,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    if db.scalar(select(Category).where(Category.name==data.name)): raise HTTPException(409,'Category exists')
    obj=Category(**data.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
@router.get('/categories',response_model=list[CategoryOut])
def categories(db:Session=Depends(get_db),u:User=Depends(current_user)): return db.scalars(select(Category).order_by(Category.name)).all()

@router.post('/products',response_model=ProductOut,status_code=201)
def create_product(data:ProductIn,db:Session=Depends(get_db),u:User=Depends(require_roles(Role.super_admin,Role.inventory_manager))):
    if not db.get(Category,data.category_id): raise HTTPException(404,'Category not found')
    if db.scalar(select(Product).where(Product.sku==data.sku.upper())): raise HTTPException(409,'SKU exists')
    obj=Product(sku=data.sku.upper(),**data.model_dump(exclude={'sku'})); db.add(obj); db.flush(); audit(db,u.id,'create','product',obj.id); db.commit(); db.refresh(obj); return obj
@router.get('/products',response_model=list[ProductOut])
def products(q:str|None=None,category_id:str|None=None,active_only:bool=True,db:Session=Depends(get_db),u:User=Depends(current_user)):
    stmt=select(Product)
    if q: stmt=stmt.where(or_(Product.name.ilike(f'%{q}%'),Product.sku.ilike(f'%{q}%'),Product.barcode==q))
    if category_id: stmt=stmt.where(Product.category_id==category_id)
    if active_only: stmt=stmt.where(Product.is_active.is_(True))
    return db.scalars(stmt.order_by(Product.name)).all()
@router.get('/products/{product_id}',response_model=ProductOut)
def product(product_id:str,db:Session=Depends(get_db),u:User=Depends(current_user)):
    obj=db.get(Product,product_id)
    if not obj: raise HTTPException(404,'Product not found')
    return obj
