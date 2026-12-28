import argparse, json, sys
from pathlib import Path
from .validator import validate
from .builder import build_invoice
from .simulator import make_server
from .errors import explain

def main():
    p=argparse.ArgumentParser(description="Offline JoFotara development tools (unofficial)")
    subs=p.add_subparsers(dest="command",required=True)
    for name in ("build","validate"):
        cmd=subs.add_parser(name); cmd.add_argument("file",type=Path)
        if name=="validate": cmd.add_argument("--xsd",type=Path,help="trusted local schema entry point (optional lxml)")
    mock=subs.add_parser("serve"); mock.add_argument("--port",type=int,default=8765)
    error=subs.add_parser("explain"); error.add_argument("code"); error.add_argument("--message",default="")
    args=p.parse_args()
    try:
        if args.command=="build": print(build_invoice(json.loads(args.file.read_text()))); return 0
        if args.command=="validate":
            raw=args.file.read_bytes(); r=validate(raw); result=r.to_dict()
            if args.xsd:
                from .schema import validate_xsd
                result["xsd"]=validate_xsd(raw,args.xsd); result["valid"]=r.valid and result["xsd"]["valid"]
            print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result["valid"] else 1
        if args.command=="explain": print(json.dumps(explain(args.code,args.message),ensure_ascii=False,indent=2)); return 0
        with make_server(args.port) as server:
            print(f"LOCAL SIMULATION ONLY: http://127.0.0.1:{server.server_port}",flush=True)
            try: server.serve_forever()
            except KeyboardInterrupt: pass
        return 0
    except (ValueError,OSError,TypeError,ArithmeticError,RuntimeError) as e:
        print(str(e),file=sys.stderr); return 1

if __name__=="__main__": sys.exit(main())
