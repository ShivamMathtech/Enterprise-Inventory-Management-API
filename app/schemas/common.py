from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Any

class ORM(BaseModel):
    model_config=ConfigDict(from_attributes=True)
class Message(BaseModel): message:str
class Page(BaseModel): items:list[Any]; total:int; page:int; size:int
class LoginIn(BaseModel): email:EmailStr; password:str
class TokenOut(BaseModel): access_token:str; refresh_token:str; token_type:str='bearer'
class RefreshIn(BaseModel): refresh_token:str
class UserCreate(BaseModel): email:EmailStr; full_name:str=Field(min_length=2,max_length=150); password:str=Field(min_length=10,max_length=128); role:str='viewer'
class UserOut(ORM): id:str; email:EmailStr; full_name:str; role:str; is_active:bool; created_at:datetime
class WarehouseIn(BaseModel): code:str; name:str; address:str; city:str
class WarehouseOut(ORM): id:str; code:str; name:str; address:str; city:str; is_active:bool; created_at:datetime
class SupplierIn(BaseModel): code:str; name:str; email:EmailStr|None=None; phone:str|None=None; tax_id:str|None=None; payment_terms_days:int=30
class SupplierOut(ORM): id:str; code:str; name:str; email:str|None; phone:str|None; tax_id:str|None; payment_terms_days:int; is_active:bool; created_at:datetime
class CategoryIn(BaseModel): name:str; description:str|None=None
class CategoryOut(ORM): id:str; name:str; description:str|None
class ProductIn(BaseModel): sku:str; barcode:str|None=None; name:str; description:str|None=None; category_id:str; unit:str='pcs'; cost_price:Decimal=0; sale_price:Decimal=0; reorder_point:int=10; reorder_quantity:int=50; track_lot:bool=False; track_expiry:bool=False
class ProductOut(ORM): id:str; sku:str; barcode:str|None; name:str; description:str|None; category_id:str; unit:str; cost_price:Decimal; sale_price:Decimal; reorder_point:int; reorder_quantity:int; track_lot:bool; track_expiry:bool; is_active:bool; created_at:datetime
class AdjustmentIn(BaseModel): warehouse_id:str; product_id:str; quantity_delta:int; note:str; unit_cost:Decimal|None=None; lot_number:str|None=None; expiry_date:date|None=None
class BalanceOut(BaseModel): warehouse_id:str; product_id:str; on_hand:int; reserved:int; damaged:int; available:int
class MovementOut(ORM): id:str; warehouse_id:str; product_id:str; movement_type:str; quantity_delta:int; reserved_delta:int; reference_type:str|None; reference_id:str|None; unit_cost:Decimal|None; note:str|None; created_by:str; created_at:datetime
class POItemIn(BaseModel): product_id:str; ordered_quantity:int=Field(gt=0); unit_cost:Decimal=Field(gt=0); tax_rate:Decimal=0
class POCreate(BaseModel): supplier_id:str; warehouse_id:str; expected_date:date|None=None; notes:str|None=None; items:list[POItemIn]=Field(min_length=1)
class POReceiveItem(BaseModel): product_id:str; quantity:int=Field(gt=0); lot_number:str|None=None; expiry_date:date|None=None
class POReceive(BaseModel): items:list[POReceiveItem]=Field(min_length=1)
class TransferItemIn(BaseModel): product_id:str; quantity:int=Field(gt=0)
class TransferCreate(BaseModel): source_warehouse_id:str; destination_warehouse_id:str; notes:str|None=None; items:list[TransferItemIn]=Field(min_length=1)
class TransferReceive(BaseModel): items:list[TransferItemIn]=Field(min_length=1)
class ReservationCreate(BaseModel): warehouse_id:str; product_id:str; quantity:int=Field(gt=0); external_reference:str|None=None; expires_at:datetime|None=None
class CycleCountCreate(BaseModel): warehouse_id:str; scheduled_date:date; notes:str|None=None; product_ids:list[str]=Field(min_length=1)
class CountRecord(BaseModel): product_id:str; counted_quantity:int=Field(ge=0)
class CountSubmit(BaseModel): items:list[CountRecord]=Field(min_length=1)
class AlertOut(ORM): id:str; alert_type:str; severity:str; title:str; message:str; warehouse_id:str|None; product_id:str|None; is_resolved:bool; created_at:datetime
