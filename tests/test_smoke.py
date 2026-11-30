from bangladesh_data import BangladeshData
from bangladesh_sdk import Bangladesh


def test_public_packages_work_together():
    assert BangladeshData().country().code == "BD"
    with Bangladesh(offline=True) as client:
        assert client.country.get()["name"] == "বাংলাদেশ"
