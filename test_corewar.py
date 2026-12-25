"""python3 -m unittest test_corewar    the 1985 machine does what the 1985 source does, quirks and all."""
import unittest
import corewar as c

A = lambda text: c.assemble(text)


class Machine(unittest.TestCase):
    def test_a_one_operand_line_borrows_the_a_field_above_it(self):
        _, jmp = A("ADD #8 3\nJMP 0")
        self.assertEqual((jmp[1], jmp[3]), (c.IMM, 8))

    def test_rnd_with_nothing_above_it_kills_whoever_runs_it(self):
        r = c.fight([A("RND 1\nJMP 0")])
        self.assertEqual(r["dead"][0][2], "bad addressing mode")

    def test_rnd_writes_through_the_borrowed_a(self):
        r = c.fight([A("MOV 3 4\nRND 1\nJMP 0")], cycles=3)           # RND inherits relative 3: the word three on from itself
        self.assertNotEqual(r["core"][(r["starts"][0] + 4) % c.MEM][4], 0); self.assertFalse(r["dead"])

    def test_cmp_skips_the_next_line_when_they_differ(self):
        def stops_at(a):                                            # she spins on line 1 if equal, on line 2 if not
            r = c.fight([A(f"CMP {a} 3\nJMP 0\nJMP 0\nDAT 0")], cycles=5)
            return r["pcs"][0] - r["starts"][0]
        self.assertEqual((stops_at("#0"), stops_at("#7")), (1, 2))

    def test_the_comment_on_dwarf_is_true(self):
        nine = A(c.find("dwarf").read_text()); four = A(c.find("dwarf").read_text().replace("DAT              9", "DAT              4"))
        self.assertTrue(any(c.fight([nine, nine], s)["dead"] for s in range(10)))
        self.assertFalse(any(c.fight([four, four], s)["dead"] for s in range(40)))
        self.assertEqual(c.fight([nine], 0)["dead"][0][0], 3070)    # and alone, she gets herself when the bombs come round

    def test_being_shot_is_not_being_possessed(self):
        r = c.fight([A("MOV #0 2\nJMP -1"), A("JMP 0")])
        self.assertEqual(r["possessed"], [set(), set()])

    def test_every_warrior_on_the_hill_assembles(self):
        for p in c.HILL.glob("*.rc"):
            self.assertTrue(c.load(p)[2], p.name)


if __name__ == "__main__":
    unittest.main()
