import numpy as np


class TrueValue:
    def __init__(self, start: float, sigma: float, rng: np.random.Generator) -> None:
        self._value = start
        self._sigma = sigma
        self._rng = rng

    def advance(self, dt: float) -> float:
        self._value += self._sigma * np.sqrt(dt) * self._rng.standard_normal()
        return self._value


class EventClock:
    def __init__(self, rate: float, rng: np.random.Generator) -> None:
        self._rate = rate
        self._rng = rng

    def next_gap(self) -> float:
        return self._rng.exponential(1 / self._rate)


def make_rngs(seed: int) -> list[np.random.Generator]:
    seeds = np.random.SeedSequence(seed).spawn(3)
    return [np.random.default_rng(s) for s in seeds]