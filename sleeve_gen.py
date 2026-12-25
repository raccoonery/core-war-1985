import sys
def build(step=2360,back=6,wipe=16,g1=99,g2=193,head="/ by: opus56\n"):
    N=("","CMP #0 0","")
    B=[ [N,("SCAN","ADD #%d $PTR"%step,"next lid"),("","CMP @$PTR #0","anything in there?"),("","JMP $SCAN","no")],
        [N,("","CMP @$PTR #1","smells of imp?"),("","JMP $SNIFF",""),("FOUND","MOV $PTR $KEEP","remember where we were")],
        [("F1","ADD #%d $PTR"%g1,"another footprint, %d along?"%g1),("","CMP @$PTR #0",""),("","JMP $L1","no: she's still standing in the last one"),("","JMP $F1","yes: keep walking")],
        [("L1","ADD #%d $PTR"%(g2-g1),"back one, and try a longer stride, %d"%g2),("C2","CMP @$PTR #0",""),("","JMP $L2",""),("","JMP $F2","")],
        [("L2","SUB #%d $PTR"%(g2+back),"back to the last one, and a bit"),("","JMP $BITE",""),("F2","ADD #%d $PTR"%g2,""),("","JMP $C2","")],
        [("BITE","MOV #0 @$PTR",""),("","ADD #1 $PTR",""),("","DJZ $CNT $DONE",""),("","JMP $BITE","")],
        [("PTR","DAT %d","the lid"),("KEEP","DAT 0",""),("CNT","DAT %d"%wipe,"mouthfuls"),("","DAT 0","")],
        [("DONE","MOV #%d $CNT"%wipe,""),("","MOV $KEEP $PTR","back to where we were"),("","JMP $SCAN",""),("","DAT 0","")],
        [("SNIFF","ADD #1 $PTR","a one can be anybody's. Two together is an imp"),("","CMP @$PTR #1",""),("","JMP $GATE",""),("","JMP $NOIMP","")],
        [("NOIMP","SUB #1 $PTR",""),("","JMP $FOUND",""),("GATE","MOV #1 %d","a one at word -1"),("","DJZ %d $GATE","and take it away. DJZ writes too, so something lands there every single cycle")]]
    out=[]; n=0
    for b in B:
        ws=[("","CMP #0 0",""),("","CMP #1 0",""),("","DAT 0",""),b[0],("","CMP #0 0",""),*b[1:]]
        for l,c,t in ws:
            if l=="PTR": c=c%(1-n)
            elif '%d' in c: c=c%(-n-1)
            w=c.split(); out.append(f"{('$'+l+':') if l else '':8s}{w[0]:8s}{w[1]:8s}{w[2] if len(w)>2 else '':8s}/ {n}"+(f": {t}" if t else "")); n+=1
    return head+"\n".join(l.rstrip() for l in out)+"\n"
if __name__=="__main__": open(sys.argv[1],'w').write(build())
