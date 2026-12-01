# -*- coding: utf-8 -*-
"""Tests for PropagationTvro on per-path (masked) inputs.

PropagationPath hands the propagation models 1-D vectors with one entry per
active path. The TVRO macrocell branch (system <-> IMT BS and IMT UE <-> BS)
used to add a column axis to the height vector, which turned the clutter loss
into an (N, N) matrix and crashed with a broadcast error whenever more than
one path was active.
"""

import unittest

import numpy as np
import numpy.testing as npt

from sharc.parameters.parameters import Parameters
from sharc.propagation.propagation_path import PropagationPath
from sharc.propagation.propagation_tvro import PropagationTvro
from sharc.station_manager import StationManager
from sharc.support.enumerations import StationType


def _reference_macrocell_loss(prop, distance_3d, frequency, height, indoor, shadow=None):
    """Scalar, path-by-path implementation of the TVRO macrocell model used
    as an independent reference. `shadow` (one value per path) is added
    before the free-space floor, as the model does."""
    if shadow is None:
        shadow = np.zeros(len(distance_3d))
    loss = np.empty(len(distance_3d))
    for i, (d, f, h, ind, sh) in enumerate(
            zip(distance_3d, frequency, height, indoor, shadow)):
        fspl = 20 * np.log10(d) + 20 * np.log10(f) - 27.55
        f_fc = .25 + .375 * (1 + np.tanh(7.5 * (f / 1000 - .5)))
        clutter = 10.25 * f_fc * np.exp(-prop.d_k) * \
            (1 - np.tanh(6 * (h / prop.h_a - .625))) - .33
        val = fspl
        if 40 <= d < 10 * prop.d_k * 1000:
            val += (d / 1000 - 0.04) / (10 * prop.d_k - 0.04) * clutter
        elif d >= 10 * prop.d_k * 1000:
            val += clutter
        val += prop.building_loss * ind + sh
        loss[i] = max(val, fspl)
    return loss


class PropagationTvroTest(unittest.TestCase):
    """Unit tests for PropagationTvro with PropagationPath inputs."""

    def setUp(self):
        """Parameters of a hotspot topology for the TVRO paths."""
        self.parameters = Parameters()
        self.parameters.imt.topology.type = "HOTSPOT"
        self.parameters.imt.topology.hotspot.wrap_around = False

    def _make_es(self, height=6.0):
        es = StationManager(1)
        es.station_type = StationType.SINGLE_EARTH_STATION
        es.geom.set_global_coords(
            np.array([30.]), np.array([20.]), np.array([height]),
        )
        es.active[:] = True
        es.indoor[:] = False
        return es

    def _make_bs(self, n=57):
        bs = StationManager(n)
        bs.station_type = StationType.IMT_BS
        # spread from 10 m to ~2.5 km so all three distance regimes of the
        # macrocell model (< 40 m, 40 m .. 10*d_k, >= 10*d_k) are hit
        bs.geom.set_global_coords(
            np.geomspace(10., 2500., n),
            np.zeros(n),
            np.full(n, 20.),
        )
        bs.active[:] = True
        return bs

    def test_macrocell_per_path_vectors(self):
        """get_loss_macrocell must treat height element-wise for 1-D input."""
        prop = PropagationTvro(np.random.RandomState(1), "URBAN")
        distance = np.array([10., 50., 150., 400., 2000.])
        frequency = np.full(distance.shape, 3600.)
        height = np.array([1.5, 3., 6., 10., 25.])
        indoor = np.array([False, True, False, True, False])

        loss = prop.get_loss_macrocell(distance, frequency, height, indoor, False)

        self.assertEqual(loss.shape, distance.shape)
        npt.assert_allclose(
            loss,
            _reference_macrocell_loss(prop, distance, frequency, height, indoor),
            atol=1e-2,
        )

    def test_system_to_bs_path_loss(self):
        """System <-> IMT BS path with many BSs (the reported crash)."""
        for env in ["URBAN", "SUBURBAN"]:
            es = self._make_es()
            bs = self._make_bs()
            bs.active[[0, 5, 40]] = False
            path = PropagationPath.create_default(es, bs)
            prop = PropagationTvro(np.random.RandomState(7), env)

            ploss = path.get_path_loss(prop, self.parameters, 3600.)

            self.assertEqual(ploss.shape, (1, bs.num_stations))
            self.assertTrue(np.all(np.isnan(ploss[0, ~bs.active])))
            self.assertFalse(np.any(np.isnan(ploss[0, bs.active])))

            # Compare against the scalar reference, replaying the shadowing
            # draw that get_path_loss consumed from the same seed.
            n_active = int(bs.active.sum())
            shadow = np.random.RandomState(7).normal(0, prop.shadowing_std, n_active)
            d3d = es.geom.get_3d_distance_to(bs.geom)[0, bs.active]
            expected = _reference_macrocell_loss(
                prop, d3d, np.full(n_active, 3600.),
                np.full(n_active, 6.), np.zeros(n_active, dtype=bool), shadow,
            )
            npt.assert_allclose(ploss[0, bs.active], expected, atol=1e-2)

    def test_bs_to_system_path_order(self):
        """The model must also work when the BS is station A of the path."""
        es = self._make_es()
        bs = self._make_bs(12)
        path = PropagationPath.create_default(bs, es)
        prop = PropagationTvro(np.random.RandomState(3), "URBAN")

        ploss = path.get_path_loss(prop, self.parameters, 3600.)

        self.assertEqual(ploss.shape, (bs.num_stations, 1))
        self.assertFalse(np.any(np.isnan(ploss)))


if __name__ == "__main__":
    unittest.main()
