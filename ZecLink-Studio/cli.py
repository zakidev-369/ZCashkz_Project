"""Use the same request engine without a browser."""
import argparse,json,sys
from zeclink import build,inspect,RequestError
def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="command",required=True)
    new=s.add_parser("build")
    new.add_argument("address")
    new.add_argument("--amount",default="")
    new.add_argument("--memo",default="")
    new.add_argument("--label",default="")
    new.add_argument("--message",default="")
    new.add_argument("--network",choices=["testnet","mainnet"],default="testnet")
    new.add_argument("--allow-transparent",action="store_true")
    check=s.add_parser("inspect")
    check.add_argument("uri")
    check.add_argument("--network",choices=["testnet","mainnet","auto"],default="auto")
    check.add_argument("--shielded-only",action="store_true")
    a=p.parse_args()
    try:
        result=build([{k:getattr(a,k) for k in ("address","amount","memo","label","message")}],a.network,not a.allow_transparent) if a.command=="build" else inspect(a.uri,a.network,a.shielded_only)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except RequestError as e:
        print(f"Invalid request: {e}",file=sys.stderr)
        return 1
    return 0
if __name__=="__main__":
    raise SystemExit(main())
