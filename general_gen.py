import sys
HEAD="/ by: opus56\n"
def build(S=(4,5,7), look=6, start=None, s=2360, up=4, n=24, bite='count', two=False, chase=True, g1=99, g2=193, back=None, head=HEAD, notes=True, hop=False):
    """S: the only columns (mod 8) where anything may show. look: which column to lift lids in (mustn't be in S)."""
    assert look%8 not in S; J=[]; G=lambda *x: J.append(x); s1=(s//16*8 if two else s)
    if two: G(("SCAN","ADD",f"#{s1}","$PTR","one lid"),("","CMP","@$PTR","#0","anybody?"),("","ADD",f"#{s-s1}","$PTR","no: the next"),("","CMP","@$PTR","#0","anybody?"),("","JMP","","$SCAN","no"))
    else: G(("SCAN","ADD",f"#{s}","$PTR","next lid"),("","CMP","@$PTR","#0","anybody in?"),("","JMP","","$SCAN","no"))
    G(("","CMP","@$PTR","$ONE","smells of imp?")); G(("","CMP","#1","0",".")) if False else None
    J.pop() if J[-1] is None else None
    J[-1]=(("","CMP","$ONE","@$PTR","a one? might be an imp"),("","CMP","#1","0","(so hop the next)"),("","JMP","","$FOUND","no"))
    G(("","ADD","#1","$PTR","two together is an imp")); G(("","CMP","$ONE","@$PTR",""),("","CMP","#1","0",""),("","JMP","","$NOIMP","")); G(("","JMP","","$GATE",""))
    G(("NOIMP","DJZ","$PTR","0","take one away, and it doesn't show"))
    G(("FOUND","MOV","$PTR","$KEEP","remember where we were"))
    if chase:
        G(("F1","ADD",f"#{g1}","$PTR","an old skin, and another one further on?")); G(("","CMP","@$PTR","#0",""),("","JMP","","$L1","no")); G(("","JMP","","$F1","yes"))
        G(("L1","ADD",f"#{g2-g1}","$PTR","back one, and a longer stride")); G(("C2","CMP","@$PTR","#0",""),("","JMP","","$L2","no")); G(("","ADD",f"#{g2}","$PTR","yes")); G(("","JMP","","$C2",""))
        G(("L2","SUB",f"#{g2-up}","$PTR","the last one, and a bit above"))
    else: G(("","ADD",f"#{up}","$PTR","a bit above"))
    if bite=='count': G(("BITE","MOV","#0","@$PTR","sit on it"),("","DJZ","$CNT","$DONE",""),("","DJZ","$PTR","0","and work down"),("","JMP","","$BITE",""))
    elif bite=='forever': G(("BITE","MOV","#0","@$PTR","sit on it"),("","DJZ","$PTR","0","and work down"),("","JMP","","$BITE","till it's over"))
    else:
        for i in range(n): G(("BITE" if i==0 else "","MOV","#0","@$PTR",""),("","DJZ","$PTR","0",""))
    if bite!='forever':
        G(("DONE","MOV",f"#{n}","$CNT","")) if bite=='count' else None
        G(("","MOV","$KEEP","$PTR","back to where we were")); G(("","JMP","","$SCAN",""))
    G(("GATE","MOV","#1","%G","a one at the doorstep"),("","DJZ","%g","$GATE","and take it away"))  if 0 else None
    out=[]; J=[g for g in J if g]
    nz=lambda w: w[3] not in ("#0","0")
    def place(g):
        k=0
        while any((len(out)+i)%8 not in S and nz(w) or (hop and (len(out)+i)%8==2) for i,w in enumerate(g)):
            out.append(("","CMP","#1" if hop and len(out)%8==1 else "#0","0","(hop over dwarf's column)" if hop and len(out)%8==1 else ".")); k+=1
            if k>16: raise ValueError(f"can't fit {[w[1] for w in g]} in {S}")
        out.extend(g)
    for g in J: place(g)
    try: place((("GATE","MOV","#1","%G","an imp: a one on the doorstep"),("","DJZ","%g","$GATE","and take it away again")))
    except ValueError:
        del out[-17:]; place((("GATE","MOV","#0","%G","an imp: keep the doorstep shut"),("","CMP","#0","0","."),("","JMP","","$GATE","")))
    for w in (("PTR","DAT","","%P","the lid"),("KEEP","DAT","","0",""),("ONE","DAT","","1",""),("CNT","DAT","",str(n),"")): place((w,))
    txt=[]
    for i,(l,op,A,B,t) in enumerate(out):
        if B=="%G": B=str(-i-1)
        if A=="%g": A=str(-i-1)
        if B=="%P": B=str((look if start is None else start)-i)
        txt.append(f"{('$'+l+':') if l else '':8s}{op:8s}{A or B:8s}{B if A else '':8s}/ {i}"+(f": {t}" if t and t!='.' and notes else ""))
    return head+"\n".join(x.rstrip() for x in txt)+"\n"
if __name__=="__main__": print(build(),end="")
