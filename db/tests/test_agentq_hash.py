#!/usr/bin/env python3
"""§8 test 1: input hash stability and exclusions."""
import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


class HashTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def test_1_hash_stable_across_key_order_and_changes(self):
        import agentq.hashing as hashing
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('NEW '), stdout)
        h0 = stdout.strip().split()[1]
        self.assertEqual(len(h0), 64)
        self.assertEqual(h0, h0.lower())

        doc = __import__('json').loads((self.h.out / 'packet.json').read_text(encoding='utf-8'))
        bundle = doc['bundle']
        # permute insertion order of every object
        def scramble(obj):
            if isinstance(obj, dict):
                items = list(obj.items())
                items.reverse()
                return {k: scramble(v) for k, v in items}
            if isinstance(obj, list):
                return [scramble(x) for x in obj]
            return obj
        self.assertEqual(hashing.input_hash(scramble(bundle)), h0)

        orig_p = self.h.persona.read_bytes()
        self.h.persona.write_bytes(orig_p + b'x')
        code, stdout, err = self.h.packet(out=self.h.root / 'out-p')
        self.assertEqual(code, 0, err)
        self.assertNotEqual(stdout.strip().split()[1], h0)
        self.h.persona.write_bytes(orig_p)

        orig_v = self.h.voice.read_bytes()
        self.h.voice.write_bytes(orig_v + b'y')
        code, stdout, err = self.h.packet(out=self.h.root / 'out-v')
        self.assertEqual(code, 0, err)
        self.assertNotEqual(stdout.strip().split()[1], h0)
        self.h.voice.write_bytes(orig_v)

        self.h.write_registry(model='grok-4.7')
        code, stdout, err = self.h.packet(out=self.h.root / 'out-m')
        self.assertEqual(code, 0, err)
        self.assertNotEqual(stdout.strip().split()[1], h0)
        self.h.write_registry()

        self.h.write_registry(effort='xhigh')
        code, stdout, err = self.h.packet(out=self.h.root / 'out-e')
        self.assertEqual(code, 0, err)
        self.assertNotEqual(stdout.strip().split()[1], h0)
        self.h.write_registry()

        code, stdout, err = self.h.packet(sample=1, out=self.h.root / 'out-s')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout.strip().split()[1], h0)


if __name__ == '__main__':
    unittest.main()
