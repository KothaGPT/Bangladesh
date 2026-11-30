from bangladesh_data import BangladeshData

bd = BangladeshData(language="bn-BD")
print(bd.country().model_dump())
print(bd.list_datasets())
