from copy import deepcopy
from decimal import Decimal
from zipfile import ZipFile
import pytest
from test_gold_extended import fixture
from src.transform.gold_extended import publish
from scripts.package_gold_extended import package
from src.quality.gold_comparison import compare

def data(sk=1, count=3):
    d=fixture()
    for n,measure in (("gold_quejas_componentes","quejas_asociadas"),
                      ("gold_recalls_componentes","asociaciones_vehiculo")):
        _,_,_,key,w,nature=d[n]
        d[n]=(["run_sha256","componente_sk","nhtsa_component_raw","categoria_taxonomia",measure],
              [25,23,25,25,23],[("x",sk,"ENGINE","MOTOR",count)],key,w,nature)
    return d

def archive(tmp_path,name,d,meta=None):
    root=tmp_path/name
    publish(root,d,{"test":"same"} if meta is None else meta)
    return package(root,tmp_path/(name+".zip"))

def test_identical(tmp_path):
    a=archive(tmp_path,"a",data())
    b=archive(tmp_path,"b",data())
    r=compare(a,b)
    assert r["status"]=="equivalent" and r["identical_hashes"]==16

def test_surrogate(tmp_path):
    a=archive(tmp_path,"a",data(1))
    b=archive(tmp_path,"b",data(2))
    r=compare(a,b)
    assert r["status"]=="equivalent"
    assert r["identical_hashes"]==14 and r["equivalent_datasets"]==16

def test_changed_measure(tmp_path):
    a=archive(tmp_path,"a",data())
    b=archive(tmp_path,"b",data(2,4))
    assert compare(a,b)["status"]=="different"

def test_provenance(tmp_path):
    a=archive(tmp_path,"a",data())
    b=archive(tmp_path,"b",data(),{"test":"other"})
    assert not compare(a,b)["provenance_equal"]
    assert compare(a,b)["status"]=="different"

def test_cross_dataset_id_mismatch(tmp_path):
    a=archive(tmp_path,"a",data())
    d=data()
    n="gold_recalls_componentes"
    cols,types,rows,key,w,nature=d[n]
    d[n]=(cols,types,[("x",2,"ENGINE","MOTOR",3)],key,w,nature)
    b=archive(tmp_path,"b",d)
    with pytest.raises(ValueError,match="Inconsistent"):
        compare(a,b)

def test_numeric_representation(tmp_path):
    a=archive(tmp_path,"a",data())
    d=data()
    n="gold_produccion_ewr"
    cols,types,rows,key,w,nature=d[n]
    d[n]=(cols,types,[(*rows[0][:-1],Decimal("-1.2500"))],key,w,nature)
    b=archive(tmp_path,"b",d)
    assert compare(a,b)["datasets"][n]["status"]=="serialization_equivalent"

def test_tampered_archive(tmp_path):
    a=archive(tmp_path,"a",data())
    b=tmp_path/"tampered.zip"
    with ZipFile(a) as src, ZipFile(b,"w") as dst:
        for n in src.namelist():
            dst.writestr(n,src.read(n)+(b"bad" if n.endswith("gold_produccion_ewr.csv") else b""))
    with pytest.raises(ValueError,match="Hash"):
        compare(a,b)

def test_unsafe_archive(tmp_path):
    a=archive(tmp_path,"a",data())
    b=tmp_path/"unsafe.zip"
    with ZipFile(b,"w") as z:
        z.writestr("../manifest.json","{}")
    with pytest.raises(ValueError,match="Unsafe"):
        compare(a,b)
