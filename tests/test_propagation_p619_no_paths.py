"""P.619 when no path is active (space station below every earth station's horizon)."""
import os
import tempfile
import unittest

import numpy as np

from sharc.parameters.parameters import Parameters
from sharc.simulation_downlink import SimulationDownlink

PARAMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parameters", "parameters_for_testing.yaml")


class TestP619WithoutActivePaths(unittest.TestCase):
    """PropagationPath masks the paths to a satellite below the horizon; P.619 must cope."""

    def _simulation(self, satellite_long_deg):
        p = Parameters()
        p.set_file_name(PARAMS)
        p.read_params()
        p.general.system = "SINGLE_SPACE_STATION"
        p.general.imt_link = "DOWNLINK"
        p.general.enable_cochannel, p.general.enable_adjacent_channel = True, False
        p.general.num_snapshots = 1
        p.imt.interfered_with = False
        p.imt.spectral_mask = "IMT-2020"
        p.imt.topology.type = "MACROCELL"
        p.imt.topology.macrocell.num_clusters = 1
        p.imt.topology.macrocell.wrap_around = False
        s = p.single_space_station
        s.channel_model = "P619"
        s.frequency = p.imt.frequency
        s.polarization_loss = 3.0
        s.geometry.altitude = 35786000.0
        s.geometry.location.fixed.lat_deg = 0.0
        s.geometry.location.fixed.long_deg = satellite_long_deg
        s.geometry.es_lat_deg = p.imt.topology.central_latitude
        s.geometry.es_long_deg = p.imt.topology.central_longitude
        s.geometry.es_altitude = p.imt.topology.central_altitude
        p.general.output_dir = tempfile.mkdtemp(prefix="sharc_p619_") + "/"
        sim = SimulationDownlink(p, PARAMS)
        sim.initialize()
        sim.snapshot(write_to_file=False, snapshot_number=1, seed=11)
        return sim

    def test_satellite_below_the_horizon_gives_no_path(self):
        """A satellite on the other side of the Earth: every loss is NaN, nothing crashes."""
        sim = self._simulation(satellite_long_deg=167.0)
        self.assertTrue(np.all(sim.bs.geom.get_local_elevation(sim.system.geom) < 0))
        self.assertTrue(np.all(np.isnan(np.asarray(sim.imt_system_path_loss, dtype=float))))

    def test_visible_satellite_gives_finite_losses(self):
        """A geostationary satellite over the network: finite losses for the active BSs."""
        sim = self._simulation(satellite_long_deg=-12.134)
        loss = np.asarray(sim.imt_system_path_loss, dtype=float)
        self.assertTrue(np.any(np.isfinite(loss)))
        self.assertTrue(np.all(loss[np.isfinite(loss)] > 190.0))  # GSO free-space loss alone is ~200 dB


if __name__ == "__main__":
    unittest.main()
