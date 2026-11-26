"""Bulk component normalization with identical replay and activation checks."""
import json
from uuid import uuid4
from psycopg import sql

def load_components_fast(conn,h,metadata,rows,activate=False):
    # Unique temporary names allow replay within an outer transaction.
    suffix=uuid4().hex
    source=sql.Identifier("e3_component_src_"+suffix)
    parts=sql.Identifier("e3_component_parts_"+suffix)
    matched=sql.Identifier("e3_component_match_"+suffix)
    rows=list(rows)
    with conn.transaction(),conn.cursor() as c:
        c.execute("SELECT pg_advisory_xact_lock(20261125)")
        c.execute("SELECT 1 FROM e3_v4_audit WHERE package_sha256=%s",(metadata["package_sha256"],))
        if not c.fetchone(): raise ValueError("Package not loaded in analytical database")
        c.execute("SELECT run_sha256 FROM component_normalization_run WHERE run_sha256=%s",(h,))
        exists=c.fetchone() is not None
        if not exists:
            c.execute("INSERT INTO component_normalization_run VALUES(%s,%s::jsonb)",(h,json.dumps(metadata)))
        for kind,table in (("complaints","fact_queja"),("recalls","fact_recall")):
            c.execute("SELECT count(*) FROM "+table)
            if c.fetchone()[0]!=sum(r["kind"]==kind for r in rows):
                raise ValueError("Fact coverage mismatch")
        c.execute(sql.SQL("CREATE TEMP TABLE {} (record_id text PRIMARY KEY, kind text NOT NULL CHECK(kind IN ('complaints','recalls')), external_id text NOT NULL, model text NOT NULL, model_year int NOT NULL, raw_component text NOT NULL, status text NOT NULL) ON COMMIT DROP").format(source))
        c.execute(sql.SQL("CREATE TEMP TABLE {} (record_id text, raw text, cat text, PRIMARY KEY(record_id,raw,cat)) ON COMMIT DROP").format(parts))
        with c.copy(sql.SQL("COPY {} FROM STDIN").format(source)) as cp:
            for r in rows:
                cp.write_row((r["record_id"],r["kind"],r["external_id"],r["model"],r["model_year"],r["raw"],r["status"]))
        with c.copy(sql.SQL("COPY {} FROM STDIN").format(parts)) as cp:
            for r in rows:
                for raw,cat in r["parts"]:
                    cp.write_row((r["record_id"],raw,cat))
        c.execute(sql.SQL("""CREATE TEMP TABLE {} ON COMMIT DROP AS
            SELECT s.record_id,s.raw_component,s.status,f.queja_sk,NULL::int AS recall_sk
            FROM {} s JOIN fact_queja f ON s.external_id=f.odi_number
            JOIN dim_vehiculo v USING(vehiculo_sk)
            WHERE s.kind='complaints' AND lower(v.make)='toyota'
            AND lower(v.model)=lower(s.model) AND v.model_year=s.model_year
            UNION ALL
            SELECT s.record_id,s.raw_component,s.status,NULL::int,f.recall_sk
            FROM {} s JOIN fact_recall f ON s.external_id=f.campaign_number
            JOIN dim_vehiculo v USING(vehiculo_sk)
            WHERE s.kind='recalls' AND lower(v.make)='toyota'
            AND lower(v.model)=lower(s.model) AND v.model_year=s.model_year""").format(matched,source,source))
        c.execute(sql.SQL("SELECT count(*),count(DISTINCT record_id),count(DISTINCT queja_sk)+count(DISTINCT recall_sk) FROM {}").format(matched))
        if c.fetchone()!=(len(rows),len(rows),len(rows)):
            raise ValueError("Missing or ambiguous fact")
        # Preserve natural component identity; surrogate allocation order is not contractual.
        c.execute(sql.SQL("""INSERT INTO dim_componente(nhtsa_component_raw,categoria_taxonomia)
            SELECT DISTINCT raw,cat FROM {} ORDER BY raw,cat ON CONFLICT DO NOTHING""").format(parts))
        c.execute(sql.SQL("SELECT record_id,raw_component,status,queja_sk,recall_sk FROM {}").format(matched))
        expected=set(c.fetchall())
        if not exists:
            c.execute(sql.SQL("INSERT INTO component_source_record SELECT %s,record_id,raw_component,status,queja_sk,recall_sk FROM {}").format(matched),(h,))
        links={}
        for kind,idcol in (("queja","queja_sk"),("recall","recall_sk")):
            join=sql.SQL("""SELECT m.{id},d.componente_sk FROM {m} m JOIN {p} p USING(record_id)
                JOIN dim_componente d ON d.nhtsa_component_raw=p.raw AND d.categoria_taxonomia=p.cat
                WHERE m.{id} IS NOT NULL""").format(id=sql.Identifier(idcol),m=matched,p=parts)
            c.execute(join)
            links[kind]=set(c.fetchall())
            if not exists:
                c.execute(sql.SQL("INSERT INTO {} SELECT %s,q.* FROM ({}) q").format(sql.Identifier("bridge_"+kind+"_componente"),join),(h,))
        c.execute("SELECT record_id,raw_component,status,queja_sk,recall_sk FROM component_source_record WHERE run_sha256=%s",(h,))
        if set(c.fetchall())!=expected: raise ValueError("Source record mismatch")
        for kind,idcol in (("queja","queja_sk"),("recall","recall_sk")):
            c.execute(sql.SQL("SELECT {},componente_sk FROM {} WHERE run_sha256=%s").format(sql.Identifier(idcol),sql.Identifier("bridge_"+kind+"_componente")),(h,))
            if set(c.fetchall())!=links[kind]: raise ValueError("Bridge mismatch")
        c.execute("SELECT metadata FROM component_normalization_run WHERE run_sha256=%s",(h,))
        if c.fetchone()[0]!=metadata: raise ValueError("Run metadata mismatch")
        if activate:
            c.execute("INSERT INTO component_active_run VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET run_sha256=excluded.run_sha256",(h,))
        for table in (matched,parts,source):
            c.execute(sql.SQL("DROP TABLE {}").format(table))
    return {"run_sha256":h,"records":len(expected),"complaint_links":len(links["queja"]),"recall_links":len(links["recall"]),"reused":exists,"activated":activate}
