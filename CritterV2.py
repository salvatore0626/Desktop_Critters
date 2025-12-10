import random
import pygame

class Config:
    # ── World settings ──────────────────────────────────────────────────────
    GRID_WIDTH = 300          # number of cells horizontally
    GRID_HEIGHT = 165         # number of cells vertically
    CELL_SIZE = 8             # pixels per grid cell
    
    INITIAL_GRASS_COUNT = 18
    INITIAL_HERB_COUNT = 160
    INITIAL_PRED_COUNT = 5

    HERB_MAX_BREEDS = 5
    PRED_MAX_BREEDS = 3
    PRED_HOME_MIGRATE_TICKS = 800

    # ── Grass settings ──────────────────────────────────────────────────────
    GRASS_MIN_ENERGY = 1.0
    GRASS_MAX_ENERGY = 45.0
    GRASS_REGEN_RATE = 0.3             # energy per step
    GRASS_SPAWN_CHANCE = 0.6       # probability each step to attempt a new grass spawn
    GRASS_MIN_DISTANCE = 6           # no new grass if another grass within this manhattan distance

    # ── Herbivore settings ──────────────────────────────────────────────────
    HERB_START_ENERGY = 90
    HERB_MAX_ENERGY_MIN = 200
    HERB_MAX_ENERGY_MAX = 300
    HERB_METABOLISM_MIN = 0.03
    HERB_METABOLISM_MAX = 0.5
    HERB_EAT_RATE_MIN = 0.5
    HERB_EAT_RATE_MAX = 5.0
    HERB_HUNGRY_THRESHOLD_MIN = 40.0
    HERB_HUNGRY_THRESHOLD_MAX = 90.0
    HERB_FULL_THRESHOLD_MIN = 100.0
    HERB_FULL_THRESHOLD_MAX = 180.0
    HERB_VIEW_GRASS_RANGE_MIN = 5
    HERB_VIEW_GRASS_RANGE_MAX = 30
    HERB_VIEW_BREED_RANGE_MIN = 5
    HERB_VIEW_BREED_RANGE_MAX = 50
    HERB_VIEW_DANGER_RANGE_MIN = 0
    HERB_VIEW_DANGER_RANGE_MAX = 20
    HERB_BREED_ENERGY_THRESHOLD_MIN = 30.0
    HERB_BREED_ENERGY_THRESHOLD_MAX = 150.0
    HERB_BREED_COST_MIN = 0.1
    HERB_BREED_COST_MAX = 0.8
    HERB_BREED_DISTANCE_MIN = 1
    HERB_BREED_DISTANCE_MAX = 2
    HERB_CHILD_STAT_MODIFIER = 0.15
    
    # ── Predator settings ───────────────────────────────────────────────────
    PRED_START_ENERGY = 75
    PRED_MAX_ENERGY_MIN = 400
    PRED_MAX_ENERGY_MAX = 500
    PRED_METABOLISM_MIN = 0.1
    PRED_METABOLISM_MAX = 1.0
    PRED_DASH_MIN = 0.01
    PRED_DASH_MAX = 0.75
    PRED_SLEEP_METABOLISM_MIN = 0.01
    PRED_SLEEP_METABOLISM_MAX = 0.3
    PRED_EAT_RATE_MIN = 2.0
    PRED_EAT_RATE_MAX = 35.0
    PRED_HUNGRY_THRESHOLD_MIN = 75.0
    PRED_HUNGRY_THRESHOLD_MAX = 120.0
    PRED_FULL_THRESHOLD_MIN = 125.0
    PRED_FULL_THRESHOLD_MAX = 190.0
    PRED_VIEW_HUNT_RANGE_MIN = 5
    PRED_VIEW_HUNT_RANGE_MAX = 45
    PRED_VIEW_CARCASS_RANGE_MIN = 10
    PRED_VIEW_CARCASS_RANGE_MAX = 45
    PRED_VIEW_BREED_RANGE_MIN = 5
    PRED_VIEW_BREED_RANGE_MAX = 65
    PRED_BREED_ENERGY_THRESHOLD_MIN = 80.0
    PRED_BREED_ENERGY_THRESHOLD_MAX = 150.0
    PRED_BREED_COST_MIN = 0.3
    PRED_BREED_COST_MAX = 0.8
    PRED_BREED_DISTANCE_MIN = 1
    PRED_BREED_DISTANCE_MAX = 2
    PRED_CHILD_STAT_MODIFIER = 0.2
   
    # ── Carcass settings ────────────────────────────────────────────────────
    CARCASS_ENERGY_FROM_HERB = 125.0  # how much energy a dead herb turns into
    CARCASS_DECAY_RATE = 0.02        # fractional decay per step

    # ── Breeding seasons (split) ────────────────────────────────────────────
    HERB_BREED_INTERVAL = 100        # total steps per herb cycle
    HERB_BREED_LENGTH = 50           # steps herb season is active
    PRED_BREED_INTERVAL = 500        # total steps per pred cycle
    PRED_BREED_LENGTH = 150           # steps pred season is active

    # ── Simulation speed ────────────────────────────────────────────────────
    # Speed level: 0 = paused, 1 = 3 ticks/sec, 2 = 6 ticks/sec, etc.
    SPEED_BASE_TICKS = 3.0
    SPEED_MIN = 0
    SPEED_MAX = 25

    # ── Colors ──────────────────────────────────────────────────────────────
    BACKGROUND_COLOR = (26, 26, 26)
    GRID_COLOR = (28, 28, 30)

    GRASS_COLOR = (5, 200, 40)

    HERB_COLOR = (80, 160, 255)
    HERB_BREED_COLOR = (230, 30, 80)       
    
    PRED_COLOR = (255, 56, 0)               #Pred Color
    PRED_BREED_COLOR = (191, 0, 255)        #Pred Breeding color
    PRED_HOME_COLOR = (220, 220, 200)          #Preds Home Color
    
    CARCASS_COLOR = (245, 120, 10)         #Dead Herb Color

    UI_TEXT_COLOR = (230, 230, 230)
    GRAPH_BG_COLOR = (0, 0, 0)
    GRAPH_AXIS_COLOR = (200, 200, 200)

def clamp(value, min_value, max_value):
    return max(min_value, min(max_value, value))

def manhattan(a_x, a_y, b_x, b_y):
    return abs(a_x - b_x) + abs(a_y - b_y)

# ─────────────────────────────────────────────────────────────────────────────
#  Entities
# ─────────────────────────────────────────────────────────────────────────────

class Grass:
    def __init__(self, x, y, energy, cfg: Config):
        self.x = x
        self.y = y
        self.energy = energy
        self.cfg = cfg

    def step(self):
        self.energy = clamp(
            self.energy + self.cfg.GRASS_REGEN_RATE,
            self.cfg.GRASS_MIN_ENERGY,
            self.cfg.GRASS_MAX_ENERGY,
        )

class Carcass:
    def __init__(self, x, y, energy, cfg: Config):
        self.x = x
        self.y = y
        self.energy = energy
        self.cfg = cfg
        self.alive = True

    def step(self):
        self.energy -= self.cfg.CARCASS_DECAY_RATE * self.energy
        if self.energy <= 0:
            self.alive = False

class Herbivore:
    # States
    HUNGRY = "Hungry"
    WANDER = "Wander"
    RUN = "Run"
    BREED = "Breed"

    def __init__(self, x, y, cfg: Config, *, stats=None):
        self.x = x
        self.y = y
        self.cfg = cfg

        # Per-critter stats (v3): either random from ranges or inherited
        if stats is None:
            # Spawned at world start / random spawn
            self.max_energy = random.uniform(cfg.HERB_MAX_ENERGY_MIN, cfg.HERB_MAX_ENERGY_MAX)
            self.metabolism = random.uniform(cfg.HERB_METABOLISM_MIN, cfg.HERB_METABOLISM_MAX)
            self.eat_rate = random.uniform(cfg.HERB_EAT_RATE_MIN, cfg.HERB_EAT_RATE_MAX)
            self.hungry_threshold = random.uniform(cfg.HERB_HUNGRY_THRESHOLD_MIN, cfg.HERB_HUNGRY_THRESHOLD_MAX)
            self.full_threshold = random.uniform(cfg.HERB_FULL_THRESHOLD_MIN, cfg.HERB_FULL_THRESHOLD_MAX)
            self.view_grass_range = random.randint(cfg.HERB_VIEW_GRASS_RANGE_MIN, cfg.HERB_VIEW_GRASS_RANGE_MAX)
            self.view_breed_range = random.randint(cfg.HERB_VIEW_BREED_RANGE_MIN, cfg.HERB_VIEW_BREED_RANGE_MAX)
            self.view_danger_range = random.randint(cfg.HERB_VIEW_DANGER_RANGE_MIN, cfg.HERB_VIEW_DANGER_RANGE_MAX)
            self.breed_energy_threshold = random.uniform(
                cfg.HERB_BREED_ENERGY_THRESHOLD_MIN,
                cfg.HERB_BREED_ENERGY_THRESHOLD_MAX,
            )
            self.breed_cost = random.uniform(cfg.HERB_BREED_COST_MIN, cfg.HERB_BREED_COST_MAX)
            self.breed_distance = random.randint(cfg.HERB_BREED_DISTANCE_MIN, cfg.HERB_BREED_DISTANCE_MAX)
        else:
            # Child created from parents: stats is a dict of fields
            for k, v in stats.items():
                setattr(self, k, v)

        self.breeds_left = cfg.HERB_MAX_BREEDS

        self.energy = cfg.HERB_START_ENERGY
        self.alive = True
        self.state = Herbivore.HUNGRY

    def offspring_stats(parent1, parent2, cfg: Config):
        """Average parents' stats and apply a ±mutation factor, clamped to config ranges."""
        mut = cfg.HERB_CHILD_STAT_MODIFIER  # e.g. 0.2 → ±20%

        def inherit(attr: str, lo: float, hi: float, is_int=False):
            base = (getattr(parent1, attr) + getattr(parent2, attr)) / 2.0
            # mutation factor in [1-mut, 1+mut]
            factor = 1.0 + random.uniform(-mut, mut)
            val = base * factor
            val = max(lo, min(hi, val))
            return int(round(val)) if is_int else val

        stats = {}
        stats["max_energy"] = inherit("max_energy", cfg.HERB_MAX_ENERGY_MIN, cfg.HERB_MAX_ENERGY_MAX)
        stats["metabolism"] = inherit("metabolism", cfg.HERB_METABOLISM_MIN, cfg.HERB_METABOLISM_MAX)
        stats["eat_rate"] = inherit("eat_rate", cfg.HERB_EAT_RATE_MIN, cfg.HERB_EAT_RATE_MAX)
        stats["hungry_threshold"] = inherit(
            "hungry_threshold",
            cfg.HERB_HUNGRY_THRESHOLD_MIN,
            cfg.HERB_HUNGRY_THRESHOLD_MAX,
        )
        stats["full_threshold"] = inherit(
            "full_threshold",
            cfg.HERB_FULL_THRESHOLD_MIN,
            cfg.HERB_FULL_THRESHOLD_MAX,
        )
        stats["view_grass_range"] = inherit(
            "view_grass_range",
            cfg.HERB_VIEW_GRASS_RANGE_MIN,
            cfg.HERB_VIEW_GRASS_RANGE_MAX,
            is_int=True,
        )
        stats["view_breed_range"] = inherit(
            "view_breed_range",
            cfg.HERB_VIEW_BREED_RANGE_MIN,
            cfg.HERB_VIEW_BREED_RANGE_MAX,
            is_int=True,
        )
        stats["view_danger_range"] = inherit(
            "view_danger_range",
            cfg.HERB_VIEW_DANGER_RANGE_MIN,
            cfg.HERB_VIEW_DANGER_RANGE_MAX,
            is_int=True,
        )
        stats["breed_energy_threshold"] = inherit(
            "breed_energy_threshold",
            cfg.HERB_BREED_ENERGY_THRESHOLD_MIN,
            cfg.HERB_BREED_ENERGY_THRESHOLD_MAX,
        )
        stats["breed_cost"] = inherit(
            "breed_cost",
            cfg.HERB_BREED_COST_MIN,
            cfg.HERB_BREED_COST_MAX,
        )
        stats["breed_distance"] = inherit(
            "breed_distance",
            cfg.HERB_BREED_DISTANCE_MIN,
            cfg.HERB_BREED_DISTANCE_MAX,
            is_int=True,
        )
        return stats
    
    def choose_state(self, sim):
        if not self.alive:
            return

        was_hungry = (self.state == Herbivore.HUNGRY)

        # Base state from energy with hysteresis:
        # - If energy drops below HERB_HUNGRY_THRESHOLD → become Hungry.
        # - Once Hungry, stay Hungry until HERB_FULL_THRESHOLD.
        if (
            self.energy <= self.hungry_threshold
            or (was_hungry and self.energy < self.full_threshold)
        ):
            self.state = Herbivore.HUNGRY
        else:
            if sim.herb_breeding_season and self.energy >= self.breed_energy_threshold:
                self.state = Herbivore.BREED
            else:
                self.state = Herbivore.WANDER

        if self.state in (Herbivore.WANDER, Herbivore.BREED):
            nearest_pred, dist = sim.find_nearest_predator(
                self.x, self.y, self.view_danger_range
            )
            if nearest_pred is not None:
                self.state = Herbivore.RUN

    def step(self, sim):
        if not self.alive:
            return

        # Flat metabolism (no move cost)
        self.energy -= self.metabolism
        if self.energy <= 0:
            sim.remove_herb(self, make_carcass=False)
            return

        self.choose_state(sim)

        # Behaviors
        if self.state == Herbivore.HUNGRY:
            self.act_hungry(sim)
        elif self.state == Herbivore.RUN:
            self.act_run(sim)
        else:  # WANDER or BREED
            self.act_wander(sim)

        # Clamp using this critter's own max_energy
        self.energy = clamp(self.energy, 0, self.max_energy)

    def act_hungry(self, sim):
        # Look for nearest grass
        target, dist = sim.find_nearest_grass(
            self.x, self.y, self.view_grass_range, self   # <-- add self here
        )
        if target is not None:
            if dist > 0:
                self.move_towards(target.x, target.y, sim)
            else:
                # On top of grass: eat
                bite = min(self.eat_rate, target.energy)
                target.energy -= bite
                self.energy += bite
                if target.energy <= 0:
                    sim.remove_grass(target)
        else:
            # No grass in sight → wander
            self.random_move(sim)

    def act_run(self, sim):
        # Find nearest predator and move away
        nearest_pred, dist = sim.find_nearest_predator(self.x, self.y, self.view_danger_range)
        if nearest_pred is None or dist == 0:
            # Just jitter if nothing
            self.random_move(sim)
            return

        dx = self.x - nearest_pred.x
        dy = self.y - nearest_pred.y

        step_x = 0
        step_y = 0

        if dx > 0:
            step_x = 1
        elif dx < 0:
            step_x = -1

        if dy > 0:
            step_y = 1
        elif dy < 0:
            step_y = -1

        self.apply_move(step_x, step_y, sim)

    def act_wander(self, sim):
        # If I'm in BREED state, try to move toward another breeding herb
        if self.state == Herbivore.BREED:
            mate, dist = sim.find_nearest_breeding_herb(
                self.x, self.y, self.view_breed_range, self
            )
            if mate is not None and dist is not None and dist > 0:
                self.move_towards(mate.x, mate.y, sim)
                return

        # Otherwise (or if no mate found), just wander randomly
        self.random_move(sim)

    def random_move(self, sim):
        dx, dy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)])
        self.apply_move(dx, dy, sim)

    def move_towards(self, target_x, target_y, sim):
        dx = 0
        dy = 0
        if target_x > self.x:
            dx = 1
        elif target_x < self.x:
            dx = -1

        if target_y > self.y:
            dy = 1
        elif target_y < self.y:
            dy = -1

        # 4-direction movement: pick dominant axis
        if abs(target_x - self.x) > abs(target_y - self.y):
            dy = 0
        else:
            dx = 0

        self.apply_move(dx, dy, sim)

    def apply_move(self, dx, dy, sim):
        if dx == 0 and dy == 0:
            return
        nx = clamp(self.x + dx, 0, sim.cfg.GRID_WIDTH - 1)
        ny = clamp(self.y + dy, 0, sim.cfg.GRID_HEIGHT - 1)
        self.x = nx
        self.y = ny
        # no extra move cost in v2

class Predator:
    HUNT = "Hunt"
    EAT = "Eat"
    SLEEP = "Sleep"
    BREED = "Breed"

    def __init__(self, x, y, cfg: Config, *, stats=None):
        self.x = x
        self.y = y
        self.home_x = x
        self.home_y = y
        self.cfg = cfg

        # Per-critter stats (v3): either random from ranges or inherited
        if stats is None:
            self.max_energy = random.uniform(cfg.PRED_MAX_ENERGY_MIN, cfg.PRED_MAX_ENERGY_MAX)
            self.metabolism = random.uniform(cfg.PRED_METABOLISM_MIN, cfg.PRED_METABOLISM_MAX)
            self.sleep_metabolism = random.uniform(cfg.PRED_SLEEP_METABOLISM_MIN,cfg.PRED_SLEEP_METABOLISM_MAX,)
            self.eat_rate = random.uniform(cfg.PRED_EAT_RATE_MIN, cfg.PRED_EAT_RATE_MAX)
            self.hungry_threshold = random.uniform(cfg.PRED_HUNGRY_THRESHOLD_MIN,cfg.PRED_HUNGRY_THRESHOLD_MAX,)
            self.full_threshold = random.uniform(cfg.PRED_FULL_THRESHOLD_MIN,cfg.PRED_FULL_THRESHOLD_MAX,)
            self.view_hunt_range = random.randint(cfg.PRED_VIEW_HUNT_RANGE_MIN,cfg.PRED_VIEW_HUNT_RANGE_MAX,)
            self.view_carcass_range = random.randint(cfg.PRED_VIEW_CARCASS_RANGE_MIN,cfg.PRED_VIEW_CARCASS_RANGE_MAX,)
            self.view_breed_range = random.randint(cfg.PRED_VIEW_BREED_RANGE_MIN,cfg.PRED_VIEW_BREED_RANGE_MAX,)
            self.breed_energy_threshold = random.uniform(cfg.PRED_BREED_ENERGY_THRESHOLD_MIN,cfg.PRED_BREED_ENERGY_THRESHOLD_MAX,)
            self.breed_cost = random.uniform(cfg.PRED_BREED_COST_MIN, cfg.PRED_BREED_COST_MAX)
            self.breed_distance = random.randint(cfg.PRED_BREED_DISTANCE_MIN,cfg.PRED_BREED_DISTANCE_MAX,)
            self.dash_chance = random.uniform(cfg.PRED_DASH_MIN, cfg.PRED_DASH_MAX)
        else:
            for k, v in stats.items():
                setattr(self, k, v)

        self.breeds_left = cfg.PRED_MAX_BREEDS
        self.ticks_since_breed = 0
        self.energy = cfg.PRED_START_ENERGY
        self.alive = True
        self.state = Predator.HUNT
        self.current_carcass: Carcass | None = None

    def offspring_stats(parent1, parent2, cfg: Config):
        """Average parents' stats and apply a ±mutation factor, clamped to config ranges."""
        mut = cfg.PRED_CHILD_STAT_MODIFIER  # e.g. 0.2 → ±20%

        def inherit(attr: str, lo: float, hi: float, is_int: bool = False):
            # Average of the parents
            base = (getattr(parent1, attr) + getattr(parent2, attr)) / 2.0
            # Mutation factor in [1 - mut, 1 + mut]
            factor = 1.0 + random.uniform(-mut, mut)
            val = base * factor
            # Clamp into allowed range
            val = max(lo, min(hi, val))
            return int(round(val)) if is_int else val

        stats = {}
        stats["max_energy"] = inherit(
            "max_energy",
            cfg.PRED_MAX_ENERGY_MIN,
            cfg.PRED_MAX_ENERGY_MAX,
        )
        stats["metabolism"] = inherit(
            "metabolism",
            cfg.PRED_METABOLISM_MIN,
            cfg.PRED_METABOLISM_MAX,
        )
        stats["dash_chance"] = inherit("dash_chance",cfg.PRED_DASH_MIN,cfg.PRED_DASH_MAX,)
        stats["sleep_metabolism"] = inherit(
            "sleep_metabolism",
            cfg.PRED_SLEEP_METABOLISM_MIN,
            cfg.PRED_SLEEP_METABOLISM_MAX,
        )
        stats["eat_rate"] = inherit(
            "eat_rate",
            cfg.PRED_EAT_RATE_MIN,
            cfg.PRED_EAT_RATE_MAX,
        )
        stats["hungry_threshold"] = inherit(
            "hungry_threshold",
            cfg.PRED_HUNGRY_THRESHOLD_MIN,
            cfg.PRED_HUNGRY_THRESHOLD_MAX,
        )
        stats["full_threshold"] = inherit(
            "full_threshold",
            cfg.PRED_FULL_THRESHOLD_MIN,
            cfg.PRED_FULL_THRESHOLD_MAX,
        )
        stats["view_hunt_range"] = inherit(
            "view_hunt_range",
            cfg.PRED_VIEW_HUNT_RANGE_MIN,
            cfg.PRED_VIEW_HUNT_RANGE_MAX,
            is_int=True,
        )
        stats["view_carcass_range"] = inherit(
            "view_carcass_range",
            cfg.PRED_VIEW_CARCASS_RANGE_MIN,
            cfg.PRED_VIEW_CARCASS_RANGE_MAX,
            is_int=True,
        )
        stats["view_breed_range"] = inherit(
            "view_breed_range",
            cfg.PRED_VIEW_BREED_RANGE_MIN,
            cfg.PRED_VIEW_BREED_RANGE_MAX,
            is_int=True,
        )
        stats["breed_energy_threshold"] = inherit(
            "breed_energy_threshold",
            cfg.PRED_BREED_ENERGY_THRESHOLD_MIN,
            cfg.PRED_BREED_ENERGY_THRESHOLD_MAX,
        )
        stats["breed_cost"] = inherit(
            "breed_cost",
            cfg.PRED_BREED_COST_MIN,
            cfg.PRED_BREED_COST_MAX,
        )
        stats["breed_distance"] = inherit(
            "breed_distance",
            cfg.PRED_BREED_DISTANCE_MIN,
            cfg.PRED_BREED_DISTANCE_MAX,
            is_int=True,
        )
        return stats

    def pick_new_home(self):
        """Choose a new random home cell somewhere in the world."""
        # Try a few times to avoid picking exactly the same cell
        for _ in range(10):
            nx = random.randrange(self.cfg.GRID_WIDTH)
            ny = random.randrange(self.cfg.GRID_HEIGHT)
            if nx != self.home_x or ny != self.home_y:
                self.home_x = nx
                self.home_y = ny
                return
        # Fallback: just accept whatever we got
        self.home_x = nx
        self.home_y = ny

    def choose_state(self, sim):
        if not self.alive:
            return

        # Look for any carcass in view
        carcass, dist_c = sim.find_nearest_carcass(
            self.x, self.y, self.view_carcass_range, self
        )
        has_carcass_in_view = carcass is not None
        breeding_season = sim.pred_breeding_season

        # 1) Very hungry → prioritize food
        if self.energy <= self.hungry_threshold:
            if has_carcass_in_view:
                self.state = Predator.EAT
            else:
                self.state = Predator.HUNT
            return

        # 2) Breeding: only if season is on AND enough energy
        #    (they will stay in BREED as long as energy >= breed_energy_threshold)
        if breeding_season and self.energy >= self.breed_energy_threshold:
            self.state = Predator.BREED
            return

        # 3) Above "full" → sleep to conserve energy
        #    (this also covers the case where it's NOT breeding season but energy is high)
        if self.energy >= self.full_threshold:
            self.state = Predator.SLEEP
            return

        # 4) Middle range (between hungry and full) → keep feeding until full
        if has_carcass_in_view:
            self.state = Predator.EAT
        else:
            self.state = Predator.HUNT
    
    def step(self, sim):
        if not self.alive:
            return
        
        # Migration timer: count ticks since last breeding
        self.ticks_since_breed += 1
        if (
            self.cfg.PRED_HOME_MIGRATE_TICKS > 0
            and self.ticks_since_breed >= self.cfg.PRED_HOME_MIGRATE_TICKS
        ):
            self.pick_new_home()
            self.ticks_since_breed = 0

        # Decide state using previous energy
        self.choose_state(sim)

        # Flat metabolism, with cheaper sleep burn
        if self.state == Predator.SLEEP:
            self.energy -= self.sleep_metabolism
        else:
            self.energy -= self.metabolism

        if self.energy <= 0:
            self.alive = False
            return

        if self.state == Predator.HUNT:
            self.act_hunt(sim)
        elif self.state == Predator.EAT:
            self.act_eat(sim)
        elif self.state == Predator.SLEEP:
            self.act_sleep(sim)
        elif self.state == Predator.BREED:
            self.act_breed(sim)

        self.energy = clamp(self.energy, 0, self.max_energy)

    def act_hunt(self, sim):
        # 1) First, try to go to the nearest carcass in view
        carcass, dist_c = sim.find_nearest_carcass(self.x, self.y, self.view_carcass_range, self)
        if carcass is not None:
            if dist_c > 0:
                self.move_towards(carcass.x, carcass.y, sim)
            else:
                # Standing on a carcass → switch to eat mode
                self.state = Predator.EAT
            return

        # 2) No carcass in view → hunt herbivore
        target, dist = sim.find_nearest_herb(self.x, self.y, self.view_hunt_range)
        if target is not None:
            if dist > 0:
                self.move_towards(target.x, target.y, sim)
                dash_p = getattr(self, "dash_chance", 0.0)
                if random.random() < dash_p:
                    self.move_towards(target.x, target.y, sim)
            else:
                # Kill herbivore → carcass appears here
                sim.remove_herb(target, make_carcass=True)
                # We don't "own" the carcass; any pred can see/eat it next tick.
        else:
            # 3) Nothing in view at all → wander randomly
            self.random_move(sim)

    def act_eat(self, sim):
        # Always look for the nearest carcass in view (using this predator's own vision range)
        carcass, dist_c = sim.find_nearest_carcass(
            self.x, self.y, self.view_carcass_range, self
        )

        if carcass is None:
            # No carcass around anymore → go back to hunting
            self.state = Predator.HUNT
            return

        # Move onto the carcass if not already there
        if dist_c > 0:
            self.move_towards(carcass.x, carcass.y, sim)
            return

        # We are standing on a carcass → eat from it
        needed = self.max_energy - self.energy
        if needed <= 0:
            # Already full; choose_state will decide next tick (sleep/breed/etc.)
            return

        # Take a bite, but don't exceed what we need or what the carcass has
        bite = min(self.eat_rate, needed, carcass.energy)

        if bite <= 0:
            # Carcass is effectively empty
            carcass.alive = False
            self.state = Predator.HUNT
            return

        carcass.energy -= bite
        self.energy += bite

        if carcass.energy <= 0:
            carcass.alive = False

    def act_sleep(self, sim):
        # Go home; once home we just sit there and let metabolism tick
        if self.x != self.home_x or self.y != self.home_y:
            self.move_towards(self.home_x, self.home_y, sim)

    def act_breed(self, sim):
        # In breed mode, try to move toward another breeding predator
        mate, dist = sim.find_nearest_breeding_pred(
            self.x, self.y, self.view_breed_range, self
        )
        if mate is not None and dist is not None and dist > 0:
            self.move_towards(mate.x, mate.y, sim)
        else:
            # No mate in view (or we're already on top of one) → wander
            self.random_move(sim)

    def random_move(self, sim):
        dx, dy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)])
        self.apply_move(dx, dy, sim)

    def move_towards(self, tx, ty, sim):
        dx = 0
        dy = 0
        if tx > self.x:
            dx = 1
        elif tx < self.x:
            dx = -1

        if ty > self.y:
            dy = 1
        elif ty < self.y:
            dy = -1

        # 4-direction movement
        if abs(tx - self.x) > abs(ty - self.y):
            dy = 0
        else:
            dx = 0

        self.apply_move(dx, dy, sim)

    def apply_move(self, dx, dy, sim):
        if dx == 0 and dy == 0:
            return
        nx = clamp(self.x + dx, 0, sim.cfg.GRID_WIDTH - 1)
        ny = clamp(self.y + dy, 0, sim.cfg.GRID_HEIGHT - 1)
        self.x = nx
        self.y = ny
        # no move cost in v2

# ─────────────────────────────────────────────────────────────────────────────
#  Simulation core
# ─────────────────────────────────────────────────────────────────────────────

class Simulation:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.step_count = 0
        self.herb_breeding_season = False
        self.pred_breeding_season = False

        self.grasses: list[Grass] = []
        self.herbs: list[Herbivore] = []
        self.predators: list[Predator] = []
        self.carcasses: list[Carcass] = []

        # history for graph
        self.history_grass = []
        self.history_herb = []
        self.history_pred = []
        self.history_herb_breeding_season = []
        self.history_pred_breeding_season = []
        self.history_herb_energy = []
        self.history_pred_energy = []
        self.history_grass_energy = []
        self.history_carcass_energy = []
        

        # history for average stats
        self.history_herb_metabolism = []
        self.history_herb_eat_rate = []
        self.history_herb_hungry_threshold = []
        self.history_herb_full_threshold = []
        self.history_herb_view_grass = []
        self.history_herb_view_breed = []
        self.history_herb_view_danger = []
        self.history_herb_breed_energy_threshold = []
        self.history_herb_breed_cost = []
        self.history_herb_breed_distance = []

        self.history_pred_metabolism = []
        self.history_pred_sleep_metabolism = []
        self.history_pred_eat_rate = []
        self.history_pred_hungry_threshold = []
        self.history_pred_full_threshold = []
        self.history_pred_view_hunt = []
        self.history_pred_view_carcass = []
        self.history_pred_view_breed = []
        self.history_pred_breed_energy_threshold = []
        self.history_pred_breed_cost = []
        self.history_pred_breed_distance = []
        self.history_pred_dash_chance = []

        self._pending_new_herbs: list[Herbivore] = []
        self._pending_new_preds: list[Predator] = []

        self._init_world()

    # ── world init and helpers ──────────────────────────────────────────────

    def _init_world(self):
        self.grasses.clear()
        self.herbs.clear()
        self.predators.clear()
        self.carcasses.clear()
        self._pending_new_herbs.clear()
        self._pending_new_preds.clear()
        self.history_grass.clear()
        self.history_herb.clear()
        self.history_pred.clear()
        self.history_herb_breeding_season.clear()
        self.history_pred_breeding_season.clear()
        self.history_herb_energy.clear()
        self.history_pred_energy.clear()
        self.history_grass_energy.clear()
        self.history_carcass_energy.clear()

        self.history_herb_metabolism.clear()
        self.history_herb_eat_rate.clear()
        self.history_herb_hungry_threshold.clear()
        self.history_herb_full_threshold.clear()
        self.history_herb_view_grass.clear()
        self.history_herb_view_breed.clear()
        self.history_herb_view_danger.clear()
        self.history_herb_breed_energy_threshold.clear()
        self.history_herb_breed_cost.clear()
        self.history_herb_breed_distance.clear()

        self.history_pred_metabolism.clear()
        self.history_pred_sleep_metabolism.clear()
        self.history_pred_eat_rate.clear()
        self.history_pred_hungry_threshold.clear()
        self.history_pred_full_threshold.clear()
        self.history_pred_view_hunt.clear()
        self.history_pred_view_carcass.clear()
        self.history_pred_view_breed.clear()
        self.history_pred_breed_energy_threshold.clear()
        self.history_pred_breed_cost.clear()
        self.history_pred_breed_distance.clear()
        self.history_pred_dash_chance.clear()

        self.step_count = 0
        self.herb_breeding_season = False
        self.pred_breeding_season = False

        # Initial grass
        for _ in range(self.cfg.INITIAL_GRASS_COUNT):
            x = random.randrange(self.cfg.GRID_WIDTH)
            y = random.randrange(self.cfg.GRID_HEIGHT)
            if self.get_grass_at(x, y) is None:
                energy = random.uniform(self.cfg.GRASS_MIN_ENERGY, self.cfg.GRASS_MAX_ENERGY)
                self.grasses.append(Grass(x, y, energy, self.cfg))

        # Initial herbivores
        for _ in range(self.cfg.INITIAL_HERB_COUNT):
            x = random.randrange(self.cfg.GRID_WIDTH)
            y = random.randrange(self.cfg.GRID_HEIGHT)
            self.herbs.append(Herbivore(x, y, self.cfg))

        # Initial predators
        for _ in range(self.cfg.INITIAL_PRED_COUNT):
            x = random.randrange(self.cfg.GRID_WIDTH)
            y = random.randrange(self.cfg.GRID_HEIGHT)
            self.predators.append(Predator(x, y, self.cfg))

    def reset(self):
        self._init_world()

    def is_in_bounds(self, x, y):
        return 0 <= x < self.cfg.GRID_WIDTH and 0 <= y < self.cfg.GRID_HEIGHT

    # ── lookup helpers ──────────────────────────────────────────────────────

    def get_grass_at(self, x, y):
        for g in self.grasses:
            if g.x == x and g.y == y:
                return g
        return None

    def get_carcass_at(self, x, y):
        for c in self.carcasses:
            if c.x == x and c.y == y and c.alive and c.energy > 0:
                return c
        return None

    def get_herb_at(self, x, y):
        for h in self.herbs:
            if h.x == x and h.y == y and h.alive:
                return h
        return None

    def get_predator_at(self, x, y):
        for p in self.predators:
            if p.x == x and p.y == y and p.alive:
                return p
        return None

    def find_nearest_grass(self, x, y, max_range, consumer=None):
        """Nearest grass within max_range.
        If consumer is a Herbivore, skip grass tiles that already have a *different*
        herbivore standing on them, so herbs don't share grass.
        """
        best = None
        best_dist = None
        for g in self.grasses:
            # Distance check first
            d = manhattan(x, y, g.x, g.y)
            if d > max_range:
                continue

            # If we care about exclusive use, ensure no *other* herb is on this tile
            if consumer is not None:
                occupant = self.get_herb_at(g.x, g.y)
                if occupant is not None and occupant is not consumer:
                    # Another herb is already on this grass; treat as unavailable
                    continue

            if best is None or d < best_dist:
                best = g
                best_dist = d

        return best, best_dist

    def find_nearest_herb(self, x, y, max_range):
        best = None
        best_dist = None
        for h in self.herbs:
            if not h.alive:
                continue
            d = manhattan(x, y, h.x, h.y)
            if d <= max_range:
                if best is None or d < best_dist:
                    best = h
                    best_dist = d
        return best, best_dist

    def find_nearest_predator(self, x, y, max_range):
        best = None
        best_dist = None
        for p in self.predators:
            if not p.alive:
                continue
            d = manhattan(x, y, p.x, p.y)
            if d <= max_range:
                if best is None or d < best_dist:
                    best = p
                    best_dist = d
        return best, best_dist

    def find_nearest_carcass(self, x, y, max_range, consumer=None):
        """Nearest carcass within max_range.
        If consumer is a Predator, skip carcasses that already have a *different*
        predator standing on them, so preds don't share carcasses.
        """
        best = None
        best_dist = None
        for c in self.carcasses:
            if not c.alive or c.energy <= 0:
                continue

            # If exclusive use is enabled, ensure no *other* predator is on this tile
            if consumer is not None:
                occupant = self.get_predator_at(c.x, c.y)
                if occupant is not None and occupant is not consumer:
                    # Another predator is already on this carcass; treat as unavailable
                    continue

            d = manhattan(x, y, c.x, c.y)
            if d > max_range:
                continue

            if best is None or d < best_dist:
                best = c
                best_dist = d

        return best, best_dist

    def find_nearest_breeding_herb(self, x, y, max_range, consumer=None):
        best = None
        best_dist = None
        for h in self.herbs:
            if not h.alive:
                continue
            if h.state != Herbivore.BREED:
                continue

            # Don't pick yourself as your own breeding partner
            if consumer is not None and h is consumer:
                continue

            d = manhattan(x, y, h.x, h.y)
            if d <= max_range:
                if best is None or d < best_dist:
                    best = h
                    best_dist = d
        return best, best_dist

    # in class Simulation
    def find_nearest_breeding_pred(self, x, y, max_range, consumer=None):
        best = None
        best_dist = None
        for p in self.predators:
            if not p.alive:
                continue
            if p.state != Predator.BREED:
                continue

            # <--- skip the caller so they don't "find themselves"
            if consumer is not None and p is consumer:
                continue

            d = manhattan(x, y, p.x, p.y)
            if d <= max_range:
                if best is None or d < best_dist:
                    best = p
                    best_dist = d
        return best, best_dist


    def has_grass_within(self, x, y, min_dist):
        for g in self.grasses:
            d = manhattan(x, y, g.x, g.y)
            if d <= min_dist:
                return True
        return False



    def find_empty_neighbor(self, x, y):
        # For breeding: try nearby tiles for a baby spawn
        offsets = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (1, 1), (1, -1), (-1, 1), (-1, -1),
        ]
        random.shuffle(offsets)
        for dx, dy in offsets:
            nx = x + dx
            ny = y + dy
            if not self.is_in_bounds(nx, ny):
                continue
            if (self.get_herb_at(nx, ny) is None and
                    self.get_predator_at(nx, ny) is None and
                    self.get_grass_at(nx, ny) is None and
                    self.get_carcass_at(nx, ny) is None):
                return nx, ny
        return None

    # ── entity management ───────────────────────────────────────────────────

    def remove_grass(self, grass):
        if grass in self.grasses:
            self.grasses.remove(grass)

    def remove_herb(self, herb, make_carcass=False):
        """
        Remove a herbivore; if make_carcass=True, leave a carcass at its location.
        Returns the carcass if created.
        """
        if not herb.alive:
            return None
        herb.alive = False
        if make_carcass:
            energy = self.cfg.CARCASS_ENERGY_FROM_HERB
            carcass = Carcass(herb.x, herb.y, energy, self.cfg)
            self.carcasses.append(carcass)
            return carcass
        return None

    def add_herb_baby(self, x, y):
        self._pending_new_herbs.append(Herbivore(x, y, self.cfg))

    def add_pred_baby(self, x, y):
        self._pending_new_preds.append(Predator(x, y, self.cfg))

    # ── breeding pairing ────────────────────────────────────────────────────

    def handle_herb_breeding(self):
        if not self.herb_breeding_season:
            return
        used_indices = set()
        new_babies = []
        for i, h in enumerate(self.herbs):
            if not h.alive or h.energy < h.breed_energy_threshold:
                continue
            if getattr(h, "breeds_left", self.cfg.HERB_MAX_BREEDS) <= 0:
                continue
            if h.state != Herbivore.BREED:
                continue
            if i in used_indices:
                continue
            # Find mate
            for j in range(i + 1, len(self.herbs)):
                h2 = self.herbs[j]
                if j in used_indices:
                    continue
                if not h2.alive or h2.energy < h2.breed_energy_threshold:
                    continue
                if getattr(h2, "breeds_left", self.cfg.HERB_MAX_BREEDS) <= 0:
                    continue
                if h2.state != Herbivore.BREED:
                    continue

                # Must be close enough for BOTH parents
                dist = manhattan(h.x, h.y, h2.x, h2.y)
                max_dist = min(h.breed_distance, h2.breed_distance)
                if dist <= max_dist:
                    pos = self.find_empty_neighbor(h.x, h.y)
                    if pos is not None:
                        bx, by = pos
                        # Average parents' stats with modifier and clamp to ranges
                        baby_stats = Herbivore.offspring_stats(h, h2, self.cfg)
                        baby = Herbivore(bx, by, self.cfg, stats=baby_stats)
                        baby.energy = self.cfg.HERB_START_ENERGY
                        new_babies.append(baby)

                        # Pay breeding energy cost per parent as a percentage
                        cost_frac1 = clamp(h.breed_cost, 0.0, 0.95)
                        cost_frac2 = clamp(h2.breed_cost, 0.0, 0.95)

                        e1_before = h.energy
                        e2_before = h2.energy

                        h.energy  -= e1_before * cost_frac1
                        h2.energy -= e2_before * cost_frac2

                        h.energy  = max(0.0, h.energy)
                        h2.energy = max(0.0, h2.energy)

                        # Age: each successful breeding uses up one "slot"
                        h.breeds_left  -= 1
                        h2.breeds_left -= 1

                        if h.breeds_left <= 0:
                            h.alive = False
                        if h2.breeds_left <= 0:
                            h2.alive = False

                        used_indices.add(i)
                        used_indices.add(j)
                    break
        self.herbs.extend(new_babies)


    def handle_pred_breeding(self):
        if not self.pred_breeding_season:
            return
        used_indices = set()
        new_babies = []
        for i, p in enumerate(self.predators):
            if not p.alive or p.energy < p.breed_energy_threshold:
                continue
            if getattr(p, "breeds_left", self.cfg.PRED_MAX_BREEDS) <= 0:
                continue
            if p.state != Predator.BREED:
                continue
            if i in used_indices:
                continue
            # Find mate
            for j in range(i + 1, len(self.predators)):
                p2 = self.predators[j]
                if j in used_indices:
                    continue
                if not p2.alive or p2.energy < p2.breed_energy_threshold:
                    continue
                if getattr(p2, "breeds_left", self.cfg.PRED_MAX_BREEDS) <= 0:
                    continue
                if p2.state != Predator.BREED:
                    continue

                # Must be close enough for BOTH parents
                dist = manhattan(p.x, p.y, p2.x, p2.y)
                max_dist = min(p.breed_distance, p2.breed_distance)
                if dist <= max_dist:
                    pos = self.find_empty_neighbor(p.x, p.y)
                    if pos is not None:
                        bx, by = pos
                        # Average parents' stats with modifier and clamp to ranges
                        baby_stats = Predator.offspring_stats(p, p2, self.cfg)
                        baby = Predator(bx, by, self.cfg, stats=baby_stats)
                        baby.energy = self.cfg.PRED_START_ENERGY
                        new_babies.append(baby)

                        # Pay breeding energy cost per parent
                        cost_frac1 = clamp(p.breed_cost, 0.0, 0.95)
                        cost_frac2 = clamp(p2.breed_cost, 0.0, 0.95)

                        e1_before = p.energy
                        e2_before = p2.energy

                        p.energy  -= e1_before * cost_frac1
                        p2.energy -= e2_before * cost_frac2

                        p.energy  = max(0.0, p.energy)
                        p2.energy = max(0.0, p2.energy)

                        p.ticks_since_breed = 0
                        p2.ticks_since_breed = 0

                        used_indices.add(i)
                        used_indices.add(j)

                        p.breeds_left  -= 1
                        p2.breeds_left -= 1

                        if p.breeds_left <= 0:
                            p.alive = False
                        if p2.breeds_left <= 0:
                            p2.alive = False
                    break
        self.predators.extend(new_babies)


    # ── grass spawning ──────────────────────────────────────────────────────

    def maybe_spawn_grass(self):
        if random.random() > self.cfg.GRASS_SPAWN_CHANCE:
            return
        x = random.randrange(self.cfg.GRID_WIDTH)
        y = random.randrange(self.cfg.GRID_HEIGHT)
        if self.get_grass_at(x, y) is not None:
            return
        if self.has_grass_within(x, y, self.cfg.GRASS_MIN_DISTANCE):
            return
        energy = random.uniform(self.cfg.GRASS_MIN_ENERGY, self.cfg.GRASS_MAX_ENERGY)
        self.grasses.append(Grass(x, y, energy, self.cfg))

    # ── global step ─────────────────────────────────────────────────────────

    def update_breeding_seasons(self):
        cycle_h = self.step_count % self.cfg.HERB_BREED_INTERVAL
        self.herb_breeding_season = cycle_h < self.cfg.HERB_BREED_LENGTH

        cycle_p = self.step_count % self.cfg.PRED_BREED_INTERVAL
        self.pred_breeding_season = cycle_p < self.cfg.PRED_BREED_LENGTH

    def record_history(self):
        # ── population history ─────────────────────────────────────────
        self.history_grass.append(len(self.grasses))
        self.history_herb.append(len(self.herbs))
        self.history_pred.append(len(self.predators))
        self.history_herb_breeding_season.append(self.herb_breeding_season)
        self.history_pred_breeding_season.append(self.pred_breeding_season)

        # --- average energies ---
        # Herbivores
        if self.herbs:
            avg_herb_e = sum(h.energy for h in self.herbs) / len(self.herbs)
        else:
            avg_herb_e = 0.0
        self.history_herb_energy.append(avg_herb_e)

        # Predators
        if self.predators:
            avg_pred_e = sum(p.energy for p in self.predators) / len(self.predators)
        else:
            avg_pred_e = 0.0
        self.history_pred_energy.append(avg_pred_e)

        # Grass tiles
        if self.grasses:
            avg_grass_e = sum(g.energy for g in self.grasses) / len(self.grasses)
        else:
            avg_grass_e = 0.0
        self.history_grass_energy.append(avg_grass_e)

        # Carcasses (only alive, with energy > 0)
        alive_carcasses = [c for c in self.carcasses if c.alive and c.energy > 0]
        if alive_carcasses:
            avg_carc_e = sum(c.energy for c in alive_carcasses) / len(alive_carcasses)
        else:
            avg_carc_e = 0.0
        self.history_carcass_energy.append(avg_carc_e)

        # ── herbivore average stats ───────────────────────────────────
        if self.herbs:
            n = len(self.herbs)
            avg_h_metab = sum(h.metabolism for h in self.herbs) / n
            avg_h_eat = sum(h.eat_rate for h in self.herbs) / n
            avg_h_hungry = sum(h.hungry_threshold for h in self.herbs) / n
            avg_h_full = sum(h.full_threshold for h in self.herbs) / n
            avg_h_view_grass = sum(h.view_grass_range for h in self.herbs) / n
            avg_h_view_breed = sum(h.view_breed_range for h in self.herbs) / n
            avg_h_view_danger = sum(h.view_danger_range for h in self.herbs) / n
            avg_h_breed_thr = sum(h.breed_energy_threshold for h in self.herbs) / n
            avg_h_breed_cost = sum(h.breed_cost for h in self.herbs) / n
            avg_h_breed_dist = sum(h.breed_distance for h in self.herbs) / n
        else:
            avg_h_metab = avg_h_eat = 0.0
            avg_h_hungry = avg_h_full = 0.0
            avg_h_view_grass = avg_h_view_breed = avg_h_view_danger = 0.0
            avg_h_breed_thr = avg_h_breed_cost = avg_h_breed_dist = 0.0

        self.history_herb_metabolism.append(avg_h_metab)
        self.history_herb_eat_rate.append(avg_h_eat)
        self.history_herb_hungry_threshold.append(avg_h_hungry)
        self.history_herb_full_threshold.append(avg_h_full)
        self.history_herb_view_grass.append(avg_h_view_grass)
        self.history_herb_view_breed.append(avg_h_view_breed)
        self.history_herb_view_danger.append(avg_h_view_danger)
        self.history_herb_breed_energy_threshold.append(avg_h_breed_thr)
        self.history_herb_breed_cost.append(avg_h_breed_cost)
        self.history_herb_breed_distance.append(avg_h_breed_dist)

        # ── predator average stats ────────────────────────────────────
        if self.predators:
            n = len(self.predators)
            avg_p_metab = sum(p.metabolism for p in self.predators) / n
            avg_p_sleep_metab = sum(p.sleep_metabolism for p in self.predators) / n
            avg_p_eat = sum(p.eat_rate for p in self.predators) / n
            avg_p_hungry = sum(p.hungry_threshold for p in self.predators) / n
            avg_p_full = sum(p.full_threshold for p in self.predators) / n
            avg_p_view_hunt = sum(p.view_hunt_range for p in self.predators) / n
            avg_p_view_carc = sum(p.view_carcass_range for p in self.predators) / n
            avg_p_view_breed = sum(p.view_breed_range for p in self.predators) / n
            avg_p_breed_thr = sum(p.breed_energy_threshold for p in self.predators) / n
            avg_p_breed_cost = sum(p.breed_cost for p in self.predators) / n
            avg_p_breed_dist = sum(p.breed_distance for p in self.predators) / n
            avg_p_dash = sum(p.dash_chance for p in self.predators) / n
        else:
            avg_p_metab = avg_p_sleep_metab = 0.0
            avg_p_eat = 0.0
            avg_p_hungry = avg_p_full = 0.0
            avg_p_view_hunt = avg_p_view_carc = avg_p_view_breed = 0.0
            avg_p_breed_thr = avg_p_breed_cost = avg_p_breed_dist = 0.0
            avg_p_dash = 0.0

        self.history_pred_metabolism.append(avg_p_metab)
        self.history_pred_sleep_metabolism.append(avg_p_sleep_metab)
        self.history_pred_eat_rate.append(avg_p_eat)
        self.history_pred_hungry_threshold.append(avg_p_hungry)
        self.history_pred_full_threshold.append(avg_p_full)
        self.history_pred_view_hunt.append(avg_p_view_hunt)
        self.history_pred_view_carcass.append(avg_p_view_carc)
        self.history_pred_view_breed.append(avg_p_view_breed)
        self.history_pred_breed_energy_threshold.append(avg_p_breed_thr)
        self.history_pred_breed_cost.append(avg_p_breed_cost)
        self.history_pred_breed_distance.append(avg_p_breed_dist)
        self.history_pred_dash_chance.append(avg_p_dash)

        # ── keep history bounded so it doesn't grow forever ───────────
        max_len = 10000
        if len(self.history_grass) > max_len:
            # slice all history arrays to last max_len entries
            self.history_grass = self.history_grass[-max_len:]
            self.history_herb = self.history_herb[-max_len:]
            self.history_pred = self.history_pred[-max_len:]
            self.history_herb_breeding_season = self.history_herb_breeding_season[-max_len:]
            self.history_pred_breeding_season = self.history_pred_breeding_season[-max_len:]
            self.history_herb_energy = self.history_herb_energy[-max_len:]
            self.history_pred_energy = self.history_pred_energy[-max_len:]
            self.history_grass_energy = self.history_grass_energy[-max_len:]
            self.history_carcass_energy = self.history_carcass_energy[-max_len:]

            self.history_herb_metabolism = self.history_herb_metabolism[-max_len:]
            self.history_herb_eat_rate = self.history_herb_eat_rate[-max_len:]
            self.history_herb_hungry_threshold = self.history_herb_hungry_threshold[-max_len:]
            self.history_herb_full_threshold = self.history_herb_full_threshold[-max_len:]
            self.history_herb_view_grass = self.history_herb_view_grass[-max_len:]
            self.history_herb_view_breed = self.history_herb_view_breed[-max_len:]
            self.history_herb_view_danger = self.history_herb_view_danger[-max_len:]
            self.history_herb_breed_energy_threshold = self.history_herb_breed_energy_threshold[-max_len:]
            self.history_herb_breed_cost = self.history_herb_breed_cost[-max_len:]
            self.history_herb_breed_distance = self.history_herb_breed_distance[-max_len:]

            self.history_pred_metabolism = self.history_pred_metabolism[-max_len:]
            self.history_pred_sleep_metabolism = self.history_pred_sleep_metabolism[-max_len:]
            self.history_pred_eat_rate = self.history_pred_eat_rate[-max_len:]
            self.history_pred_hungry_threshold = self.history_pred_hungry_threshold[-max_len:]
            self.history_pred_full_threshold = self.history_pred_full_threshold[-max_len:]
            self.history_pred_view_hunt = self.history_pred_view_hunt[-max_len:]
            self.history_pred_view_carcass = self.history_pred_view_carcass[-max_len:]
            self.history_pred_view_breed = self.history_pred_view_breed[-max_len:]
            self.history_pred_breed_energy_threshold = self.history_pred_breed_energy_threshold[-max_len:]
            self.history_pred_breed_cost = self.history_pred_breed_cost[-max_len:]
            self.history_pred_breed_distance = self.history_pred_breed_distance[-max_len:]
            self.history_pred_dash_chance = self.history_pred_dash_chance[-max_len:]

    def step(self):
        self.step_count += 1
        self.update_breeding_seasons()

        # Grass
        for g in self.grasses:
            g.step()
        self.maybe_spawn_grass()

        # Carcasses
        new_carcasses = []
        for c in self.carcasses:
            if not c.alive:
                continue
            c.step()
            if c.alive and c.energy > 0:
                new_carcasses.append(c)
        self.carcasses = new_carcasses

        # Herbivores
        new_herbs = []
        for h in list(self.herbs):
            if not h.alive:
                continue
            h.step(self)
            if h.alive:
                new_herbs.append(h)
        new_herbs.extend(self._pending_new_herbs)
        self._pending_new_herbs.clear()
        self.herbs = new_herbs

        # Predators
        new_preds = []
        for p in list(self.predators):
            if not p.alive:
                continue
            p.step(self)
            if p.alive:
                new_preds.append(p)
        new_preds.extend(self._pending_new_preds)
        self._pending_new_preds.clear()
        self.predators = new_preds

        # Breeding pairing (after movement)
        self.handle_herb_breeding()
        self.handle_pred_breeding()

        # Log counts for graph
        self.record_history()

# ─────────────────────────────────────────────────────────────────────────────
#  Rendering
# ─────────────────────────────────────────────────────────────────────────────

def draw_sim(screen, sim: Simulation, cfg: Config, font, speed_level, show_controls, show_pred_view, show_herb_view):
    cell = cfg.CELL_SIZE
    screen.fill(cfg.BACKGROUND_COLOR)

    # Grid lines
    for x in range(cfg.GRID_WIDTH):
        pygame.draw.line(
            screen,
            cfg.GRID_COLOR,
            (x * cell, 0),
            (x * cell, cfg.GRID_HEIGHT * cell),
            1,
        )
    for y in range(cfg.GRID_HEIGHT):
        pygame.draw.line(
            screen,
            cfg.GRID_COLOR,
            (0, y * cell),
            (cfg.GRID_WIDTH * cell, y * cell),
            1,
        )

    # Predator homes
    home_cells = {(p.home_x, p.home_y) for p in sim.predators}
    for hx, hy in home_cells:
        rect = pygame.Rect(hx * cell, hy * cell, cell, cell)
        pygame.draw.rect(screen, cfg.PRED_HOME_COLOR, rect)

    # Grass
    for g in sim.grasses:
        rect = pygame.Rect(g.x * cell, g.y * cell, cell, cell)
        # dimmer grass so critters stand out
        intensity = g.energy / cfg.GRASS_MAX_ENERGY
        intensity = clamp(intensity, 0.2, 0.8)
        color = (
            int(cfg.GRASS_COLOR[0] * intensity),
            int(cfg.GRASS_COLOR[1] * intensity),
            int(cfg.GRASS_COLOR[2] * intensity),
        )
        pygame.draw.rect(screen, color, rect)

    # Carcasses
    for c in sim.carcasses:
        rect = pygame.Rect(c.x * cell, c.y * cell, cell, cell)
        intensity = c.energy / cfg.CARCASS_ENERGY_FROM_HERB
        intensity = clamp(intensity, 0.5, 0.95)
        color = (
            int(cfg.CARCASS_COLOR[0] * intensity),
            int(cfg.CARCASS_COLOR[1] * intensity),
            int(cfg.CARCASS_COLOR[2] * intensity),
        )
        pygame.draw.rect(screen, color, rect)

    # Herbivores
    for h in sim.herbs:
        rect = pygame.Rect(h.x * cell + 2, h.y * cell + 2, cell - 4, cell - 4)
        pygame.draw.rect(screen, cfg.HERB_COLOR, rect)

    # Predators
    for p in sim.predators:
        rect = pygame.Rect(p.x * cell + 2, p.y * cell + 2, cell - 4, cell - 4)
        pygame.draw.rect(screen, cfg.PRED_COLOR, rect)


    # Predator View (Circles and lines)
    if show_pred_view:
        for p in sim.predators:
            # Center of predator in pixels
            cx = int(p.x * cell + cell / 2)
            cy = int(p.y * cell + cell / 2)

            # Draw state-based vision circle
            if p.state == Predator.HUNT or p.state == Predator.EAT:
                radius = int(p.view_hunt_range * cell)
                if radius > 0:
                    pygame.draw.circle(screen, cfg.PRED_COLOR, (cx, cy), radius, 1)
            elif p.state == Predator.BREED:
                radius = int(p.view_breed_range * cell)
                if radius > 0:
                    pygame.draw.circle(screen, cfg.PRED_BREED_COLOR, (cx, cy), radius, 1)
            # SLEEP → no circle

            # Draw line from predator back to its home position
            hx = int(p.home_x * cell + cell / 2)
            hy = int(p.home_y * cell + cell / 2)
            pygame.draw.line(screen, cfg.PRED_HOME_COLOR, (cx, cy), (hx, hy), 1)

    # Herbivore View (Circles)
    if show_herb_view:
        for h in sim.herbs:
            if not h.alive:
                continue

            cx = int(h.x * cell + cell / 2)
            cy = int(h.y * cell + cell / 2)

            radius = 0
            color = cfg.HERB_COLOR

            # HUNGRY → grass view
            if h.state == Herbivore.HUNGRY:
                radius = int(h.view_grass_range * cell)

            # BREED → mate view
            elif h.state == Herbivore.BREED:
                # you asked for HERB_VIEW_BREED_RANGE_MAX;
                # using per-critter stat here so you see individual variation
                radius = int(h.view_breed_range * cell)
                color = cfg.HERB_BREED_COLOR

            # WANDER (and RUN) → danger view
            elif h.state == Herbivore.WANDER or h.state == Herbivore.RUN:
                radius = int(h.view_danger_range * cell)

            # other states (e.g. DEAD) → no circle
            if radius > 0:
                pygame.draw.circle(screen, color, (cx, cy), radius, 1)
    
    # UI text overlay
    if show_controls:
        info_lines = [
            "G: graph  P: predator view  C: toggle controls  Left/Right: speed  Down: pause  R: reset  ESC: quit",
            f"Step: {sim.step_count} Speed level: {speed_level}",
        ]
        y = 5
        for line in info_lines:
            surf = font.render(line, True, cfg.UI_TEXT_COLOR)
            screen.blit(surf, (5, y))
            y += surf.get_height() + 2

def draw_graph(screen, sim: Simulation, cfg: Config, font, speed_level, show_controls):
    screen.fill(cfg.GRAPH_BG_COLOR)
    w, h = screen.get_size()
    margin = 40

    # Axes
    pygame.draw.line(screen, cfg.GRAPH_AXIS_COLOR,
                     (margin, h - margin), (w - margin, h - margin), 1)
    pygame.draw.line(screen, cfg.GRAPH_AXIS_COLOR,
                     (margin, margin), (margin, h - margin), 1)

    if len(sim.history_grass) > 1:
        max_pop = max(max(sim.history_grass),max(sim.history_herb) if sim.history_herb else 0,max(sim.history_pred) if sim.history_pred else 0,1,)

        x_span = w - 2 * margin
        y_span = h - 2 * margin
        max_points = int(x_span)  # at most one point per pixel

        def downsample_indices(n: int):
            """Return indices into a history array, downsampled to <= max_points."""
            if n <= max_points:
                return list(range(n))
            step = (n - 1) / (max_points - 1)
            return [int(i * step) for i in range(max_points)]

        def plot_line(data, color):
            """Generic line plot (for grass)."""
            n = len(data)
            if n < 2:
                return

            idxs = downsample_indices(n)
            sub = [data[i] for i in idxs]
            m = len(sub)
            if m < 2:
                return

            points = []
            for i, val in enumerate(sub):
                x = margin + i * (x_span / max(1, m - 1))
                y = (h - margin) - (val / max_pop) * y_span
                points.append((x, y))
            if len(points) >= 2:
                pygame.draw.lines(screen, color, False, points, 2)

        def plot_herb_line():
            """Herb population, colored by herb breeding season."""
            n_vals = len(sim.history_herb)
            n_flags = len(sim.history_herb_breeding_season)
            n = min(n_vals, n_flags)
            if n < 2:
                return

            idxs = downsample_indices(n)
            vals = [sim.history_herb[i] for i in idxs]
            flags = [sim.history_herb_breeding_season[i] for i in idxs]

            m = len(vals)
            if m < 2:
                return

            coords = []
            for i, val in enumerate(vals):
                x = margin + i * (x_span / max(1, m - 1))
                y = (h - margin) - (val / max_pop) * y_span
                coords.append((x, y))

            # Draw segments where the breeding flag is constant
            start = 0
            for i in range(1, m):
                if flags[i] != flags[i - 1]:
                    color = cfg.HERB_BREED_COLOR if flags[start] else cfg.HERB_COLOR
                    if i - start >= 2:
                        pygame.draw.lines(screen, color, False, coords[start:i], 2)
                    start = i

            # Last segment
            color = cfg.HERB_BREED_COLOR if flags[start] else cfg.HERB_COLOR
            if m - start >= 2:
                pygame.draw.lines(screen, color, False, coords[start:m], 2)

        def plot_pred_line():
            """Predator population, colored by pred breeding season."""
            n_vals = len(sim.history_pred)
            n_flags = len(sim.history_pred_breeding_season)
            n = min(n_vals, n_flags)
            if n < 2:
                return

            idxs = downsample_indices(n)
            vals = [sim.history_pred[i] for i in idxs]
            flags = [sim.history_pred_breeding_season[i] for i in idxs]

            m = len(vals)
            if m < 2:
                return

            coords = []
            for i, val in enumerate(vals):
                x = margin + i * (x_span / max(1, m - 1))
                y = (h - margin) - (val / max_pop) * y_span
                coords.append((x, y))

            start = 0
            for i in range(1, m):
                if flags[i] != flags[i - 1]:
                    color = cfg.PRED_BREED_COLOR if flags[start] else cfg.PRED_COLOR
                    if i - start >= 2:
                        pygame.draw.lines(screen, color, False, coords[start:i], 2)
                    start = i

            color = cfg.PRED_BREED_COLOR if flags[start] else cfg.PRED_COLOR
            if m - start >= 2:
                pygame.draw.lines(screen, color, False, coords[start:m], 2)

        # Plot lines (whole run, compressed to width)
        plot_line(sim.history_grass, cfg.GRASS_COLOR)  # plain green
        plot_herb_line()                               # herb: yellow / HERB_BREED_COLOR
        plot_pred_line()                               # pred: red / PRED_BREED_COLOR

        # Legend + live counts
        label_grass = font.render("Grass:", True, cfg.GRASS_COLOR)
        label_herb = font.render("Herb:", True, cfg.HERB_COLOR)
        label_pred = font.render("Pred:", True, cfg.PRED_COLOR)

        count_grass = font.render(str(len(sim.grasses)), True, cfg.GRASS_COLOR)
        count_herb = font.render(str(len(sim.herbs)), True, cfg.HERB_COLOR)
        count_pred = font.render(str(len(sim.predators)), True, cfg.PRED_COLOR)

        x0 = margin + 10
        y0 = margin

        screen.blit(label_grass, (x0, y0))
        screen.blit(count_grass, (x0 + 70, y0))

        screen.blit(label_herb, (x0, y0 + 20))
        screen.blit(count_herb, (x0 + 70, y0 + 20))

        screen.blit(label_pred, (x0, y0 + 40))
        screen.blit(count_pred, (x0 + 70, y0 + 40))

    # Controls/info text (toggled with C)
    if show_controls:
        info_lines = [
            f"Step: {sim.step_count}",
            f"Speed level: {speed_level}  (Left/Right to change, Down=0)",
            "G: back to map  S: critter stats  C: toggle controls  R: reset  ESC: quit",
            "Breeding seasons: colored segments on Herb/Pred lines.",
        ]
        y = 5
        for line in info_lines:
            surf = font.render(line, True, cfg.UI_TEXT_COLOR)
            screen.blit(surf, (5, y))
            y += surf.get_height() + 2

def draw_stats(screen, sim: Simulation, cfg: Config, font, speed_level, show_controls, scroll_offset):
    screen.fill(cfg.BACKGROUND_COLOR)
    w, h = screen.get_size()
    margin_x = 40

    # Start drawing shifted by scroll_offset (bigger offset = content moves up)
    y = 10 - scroll_offset

    def blit_line(text, y_pos, color=cfg.UI_TEXT_COLOR, x_pos=margin_x):
        surf = font.render(text, True, color)
        screen.blit(surf, (x_pos, y_pos))
        return y_pos + surf.get_height() + 4

    # Helper: tiny horizontal graph
    def draw_mini_graph(label, history, color, y_pos):
        """Draw a very short but wide graph for a single stat history."""
        if not history or len(history) < 2:
            return y_pos  # nothing to plot yet

        # Label
        surf = font.render(label, True, color)
        screen.blit(surf, (margin_x, y_pos))
        y_pos += surf.get_height() + 2

        graph_height = 32 * 3  # 84px tall instead of 28
        x0 = margin_x
        x1 = w - margin_x
        width = x1 - x0

        # Border rectangle
        rect = pygame.Rect(x0, y_pos, width, graph_height)
        pygame.draw.rect(screen, cfg.GRAPH_AXIS_COLOR, rect, 1)

        data = history
        n = len(data)
        max_points = width  # max points we’ll draw (≈ one per pixel)

        if n <= max_points:
            # Short history: draw everything 1:1
            sub = data
        else:
            # Long history: downsample the entire history into max_points slots
            step = (n - 1) / (max_points - 1)
            sub = [data[int(i * step)] for i in range(max_points)]

        m = len(sub)
        if m < 2:
            return y_pos + graph_height + 8

        # Compute min/max over the visible subset
        min_val = min(sub)
        max_val = max(sub)
        if max_val == min_val:
            max_val = min_val + 1.0  # avoid div/0, flat line in middle

        # Build polyline
        points = []
        for i, val in enumerate(sub):
            x = x0 + i * (width - 1) / max(1, m - 1)
            norm = (val - min_val) / (max_val - min_val)
            y_line = y_pos + graph_height - norm * graph_height
            points.append((x, y_line))
        if len(points) >= 2:
            pygame.draw.lines(screen, color, False, points, 2)

        # ── draw min / max labels on the right side ─────────────────
        min_text = f"min {min_val:.2f}"
        max_text = f"max {max_val:.2f}"

        min_surf = font.render(min_text, True, cfg.UI_TEXT_COLOR)
        max_surf = font.render(max_text, True, cfg.UI_TEXT_COLOR)

        # Align both to the right edge of the graph box
        label_x = x1 - max(min_surf.get_width(), max_surf.get_width()) - 4
        max_y = y_pos + 2
        min_y = y_pos + graph_height - min_surf.get_height() - 2

        screen.blit(max_surf, (label_x, max_y))
        screen.blit(min_surf, (label_x, min_y))

        return y_pos + graph_height + 12

    def draw_mini_graph_dual(label, history_a, color_a, history_b, color_b, y_pos):
        """Draw a mini graph with two history lines (e.g., herb + pred)."""
        # If both histories are too short, nothing to show
        valid_a = history_a and len(history_a) >= 2
        valid_b = history_b and len(history_b) >= 2
        if not (valid_a or valid_b):
            return y_pos

        # Label (neutral color; line colors carry the meaning)
        surf = font.render(label, True, cfg.UI_TEXT_COLOR)
        screen.blit(surf, (margin_x, y_pos))
        y_pos += surf.get_height() + 2

        graph_height = 32 * 3
        x0 = margin_x
        x1 = w - margin_x
        width = x1 - x0

        rect = pygame.Rect(x0, y_pos, width, graph_height)
        pygame.draw.rect(screen, cfg.GRAPH_AXIS_COLOR, rect, 1)

        # Histories are recorded every tick together, so lengths should match,
        # but we guard anyway.
        n = max(len(history_a) if history_a else 0,
                len(history_b) if history_b else 0)
        if n < 2:
            return y_pos + graph_height + 8

        max_points = width
        if n <= max_points:
            idxs = list(range(n))
        else:
            step = (n - 1) / (max_points - 1)
            idxs = [int(i * step) for i in range(max_points)]

        subs_a = [history_a[i] for i in idxs] if history_a else []
        subs_b = [history_b[i] for i in idxs] if history_b else []

        combined = []
        if subs_a:
            combined.extend(subs_a)
        if subs_b:
            combined.extend(subs_b)
        if not combined:
            return y_pos + graph_height + 8

        min_val = min(combined)
        max_val = max(combined)
        if max_val == min_val:
            max_val = min_val + 1.0

        def build_points(sub):
            pts = []
            m = len(sub)
            if m < 2:
                return pts
            for j, val in enumerate(sub):
                x = x0 + j * (width - 1) / max(1, m - 1)
                norm = (val - min_val) / (max_val - min_val)
                y_line = y_pos + graph_height - norm * graph_height
                pts.append((x, y_line))
            return pts

        pts_a = build_points(subs_a)
        pts_b = build_points(subs_b)

        if len(pts_a) >= 2:
            pygame.draw.lines(screen, color_a, False, pts_a, 2)
        if len(pts_b) >= 2:
            pygame.draw.lines(screen, color_b, False, pts_b, 2)

        # Shared min/max labels on the right
        min_text = f"min {min_val:.2f}"
        max_text = f"max {max_val:.2f}"
        min_surf = font.render(min_text, True, cfg.UI_TEXT_COLOR)
        max_surf = font.render(max_text, True, cfg.UI_TEXT_COLOR)

        label_x = x1 - max(min_surf.get_width(), max_surf.get_width()) - 4
        max_y = y_pos + 2
        min_y = y_pos + graph_height - min_surf.get_height() - 2
        screen.blit(max_surf, (label_x, max_y))
        screen.blit(min_surf, (label_x, min_y))

        return y_pos + graph_height + 12


    # Optional top info / controls text
    if show_controls:
        info_lines = [
            f"Step: {sim.step_count}",
            f"Speed level: {speed_level} (Left/Right to change, Down=0)",
            "S: back to map  G: graph  C: toggle controls  R: reset  ESC: quit",
            "Stats view: shows current averages and mini-graphs for each stat.",
        ]
        for line in info_lines:
            y = blit_line(line, y)
        y += 10  # extra spacing before stats

    # ── Herbivore stats ──────────────────────────────────────────────
    y = blit_line("Herbivores", y, cfg.HERB_COLOR)
    num_herb = len(sim.herbs)
    if num_herb == 0:
        y = blit_line("  None alive.", y)
    else:
        total_e = sum(h.energy for h in sim.herbs)
        min_e = min(h.energy for h in sim.herbs)
        max_e = max(h.energy for h in sim.herbs)
        avg_e = total_e / num_herb if num_herb > 0 else 0.0

        y = blit_line(f"  Count: {num_herb}", y)
        y = blit_line(f"  Energy: avg={avg_e:.1f}, min={min_e:.1f}, max={max_e:.1f}", y)

        # States (what you already had)
        y = blit_line("  States:", y)
        herb_states = [
            Herbivore.HUNGRY,
            Herbivore.WANDER,
            Herbivore.RUN,
            Herbivore.BREED,
        ]
        for state in herb_states:
            count = sum(1 for h in sim.herbs if h.state == state)
            y = blit_line(f"    {state}: {count}", y)

        # Current averages of per-critter stats (not history, just now)
        n = num_herb
        avg_h_metab = sum(h.metabolism for h in sim.herbs) / n
        avg_h_eat = sum(h.eat_rate for h in sim.herbs) / n
        avg_h_hungry = sum(h.hungry_threshold for h in sim.herbs) / n
        avg_h_full = sum(h.full_threshold for h in sim.herbs) / n
        avg_h_view_grass = sum(h.view_grass_range for h in sim.herbs) / n
        avg_h_view_breed = sum(h.view_breed_range for h in sim.herbs) / n
        avg_h_view_danger = sum(h.view_danger_range for h in sim.herbs) / n
        avg_h_breed_thr = sum(h.breed_energy_threshold for h in sim.herbs) / n
        avg_h_breed_cost = sum(h.breed_cost for h in sim.herbs) / n
        avg_h_breed_dist = sum(h.breed_distance for h in sim.herbs) / n

        y = blit_line("  Current average stats:", y)
        y = blit_line(
            f"    metab={avg_h_metab:.3f}, eat={avg_h_eat:.2f}, "
            f"hungry_thr={avg_h_hungry:.1f}, full_thr={avg_h_full:.1f}",
            y,
        )
        y = blit_line(
            f"    view_grass={avg_h_view_grass:.1f}, "
            f"view_breed={avg_h_view_breed:.1f}, "
            f"view_danger={avg_h_view_danger:.1f}",
            y,
        )
        y = blit_line(
            f"    breed_thr={avg_h_breed_thr:.1f}, "
            f"breed_cost={avg_h_breed_cost:.1f}, "
            f"breed_dist={avg_h_breed_dist:.1f}",
            y,
        )

    y += 6

    # Herbivore mini-graphs (history)
    y = blit_line("Herbivore stat history:", y, cfg.HERB_COLOR)
    try:
        y = draw_mini_graph("metabolism", sim.history_herb_metabolism, cfg.HERB_COLOR, y)
        y = draw_mini_graph("eat_rate", sim.history_herb_eat_rate, cfg.HERB_COLOR, y)
        y = draw_mini_graph("hungry_threshold", sim.history_herb_hungry_threshold, cfg.HERB_COLOR, y)
        y = draw_mini_graph("full_threshold", sim.history_herb_full_threshold, cfg.HERB_COLOR, y)
        y = draw_mini_graph("view_grass", sim.history_herb_view_grass, cfg.HERB_COLOR, y)
        y = draw_mini_graph("view_breed", sim.history_herb_view_breed, cfg.HERB_COLOR, y)
        y = draw_mini_graph("view_danger", sim.history_herb_view_danger, cfg.HERB_COLOR, y)
        y = draw_mini_graph("breed_energy_threshold", sim.history_herb_breed_energy_threshold, cfg.HERB_COLOR, y)
        y = draw_mini_graph("breed_cost", sim.history_herb_breed_cost, cfg.HERB_COLOR, y)
    except AttributeError:
        # If you haven't wired some history arrays yet, just skip them.
        pass

    y += 10

    # ── Predator stats ───────────────────────────────────────────────
    y = blit_line("Predators", y, cfg.PRED_COLOR)
    num_pred = len(sim.predators)
    if num_pred == 0:
        y = blit_line("  None alive.", y)
    else:
        total_e = sum(p.energy for p in sim.predators)
        min_e = min(p.energy for p in sim.predators)
        max_e = max(p.energy for p in sim.predators)
        avg_e = total_e / num_pred if num_pred > 0 else 0.0

        y = blit_line(f"  Count: {num_pred}", y)
        y = blit_line(f"  Energy: avg={avg_e:.1f}, min={min_e:.1f}, max={max_e:.1f}", y)

        y = blit_line("  States:", y)
        pred_states = [
            Predator.HUNT,
            Predator.EAT,
            Predator.SLEEP,
            Predator.BREED,
        ]
        for state in pred_states:
            count = sum(1 for p in sim.predators if p.state == state)
            y = blit_line(f"    {state}: {count}", y)

        # Current averages of per-critter stats
        n = num_pred
        avg_p_metab = sum(p.metabolism for p in sim.predators) / n
        avg_p_sleep_metab = sum(p.sleep_metabolism for p in sim.predators) / n
        avg_p_eat = sum(p.eat_rate for p in sim.predators) / n
        avg_p_dash = sum(p.dash_chance for p in sim.predators) / n
        avg_p_hungry = sum(p.hungry_threshold for p in sim.predators) / n
        avg_p_full = sum(p.full_threshold for p in sim.predators) / n
        avg_p_view_hunt = sum(p.view_hunt_range for p in sim.predators) / n
        avg_p_view_carc = sum(p.view_carcass_range for p in sim.predators) / n
        avg_p_view_breed = sum(p.view_breed_range for p in sim.predators) / n
        avg_p_breed_thr = sum(p.breed_energy_threshold for p in sim.predators) / n
        avg_p_breed_cost = sum(p.breed_cost for p in sim.predators) / n
        avg_p_breed_dist = sum(p.breed_distance for p in sim.predators) / n

        y = blit_line("  Current average stats:", y)
        y = blit_line(
            f"    Metab={avg_p_metab:.3f}, Sleep Metab={avg_p_sleep_metab:.3f}, "
            f"Eat Speed={avg_p_eat:.2f}",
            y,
        )
        y = blit_line(
            f"    Hungry_thr={avg_p_hungry:.1f}, Full_thr={avg_p_full:.1f}, Dash_Chance={avg_p_dash:.1f}",
            y,
        )
        y = blit_line(
            f"    View_hunt={avg_p_view_hunt:.1f}, "
            f"View_carc={avg_p_view_carc:.1f}, "
            f"View_breed={avg_p_view_breed:.1f}",
            y,
        )
        y = blit_line(
            f"    Breed_thr={avg_p_breed_thr:.1f}, "
            f"Breed_cost={avg_p_breed_cost:.1f}, "
            f"Breed_dist={avg_p_breed_dist:.1f}",
            y,
        )

    y += 6

    # Predator mini-graphs (history)
    y = blit_line("Predator stat history:", y, cfg.PRED_COLOR)
    try:
        y = draw_mini_graph("metabolism", sim.history_pred_metabolism, cfg.PRED_COLOR, y)
        y = draw_mini_graph("sleep_metabolism", sim.history_pred_sleep_metabolism, cfg.PRED_COLOR, y)
        y = draw_mini_graph("eat_rate", sim.history_pred_eat_rate, cfg.PRED_COLOR, y)
        y = draw_mini_graph("hungry_threshold", sim.history_pred_hungry_threshold, cfg.PRED_COLOR, y)
        y = draw_mini_graph("full_threshold", sim.history_pred_full_threshold, cfg.PRED_COLOR, y)
        y = draw_mini_graph("view_hunt", sim.history_pred_view_hunt, cfg.PRED_COLOR, y)
        y = draw_mini_graph("view_carcass", sim.history_pred_view_carcass, cfg.PRED_COLOR, y)
        y = draw_mini_graph("view_breed", sim.history_pred_view_breed, cfg.PRED_COLOR, y)
        y = draw_mini_graph("breed_energy_threshold", sim.history_pred_breed_energy_threshold, cfg.PRED_COLOR, y)
        y = draw_mini_graph("breed_cost", sim.history_pred_breed_cost, cfg.PRED_COLOR, y)
        y = draw_mini_graph("dash_chance", sim.history_pred_dash_chance, cfg.PRED_COLOR, y)
    except AttributeError:
        pass

    y += 10
    # ── Shared/Stacked Graphs ────────────────────
    y = blit_line("Shared Herb/Pred stat history:", y)
    try:
        y = draw_mini_graph_dual("metabolism",
                                 sim.history_herb_metabolism,          cfg.HERB_COLOR,
                                 sim.history_pred_metabolism,          cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("eat_rate",
                                 sim.history_herb_eat_rate,            cfg.HERB_COLOR,
                                 sim.history_pred_eat_rate,            cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("hungry_threshold",
                                 sim.history_herb_hungry_threshold,    cfg.HERB_COLOR,
                                 sim.history_pred_hungry_threshold,    cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("full_threshold",
                                 sim.history_herb_full_threshold,      cfg.HERB_COLOR,
                                 sim.history_pred_full_threshold,      cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("view_breed",
                                 sim.history_herb_view_breed,          cfg.HERB_COLOR,
                                 sim.history_pred_view_breed,          cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("breed_energy_threshold",
                                 sim.history_herb_breed_energy_threshold, cfg.HERB_COLOR,
                                 sim.history_pred_breed_energy_threshold, cfg.PRED_COLOR, y)
        y = draw_mini_graph_dual("breed_cost",
                                 sim.history_herb_breed_cost,          cfg.HERB_COLOR,
                                 sim.history_pred_breed_cost,          cfg.PRED_COLOR, y)
    except AttributeError:
        pass

    y += 10

    # ── World resource stats (optional but handy) ────────────────────
    y = blit_line("World Stats", y, cfg.UI_TEXT_COLOR)
    num_grass = len(sim.grasses)
    if num_grass > 0:
        total_g = sum(g.energy for g in sim.grasses)
        avg_g = total_g / num_grass
        y = blit_line(f"  Grass tiles: {num_grass}", y)
        y = blit_line(f"  Grass energy avg={avg_g:.1f}", y)
    else:
        y = blit_line("  Grass tiles: 0", y)

    alive_carcasses = [c for c in sim.carcasses if c.alive and c.energy > 0]
    num_carc = len(alive_carcasses)
    if num_carc > 0:
        total_c = sum(c.energy for c in alive_carcasses)
        avg_c = total_c / num_carc
        y = blit_line(f"  Carcasses: {num_carc}", y)
        y = blit_line(f"  Carcass energy avg={avg_c:.1f}", y)
    else:
        y = blit_line("  Carcasses: 0", y)

    if len(sim.history_herb_energy) > 1:
        graph_height = 140
        graph_margin_x = margin_x
        graph_width = w - 2 * graph_margin_x
        graph_left = graph_margin_x

        # put the graph at the current content y, so it scrolls with the page
        graph_top = y

        graph_rect = pygame.Rect(graph_left, graph_top, graph_width, graph_height)

        # background + border
        pygame.draw.rect(screen, cfg.GRAPH_BG_COLOR, graph_rect)
        pygame.draw.rect(screen, cfg.GRAPH_AXIS_COLOR, graph_rect, 1)

        # collect series: (label, history, color)
        series = [
            ("Herb",   sim.history_herb_energy,     cfg.HERB_COLOR),
            ("Pred",   sim.history_pred_energy,     cfg.PRED_COLOR),
            ("Grass",  sim.history_grass_energy,    cfg.GRASS_COLOR),
            ("Carcass", sim.history_carcass_energy, cfg.CARCASS_COLOR),
        ]

        # global max for y scaling
        max_val = 0.0
        for _, hist, _ in series:
            if hist:
                v = max(hist)
                if v > max_val:
                    max_val = v
        if max_val <= 0:
            max_val = 1.0  # avoid divide by zero

        # time axis based on herb history length (all histories advance together)
        n = len(sim.history_herb_energy)
        if n > 1:
            max_points = max(2, graph_width)
            if n <= max_points:
                idxs = list(range(n))
            else:
                step = (n - 1) / (max_points - 1)
                idxs = [int(i * step) for i in range(max_points)]

            num_idx = len(idxs)
            usable_height = graph_height - 20  # leave a bit of padding at top/bottom

            # draw each series as a line
            for label, hist, color in series:
                if not hist:
                    continue
                pts = []
                for j, idx in enumerate(idxs):
                    val = hist[idx]
                    x = graph_left + int(j * (graph_width - 1) / max(1, num_idx - 1))
                    y_norm = val / max_val
                    y_pix = graph_rect.bottom - 10 - int(y_norm * usable_height)
                    pts.append((x, y_pix))
                if len(pts) >= 2:
                    pygame.draw.lines(screen, color, False, pts, 2)

            # simple legend in the top-left of the graph
            legend_x = graph_left + 6
            legend_y = graph_top + 4
            for label, _, color in series:
                text_surf = font.render(label[0], True, color)  # H, P, G, C
                screen.blit(text_surf, (legend_x, legend_y))
                legend_y += text_surf.get_height() + 2

    
# ─────────────────────────────────────────────────────────────────────────────
#  Main loop
# ─────────────────────────────────────────────────────────────────────────────

def main():
    cfg = Config()
    pygame.init()
    pygame.display.set_caption("2D Critter Ecosystem v2")
    screen_width = cfg.GRID_WIDTH * cfg.CELL_SIZE
    screen_height = cfg.GRID_HEIGHT * cfg.CELL_SIZE
    screen = pygame.display.set_mode((screen_width, screen_height))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 16)

    sim = Simulation(cfg)

    # speed_level: 0 = paused, 1 = 3 ticks/sec, 2 = 6 ticks/sec, ...
    speed_level = 1
    tick_accumulator = 0.0
    stats_scroll = 0 
    show_graph = False
    show_stats = False
    show_controls = True
    show_pred_view = False
    show_herb_view = False

    running = True
    while running:
        dt = clock.tick(60) / 1000.0  # seconds since last frame

        # Input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            elif event.type == pygame.MOUSEWHEEL:
                # Scroll stats page with mouse wheel
                if show_stats:
                    # event.y: +1 = wheel up, -1 = wheel down
                    stats_scroll -= event.y * 40  # 40 px per notch
                    if stats_scroll < 0:
                        stats_scroll = 0

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    sim.reset()
                    tick_accumulator = 0.0
                elif event.key == pygame.K_LEFT:
                    speed_level = max(cfg.SPEED_MIN, speed_level - 1)
                elif event.key == pygame.K_RIGHT:
                    speed_level = max(cfg.SPEED_MIN,
                                      min(cfg.SPEED_MAX, speed_level + 1))
                elif event.key == pygame.K_DOWN:
                    speed_level = 0
                elif event.key == pygame.K_g:
                    show_graph = not show_graph
                    if show_graph:
                        show_stats = False

                elif event.key == pygame.K_s:
                    show_stats = not show_stats
                    if show_stats:
                        show_graph = False
                        stats_scroll = 0  # reset scroll when opening stats
                elif event.key == pygame.K_h:
                    show_herb_view = not show_herb_view

                # Optional: PageUp/PageDown also scroll the stats screen
                elif event.key == pygame.K_PAGEUP and show_stats:
                    stats_scroll = max(0, stats_scroll - 80)
                elif event.key == pygame.K_PAGEDOWN and show_stats:
                    stats_scroll += 80
                elif event.key == pygame.K_p:
                    show_pred_view = not show_pred_view
                elif event.key == pygame.K_c:
                    show_controls = not show_controls

        # Simulation timing: speed_level * SPEED_BASE_TICKS ticks/sec
        if speed_level > 0:
            ticks_per_second = cfg.SPEED_BASE_TICKS * speed_level
            tick_interval = 1.0 / ticks_per_second
            tick_accumulator += dt
            while tick_accumulator >= tick_interval:
                sim.step()
                tick_accumulator -= tick_interval

        # Draw frame
        if show_stats:
            draw_stats(screen, sim, cfg, font, speed_level, show_controls, stats_scroll)
        elif show_graph:
            draw_graph(screen, sim, cfg, font, speed_level, show_controls)
        else:
            draw_sim(screen, sim, cfg, font, speed_level, show_controls, show_pred_view, show_herb_view)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
