"""Conditional national survival sensitivity, not an observed Toyota fleet."""
import json,hashlib
from pathlib import Path
from decimal import Decimal,localcontext

D=Decimal
def curve_rows(config):
    if config["version"]!="1.0" or config["population_equivalence"]!="unverified" or config["registration_fraction"] is not None:
        raise ValueError("Unreviewed population assumptions")
    e=config["sources"]["epa"]; a=config["sources"]["doe"]
    # Source vintage is deliberately conservative (last day of publication month).
    if e["available_by"]!="2020-11-30" or a["available_by"]!="2022-10-31": raise ValueError("Unexpected source vintage")
    if e["kind"]!="annual_conditional" or a["kind"]!="logistic_marginal": raise ValueError("Unexpected curve semantics")
    # Version 1.0 is a reviewed transcription, not a freely configurable model.
    if e["PC"]!=["0.997","0.997","0.997","0.993","0.990","0.986","0.981"] or e["MP"]!=["0.991","0.991","0.991","0.986","0.981","0.976","0.970"]: raise ValueError("Unreviewed EPA coefficients")
    if a["classes"]!={"PC":["16.2","0.200"],"MP":["18.6","0.197"]} or a["powertrains"]!={"HEV":["18.3","0.152"],"EBP":["13.4","0.183"],"PHV":["10.7","0.632"]}: raise ValueError("Unreviewed DOE coefficients")
    with localcontext() as ctx:
        ctx.prec=34
        for typ in ("PC","MP"):
            rates=[D(x) for x in e[typ]]
            if len(rates)!=7 or any(not x.is_finite() or not 0<x<=1 for x in rates): raise ValueError("Invalid annual survival")
            cumulative=D(1)
            for age,rate in enumerate(rates):
                cumulative*=rate
                for prop in ("SIF","HEV","EBP","PHV"):
                    alternatives=[cumulative]
                    for params in [a["classes"][typ]]+([a["powertrains"][prop]] if prop in a["powertrains"] else []):
                        median,beta=map(D,params)
                        if not median.is_finite() or not beta.is_finite() or median<=0 or beta<=0: raise ValueError("Invalid logistic parameters")
                        alternatives.append(1/(1+(beta*(D(age)-median)).exp()))
                    yield (typ,prop,age,min(alternatives),cumulative,max(alternatives))
def read_registry(path):
    raw=Path(path).read_bytes()
    config=json.loads(raw)
    return hashlib.sha256(raw).hexdigest(),config,list(curve_rows(config))
