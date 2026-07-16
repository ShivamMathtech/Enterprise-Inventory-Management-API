def test_complete_inventory_lifecycle(client,auth):
    admin=auth(client,'admin@test.example.com')
    inv=auth(client,'inventory@test.example.com')
    whm=auth(client,'warehouse@test.example.com')
    proc=auth(client,'procurement@test.example.com')
    sales=auth(client,'sales@test.example.com')
    cat=client.post('/api/v1/categories',headers=inv,json={'name':'Electronics','description':'Devices'});assert cat.status_code==201,cat.text;cat_id=cat.json()['id']
    w1=client.post('/api/v1/warehouses',headers=inv,json={'code':'W1','name':'Central','address':'A','city':'Delhi'});assert w1.status_code==201;w1=w1.json()['id']
    w2=client.post('/api/v1/warehouses',headers=inv,json={'code':'W2','name':'Regional','address':'B','city':'Noida'});assert w2.status_code==201;w2=w2.json()['id']
    sup=client.post('/api/v1/suppliers',headers=proc,json={'code':'S1','name':'Vendor One','email':'vendor@example.com'});assert sup.status_code==201;sup=sup.json()['id']
    p=client.post('/api/v1/products',headers=inv,json={'sku':'LAP-001','name':'Laptop','category_id':cat_id,'cost_price':'50000','sale_price':'65000','reorder_point':5,'reorder_quantity':20});assert p.status_code==201,p.text;pid=p.json()['id']
    po=client.post('/api/v1/purchase-orders',headers=proc,json={'supplier_id':sup,'warehouse_id':w1,'items':[{'product_id':pid,'ordered_quantity':20,'unit_cost':'50000','tax_rate':'18'}]});assert po.status_code==201,po.text;poid=po.json()['id']
    assert client.post(f'/api/v1/purchase-orders/{poid}/submit',headers=proc).status_code==200
    assert client.post(f'/api/v1/purchase-orders/{poid}/approve',headers=inv).status_code==200
    rec=client.post(f'/api/v1/purchase-orders/{poid}/receive',headers=whm,json={'items':[{'product_id':pid,'quantity':20}]});assert rec.status_code==200,rec.text
    bal=client.get('/api/v1/inventory/balances',headers=admin,params={'warehouse_id':w1,'product_id':pid}).json()[0];assert bal['on_hand']==20 and bal['available']==20
    tr=client.post('/api/v1/transfers',headers=inv,json={'source_warehouse_id':w1,'destination_warehouse_id':w2,'items':[{'product_id':pid,'quantity':5}]});assert tr.status_code==201,tr.text;tid=tr.json()['id']
    assert client.post(f'/api/v1/transfers/{tid}/approve',headers=admin).status_code==200
    assert client.post(f'/api/v1/transfers/{tid}/dispatch',headers=whm).status_code==200
    assert client.post(f'/api/v1/transfers/{tid}/receive',headers=whm,json={'items':[{'product_id':pid,'quantity':5}]}).status_code==200
    r=client.post('/api/v1/inventory/reservations',headers=sales,json={'warehouse_id':w2,'product_id':pid,'quantity':2,'external_reference':'SO-1001'});assert r.status_code==201,r.text;rid=r.json()['id']
    assert client.post(f'/api/v1/inventory/reservations/{rid}/fulfill',headers=sales).status_code==200
    bal2=client.get('/api/v1/inventory/balances',headers=admin,params={'warehouse_id':w2,'product_id':pid}).json()[0];assert bal2['on_hand']==3 and bal2['reserved']==0
    dash=client.get('/api/v1/reports/dashboard',headers=admin);assert dash.status_code==200 and dash.json()['products']==1

def test_refresh_rotation(client):
    login=client.post('/api/v1/auth/login',json={'email':'admin@test.example.com','password':'Password@123'}).json()
    r=client.post('/api/v1/auth/refresh',json={'refresh_token':login['refresh_token']});assert r.status_code==200
    reuse=client.post('/api/v1/auth/refresh',json={'refresh_token':login['refresh_token']});assert reuse.status_code==401
