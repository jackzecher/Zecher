"""In-memory entry point. Read the modern state after hydro(), leave it unchanged."""
from dataclasses import dataclass
import numpy as np

from aquifer import network, equilibrium
from observer import baseline
from storms import Scenario, Weather, succession


@dataclass
class Habitat:
    fractions: dict   # G13 cover keys plus heat, at native nodes
    depth: np.ndarray  # below land surface, m
    return_flow: np.ndarray | None  # m³/yr at seepage and outlets, diagnostic only
    diagnostics: dict


def evaluate(island, *, hydraulic=True, multiplier=1., wind=None):
    """Evaluate a final G13 island. Set wind=Scenario() to turn on E1.

    Historical G13 stream fluxes are untouched. Return flow is a diagnostic
    partition of their existing slow supply. Never add it to the stream flux.
    """
    if island.t != 0:
        raise ValueError('A modern G13 state is required')
    if wind is not None and not isinstance(wind, Scenario):
        raise TypeError('Specify a Scenario or leave wind off')
    if not hydraulic and multiplier != 1.:
        raise ValueError('Transmissivity has no effect without the hydraulic solver')
    kw, original = baseline(island)
    notes = dict(hydraulic=hydraulic, wind=vars(wind).copy() if wind else None)
    outflow = None
    if hydraulic:
        net, notes['max_legacy_replay_error_m'] = network(island)
        kw['depth'], outflow, notes['ledger'] = equilibrium(net, factor=multiplier)
        notes['transmissivity_multiplier'] = multiplier
        del net
    if wind is not None:
        _, hazards = next(Weather(island).hazards({'case': wind}))
    else:
        hazards = (0., 0.)
    eco = succession(kw, *hazards) if hydraulic or wind else original
    return Habitat(eco, kw['depth'].copy(), outflow, notes)
