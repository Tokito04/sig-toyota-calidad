import csv,json
from decimal import Decimal
import pytest
from src.transform.gold_extended import SPECS,SCHEMAS,validate_rows,publish,verify
def fixture():
    data={}
    for n,(_,key,w,nature) in SPECS.items():
        cols=key.split()+["revision"]
        data["gold_"+n]=(cols,[25]*len(key.split())+[1700],[tuple(["x"]*len(key.split())+[Decimal("-1.25")])],key,w,nature)
    for n,cols in SCHEMAS.items():
        data[n]=([*cols,"tipo_dato","advertencia"],[25]*(len(cols)+2),[],"","legacy","legacy")
    return data
def test_publish_verify(tmp_path):
    run=publish(tmp_path,fixture(),{})
    assert verify(tmp_path)==run
    m=json.loads((run/"manifest.json").read_text())
    assert len(m["datasets"])==16
    assert m["datasets"]["gold_revisiones_produccion"]["types"]["revision"]=="decimal"
def test_tamper(tmp_path):
    run=publish(tmp_path,fixture(),{})
    with (run/"gold_produccion_ewr.csv").open("a") as f:f.write("changed")
    with pytest.raises(ValueError,match="Hash"):verify(tmp_path)
def test_duplicate():
    with pytest.raises(ValueError,match="duplicate"):validate_rows(["id"],[(1,),(1,)],"id")
def test_null_key():
    with pytest.raises(ValueError,match="Null"):validate_rows(["id"],[(None,)],"id")
def test_unsafe_text():
    with pytest.raises(ValueError,match="Unsafe"):validate_rows(["id"],[("=1+1",)],"id")
def test_failure_keeps_pointer(tmp_path):
    old=publish(tmp_path,fixture(),{})
    data=fixture();data.pop("gold_produccion_ewr")
    with pytest.raises(ValueError):publish(tmp_path,data,{})
    assert verify(tmp_path)==old

def test_optional_configuration_keys(tmp_path):
    data=fixture()
    n="gold_configuracion_ewr"
    cols,types,rows,key,w,nature=data[n]
    row=list(rows[0])
    for k in ("plataforma_ewr","propulsion_ewr","combustible","frenos"):row[cols.index(k)]=""
    data[n]=(cols,types,[tuple(row)],key,w,nature)
    run=publish(tmp_path,data,{})
    assert verify(tmp_path)==run
def test_required_configuration_key(tmp_path):
    data=fixture();n="gold_configuracion_ewr"
    cols,types,rows,key,w,nature=data[n]
    row=list(rows[0]);row[cols.index("tipo")]=""
    data[n]=(cols,types,[tuple(row)],key,w,nature)
    with pytest.raises(ValueError,match="Empty required key"):publish(tmp_path,data,{})
def test_optional_key_null_rejected(tmp_path):
    data=fixture();n="gold_configuracion_ewr"
    cols,types,rows,key,w,nature=data[n]
    row=list(rows[0]);row[cols.index("frenos")]=None
    data[n]=(cols,types,[tuple(row)],key,w,nature)
    with pytest.raises(ValueError,match="Null"):publish(tmp_path,data,{})
def test_optional_key_duplicate_rejected(tmp_path):
    data=fixture();n="gold_configuracion_ewr"
    cols,types,rows,key,w,nature=data[n]
    row=list(rows[0]);row[cols.index("frenos")]=""
    data[n]=(cols,types,[tuple(row),tuple(row)],key,w,nature)
    with pytest.raises(ValueError,match="duplicate"):publish(tmp_path,data,{})

def test_portable_package(tmp_path):
    from scripts.package_gold_extended import package
    from zipfile import ZipFile
    root=tmp_path/"gold"
    run=publish(root,fixture(),{})
    output=package(root,tmp_path/"release.zip")
    with ZipFile(output) as z:
        assert len(z.namelist())==17
        assert all(n.startswith(run.name+"/") and "\\" not in n for n in z.namelist())
        assert z.testzip() is None
    with pytest.raises(FileExistsError):package(root,output)
