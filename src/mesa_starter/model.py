"""A small, deliberately neutral example of model-owned randomness and activation."""

from mesa import Agent, Model


class Walker(Agent):
    """Example agent with an integer coordinate and one random move per tick."""

    def __init__(self, model: Model) -> None:
        super().__init__(model)
        self.position = 0

    def move(self) -> None:
        self.position += self.random.choice((-1, 1))


class WalkModel(Model):
    """Independent walkers; not a spatial or social simulation."""

    def __init__(self, *, population: int = 4, rng: int | None = None) -> None:
        if population < 0:
            raise ValueError("population must be non-negative")
        super().__init__(rng=rng)
        for _ in range(population):
            Walker(self)

    def step(self) -> None:
        self.agents.shuffle_do("move")

    def positions(self) -> tuple[int, ...]:
        """Return a snapshot ordered by stable agent ID, not activation order."""
        walkers = (agent for agent in self.agents if isinstance(agent, Walker))
        return tuple(agent.position for agent in sorted(walkers, key=lambda a: a.unique_id))
