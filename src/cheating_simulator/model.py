"""Core Mesa 3.5.4 town simulation of proximity, friend norms, and infidelity."""

from __future__ import annotations

import math

from mesa import DataCollector, Model
from mesa.experimental.continuous_space import ContinuousSpace, ContinuousSpaceAgent

from cheating_simulator.geometry import step_toward_torus_xy, torus_distance_xy
from cheating_simulator.metrics import (
    cumulative_cheater_fraction,
    daily_breakups,
    daily_cheating_events,
    daily_cheating_rate,
    friend_cheating_assortativity,
    mean_known_friend_cheating_fraction,
    mean_relationship_duration_hours,
    partnered_fraction,
)
from cheating_simulator.social import build_friend_graph, cheating_acceptance_prob
from cheating_simulator.town import (
    TownLayout,
    Venue,
    generate_town_layout,
    sample_disk_point,
    scheduled_anchor,
)


class TownAgent(ContinuousSpaceAgent):
    """Town resident moving between home, workplace, and shops on a 2D torus."""

    model: TownModel
    unique_id: int

    def __init__(
        self,
        space: ContinuousSpace,
        model: TownModel,
        *,
        home_pos: tuple[float, float],
        work_id: int,
        work_pos: tuple[float, float],
        favorite_shops: tuple[Venue, ...],
        base_logit: float,
    ) -> None:
        super().__init__(space, model)
        self.home_pos = home_pos
        self.work_id = work_id
        self.work_pos = work_pos
        self.favorite_shops = favorite_shops
        self.base_logit = base_logit

        self.partner: TownAgent | None = None
        self.relationship_start_tick: int = 0
        self.re_pair_cooldown: int = 0

        self.cheated_count: int = 0
        self.ever_cheated: bool = False
        self.undiscovered_cheater: bool = False
        self.acted_this_tick: bool = False

        self.friends: frozenset[int] = frozenset()
        self.known_cheaters: set[int] = set()
        self.pending_known_cheaters: set[int] = set()

        self.snapshot_f_known: float = 0.0
        self.snapshot_sep: float = 0.0

        self.position = self.space.torus_correct(home_pos)

    def move_toward_schedule(self) -> None:
        """Advance along shortest toroidal path toward current scheduled venue."""
        anchor, radius = scheduled_anchor(
            self.model.steps,
            home_pos=self.home_pos,
            work_pos=self.work_pos,
            work_radius=self.model.venue_radius,
            favorite_shops=self.favorite_shops,
            rng=self.random,
            weekday_shop_prob=self.model.weekday_shop_prob,
            weekend_shop_prob=self.model.weekend_shop_prob,
        )
        target = sample_disk_point(
            anchor, radius, (self.model.width, self.model.height), self.random
        )
        pos = self.position
        nx, ny = step_toward_torus_xy(
            float(pos[0]),
            float(pos[1]),
            target[0],
            target[1],
            self.model.speed,
            self.model.width,
            self.model.height,
        )
        # step_toward_torus_xy already wraps into [0, width) x [0, height).
        pos[0] = nx
        pos[1] = ny

    def _acceptance_probability(self, partner_nearby: bool) -> float:
        return cheating_acceptance_prob(
            base_logit=self.base_logit,
            beta_sep=self.model.beta_sep,
            separation=self.snapshot_sep,
            beta_peer=self.model.beta_peer,
            friend_cheating_fraction=self.snapshot_f_known,
            beta_watch=self.model.beta_watch,
            partner_nearby=partner_nearby,
        )

    def attempt_encounter(self) -> None:
        """Attempt at most one dyadic encounter with a nearby non-partner agent."""
        if self.acted_this_tick:
            return

        neighbors, _ = self.get_neighbors_in_radius(radius=self.model.r_meet)
        candidates: list[TownAgent] = [
            other
            for other in neighbors
            if isinstance(other, TownAgent)
            and not other.acted_this_tick
            and other is not self.partner
            and (self.partner is not None or other.partner is not None)
        ]
        if not candidates:
            return

        candidates.sort(key=lambda a: a.unique_id)
        target = self.random.choice(candidates)

        # Ego commits its single encounter slot for this tick regardless of outcome.
        self.acted_this_tick = True

        self_near_partner = self._is_partner_within_watch()
        target_near_partner = target._is_partner_within_watch()
        p_self = self._acceptance_probability(self_near_partner)
        p_target = target._acceptance_probability(target_near_partner)

        if self.random.random() < p_self and self.random.random() < p_target:
            target.acted_this_tick = True
            self.model.record_cheating_encounter(self, target)

    def _is_partner_within_watch(self) -> bool:
        if self.partner is None:
            return False
        p1 = self.position
        p2 = self.partner.position
        dist = torus_distance_xy(
            float(p1[0]),
            float(p1[1]),
            float(p2[0]),
            float(p2[1]),
            self.model.width,
            self.model.height,
        )
        return dist <= self.model.r_watch


class TownModel(Model):
    """Agent-based simulation of town routines, spatial separation, and friend contagion."""

    def __init__(
        self,
        *,
        population: int = 100,
        width: float = 100.0,
        height: float = 100.0,
        n_companies: int = 4,
        n_shops: int = 5,
        initial_partnered_fraction: float = 0.8,
        non_cohabiting_fraction: float = 0.25,
        speed: float = 35.0,
        venue_radius: float = 1.5,
        r_meet: float = 2.0,
        r_watch: float = 4.0,
        weekday_shop_prob: float = 0.25,
        weekend_shop_prob: float = 0.45,
        base_logit: float = -4.2,
        beta_sep: float = 1.2,
        beta_peer: float = 1.5,
        beta_watch: float = 3.0,
        confide_prob: float = 0.35,
        leak_prob: float = 0.05,
        gossip_prob: float = 0.25,
        breakup_prob: float = 1.0,
        re_pair_cooldown_hours: int = 72,
        re_pair_prob: float = 0.05,
        mean_friend_degree: float = 6.0,
        workplace_friend_bias: float = 0.25,
        max_days: int = 180,
        rng: int | None = None,
    ) -> None:
        self._validate_params(
            population=population,
            width=width,
            height=height,
            initial_partnered_fraction=initial_partnered_fraction,
            non_cohabiting_fraction=non_cohabiting_fraction,
            speed=speed,
            r_meet=r_meet,
            r_watch=r_watch,
            probs=(
                weekday_shop_prob,
                weekend_shop_prob,
                confide_prob,
                leak_prob,
                gossip_prob,
                breakup_prob,
                re_pair_prob,
            ),
            re_pair_cooldown_hours=re_pair_cooldown_hours,
            max_days=max_days,
        )
        super().__init__(rng=rng)

        self.population = population
        self.width = float(width)
        self.height = float(height)
        self.half_diag = math.hypot(0.5 * self.width, 0.5 * self.height)
        self.speed = float(speed)
        self.venue_radius = float(venue_radius)
        self.r_meet = float(r_meet)
        self.r_watch = float(r_watch)
        self.weekday_shop_prob = float(weekday_shop_prob)
        self.weekend_shop_prob = float(weekend_shop_prob)
        self.base_logit = float(base_logit)
        self.beta_sep = float(beta_sep)
        self.beta_peer = float(beta_peer)
        self.beta_watch = float(beta_watch)
        self.confide_prob = float(confide_prob)
        self.leak_prob = float(leak_prob)
        self.gossip_prob = float(gossip_prob)
        self.breakup_prob = float(breakup_prob)
        self.re_pair_cooldown_hours = re_pair_cooldown_hours
        self.re_pair_prob = float(re_pair_prob)
        self.max_days = max_days
        self.max_ticks = max_days * 24

        self.space = ContinuousSpace(
            dimensions=[[0.0, self.width], [0.0, self.height]],
            torus=True,
            random=self.random,
            n_agents=max(population, 1),
        )
        self.layout: TownLayout = generate_town_layout(
            width=self.width,
            height=self.height,
            n_companies=n_companies,
            n_shops=n_shops,
            venue_radius=self.venue_radius,
            rng=self.random,
        )

        self.town_agents: list[TownAgent] = []
        self.agent_by_id: dict[int, TownAgent] = {}
        self._discovered_this_tick: set[int] = set()

        self.daily_cheating_events_count: int = 0
        self.daily_partnered_acts_count: int = 0
        self.daily_breakups_count: int = 0
        self._daily_partnered_sum: int = 0
        self._daily_partnered_ticks: int = 0

        self._initialize_agents_and_relationships(
            population=population,
            initial_partnered_fraction=initial_partnered_fraction,
            non_cohabiting_fraction=non_cohabiting_fraction,
            mean_friend_degree=mean_friend_degree,
            workplace_friend_bias=workplace_friend_bias,
        )
        self._refresh_snapshots()

        self.datacollector = DataCollector(
            model_reporters={
                "partnered_fraction": partnered_fraction,
                "daily_cheating_events": daily_cheating_events,
                "daily_cheating_rate": daily_cheating_rate,
                "cumulative_cheater_fraction": cumulative_cheater_fraction,
                "daily_breakups": daily_breakups,
                "mean_relationship_duration_hours": mean_relationship_duration_hours,
                "mean_known_friend_cheating_fraction": mean_known_friend_cheating_fraction,
                "friend_cheating_assortativity": friend_cheating_assortativity,
            }
        )
        self.datacollector.collect(self)
        if self.max_ticks == 0:
            self.running = False

    @staticmethod
    def _validate_params(
        *,
        population: int,
        width: float,
        height: float,
        initial_partnered_fraction: float,
        non_cohabiting_fraction: float,
        speed: float,
        r_meet: float,
        r_watch: float,
        probs: tuple[float, ...],
        re_pair_cooldown_hours: int,
        max_days: int,
    ) -> None:
        if population < 0:
            raise ValueError("population must be non-negative")
        if width <= 0.0 or height <= 0.0:
            raise ValueError("width and height must be positive")
        if not (0.0 <= initial_partnered_fraction <= 1.0):
            raise ValueError("initial_partnered_fraction must lie in [0.0, 1.0]")
        if not (0.0 <= non_cohabiting_fraction <= 1.0):
            raise ValueError("non_cohabiting_fraction must lie in [0.0, 1.0]")
        if speed < 0.0 or r_meet < 0.0 or r_watch < 0.0:
            raise ValueError("speed, r_meet, and r_watch must be non-negative")
        if any(not (0.0 <= p <= 1.0) for p in probs):
            raise ValueError("all probability parameters must lie in [0.0, 1.0]")
        if re_pair_cooldown_hours < 0:
            raise ValueError("re_pair_cooldown_hours must be non-negative")
        if max_days < 0:
            raise ValueError("max_days must be non-negative")

    def _initialize_agents_and_relationships(
        self,
        *,
        population: int,
        initial_partnered_fraction: float,
        non_cohabiting_fraction: float,
        mean_friend_degree: float,
        workplace_friend_bias: float,
    ) -> None:
        if population == 0:
            return

        # Pre-generate home positions so cohabiting couples share one home coordinate.
        n_pairs = min(population // 2, round(0.5 * population * initial_partnered_fraction))
        homes: list[tuple[float, float]] = [
            (self.random.uniform(0.0, self.width), self.random.uniform(0.0, self.height))
            for _ in range(population)
        ]

        created: list[TownAgent] = []
        for idx in range(population):
            company = self.layout.companies[idx % len(self.layout.companies)]
            n_fav = min(2, len(self.layout.shops))
            fav_shops = tuple(self.random.sample(self.layout.shops, n_fav))
            agent = TownAgent(
                self.space,
                self,
                home_pos=homes[idx],
                work_id=company.venue_id,
                work_pos=company.position,
                favorite_shops=fav_shops,
                base_logit=self.base_logit,
            )
            created.append(agent)

        self.town_agents = sorted(created, key=lambda a: a.unique_id)
        self.agent_by_id = {a.unique_id: a for a in self.town_agents}

        shuffled = list(self.town_agents)
        self.random.shuffle(shuffled)
        for pair_idx in range(n_pairs):
            a = shuffled[2 * pair_idx]
            b = shuffled[2 * pair_idx + 1]
            if self.random.random() >= non_cohabiting_fraction:
                b.home_pos = a.home_pos
                b.position = self.space.torus_correct(b.home_pos)
            self.pair_agents(a, b)

        work_ids = {a.unique_id: a.work_id for a in self.town_agents}
        graph = build_friend_graph(
            [a.unique_id for a in self.town_agents],
            work_ids,
            mean_degree=mean_friend_degree,
            workplace_friend_bias=workplace_friend_bias,
            rng=self.random,
        )
        for agent in self.town_agents:
            agent.friends = graph[agent.unique_id]

    def pair_agents(self, a: TownAgent, b: TownAgent) -> None:
        """Atomically create a reciprocal monogamous partnership."""
        if a is b:
            raise ValueError("An agent cannot partner with itself")
        if a.partner is not None or b.partner is not None:
            raise ValueError("Cannot pair agents that already have a partner")
        a.partner = b
        b.partner = a
        a.relationship_start_tick = self.steps
        b.relationship_start_tick = self.steps
        a.re_pair_cooldown = 0
        b.re_pair_cooldown = 0
        a.undiscovered_cheater = False
        b.undiscovered_cheater = False

    def breakup_pair(self, a: TownAgent, b: TownAgent) -> None:
        """Atomically dissolve a reciprocal partnership and apply re-pairing cooldown."""
        if a.partner is not b or b.partner is not a:
            raise ValueError("Agents are not reciprocally partnered")
        a.partner = None
        b.partner = None
        a.undiscovered_cheater = False
        b.undiscovered_cheater = False
        a.re_pair_cooldown = self.re_pair_cooldown_hours
        b.re_pair_cooldown = self.re_pair_cooldown_hours
        self.daily_breakups_count += 1

    def daily_mean_partnered_agents(self) -> float:
        """Return mean partnered-agent count across ticks in the current 24h window."""
        if self._daily_partnered_ticks == 0:
            return float(sum(1 for a in self.town_agents if a.partner is not None))
        return self._daily_partnered_sum / self._daily_partnered_ticks

    def _reset_daily_counters(self) -> None:
        self.daily_cheating_events_count = 0
        self.daily_partnered_acts_count = 0
        self.daily_breakups_count = 0
        self._daily_partnered_sum = 0
        self._daily_partnered_ticks = 0

    def _refresh_snapshots(self) -> None:
        """Promote pending friend knowledge and freeze tick-start norm/separation values."""
        for agent in self.town_agents:
            if agent.pending_known_cheaters:
                agent.known_cheaters.update(agent.pending_known_cheaters)
                agent.pending_known_cheaters.clear()

        for agent in self.town_agents:
            partner_id = agent.partner.unique_id if agent.partner is not None else None
            eligible_friends = [fid for fid in agent.friends if fid != partner_id]
            if eligible_friends:
                known_count = sum(1 for fid in eligible_friends if fid in agent.known_cheaters)
                agent.snapshot_f_known = known_count / len(eligible_friends)
            else:
                agent.snapshot_f_known = 0.0

            if agent.partner is None or self.half_diag == 0.0:
                agent.snapshot_sep = 0.0
            else:
                p1 = agent.position
                p2 = agent.partner.position
                dist = torus_distance_xy(
                    float(p1[0]),
                    float(p1[1]),
                    float(p2[0]),
                    float(p2[1]),
                    self.width,
                    self.height,
                )
                agent.snapshot_sep = min(1.0, dist / self.half_diag)

    def record_cheating_encounter(self, initiator: TownAgent, target: TownAgent) -> None:
        """Record a mutually accepted infidelity encounter and queue confiding/discovery."""
        self.daily_cheating_events_count += 1
        for actor in (initiator, target):
            if actor.partner is None:
                continue
            self.daily_partnered_acts_count += 1
            actor.cheated_count += 1
            actor.ever_cheated = True
            actor.undiscovered_cheater = True
            self._queue_confiding(actor)
            if actor._is_partner_within_watch() or self.random.random() < self.leak_prob:
                self._discovered_this_tick.add(actor.unique_id)

    def _queue_confiding(self, cheater: TownAgent) -> None:
        partner_id = cheater.partner.unique_id if cheater.partner is not None else None
        for fid in sorted(cheater.friends):
            if fid != partner_id and self.random.random() < self.confide_prob:
                self.agent_by_id[fid].pending_known_cheaters.add(cheater.unique_id)

    def _resolve_gossip_and_breakups(self) -> None:
        # Mutual-friend gossip checks committed known_cheaters (from prior ticks).
        if self.gossip_prob > 0.0:
            for agent in self.town_agents:
                if agent.partner is None or not agent.undiscovered_cheater:
                    continue
                if agent.unique_id in self._discovered_this_tick:
                    continue
                mutual = sorted(agent.friends & agent.partner.friends)
                informants = sum(
                    1 for fid in mutual if agent.unique_id in self.agent_by_id[fid].known_cheaters
                )
                if informants > 0:
                    p_gossip = 1.0 - (1.0 - self.gossip_prob) ** informants
                    if self.random.random() < p_gossip:
                        self._discovered_this_tick.add(agent.unique_id)

        for uid in sorted(self._discovered_this_tick):
            agent = self.agent_by_id[uid]
            partner = agent.partner
            if partner is None:
                continue
            if self.random.random() < self.breakup_prob:
                self.breakup_pair(agent, partner)
            else:
                agent.undiscovered_cheater = False
        self._discovered_this_tick.clear()

    def _resolve_re_pairing(self) -> None:
        singles: list[TownAgent] = []
        for agent in self.town_agents:
            if agent.partner is None:
                if agent.re_pair_cooldown > 0:
                    agent.re_pair_cooldown -= 1
                else:
                    singles.append(agent)

        if self.re_pair_prob <= 0.0 or len(singles) < 2:
            return

        self.random.shuffle(singles)
        for i in range(0, len(singles) - 1, 2):
            if self.random.random() < self.re_pair_prob:
                self.pair_agents(singles[i], singles[i + 1])

    def step(self) -> None:
        """Advance simulation by one hourly tick using staged activation."""
        if self.steps > 1 and (self.steps - 1) % 24 == 0:
            self._reset_daily_counters()

        for agent in self.town_agents:
            agent.acted_this_tick = False
        self._discovered_this_tick.clear()

        # Stage 1: Scheduled continuous movement across the torus.
        self.agents.do("move_toward_schedule")

        # Stage 2: Promote next-tick peer knowledge and freeze tick-start snapshots.
        self._refresh_snapshots()

        # Stage 3: Encounters and mutual-consent cheating rolls (1-per-tick lock).
        self.agents.shuffle_do("attempt_encounter")

        # Stage 4: Gossip discovery, breakups, and eligible single re-pairing.
        self._resolve_gossip_and_breakups()
        self._resolve_re_pairing()

        self._daily_partnered_sum += sum(1 for a in self.town_agents if a.partner is not None)
        self._daily_partnered_ticks += 1

        # Stage 5: Collect daily DataCollector snapshot every 24 hours (or final tick).
        if self.steps % 24 == 0 or (self.max_ticks > 0 and self.steps >= self.max_ticks):
            self.datacollector.collect(self)

        if self.steps >= self.max_ticks:
            self.running = False
