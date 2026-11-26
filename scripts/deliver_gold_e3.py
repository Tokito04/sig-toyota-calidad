import argparse
from src.transform.gold_delivery import deliver
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("destination")
    p.add_argument("--allow-mock",action="store_true")
    a=p.parse_args()
    print(deliver(a.source,a.destination,a.allow_mock))
if __name__=="__main__": main()
