#!/usr/bin/env python3
from pathlib import Path
import argparse, json
from au_bp_tools import read_bp, validate_bp, decode_position, sha256

def main():
    ap=argparse.ArgumentParser(description="Inspect/validate an Approximately Up .bp file")
    ap.add_argument("bp",type=Path)
    ap.add_argument("--json",action="store_true",help="emit JSON")
    ap.add_argument("--records",action="store_true",help="list each record summary")
    args=ap.parse_args()
    bp=read_bp(args.bp); result=validate_bp(bp)
    result["sha256"]=sha256(args.bp)
    result["meta_exists"]=args.bp.with_suffix('.bpmeta').exists()
    result["position_examples"]=[decode_position(r[32:36]) for r in bp.records[:8]]
    if args.records:
        result["records"]=[{"index":i,"type":r[:16].hex(),"guid_le":r[16:32].hex(),**decode_position(r[32:36])} for i,r in enumerate(bp.records)]
    if args.json: print(json.dumps(result,indent=2))
    else:
        print(f"File: {args.bp}")
        for k,v in result.items(): print(f"{k}: {v}")
if __name__=="__main__": main()
