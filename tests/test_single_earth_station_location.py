# -*- coding: utf-8 -*-
"""Single (and deprecated FSS) earth station at a random location: CELL, NETWORK, UNIFORM_DIST."""
import unittest

import numpy as np
import numpy.testing as npt

from sharc.parameters.parameters_fss_es import ParametersFssEs
from sharc.parameters.parameters_single_earth_station import ParametersSingleEarthStation
from sharc.station_factory import StationFactory
from sharc.topology.topology_macrocell import TopologyMacrocell

INTERSITE_DISTANCE = 500.0
# A UE/ES drawn by get_random_position lies in a sector hexagon of radius
# ISD/3 that has the site at one vertex, so it is at most 2*ISD/3 from it.
MAX_DIST_TO_SITE = 2 * INTERSITE_DISTANCE / 3
HEIGHT = 6.0
NUM_DRAWS = 200


def make_param(location_type, min_dist_to_bs=100.0,
               min_dist_to_center=200.0, max_dist_to_center=800.0):
    """Earth-station parameters with a random location."""
    param = ParametersSingleEarthStation()
    param.antenna.pattern = "OMNI"
    param.antenna.gain = 0.0
    param.bandwidth = 10.0
    param.frequency = 4895.0
    param.tx_power_density = -200.0
    param.noise_temperature = 50.0
    geometry = param.geometry
    geometry.height = HEIGHT
    geometry.azimuth.type, geometry.azimuth.fixed = "FIXED", 0.0
    geometry.elevation.type, geometry.elevation.fixed = "FIXED", 10.0
    location = geometry.location
    location.type = location_type
    location.cell.min_dist_to_bs = min_dist_to_bs
    location.network.min_dist_to_bs = min_dist_to_bs
    location.uniform_dist.min_dist_to_center = min_dist_to_center
    location.uniform_dist.max_dist_to_center = max_dist_to_center
    return param


class SingleEarthStationLocationTest(unittest.TestCase):
    """Random locations of the single earth station respect their distances."""

    def setUp(self):
        """One-cluster macrocell topology (19 sites, 57 sectors)."""
        self.rng = np.random.RandomState(101)
        self.topology = TopologyMacrocell(INTERSITE_DISTANCE, 1)
        self.topology.calculate_coordinates()
        self.sites = np.unique(
            np.round(np.c_[self.topology.x, self.topology.y], 6), axis=0,
        )

    def draw_positions(self, param, topology=None):
        """Generate the station NUM_DRAWS times and return its (x, y)."""
        positions = []
        for _ in range(NUM_DRAWS):
            es = StationFactory.generate_single_earth_station(
                param, self.rng, topology=topology,
            )
            self.assertEqual(es.geom.x_global.shape, (1,))
            self.assertEqual(es.geom.y_global.shape, (1,))
            npt.assert_equal(es.geom.z_global, [HEIGHT])
            positions.append((es.geom.x_global[0], es.geom.y_global[0]))
        return np.array(positions)

    def test_cell(self):
        """CELL: in a sector of the central site, beyond min_dist_to_bs."""
        min_dist = 100.0
        pos = self.draw_positions(make_param("CELL", min_dist_to_bs=min_dist), self.topology)
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.all(dist_to_center > min_dist))
        self.assertTrue(np.all(dist_to_center <= MAX_DIST_TO_SITE))

    def test_network(self):
        """NETWORK: in a sector of any site, beyond min_dist_to_bs."""
        # min_dist_to_bs < ISD/3: the other sites are at least ISD/3 from
        # the sector hexagon, so the nearest site also respects it
        min_dist = 100.0
        pos = self.draw_positions(make_param("NETWORK", min_dist_to_bs=min_dist), self.topology)
        dist_to_sites = np.hypot(
            pos[:, 0, None] - self.sites[None, :, 0],
            pos[:, 1, None] - self.sites[None, :, 1],
        )
        dist_to_nearest = dist_to_sites.min(axis=1)
        self.assertTrue(np.all(dist_to_nearest > min_dist))
        self.assertTrue(np.all(dist_to_nearest <= MAX_DIST_TO_SITE))
        # unlike CELL, stations are spread over the whole network
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.any(dist_to_center > MAX_DIST_TO_SITE))

    def test_uniform_dist(self):
        """UNIFORM_DIST: between min_dist_to_center and max_dist_to_center."""
        min_dist, max_dist = 200.0, 800.0
        param = make_param("UNIFORM_DIST", min_dist_to_center=min_dist,
                           max_dist_to_center=max_dist)
        pos = self.draw_positions(param)
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.all(dist_to_center > min_dist))
        self.assertTrue(np.all(dist_to_center < max_dist))
        # all four quadrants are used
        quadrants = set(zip(np.sign(pos[:, 0]), np.sign(pos[:, 1])))
        self.assertEqual(len(quadrants), 4)

    def test_uniform_dist_invalid_distances(self):
        """UNIFORM_DIST: a negative minimum or a maximum not above it is rejected."""
        for min_dist, max_dist in ((-1.0, 100.0), (100.0, 100.0), (200.0, 100.0)):
            with self.subTest(min_dist=min_dist, max_dist=max_dist):
                param = make_param("UNIFORM_DIST", min_dist_to_center=min_dist,
                                   max_dist_to_center=max_dist)
                with self.assertRaises(SystemExit):
                    StationFactory.generate_single_earth_station(param, self.rng)


def make_fss_es_param(location, min_dist_to_bs=100.0, max_dist_to_bs=800.0):
    """Deprecated FSS earth-station parameters with a random location."""
    param = ParametersFssEs()
    param.location = location
    param.min_dist_to_bs = min_dist_to_bs
    param.max_dist_to_bs = max_dist_to_bs
    param.height = HEIGHT
    # the generator calls azimuth.upper(); the dataclass default is a float
    param.azimuth = "RANDOM"
    param.antenna_pattern = "OMNI"
    return param


class FssEarthStationLocationTest(SingleEarthStationLocationTest):
    """Same checks for the deprecated generate_fss_earth_station."""

    def draw_positions(self, param, topology=None):
        """Generate the station NUM_DRAWS times and return its (x, y)."""
        positions = []
        for _ in range(NUM_DRAWS):
            with self.assertWarns(DeprecationWarning):
                es = StationFactory.generate_fss_earth_station(
                    param, self.rng, topology,
                )
            self.assertEqual(es.geom.x_global.shape, (1,))
            self.assertEqual(es.geom.y_global.shape, (1,))
            npt.assert_equal(es.geom.z_global, [HEIGHT])
            positions.append((es.geom.x_global[0], es.geom.y_global[0]))
        return np.array(positions)

    def test_cell(self):
        """CELL: in a sector of the central site, beyond min_dist_to_bs."""
        min_dist = 100.0
        pos = self.draw_positions(make_fss_es_param("CELL", min_dist), self.topology)
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.all(dist_to_center > min_dist))
        self.assertTrue(np.all(dist_to_center <= MAX_DIST_TO_SITE))

    def test_network(self):
        """NETWORK: in a sector of any site, beyond min_dist_to_bs."""
        min_dist = 100.0
        pos = self.draw_positions(make_fss_es_param("NETWORK", min_dist), self.topology)
        dist_to_nearest = np.hypot(
            pos[:, 0, None] - self.sites[None, :, 0],
            pos[:, 1, None] - self.sites[None, :, 1],
        ).min(axis=1)
        self.assertTrue(np.all(dist_to_nearest > min_dist))
        self.assertTrue(np.all(dist_to_nearest <= MAX_DIST_TO_SITE))
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.any(dist_to_center > MAX_DIST_TO_SITE))

    def test_uniform_dist(self):
        """UNIFORM_DIST: between min_dist_to_bs and max_dist_to_bs from the center."""
        min_dist, max_dist = 200.0, 800.0
        pos = self.draw_positions(make_fss_es_param("UNIFORM_DIST", min_dist, max_dist))
        dist_to_center = np.hypot(pos[:, 0], pos[:, 1])
        self.assertTrue(np.all(dist_to_center > min_dist))
        self.assertTrue(np.all(dist_to_center < max_dist))

    def test_uniform_dist_invalid_distances(self):
        """UNIFORM_DIST: a negative minimum is rejected (the maximum is not checked here)."""
        param = make_fss_es_param("UNIFORM_DIST", min_dist_to_bs=-1.0)
        with self.assertWarns(DeprecationWarning), self.assertRaises(SystemExit):
            StationFactory.generate_fss_earth_station(param, self.rng)


if __name__ == "__main__":
    unittest.main()
