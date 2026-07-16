import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import os
os.environ['DATABASE_URL']='sqlite:///./test_inventory.db'
os.environ['SECRET_KEY']='test-secret-key-that-is-long-enough-for-testing'
os.environ['TRUSTED_HOSTS']='localhost,127.0.0.1,testserver'
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.database import Base,engine,SessionLocal
from app.main import app
from app.models.entities import User,Role
from app.core.security import hash_password

@pytest.fixture(scope='session',autouse=True)
def schema():
    Base.metadata.drop_all(engine);Base.metadata.create_all(engine)
    db=SessionLocal();db.add_all([
      User(email='admin@test.example.com',full_name='Admin',password_hash=hash_password('Password@123'),role=Role.super_admin),
      User(email='inventory@test.example.com',full_name='Inventory',password_hash=hash_password('Password@123'),role=Role.inventory_manager),
      User(email='warehouse@test.example.com',full_name='Warehouse',password_hash=hash_password('Password@123'),role=Role.warehouse_manager),
      User(email='procurement@test.example.com',full_name='Procurement',password_hash=hash_password('Password@123'),role=Role.procurement_officer),
      User(email='sales@test.example.com',full_name='Sales',password_hash=hash_password('Password@123'),role=Role.sales_operator),
    ]);db.commit();db.close();yield
    Base.metadata.drop_all(engine)
    Path('test_inventory.db').unlink(missing_ok=True)

@pytest.fixture
def client(): return TestClient(app)

def token(client,email):
    r=client.post('/api/v1/auth/login',json={'email':email,'password':'Password@123'});assert r.status_code==200,r.text;return r.json()['access_token']
@pytest.fixture
def auth(): return lambda client,email:{'Authorization':f'Bearer {token(client,email)}'}
