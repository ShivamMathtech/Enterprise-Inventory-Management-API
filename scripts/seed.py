from sqlalchemy import select
from app.database import SessionLocal
from app.models.entities import *
from app.core.security import hash_password

def main():
    db=SessionLocal()
    try:
        accounts=[
          ('admin@inventory.example.com','Super Admin',Role.super_admin),
          ('inventory@inventory.example.com','Inventory Manager',Role.inventory_manager),
          ('warehouse@inventory.example.com','Warehouse Manager',Role.warehouse_manager),
          ('procurement@inventory.example.com','Procurement Officer',Role.procurement_officer),
          ('controller@inventory.example.com','Stock Controller',Role.stock_controller),
          ('auditor@inventory.example.com','Auditor',Role.auditor),
          ('sales@inventory.example.com','Sales Operator',Role.sales_operator),
          ('viewer@inventory.example.com','Read Only Viewer',Role.viewer),
        ]
        for email,name,role in accounts:
            if not db.scalar(select(User).where(User.email==email)):
                db.add(User(email=email,full_name=name,password_hash=hash_password('Password@123'),role=role))
        db.flush()
        if not db.scalar(select(Warehouse).where(Warehouse.code=='MAIN')):
            db.add_all([Warehouse(code='MAIN',name='Main Distribution Center',address='Industrial Area',city='Dehradun'),Warehouse(code='NORTH',name='North Warehouse',address='North Zone',city='Delhi')])
        if not db.scalar(select(Supplier).where(Supplier.code=='SUP-001')):
            db.add(Supplier(code='SUP-001',name='Demo Supplies Pvt Ltd',email='orders@supplier.example.com',payment_terms_days=30))
        cat=db.scalar(select(Category).where(Category.name=='General'))
        if not cat: cat=Category(name='General',description='General inventory items');db.add(cat);db.flush()
        if not db.scalar(select(Product).where(Product.sku=='DEMO-001')):
            db.add(Product(sku='DEMO-001',name='Demo Inventory Item',category_id=cat.id,cost_price=100,sale_price=150,reorder_point=10,reorder_quantity=50))
        db.commit(); print('Seed completed. Demo password: Password@123')
    finally: db.close()
if __name__=='__main__': main()
