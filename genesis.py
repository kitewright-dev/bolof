#!/usr/bin/env python3
"""Build Qomero genesis tx hex. Output key + tx pubkey are 'nothing-up-my-sleeve' points:
8 * decompress(sha256(label||counter)) -> prime-order subgroup point, nobody knows its discrete log
=> the genesis block reward is provably unspendable (burned), no hidden premine."""
import hashlib, sys
p=2**255-19; d=-121665*pow(121666,-1,p)%p; L=2**252+27742317777372353535851937790883648493
def dec(y):
    y&=(1<<255)-1
    x2=(y*y-1)*pow(d*y*y+1,-1,p)%p
    x=pow(x2,(p+3)//8,p)
    if (x*x-x2)%p: x=x*pow(2,(p-1)//4,p)%p
    if (x*x-x2)%p: return None
    return (x%p,y)
def add(P,Q):
    (x1,y1),(x2,y2)=P,Q
    t=d*x1*x2*y1*y2%p
    return ((x1*y2+x2*y1)*pow(1+t,-1,p)%p,(y1*y2+x2*x1)*pow(1-t,-1,p)%p)
def mul(P,n):
    R=(0,1)
    while n:
        if n&1:R=add(R,P)
        P=add(P,P);n>>=1
    return R
def enc(P): return ((P[1])|((P[0]&1)<<255)).to_bytes(32,'little')
def point(label):
    c=0
    while True:
        h=hashlib.sha256(f"{label}/{c}".encode()).digest()
        P=dec(int.from_bytes(h,'little'))
        c+=1
        if P is None: continue
        Q=mul(P,8)
        if Q==(0,1): continue
        assert mul(Q,L)==(0,1)
        return enc(Q)
def varint(n):
    o=bytearray()
    while n>=0x80: o.append((n&0x7f)|0x80); n>>=7
    o.append(n); return bytes(o)
def genesis_hex(net, amount, launch_tag):
    key=point(f"qomero/genesis/{net}/{launch_tag}/output")
    pub=point(f"qomero/genesis/{net}/{launch_tag}/txpubkey")
    tx=bytes([1])+varint(60)+bytes([1,0xff])+varint(0)+bytes([1])+varint(amount)+bytes([2])+key+bytes([0x21,0x01])+pub
    return tx.hex()
if __name__=="__main__":
    supply=30_000_000*10**11
    amount=supply>>21
    tag=sys.argv[1] if len(sys.argv)>1 else "launch-0"
    print("amount (atomic units) =",amount,"=",amount/1e11,"QMR")
    for n in("mainnet","testnet","stagenet"): print(n, genesis_hex(n,amount,tag))
