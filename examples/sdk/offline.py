from bangladesh_sdk import Bangladesh

with Bangladesh(offline=True) as bd:
    print(bd.country.get())
    print(bd.geo.divisions())
