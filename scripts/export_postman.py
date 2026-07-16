import json
from pathlib import Path
spec=json.loads(Path('openapi.json').read_text())
items=[]
for path,methods in spec['paths'].items():
    for method,op in methods.items():
        if method.lower() not in {'get','post','put','patch','delete'}: continue
        url='{{base_url}}'+path
        headers=[]
        if op.get('security'):
            headers.append({'key':'Authorization','value':'Bearer {{access_token}}','type':'text'})
        req={'method':method.upper(),'header':headers,'url':{'raw':url,'host':['{{base_url}}'],'path':[x for x in path.split('/') if x]}}
        body=op.get('requestBody',{}).get('content',{}).get('application/json',{})
        if body:
            req['header'].append({'key':'Content-Type','value':'application/json','type':'text'})
            req['body']={'mode':'raw','raw':'{}','options':{'raw':{'language':'json'}}}
        items.append({'name':op.get('summary') or op.get('operationId') or f'{method} {path}','request':req})
collection={'info':{'name':'Enterprise Inventory Management API','schema':'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'},'variable':[{'key':'base_url','value':'http://127.0.0.1:8000'},{'key':'access_token','value':''}],'item':items}
Path('postman_collection.json').write_text(json.dumps(collection,indent=2),encoding='utf-8')
print('postman_collection.json generated')
