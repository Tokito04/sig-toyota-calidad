from decimal import Decimal
from pathlib import Path
import pytest
from src.synthetic.fleet_survival import read_registry,curve_rows
REG=Path(__file__).resolve().parents[1]/"config/fleet_survival_sources.json"
def test_registry():
    h,c,rows=read_registry(REG)
    assert len(h)==64 and len(rows)==56
    assert rows==read_registry(REG)[2]
    assert c["registration_fraction"] is None
def test_annual_product():
    _,_,rows=read_registry(REG)
    index={(t,p,a):(lo,mid,hi) for t,p,a,lo,mid,hi in rows}
    assert index["PC","HEV",2][1]==Decimal(".997")**3
    assert index["MP","EBP",3][1]==Decimal(".991")**3*Decimal(".986")
def test_bounds():
    _,_,rows=read_registry(REG)
    assert all(0<=lo<=mid<=hi<=1 for _,_,_,lo,mid,hi in rows)
    assert set(r[2] for r in rows)==set(range(7))
def test_no_population_assumption():
    _,c,_=read_registry(REG)
    c["registration_fraction"]="1"
    with pytest.raises(ValueError):list(curve_rows(c))
def test_bad_rate():
    _,c,_=read_registry(REG);c["sources"]["epa"]["PC"][0]="1.5"
    with pytest.raises(ValueError):list(curve_rows(c))
