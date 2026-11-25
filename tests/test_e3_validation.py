from decimal import Decimal
import pytest
from src.load.pg_loader import integer, amount

def test_quantities():
    assert integer("12") == 12
    assert amount("1.25") == Decimal("1.25")

@pytest.mark.parametrize("value",["-1","NaN","Infinity"])
def test_invalid_amount(value):
    with pytest.raises(ValueError):
        amount(value)

def test_negative_quantity():
    with pytest.raises(ValueError):
        integer("-1")
