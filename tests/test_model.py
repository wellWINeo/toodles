"""Small MLX checks. Run with Metal access on Apple Silicon."""
import unittest
from types import SimpleNamespace

import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
import numpy as np

from toodles.data import SIZES, LENGTH
from toodles.infer import Turn
from toodles.model import Config, Network, VARIANTS, objective, predictions
from toodles.train import jitter


class NetworkTests(unittest.TestCase):
    def setUp(self):
        mx.random.seed(17)
        self.ids = mx.array([[2, 0], [3, 5], [3, 6], [4, 7], [5, 6], [5, 7]])
        self.x = np.eye(12, dtype=np.float32)[np.arange(LENGTH) % 10 + 2]
        self.ends = mx.array([[2, 4, 6]])

    def model(self, variant):
        return Network(Config(12, variant, width=16, enc=2, dec=2))

    def test_batch_masks_and_streaming_agree_for_every_variant(self):
        for variant in VARIANTS:
            with self.subTest(variant=variant):
                net = self.model(variant)
                x = self.x.copy()
                x[4:] = x[4:, ::-1]
                batched = mx.array(np.stack([self.x, x]))
                logits, _ = net(batched, mx.broadcast_to(self.ends, (2, 3)), self.ids)
                for head in logits:
                    np.testing.assert_allclose(np.asarray(head[0, :2]), np.asarray(head[1, :2]),
                                               rtol=2e-5, atol=2e-5)
                expected = np.asarray(predictions(logits))[0]
                schema = net.schema(self.ids)[None]
                state = None
                for i, end in enumerate((2, 4, 6)):
                    # The online model gets no future word vectors.
                    seen = self.x.copy()
                    seen[end:] = 0
                    pred, state, depth = net.advance(mx.array(seen[None]), schema, end, state, 2*i)
                    np.testing.assert_array_equal(np.asarray(pred)[0], expected[i])
                    if variant == "adaptive":
                        self.assertIn(depth, range(3))

    def test_rollback_removes_stale_memory_and_empty_resets_turn(self):
        net = self.model("dynamic")
        model = SimpleNamespace(net=net, schema=net.schema(self.ids)[None], vocab=range(12))
        turn, control = Turn(model), Turn(model)
        for t in (turn, control):
            t.advance(self.x[:2])
        turn.advance(self.x[:4])
        turn.advance(self.x[:6])
        change = self.x[:5].copy()
        change[3] = self.x[7]
        self.assertEqual(turn.advance(change), control.advance(change))
        self.assertEqual(len(turn.history), 2)
        np.testing.assert_allclose(np.asarray(turn.history[-1][1]),
                                   np.asarray(control.history[-1][1]), atol=1e-6)
        turn.advance(change)
        self.assertEqual(len(turn.history), 2)
        self.assertEqual(turn.advance(self.x[:0]), {"status": "no_call"})
        self.assertFalse(turn.history)

    def test_adaptive_halt_learns_and_stops(self):
        net = self.model("adaptive")
        y = mx.zeros((1, 3, len(SIZES)), dtype=mx.int32)
        x = mx.array(self.x[None])
        loss, grad = nn.value_and_grad(net, objective)(net, x, self.ends, self.ids, y)
        self.assertTrue(np.isfinite(loss.item()))
        for _, g in tree_flatten(grad):
            self.assertTrue(np.isfinite(np.asarray(g)).all())
        self.assertGreater(np.linalg.norm(np.asarray(grad["halt"]["weight"])), 0)
        net.halt.weight = mx.zeros_like(net.halt.weight)
        for bias, expected in ((10., 0), (-10., 2)):
            net.halt.bias = mx.array([bias])
            _, _, d = net.advance(x, net.schema(self.ids)[None], 4)
            self.assertEqual(d, expected)

    def test_wide_attention_forward_and_backward(self):
        net = Network(Config(12, "recurrent", width=256, heads=4, enc=2, dec=2))
        y = mx.zeros((1, 3, len(SIZES)), dtype=mx.int32)
        x = mx.array(self.x[None])
        loss, grad = nn.value_and_grad(net, objective)(net, x, self.ends, self.ids, y)
        self.assertTrue(np.isfinite(loss.item()))
        self.assertGreater(np.linalg.norm(np.asarray(grad["decoder"]["cross"]["kv"]["weight"])), 0.)
        # Compare the explicit causal attention to the optimized forward-only operation.
        layer = net.decoder.attention
        h = net.queries.weight[None]
        heads = lambda a: a.reshape(1, -1, 4, 64).transpose(0, 2, 1, 3)
        q = heads(layer.query(h))
        k, v = map(heads, mx.split(layer.kv(h), 2, -1))
        z = mx.fast.scaled_dot_product_attention(q, k, v, scale=64**-.5, mask="causal")
        expected = layer.output(z.transpose(0, 2, 1, 3).reshape(h.shape))
        np.testing.assert_allclose(np.asarray(layer(h, h, "causal")), np.asarray(expected),
                                   atol=1e-5, rtol=1e-5)

    def test_jitter_randomizes_only_drafts_and_masks_their_losses(self):
        original = np.tile([2, 4, 6], (64, 1))
        cuts, mask = jitter(original, np.random.default_rng(18))
        self.assertTrue(np.all(cuts[:, -1] == original[:, -1]))
        self.assertTrue(np.all(np.diff(cuts) > 0) and np.all(cuts > 0))
        changed = np.any(original != cuts, axis=1)
        self.assertTrue(changed.any())
        self.assertTrue(np.all(mask[changed, :2] == 0))
        self.assertTrue(np.all(mask[:, -1] == 1))
        net = self.model("recurrent")
        y = mx.zeros((1, 3, len(SIZES)), dtype=mx.int32)
        def loss(labels):
            return objective(net, mx.array(self.x[None]), self.ends, self.ids,
                             labels, mx.array([[0., 0., 1.]])).item()
        self.assertEqual(loss(y), loss(y + mx.array([[[1], [1], [0]]])))


if __name__ == "__main__":
    unittest.main()
