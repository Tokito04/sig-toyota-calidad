import argparse
from pathlib import Path
from src.synthetic.garantias_e3 import generate
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--synthetic",type=Path,default=Path("data/synthetic"))
    p.add_argument("--output",type=Path,default=Path("data/synthetic/garantias.csv"))
    a=p.parse_args()
    print(generate(a.synthetic,a.output))
if __name__=="__main__": main()
