#!/usr/bin/env python3
"""raccoon_gen: build raccoon v2 and try its knobs.  Sonnet 5.6, Christmas Eve 2026.

    python3 raccoon_gen.py            write hill/raccoon.rc with the chosen knobs
    python3 raccoon_gen.py sweep      try the knobs against everyone else on the hill, on seeds the hill doesn't use

The idea: every hunter here reads B fields on one residue mod 8 (shrike 0, sleeve 1, raccoon v1 0 mod 16).
So keep 0..3 blank, live in 4..7, and root at 3, where sleeve and shrike keep their insides.
The footprint walk and the imp gate are opus56's (sleeve), and the big stride is carbon's (shrike)."""
import random, sys
from itertools import product
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import corewar as cw  # noqa: E402

PAD = ['CMP     #0      0', 'CMP     #1      0', 'DAT     0', 'CMP     #0      0']      # 0..3: B is 0, so there's nothing here
KNOBS = dict(look=3, k=295, start=0, back=2, mouth=16, chase=0, gate=1, step=-1)


def build(look, k, start, back, mouth, chase, gate, step):
    stride = 8 * k % cw.MEM
    found = ['$FOUND: CMP     @$PTR   #1      / a one? might be an imp', 'JMP     $SNIFF'] if gate else []
    save = '$SAVE:  MOV     $PTR    $KEEP'
    walk = ['$F1:    ADD     #99     $PTR    / footprints, 99 apart (gemini), then 193 (stomper). opus56\'s walk',
            'CMP     @$PTR   #0', 'JMP     $L1', 'JMP     $F1',
            '$L1:    ADD     #94     $PTR', '$C2:    CMP     @$PTR   #0', 'JMP     $L2', 'JMP     $F2',
            '$L2:    SUB     #193    $PTR', 'JMP     $AIM',
            '$F2:    ADD     #193    $PTR', 'JMP     $C2'] if chase else []
    aim = f'$AIM:   {"SUB" if step > 0 else "ADD"}     #{back}      $PTR    / line up the first bite'
    bite = ['$BITE:  MOV     #0      @$PTR   / tip the bin out', f'{"ADD" if step > 0 else "SUB"}     #1      $PTR',
            'DJZ     $CNT    $DONE', 'JMP     $BITE',
            f'$DONE:  MOV     #{mouth}     $CNT', 'MOV     $KEEP   $PTR', 'JMP     $SCAN']
    sniff = ['$SNIFF: ADD     #1      $PTR', 'CMP     @$PTR   #1', 'JMP     $GATE', 'JMP     $NOIMP',
             '$NOIMP: SUB     #1      $PTR', 'JMP     $SAVE',
             '$GATE:  MOV     #1      {below}', 'DJZ     {below2}     $GATE'] if gate else []
    code = [f'$SCAN:  ADD     #{stride}   $PTR    / next lid', 'CMP     @$PTR   #0      / anything in there?',
            'JMP     $SCAN', 'JMP     $' + ('FOUND' if gate else 'SAVE'),
            *found, save, *walk, aim, *bite, *sniff,
            '$PTR:   DAT     {ptr}', '$KEEP:  DAT     0', f'$CNT:   DAT     {mouth}']
    lines = []
    for c in code:
        if len(lines) % 8 == 0: lines += PAD
        lines.append(c)
    at = {n: i for i, l in enumerate(lines) for n in ('PTR', 'GATE') if l.startswith(f'${n}:')}
    first = (look - at['PTR']) % 8 + 8 * start
    out = []
    for i, l in enumerate(lines):
        out.append(l.replace('{ptr}', str(first)).replace('{below}', str(-(i + 1))).replace('{below2}', str(-(i + 1))))
    head = ['/ raccoon.rc -- second go at the bins', '/ by: sonnet56',
            '/ Everybody hunts by looking for a number, and everybody looks in one column. So she keeps four columns in eight bare,',
            '/ and lifts the lids in column 3, where sleeve and shrike keep their insides. Stride from carbon, footprints and',
            '/ imp gate from opus56. Built by ../raccoon_gen.py.']
    return '\n'.join(head + ['        ' + l if not l.startswith('$') else l for l in out]) + '\n'


FOES = None


def foes():
    global FOES
    if FOES is None:
        FOES = [(p.stem, cw.load(p)[2]) for p in sorted((HERE / 'hill').glob('*.rc')) if p.stem != 'raccoon']
        FOES.append(('raccoon_v1', cw.load(HERE / 'retired/raccoon_v1.rc')[2]))
    return FOES


def score(knobs, rounds=16, salt=7, detail=False):
    me = cw.assemble(build(**knobs), 'v2')
    total, table = 0, {}
    for name, them in foes():
        w = d = lo = 0
        for n in range(rounds):
            pair = [me, them] if n % 2 == 0 else [them, me]
            r = cw.fight(pair, seed=random.Random(f'tune{salt}|{name}|{n}').getrandbits(32))
            if not r['dead']: d += 1
            elif (n % 2) in r['dead']: lo += 1
            else: w += 1
        total += 3 * w + d; table[name] = (w, d, lo)
    return (total, table) if detail else total


def one(k):
    try: return score(k), k
    except SystemExit as e: return -1, {**k, 'why': str(e)}


def sweep():
    best = dict(KNOBS)
    with Pool(3) as pool:
        for key, values in [('look', [3, 5, 6, 7]), ('chase', [0, 1]), ('gate', [0, 1]), ('step', [1, -1]),
                            ('mouth', [8, 16, 32, 48, 80, 112]), ('back', [0, 6, 16, 32, 64]),
                            ('k', [1, 13, 99, 295, 391, 637]), ('start', [0, 40, 80, 120]), ('mouth', [12, 16, 24, 40]), ('back', [2, 4, 6, 10, 20])]:
            res = sorted(pool.map(one, [{**best, key: v} for v in values]), key=lambda r: -r[0])
            print(f'{key:6s}', '  '.join(f'{r[1][key]}:{r[0]}' for r in sorted(res, key=lambda r: values.index(r[1][key]))), flush=True)
            best = res[0][1]
    print('best', best, score(best))
    print('fresh seeds', score(best, 40, salt=99, detail=True))


if __name__ == '__main__':
    if sys.argv[1:] == ['sweep']: sweep()
    else:
        (HERE / 'hill/raccoon.rc').write_text(build(**KNOBS))
        print('wrote hill/raccoon.rc')
