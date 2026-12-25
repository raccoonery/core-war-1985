#!/usr/bin/env python3
"""corewar.py — Core War on Peter Costantinidis Jr.'s machine (net.sources.games, 13 December 1985), with Phil Budne's wish granted.

    python3 corewar.py                   the hill: every warrior against every other, and who killed who
    python3 corewar.py fight A B [--seed N]   one battle, with the 1985 memory window at the end
    python3 corewar.py rules             the whole instruction set on one screen

Warriors are *.rc files in `hill/`. Put yours there and it's on the hill.

"I think that it would be great if we could have world wide competition playing this game... Perhaps an unbeatable
program might evolve." (Costantinidis, 1985)  "I wish that mars kept track of who last wrote a location so that you
could see who killed who." (Philip Budne, Boston University, 10 September 1986)

Rebuilt from reading the posted source, not by running it. Kept on purpose, because they're load-bearing fun:
  * CMP skips the next instruction when the two are NOT equal, and only looks at B fields.
  * ADD/SUB/MUL/DIV/DJZ turn whatever they write into a DAT. Arithmetic on somebody's code is a weapon.
  * A one-operand line (DAT JMP RND) keeps the A field of the last two-operand line above it, because the 1985
    assembler never cleared it. RND writes through that borrowed A: borrowed `#`, or nothing above, and it kills you.
Changed: DIV by zero kills the warrior who did it, where 1985 would have taken down the referee. Ties in the hill get
8192 cycles (his default was 1024, with `-c` to change it).
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from pathlib import Path

HILL = Path(__file__).resolve().parent / "hill"
MEM, PAGE, SEP, CYCLES, MAXLEN = 8192, 16, 8, 8192, 512
OPS = "DAT MOV ADD SUB JMP JMZ DJZ CMP MUL DIV RND".split()
DAT, MOV, ADD, SUB, JMP, JMZ, DJZ, CMP, MUL, DIV, RND = range(11)
IMM, REL, IND = 0, 1, 2
ONE = {DAT, JMP, RND}


class Dead(Exception):
    pass


def assemble(text: str, name: str = "?") -> list[tuple[int, int, int, int, int]]:
    """redcode -> [(op, mode A, mode B, A, B)], the way rcasm did it"""
    lines, labels = [], {}
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("/")[0].strip()
        if m := re.match(r"(\$\w+)\s*:\s*(.*)", line):
            if m[1] in labels:
                raise SystemExit(f"{name}:{n}: {m[1]} is defined twice")
            labels[m[1]] = len(lines); line = m[2].strip()
        if line:
            lines.append((n, line.split()))
    if not lines:
        raise SystemExit(f"{name}: no instructions")
    if len(lines) > MAXLEN:
        raise SystemExit(f"{name}: {len(lines)} instructions, the limit is {MAXLEN}")
    out, a_mode, a_val = [], IMM, 0                                       # never cleared between lines. See above.
    for at, (n, words) in enumerate(lines):
        def bad(why): raise SystemExit(f"{name}:{n}: {why}")
        word = words[0].upper()
        if word not in OPS:
            bad(f"no instruction called {words[0]}")
        op, args = OPS.index(word), words[1:]
        if len(args) != (1 if op in ONE else 2):
            bad(f"{word} takes {1 if op in ONE else 2} operand(s), got {len(args)}")
        def operand(s):
            mode = {"#": IMM, "@": IND}.get(s[0], REL); s = s[1:] if mode != REL else s
            if s.startswith("$"):
                if s not in labels:
                    bad(f"no label {s}")
                return mode, (labels[s] - at) % MEM
            if not re.fullmatch(r"-?\d+", s):
                bad(f"can't read operand {s!r}")
            return mode, int(s) % MEM
        if op not in ONE:
            a_mode, a_val = operand(args[0])
        b_mode, b_val = operand(args[-1])
        if b_mode == IMM and op in (MOV, ADD, SUB, JMP, JMZ, DJZ, MUL, DIV, RND) or op == DAT and b_mode != REL:
            bad(f"{word} can't take that kind of B operand")
        out.append((op, a_mode, b_mode, a_val, b_val))
    return out


def fight(codes: list[list[tuple]], seed: int = 0, cycles: int = CYCLES):
    """one battle. Returns what happened, with names on: deaths, possessions, and the core as it was left."""
    rng = random.Random(seed)
    core = [(DAT, 0, 0, 0, 0)] * MEM
    owner = [None] * MEM
    pcs, starts = [], []
    for w, code in enumerate(codes):
        start = rng.randrange(MEM) // PAGE * PAGE
        while any((start - s) % MEM <= len(codes[i]) + SEP or (s - start) % MEM <= len(code) + SEP for i, s in enumerate(starts)):
            start = (start + SEP * PAGE) % MEM
        for i, word in enumerate(code):
            core[(start + i) % MEM], owner[(start + i) % MEM] = word, w
        starts.append(start); pcs.append(start)
    dead: dict[int, tuple] = {}                                            # warrior -> (cycle, whose instruction, what it was)
    possessed = [set() for _ in codes]                                     # warrior -> whose code it has run

    def addr(pc, mode, x):
        if mode == REL:
            return (pc + x) % MEM
        if mode == IND:
            t = (pc + x) % MEM
            return (t + core[t][4]) % MEM
        raise Dead("bad addressing mode")

    def get(pc, mode, x):
        return (DAT, 0, 0, 0, x) if mode == IMM else core[addr(pc, mode, x)]

    cycle = 0
    for cycle in range(cycles):
        for w, pc in enumerate(pcs):
            if w in dead or len(codes) - len(dead) < 2 and len(codes) > 1:
                continue
            op, ma, mb, a, b = core[pc]
            by = owner[pc]
            if by is not None and by != w and op != DAT:                  # running somebody's code. A DAT is just being shot.
                possessed[w].add(by)
            nxt = pc + 1
            try:
                if op == MOV:
                    dst = addr(pc, mb, b); core[dst], owner[dst] = get(pc, ma, a), w
                elif op in (ADD, SUB, MUL, DIV):
                    dst = addr(pc, mb, b)
                    x, y = get(pc, ma, a)[4], core[dst][4]
                    if op == DIV and x == 0:
                        raise Dead("divided by zero")
                    val = y + x if op == ADD else y - x if op == SUB else y * x if op == MUL else y // x
                    core[dst], owner[dst] = (DAT, *core[dst][1:4], val % MEM), w
                elif op == JMP:
                    nxt = addr(pc, mb, b)
                elif op == JMZ:
                    if get(pc, ma, a)[4] == 0:
                        nxt = addr(pc, mb, b)
                elif op == DJZ:
                    dst = addr(pc, ma, a)
                    val = (core[dst][4] - 1) % MEM
                    core[dst], owner[dst] = (DAT, *core[dst][1:4], val), w
                    if val == 0:
                        nxt = addr(pc, mb, b)
                elif op == CMP:
                    if get(pc, ma, a)[4] != get(pc, mb, b)[4]:
                        nxt = pc + 2
                elif op == RND:
                    dst = addr(pc, ma, a); core[dst], owner[dst] = (DAT, *core[dst][1:4], rng.randrange(MEM)), w
                else:
                    raise Dead("ran into a DAT")
            except Dead as why:
                dead[w] = (cycle, by, str(why))
                continue
            pcs[w] = nxt % MEM
        if len(codes) > 1 and len(codes) - len(dead) < 2:
            break
    return dict(dead=dead, possessed=possessed, cycles=cycle + 1, core=core, owner=owner, pcs=pcs, starts=starts)


def window(r) -> str:
    """the 1985 display: one character for each 16-word page. Capital = somebody's standing there, small = they wrote there last."""
    cells = []
    for p in range(MEM // PAGE):
        here = [w for w, pc in enumerate(r["pcs"]) if pc // PAGE == p and w not in r["dead"]]
        wrote = [o for o in r["owner"][p * PAGE:(p + 1) * PAGE] if o is not None]
        cells.append("AB"[here[0] % 2] if here else "ab"[max(set(wrote), key=wrote.count) % 2] if wrote else ".")
    edge = "+" + "-" * 64 + "+"
    return "\n".join([edge, *("|" + "".join(cells[i:i + 64]) + "|" for i in range(0, len(cells), 64)), edge])


def load(path: Path):
    text = path.read_text()
    by = re.search(r"^/\s*by:\s*(.+)$", text, re.M | re.I)
    return path.stem, (by[1].strip() if by else "?"), assemble(text, path.name)


def find(name: str) -> Path:
    for p in (Path(name), HILL / name, HILL / f"{name}.rc"):
        if p.is_file():
            return p
    raise SystemExit(f"no warrior called {name}; on the hill: " + " ".join(sorted(p.stem for p in HILL.glob('*.rc'))))


def story(r, names) -> list[str]:
    out = []
    for w, n in enumerate(names):
        if w in r["dead"]:
            cycle, by, why = r["dead"][w]
            who = "wandered into empty core" if by is None else "did it to herself" if by == w else f"killed by {names[by]}"
            out.append(f"  {n}: {who} at cycle {cycle} ({why})")
        else:
            out.append(f"  {n}: still standing after {r['cycles']} cycles")
        for o in sorted(r["possessed"][w]):
            out.append(f"  {n} was possessed: ran code {names[o]} wrote")
    return out


def hill(rounds: int, cycles: int) -> str:
    warriors = [load(p) for p in sorted(HILL.glob("*.rc"))]
    if len(warriors) < 2:
        return f"one warrior isn't a war. Put a .rc in {HILL}"
    n = len(warriors)
    names = [w[0] for w in warriors]
    wins, draws, losses, self_kills, possessions = ([0] * n for _ in range(5))
    kills = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(rounds):
                pair = (i, j) if k % 2 == 0 else (j, i)                    # take turns going first
                r = fight([warriors[p][2] for p in pair], seed=random.Random(f"{names[i]}|{names[j]}|{k}").getrandbits(32), cycles=cycles)
                if not r["dead"]:
                    draws[i] += 1; draws[j] += 1
                for seat, (_, by, _) in r["dead"].items():
                    loser, winner = pair[seat], pair[1 - seat]
                    losses[loser] += 1; wins[winner] += 1
                    if by is not None and pair[by] != loser:
                        kills[pair[by]][loser] += 1
                    else:
                        self_kills[loser] += 1
                for seat, whose in enumerate(r["possessed"]):
                    for o in whose:
                        if o != seat:
                            possessions[pair[o]] += 1
    order = sorted(range(n), key=lambda i: (-(3 * wins[i] + draws[i]), names[i]))
    games = rounds * (n - 1)
    out = [f"👑 the hill · {n} warriors · {rounds} battles a pair, {cycles} cycles · score = 3 a win, 1 a draw, out of {3 * games}", "",
           f"   {'warrior':14s} {'by':16s} {'score':>5s} {'won':>5s} {'drew':>5s} {'lost':>5s}  {'killed':>6s} {'own goals':>9s} {'possessed':>9s}"]
    for rank, i in enumerate(order, 1):
        out.append(f"{rank:2d} {names[i][:14]:14s} {warriors[i][1][:16]:16s} {3 * wins[i] + draws[i]:5d} {wins[i]:5d} {draws[i]:5d} {losses[i]:5d}  "
                   f"{sum(kills[i]):6d} {self_kills[i]:9d} {possessions[i]:9d}")
    out += ["", "who killed who (row did it to column):", "   " + " " * 14 + "".join(f"{names[j][:7]:>8s}" for j in order)]
    out += ["   " + f"{names[i][:14]:14s}" + "".join(f"{'—' if i == j else kills[i][j]:>8}" for j in order) for i in order]
    return "\n".join(out)


RULES = """8192 words in a ring. All addresses are relative to the instruction. One instruction each, turn about. Run a DAT and you're out.
  DAT b        data (dies if run)          JMP b        go to b
  MOV a b      copy a onto b               JMZ a b      if a is 0, go to b
  ADD a b      b = b + a   SUB a b         DJZ a b      a = a - 1, and if a is 0 go to b
  MUL a b      b = b * a   DIV a b         CMP a b      if they differ, skip the next line
  RND b        see the docstring. Really. Read it first.
operands:  5 or $label  the word that far away · #5  the number itself · @5  use the number stored there as a further offset
labels:    $name:  · comments start with /  · sign it with a line `/ by: you`
loaded on a 16-word page boundary, somewhere random. Nobody knows where anybody is."""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd")
    f = sp.add_parser("fight"); f.add_argument("a"); f.add_argument("b"); f.add_argument("--seed", type=int, default=1); f.add_argument("--cycles", type=int, default=CYCLES)
    sp.add_parser("rules")
    h = sp.add_parser("hill")
    for x in (ap, h):
        x.add_argument("--rounds", type=int, default=40); x.add_argument("--cycles", type=int, default=CYCLES)
    a = ap.parse_args(argv)
    if a.cmd == "rules":
        print(RULES)
    elif a.cmd == "fight":
        two = [load(find(a.a)), load(find(a.b))]
        r = fight([w[2] for w in two], a.seed, a.cycles)
        names = [two[0][0], two[1][0]] if two[0][0] != two[1][0] else [two[0][0] + " (A)", two[1][0] + " (B)"]
        print(f"⚔  A = {names[0]} · B = {names[1]} · seed {a.seed}\n" + "\n".join(story(r, names)) + "\n" + window(r))
    else:
        print(hill(a.rounds, a.cycles))
    return 0


if __name__ == "__main__":
    sys.exit(main())
