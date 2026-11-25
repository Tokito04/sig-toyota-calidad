"""Muestra ficticia para E4; nunca mezclar con Gold de ejecución."""
from src.transform.gold_v3 import publish

def main():
    data={
    "vw_tiempo_deteccion":[("MOCK-001","Corolla",2024,"MOTOR","2024-01-01","2024-02-01",31)],
    "vw_quejas_por_10k":[("Corolla",2024,"ICE",2024,20,100000,2.0)],
    "vw_severidad":[("Corolla",2024,"MOTOR",False,20,35,2)],
    "vw_copq":[("Corolla",2024,None,None,7800.0)]
    }
    print(publish("data/mock_gold",data,mock=True))
if __name__=="__main__":
    main()
