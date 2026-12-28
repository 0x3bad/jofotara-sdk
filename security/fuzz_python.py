"""Reproducible local mutation/property fuzzing; never invokes a live client."""
import argparse
import copy
import json
import random
from pathlib import Path
from jofotara_devkit import build_invoice, validate, parse_submission

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = json.loads((ROOT / "examples/devkit/invoice.json").read_text())
BASE = build_invoice(SAMPLE).encode()
SCALE = 10**9
def monetary(n):
    return f"{n//SCALE}.{n%SCALE:09d}"
def run(iterations,seed):
    rng=random.Random(seed)
    valid=0
    for i in range(iterations):
        mode=i%4
        if mode==0:
            candidate=rng.randbytes(rng.randrange(0,512))
            assert not validate(candidate).valid
        elif mode==1:
            p=rng.randrange(len(BASE))
            candidate=BASE[:p]+rng.randbytes(rng.randrange(1,16))+BASE[p+rng.randrange(0,15):]
            assert isinstance(validate(candidate).valid,bool)
        elif mode==2:
            data=copy.deepcopy(SAMPLE)
            q=rng.randint(1,10000);p=rng.randint(1,10000);d=rng.randint(0,q*p)
            rate=rng.choice([0,1,2,3,4,5,7,8,10,16])
            data["buyer"]={"name":"Synthetic buyer"}
            data["lines"][0].update(quantity=str(q),unitPrice=str(p),discount=str(d),rate=str(rate),category="S" if rate else "O")
            result=validate(build_invoice(data))
            expected=(q*p-d)*SCALE
            expected+=(expected*rate+50)//100
            assert result.valid and result.totals["total"]==monetary(expected)
            valid+=1
        else:
            flags=[False,True,None,"false",0,[],{}]
            sim=rng.choice(flags);official=rng.choice(flags);qr=rng.choice(["mock","SIMULATED-NOT-OFFICIAL","",None])
            response={"EINV_STATUS":"SUBMITTED","EINV_QR":qr,"simulated":sim,"official":official}
            expected=sim is False and official is True and qr=="mock"
            assert parse_submission(200,response)["accepted"]==expected
    print(f"PASS Python fuzz: {iterations} cases; {valid} exact arithmetic cases; seed={seed}")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--iterations",type=int,default=12000);p.add_argument("--seed",type=int,default=2630)
    args=p.parse_args()
    if not 1<=args.iterations<=200000: p.error("iterations must be 1–200000")
    run(args.iterations,args.seed)
