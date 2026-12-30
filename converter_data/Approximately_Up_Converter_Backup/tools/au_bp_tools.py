#!/usr/bin/env python3
"""Utilities for Approximately Up 1.0.327 .bp files (experimental reverse-engineering toolkit)."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from collections import Counter
import json, uuid, hashlib

HEADER_LEN = 5044
RECORD_LEN = 48
META_VERSION = "1.0.327"
TYPE_1X1 = bytes.fromhex("23372f57ef7420480100000000000000")
TYPE_2X1 = bytes.fromhex("d000f6459a6eba650100000000000000")
TYPE_2X2 = bytes.fromhex("a402a0d04566fe300100000000000000")
TYPE_NAMES = {TYPE_1X1:"1x1x1", TYPE_2X1:"2x1x1", TYPE_2X2:"2x2x1"}

@dataclass
class Blueprint:
    header: bytes
    records: list[bytes]


def read_bp(path: str | Path) -> Blueprint:
    p=Path(path); data=p.read_bytes()
    if len(data)<HEADER_LEN: raise ValueError(f"{p}: file shorter than {HEADER_LEN}-byte header")
    rest=len(data)-HEADER_LEN
    if rest % RECORD_LEN: raise ValueError(f"{p}: payload length {rest} is not divisible by {RECORD_LEN}")
    return Blueprint(data[:HEADER_LEN],[data[i:i+RECORD_LEN] for i in range(HEADER_LEN,len(data),RECORD_LEN)])


def decode_position(raw4: bytes, y_field_correction: int = 0) -> dict:
    if len(raw4)!=4: raise ValueError("position field must contain 4 bytes")
    p=int.from_bytes(raw4,"little")
    x=(p>>2)&0x1FF
    z=(p>>11)&0x1FF
    y_raw=(p>>20)&0xFF
    orient=(p>>28)&0x0F
    # Y values wrap in the stored 8-bit subfield. Normalize to the 0..255 residue.
    y=(y_raw-128-y_field_correction) % 256
    return {"packed_hex":raw4.hex(" ").upper(),"X_field":x,"Y_raw":y_raw,"Y_normalized_mod256":y,"Z_field":z,"orientation_nibble":orient}


def encode_position(x: int, y: int, z: int, orientation: int, y_field_correction: int = 0) -> bytes:
    vals=(x,y,z,orientation,y_field_correction)
    if any(not isinstance(v,int) for v in vals): raise TypeError("all position arguments must be integers")
    if not (0<=x<=511 and 0<=z<=511 and 0<=y<=127): raise ValueError(f"out of calibrated range: {(x,y,z)}")
    if not (0<=orientation<=15): raise ValueError("orientation nibble must be 0..15")
    yraw=(y+128+y_field_correction)&0xFF
    packed=(x<<2)|(z<<11)|(yraw<<20)|(orientation<<28)
    return packed.to_bytes(4,"little")


def validate_bp(bp: Blueprint) -> dict:
    counts=Counter(r[:16] for r in bp.records)
    guids=[r[16:32] for r in bp.records]
    pos=[r[32:36] for r in bp.records]
    return {
      "header_length":len(bp.header),"record_count":len(bp.records),
      "record_lengths_ok":all(len(r)==RECORD_LEN for r in bp.records),
      "unique_guids":len(set(guids))==len(guids),"unique_full_position_keys":len(set(pos))==len(pos),
      "block_type_counts":{TYPE_NAMES.get(k,k.hex()):v for k,v in counts.items()},
      "unknown_type_count":sum(v for k,v in counts.items() if k not in TYPE_NAMES),
      "file_size_expected":HEADER_LEN+RECORD_LEN*len(bp.records)
    }


def write_bp_pair(header: bytes, records: list[bytes], out_dir: str|Path, name: str, save_id: str|None=None) -> tuple[Path,Path]:
    out=Path(out_dir); out.mkdir(parents=True,exist_ok=True)
    sid=save_id or str(uuid.uuid4())
    if len(header)!=HEADER_LEN: raise ValueError("header must be exactly 5044 bytes")
    if any(len(r)!=RECORD_LEN for r in records): raise ValueError("each record must be 48 bytes")
    if len({r[16:32] for r in records})!=len(records): raise ValueError("duplicate GUID")
    if len({r[32:36] for r in records})!=len(records): raise ValueError("duplicate full position key")
    bp=out/f"{sid}.bp"; meta=out/f"{sid}.bpmeta"
    bp.write_bytes(header+b"".join(records))
    meta.write_text(json.dumps({"_name":name,"_folder":"","_version":META_VERSION},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    return bp,meta


def guid_bytes_le() -> bytes:
    return uuid.uuid4().bytes_le


def sha256(path: str|Path) -> str:
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()
