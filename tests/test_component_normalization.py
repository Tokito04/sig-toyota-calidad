import pytest
from src.transform.component_normalization import resolve,canonical,catalog_from_taxonomy
CAT={"STEERING":"D","ELECTRICAL SYSTEM":"E","ENGINE":"M","SERVICE BRAKES,HYDRAULIC":"B","FUEL SYSTEM,GASOLINE":"F"}
@pytest.mark.parametrize("raw,kind,expected",[
 ("STEERING,ELECTRICAL SYSTEM,ENGINE","complaints",("resolved",("ELECTRICAL SYSTEM","ENGINE","STEERING"))),
 ("SERVICE BRAKES, HYDRAULIC","complaints",("resolved",("SERVICE BRAKES,HYDRAULIC",))),
 ("FUEL SYSTEM, GASOLINE","complaints",("resolved",("FUEL SYSTEM,GASOLINE",))),
 ("SERVICE BRAKES, HYDRAULIC:FOUNDATION COMPONENTS:DISC:CALIPER","recalls",("resolved",("SERVICE BRAKES,HYDRAULIC",))),
 ("ENGINE,ENGINE","complaints",("resolved",("ENGINE",))),
 ("ENGINE,UNKNOWN","complaints",("unknown",())),
 ("","complaints",("missing",())),
 ("ENGINE:UNKNOWN","complaints",("unknown",())),
])
def test_resolve(raw,kind,expected):
    assert resolve(raw,CAT,kind)==expected
def test_ambiguous():
    assert resolve("ENGINE,STEERING",{**CAT,"ENGINE,STEERING":"X"},"complaints")==("ambiguous",())
def test_catalog_excludes_compounds():
    assert catalog_from_taxonomy({"ENGINE":"M","ENGINE,STEERING":"X","ENGINE:PART":"M"})=={"ENGINE":"M"}
