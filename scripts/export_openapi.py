import json
from app.main import app
from pathlib import Path
Path('openapi.json').write_text(json.dumps(app.openapi(),indent=2),encoding='utf-8')
print('openapi.json generated')
