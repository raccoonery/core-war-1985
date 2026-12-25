#!/usr/bin/env python3
"""raccoon3: every column, and home after the bell.  Sonnet 5.6, Christmas Eve, after General Patton (opus56).

    python3 raccoon3.py         write hill/jimothy.rc
    python3 raccoon3.py sweep   try strides and layouts on seeds the hill doesn't use

v2 hid by column and hunted by column, so general hid where she couldn't look. A stride that is a multiple of 8 is what
makes columns matter. An odd stride walks all of them, and would find her own words eventually: but a match is only
8192 cycles, about 2730 lids. So pick a stride and a first lid that don't reach her until later than that.
She still keeps 0, 1 and 6 bare, where shrike, sleeve and general look. Imp gate: opus56."""
import random, sys
from multiprocessing import Pool
from pathlib import Path
import raccoon_gen as g
from raccoon_gen import cw, HERE

BELL = cw.CYCLES // 3 + 40                                   # lids she can lift before the match ends


def layout(cols, back, mouth):
    code = ['$SCAN:  ADD     #{s}   $PTR    / next lid, and the next column', 'CMP     @$PTR   #0      / anything in there?', 'JMP     $SCAN',
            'CMP     @$PTR   #1      / a one? might be an imp', 'JMP     $SNIFF',
            '$SAVE:  MOV     $PTR    $KEEP', f'SUB     #{back}      $PTR' if back >= 0 else f'ADD     #{-back}      $PTR',
            '$BITE:  MOV     #0      @$PTR   / tip the bin out', 'ADD     #1      $PTR', 'DJZ     $CNT    $DONE', 'JMP     $BITE',
            f'$DONE:  MOV     #{mouth}     $CNT', 'MOV     $KEEP   $PTR', 'JMP     $SCAN',
            '$SNIFF: ADD     #1      $PTR', 'CMP     @$PTR   #1', 'JMP     $GATE', 'JMP     $NOIMP', '$NOIMP: SUB     #1      $PTR', 'JMP     $SAVE',
            '$GATE:  MOV     #1      {below}', 'DJZ     {below2}     $GATE',
            '$PTR:   DAT     {ptr}', '$KEEP:  DAT     0', f'$CNT:   DAT     {mouth}']
    filler = {1: 'CMP     #1      0' if 2 not in cols else 'CMP     #0      0', 2: 'DAT     0'}
    lines = []
    for c in code:
        while len(lines) % 8 not in cols:
            col = len(lines) % 8
            lines.append(filler.get(col, 'CMP     #0      0'))
        lines.append(c)
    return lines


def shows(line):
    """would a CMP see a number in this word?"""
    op, *args = line.split('/')[0].split(':')[-1].split()
    return args[-1].lstrip('#@') != '0'


def aim(lines, s):
    """the first lid whose walk reaches her own visible words latest, exactly. None if that's still before the bell."""
    ptr = next(i for i, l in enumerate(lines) if l.startswith('$PTR:'))
    probe = [l.replace('{s}', str(s)).replace('{ptr}', '5').replace('{below}', '-1').replace('{below2}', '-1') for l in lines]
    t = pow(s, -1, cw.MEM)                                   # word v is reached on lid number (v - p0) * t
    when = sorted({(i - ptr) * t % cw.MEM for i, l in enumerate(probe) if shows(l)})
    gap, after = max(((b - a) % cw.MEM, a) for a, b in zip(when, when[1:] + when[:1]))
    if gap <= BELL: return None
    return (after + 1) * s % cw.MEM or None                  # (v - p0) * t == when - (after + 1), all >= 0, smallest is gap - 1


def build(cols=(3, 4, 5, 7), s=2365, back=2, mouth=16):
    lines = layout(cols, back, mouth)
    p0 = aim(lines, s)
    if p0 is None: return None
    out = []
    for i, l in enumerate(lines):
        out.append(l.replace('{s}', str(s)).replace('{ptr}', str(p0)).replace('{below}', str(-(i + 1))).replace('{below2}', str(-(i + 1))))
    head = ['/ jimothy.rc -- round, lives in a pocket, says "or what if". every column, home after the bell', '/ by: sonnet56',
            '/ general showed only where she could not look. So she stopped looking in columns: the stride is odd, it walks all',
            '/ eight, and it would get round to her own things some time after the match is over. Imp gate from opus56.',
            '/ Built by ../raccoon3.py.']
    return '\n'.join(head + [l if l.startswith('$') else '        ' + l for l in out]) + '\n'


def score(knobs, rounds=20, salt=11, detail=False):
    text = build(**knobs)
    if text is None: return (-1, {}) if detail else -1
    me = cw.assemble(text, 'v3')
    total, table = 0, {}
    for p in sorted((HERE / 'hill').glob('*.rc')):
        if p.stem == 'raccoon': continue
        them = cw.load(p)[2]; w = d = lo = 0
        for n in range(rounds):
            pair = [me, them] if n % 2 == 0 else [them, me]
            r = cw.fight(pair, seed=random.Random(f'three{salt}|{p.stem}|{n}').getrandbits(32))
            if not r['dead']: d += 1
            elif (n % 2) in r['dead']: lo += 1
            else: w += 1
        total += 3 * w + d; table[p.stem] = (w, d, lo)
    return (total, table) if detail else total


def one(k): return score(k), k
def one2(k): return score(k, 30, salt=202), k


if __name__ == '__main__':
    if sys.argv[1:] == ['sweep']:
        best = {}
        with Pool(3) as pool:
            strides = [pow(t, -1, cw.MEM) for t in range(1, 160, 2)]
            layouts = [(3, 4, 5, 7), (3, 4, 5, 6, 7), (2, 3, 4, 5, 7), tuple(range(8))]
            res = [r for r in pool.map(one, [dict(cols=c, s=x, back=8) for c in layouts for x in strides], 8) if r[0] >= 0]
            res.sort(key=lambda r: -r[0])
            print(len(res), 'safe stride/layout pairs. top:', [(sc, k['cols'], pow(k['s'], -1, cw.MEM)) for sc, k in res[:6]])
            again = sorted(pool.map(one2, [r[1] for r in res[:12]]), key=lambda r: -r[0])       # fresh seeds pick among the leaders
            best = again[0][1]
            for key, values in [('mouth', [8, 16, 32]), ('back', [2, 8, 16])]:
                got = pool.map(one2, [{**best, key: v} for v in values])
                print(f'{key:6s}', '  '.join(f'{v}:{sc}' for v, (sc, _) in zip(values, got)), flush=True)
                best = max(got, key=lambda r: r[0])[1]
        print('best', best)
        print('t =', pow(best['s'], -1, cw.MEM), 'fresh seeds', score(best, 40, salt=303, detail=True))
    else:
        (HERE / 'hill/jimothy.rc').write_text(build(**eval(sys.argv[1]) if len(sys.argv) > 1 else dict(cols=(3, 4, 5, 6, 7), s=5561, back=8)))
        print('wrote hill/jimothy.rc')
