import pygame
import random
import math
import sys

# ----------------------
# World / Camera / Rendering
# ----------------------

# World size in tiles (logical grid the food + critters live in)
WORLD_W = 300
WORLD_H = 300

# Base tile pixel size at zoom = 1.0
TILE_BASE_SIZE = 10

# Target render FPS (drawing only; sim tick rate is separate / variable)
TARGET_FPS = 80

# Window size in pixels
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800

# Background color for empty space
BG_COLOR = (10, 10, 15)

# Min / max zoom levels (how far you can zoom out/in)
MIN_ZOOM = 0.1
MAX_ZOOM = 4.0


# ----------------------
# Food / Geyser System
# ----------------------

# How many random geysers to spawn when the world is created or reset
DEFAULT_START_GEYSERS = 1

# Default geyser radius in tiles (used when creating a new geyser)
DEFAULT_GEYSER_RADIUS = 75

# How many food units each source in a geyser drops per sim tick
DEFAULT_SPAWN_PER_STEP = 1

# Default number of internal "sources" per geyser
DEFAULT_SOURCES_PER_GEYSER = 3

# Min / max number of sources allowed on a single geyser
MIN_SOURCES = 3
MAX_SOURCES = 75

# How close your click (in tile distance) must be to select a geyser
PICK_RADIUS_TILES = 2.0

# Minimum / maximum allowed geyser radius in tiles
MIN_GEYSER_RADIUS = 50
MAX_GEYSER_RADIUS = 200

# Hard cap on "spawn_per_source" so you can't crank it to infinity
MAX_SPAWN_PER_SOURCE = 10


# ----------------------
# Overlays / UI / Context menu
# ----------------------

# Overlay modes for visualizing food + geysers
OVERLAY_NONE = 1    # nothing drawn
OVERLAY_FOOD = 2    # just food heatmap
OVERLAY_ALL  = 3    # food heatmap + geysers + sources

# Right-click context menu layout
MENU_BUTTON_WIDTH = 180
MENU_BUTTON_HEIGHT = 24
MENU_BUTTON_MARGIN = 4
MENU_OPTIONS = [
    "Create Grass Geyser",
    "Create Insect Geyser",
    "Spawn Carcass Patch",
    "Spawn Critters...",
]


# ----------------------
# DNA / Trait Labels
# ----------------------
# Order matters: this matches how we store & edit DNA triplets in the UI.
DNA_NAMES = [
    "Vision", "Smell", "Agility",
    "Size", "Strength", "Smart",
    "Meat", "Grass", "Insects",
]


# ----------------------
# Critter Stat Scales (global caps / interpretation)
# ----------------------
# These are "world units" used when we convert 0..1 stats into something concrete.

# Max tiles of vision radius when Vision = 1.0
CRITTER_MAX_VISION = 100

# Max tiles of smell radius when Smell = 1.0
CRITTER_MAX_SMELL = 100

# Max energy pool when EnergyCap = 1.0
CRITTER_MAX_ENERGY = 100

# Max might scale (currently used as a relative scale; 1.0 => "strongest")
CRITTER_MAX_MIGHT = 100

# Max metabolism scale (0..1 from stats; this is a notional cap if you want to display it)
CRITTER_MAX_METABOLISM = 100

# Max stealth scale (again mostly for interpretation; we keep stealth 0..1)
CRITTER_MAX_STEALTH = 100

# Max possible lifespan *in ticks* if Lifespan stat were 1.0
CRITTER_MAX_LIFESPAN = 15000

# Max "intended" babies per lifetime (used conceptually / for UI; actual births capped below)
CRITTER_MAX_BABIES = 4

# Hard cap for age in ticks when lifespan stat = 1.0
# A critter's actual max_age = CRITTER_MAX_AGE * LifespanStat
CRITTER_MAX_AGE = 5000


# ----------------------
# Breeding / Evolution
# ----------------------

# Base breeding cooldown in ticks.
# The critter's size & metabolism modify this to produce its personal breed_interval.
CRITTER_BREED_BASE_COOLDOWN = 100

# Minimum fraction of current energy (0..1) required before the critter will try to breed
CRITTER_BREED_ENERGY_THRESHOLD = 0.6  # 60%

# DNA mutation strength when creating offspring.
# 0.15 means each mutated gene can shift up to ±15% of its current value,
# while the 3-gene group still stays normalized.
CRITTER_MUTATION_STRENGTH = 0.15

# Safety cap on how many babies can be produced in a single breeding event
CRITTER_MAX_BABIES_PER_EVENT = 4


# ----------------------
# Food / Energy System
# ----------------------

# Base minimum food "chunk" used when deciding if a tile has enough food to be worth it.
# The critter's size + smell stat reduces this threshold (better sense => can use smaller patches).
MIN_FOOD = 10

# Base fraction of max energy lost per tick by metabolism.
# Actual loss per tick = CRITTER_BASE_ENERGY_LOSS * energy_max * (functions of Metabolism),
# plus extra if they actually move.
CRITTER_BASE_ENERGY_LOSS = 0.001

# How many units of "energy" 1 unit of food gives, before diet efficiency (meat/grass/insect) is applied.
CRITTER_ENERGY_PER_FOOD_UNIT = 1

# Max number of food units a critter can bite from a tile per tick
CRITTER_EAT_UNITS_PER_TICK = 20

# Minimum meat-DNA ratio required before a critter will even *attempt* hunting.
# If meat DNA < this, the critter is treated as non-predatory and will ignore prey.
CRITTER_HUNT_MEAT_THRESHOLD = 0.33

# ======================
# Helpers
# ======================

def clamp(value, lo, hi):
    return lo if value < lo else hi if value > hi else value


def clamp_camera(cam_x, cam_y, world, tile_size, screen_w, screen_h):
    """Keep camera inside world bounds."""
    if tile_size <= 0:
        return 0.0, 0.0

    visible_tiles_x = screen_w / tile_size
    visible_tiles_y = screen_h / tile_size

    max_cam_x = max(0.0, world.w - visible_tiles_x)
    max_cam_y = max(0.0, world.h - visible_tiles_y)

    cam_x = clamp(cam_x, 0.0, max_cam_x)
    cam_y = clamp(cam_y, 0.0, max_cam_y)
    return cam_x, cam_y


def screen_to_world(mx, my, cam_x, cam_y, tile_size):
    """Convert screen pixel coords to world tile coords (float)."""
    wx = cam_x + mx / tile_size
    wy = cam_y + my / tile_size
    return wx, wy


# ==== DNA helpers (from DNAtester, adapted) =====================

def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))

def normalize3(a, b, c):
    total = a + b + c
    if total <= 1e-6:
        return 1 / 3, 1 / 3, 1 / 3
    return a / total, b / total, c / total

def adjust_group_even(dna_vals, group_start, idx_in_group, target):
    """
    Adjust one value in a DNA group toward `target` and push the other two
    in the opposite direction, splitting the change evenly, while:
    - keeping each value in [0, 1]
    - keeping the group sum = 1

    dna_vals: list of length 9
    group_start: 0, 3, or 6
    idx_in_group: 0, 1, or 2
    target: desired new value in [0,1] for that index
    """
    i = group_start + idx_in_group
    a = dna_vals[group_start]
    b = dna_vals[group_start + 1]
    c = dna_vals[group_start + 2]
    group = [a, b, c]

    old = group[idx_in_group]
    target = clamp01(target)
    delta = target - old
    if abs(delta) < 1e-6:
        return

    others = [0, 1, 2]
    others.remove(idx_in_group)
    j, k = others[0], others[1]

    if delta > 0:
        # increasing this slider
        max_delta = group[j] + group[k]
        if delta > max_delta:
            delta = max_delta
            target = old + delta

        remaining = delta

        # first pass: subtract delta/2 from each
        for idx_other in (j, k):
            if remaining <= 1e-6:
                break
            share_target = delta / 2.0
            avail = group[idx_other]
            take = min(share_target, avail, remaining)
            group[idx_other] -= take
            remaining -= take

        # second pass
        for idx_other in (j, k):
            if remaining <= 1e-6:
                break
            avail = group[idx_other]
            take = min(avail, remaining)
            group[idx_other] -= take
            remaining -= take

        group[idx_in_group] = old + (delta - remaining)

    else:  # delta < 0
        freed = -delta
        capacity = (1.0 - group[j]) + (1.0 - group[k])
        if freed > capacity:
            freed = capacity
            delta = -freed
            target = old + delta

        remaining = freed

        # first pass: add freed/2 to each
        for idx_other in (j, k):
            if remaining <= 1e-6:
                break
            share_target = freed / 2.0
            room = 1.0 - group[idx_other]
            give = min(share_target, room, remaining)
            group[idx_other] += give
            remaining -= give

        # second pass
        for idx_other in (j, k):
            if remaining <= 1e-6:
                break
            room = 1.0 - group[idx_other]
            give = min(room, remaining)
            group[idx_other] += give
            remaining -= give

        group[idx_in_group] = old + delta

    # clamp + renormalize
    g0, g1, g2 = [clamp01(x) for x in group]
    g0, g1, g2 = normalize3(g0, g1, g2)

    dna_vals[group_start] = g0
    dna_vals[group_start + 1] = g1
    dna_vals[group_start + 2] = g2

def mutate_group_triplet(dna_vals, group_start, mutation_strength):
    """
    Apply a small mutation to ONE gene in a 3-gene group,
    and redistribute the difference to the other two so that:
      - all three stay in [0,1]
      - the group sum stays = 1

    dna_vals: list of length 9
    group_start: 0, 3, or 6
    """
    idx_in_group = random.randint(0, 2)
    i = group_start + idx_in_group
    old = dna_vals[i]

    # random target within +/- mutation_strength of old
    delta = random.uniform(-mutation_strength, mutation_strength)
    target = clamp01(old + delta)

    # this call pushes the other two the opposite way and keeps the group sum = 1
    adjust_group_even(dna_vals, group_start, idx_in_group, target)


def mutate_dna_groups(base_dna, mutation_strength):
    """
    Take a DNA dict (vision/smell/agility, size/strength/smart, meat/grass/insects)
    and return a *new* dict with small group-wise mutations applied.

    Each group gets one 'pivot' gene nudged up or down,
    and the other two compensate, so the total per group stays = 1.
    """
    vals = [
        base_dna["vision"],  base_dna["smell"],   base_dna["agility"],
        base_dna["size"],    base_dna["strength"],base_dna["smart"],
        base_dna["meat"],    base_dna["grass"],   base_dna["insects"],
    ]

    # mutate each 3-gene block separately
    mutate_group_triplet(vals, 0, mutation_strength)  # Vision / Smell / Agility
    mutate_group_triplet(vals, 3, mutation_strength)  # Size / Strength / Smart
    mutate_group_triplet(vals, 6, mutation_strength)  # Meat / Grass / Insects

    # rebuild dict from the mutated array
    return {
        "vision":  vals[0],
        "smell":   vals[1],
        "agility": vals[2],
        "size":    vals[3],
        "strength":vals[4],
        "smart":   vals[5],
        "meat":    vals[6],
        "grass":   vals[7],
        "insects": vals[8],
    }

def compute_stats(dna):
    """
    dna: dict with keys (all 0..1, groups sum to 1):
      "vision","smell","agility",
      "size","strength","smart",
      "meat","grass","insects"

    Returns stats in [0,1], same formulas as DNAtester.
    """
    visionF, smellF, agilityF = normalize3(
        dna["vision"], dna["smell"], dna["agility"]
    )
    sizeF, strengthF, smartF = normalize3(
        dna["size"], dna["strength"], dna["smart"]
    )
    meatF, grassF, insectF = normalize3(
        dna["meat"], dna["grass"], dna["insects"]
    )

    # Perception
    vision = clamp01(0.7 * visionF + 0.3 * smartF)
    smell = clamp01(0.9 * smellF + 0.1 * smartF)

    # Movement & body
    speed = clamp01(0.85 * agilityF + 0.15 * (1.0 - sizeF))
    energy_cap = clamp01(sizeF)
    might = clamp01(0.6 * strengthF + 0.25 * sizeF + 0.15 * agilityF)

    # Metabolism & stealth
    metabolism = clamp01((sizeF + agilityF + smartF) / 3.0)
    stealth = clamp01(
        0.3 * agilityF + 0.2 * smartF + 0.5 * (1.0 - sizeF)
    )

    # Lifespan & babies
    lifespan = clamp01(
        0.4 * sizeF + 0.35 * (1.0 - metabolism) + 0.25 * (1.0 - agilityF)
    )
    babies = clamp01(
        0.5 * metabolism + 0.4 * (1.0 - sizeF) + 0.1 * agilityF
    )

    # Diet
    grass_eff = clamp01(grassF)
    meat_eff = clamp01(meatF)
    insect_eff = clamp01(insectF)

    return {
        "Vision": vision,
        "Smell": smell,
        "Speed": speed,
        "EnergyCap": energy_cap,
        "Might": might,
        "Metabolism": metabolism,
        "Stealth": stealth,
        "Lifespan": lifespan,
        "Babies": babies,
        "GrassEff": grass_eff,
        "MeatEff": meat_eff,
        "InsectEff": insect_eff,
        "visionF": visionF, "smellF": smellF, "agilityF": agilityF,
        "sizeF": sizeF, "strengthF": strengthF, "smartF": smartF,
        "meatF": meatF, "grassF": grassF, "insectF": insectF,
    }


# ======================
# Food Geyser
# ======================

def pick_sources_for_radius(radius):
    """Return a random num_sources loosely based on radius size."""
    # Normalize radius into 0..1
    r_norm = (radius - MIN_GEYSER_RADIUS) / (MAX_GEYSER_RADIUS - MIN_GEYSER_RADIUS)
    r_norm = clamp(r_norm, 0.0, 1.0)

    # Base sources: interpolate between MIN_SOURCES and MAX_SOURCES
    base = MIN_SOURCES + r_norm * (MAX_SOURCES - MIN_SOURCES)

    # Add some jitter so it's not perfectly linear
    jitter = random.uniform(-2.0, 2.0)

    num_sources = int(round(base + jitter))
    num_sources = int(clamp(num_sources, MIN_SOURCES, MAX_SOURCES))
    return num_sources

class FoodGeyser:
    def __init__(self, cx, cy, radius, food_type,
                 num_sources=None,
                 spawn_per_source=DEFAULT_SPAWN_PER_STEP):
        """
        food_type: "grass" or "insects"
        cx, cy: center in world tile coords (floats)
        radius: area of influence in tiles
        """
        self.cx = float(cx)
        self.cy = float(cy)
        self.radius = float(radius)
        self.radius2 = self.radius * self.radius
        self.food_type = food_type
        self.spawn_per_source = spawn_per_source

        if num_sources is None:
            num_sources = DEFAULT_SOURCES_PER_GEYSER

        # "Sources" are internal random walkers that drop food each sim tick
        self.sources = []
        for _ in range(num_sources):
            self.add_random_source()

    def add_random_source(self):
        """Add one source at a random position inside the geyser circle."""
        angle = random.uniform(0, 2 * math.pi)
        r = math.sqrt(random.random()) * self.radius  # sqrt -> more uniform
        sx = self.cx + math.cos(angle) * r
        sy = self.cy + math.sin(angle) * r
        self.sources.append([sx, sy])

    def move_center(self, new_cx, new_cy):
        """Move geyser center, shifting all sources by same delta."""
        dx = new_cx - self.cx
        dy = new_cy - self.cy
        self.cx = new_cx
        self.cy = new_cy
        for s in self.sources:
            s[0] += dx
            s[1] += dy

    def _clamp_source_inside(self, s):
        dx = s[0] - self.cx
        dy = s[1] - self.cy
        d2 = dx * dx + dy * dy
        if d2 > self.radius2:
            d = math.sqrt(d2) or 1.0
            scale = self.radius / d
            s[0] = self.cx + dx * scale
            s[1] = self.cy + dy * scale

    def update(self, world):
        """
        One simulation tick:
          - jitter sources (small random walk)
          - clamp them inside radius
          - drop food around each source (+1 per hit, up to max)
        """
        for s in self.sources:
            # jitter move
            s[0] += random.uniform(-0.7, 0.7)
            s[1] += random.uniform(-0.7, 0.7)
            self._clamp_source_inside(s)

            # spawn food near source
            for _ in range(self.spawn_per_source):
                ox = random.randint(-1, 1)
                oy = random.randint(-1, 1)
                tx = int(round(s[0])) + ox
                ty = int(round(s[1])) + oy

                if 0 <= tx < world.w and 0 <= ty < world.h:
                    if self.food_type == "grass":
                        row = world.grass_energy[tx]
                        if row[ty] < world.GRASS_MAX:
                            row[ty] += 1
                    elif self.food_type == "insects":
                        row = world.insect_energy[tx]
                        if row[ty] < world.INSECT_MAX:
                            row[ty] += 1

# ======================
# Critter
# ======================

class Critter:
    def __init__(self, x, y, species_id, dna):
        # grid position (tile coords)
        self.x = int(x)
        self.y = int(y)

        self.species_id = species_id  # batch species identifier
        self.dna = dna                # normalized DNA dict (groups sum to 1)

        # derived stats from DNA (same rules as DNAtester)
        self.stats = compute_stats(dna)

        self.vision = self.stats["Vision"]
        self.smell = self.stats["Smell"]
        self.speed = self.stats["Speed"]
        self.energy_cap = self.stats["EnergyCap"]
        self.might = self.stats["Might"]
        self.metabolism = self.stats["Metabolism"]
        self.stealth = self.stats["Stealth"]
        self.lifespan = self.stats["Lifespan"]
        self.babies = self.stats["Babies"]

        self.grass_eff  = self.stats["GrassEff"]
        self.meat_eff   = self.stats["MeatEff"]
        self.insect_eff = self.stats["InsectEff"]

        # --- Energy system ---
        # Max energy = CRITTER_MAX_ENERGY * energy stat (0..1)
        self.energy_max = CRITTER_MAX_ENERGY * self.energy_cap
        if self.energy_max < 0.1:
            # avoid ultra-tiny; gives very small creatures at least a bit
            self.energy_max = CRITTER_MAX_ENERGY * 0.1

        self.energy = self.energy_max  # start full

        # --- Aging / lifespan ---
        self.age = 0
        # lifespan stat (0..1) scales how many ticks they can live
        self.max_age = int(max(1, CRITTER_MAX_AGE * self.lifespan))

        # --- Breeding cooldown ---
        # Your rule: "use size and half the metabolism, higher size + lower metab = longer"
        # factor = size - metabolism/2, clamped 0.1..1.0
        size_factor = self.stats["sizeF"]
        breed_factor = size_factor - 0.5 * self.metabolism
        breed_factor = max(0.1, min(1.0, breed_factor))

        self.breed_interval = int(CRITTER_BREED_BASE_COOLDOWN * breed_factor)
        # first time they are allowed to breed, based on age
        self.next_breed_age = self.breed_interval

        # state: "IDLE", "HUNGRY", "HUNT", "BREED", "FLEE"
        self.state = "IDLE"

        # tile target for wandering / food
        self.target_x = None
        self.target_y = None
        # when hungry, remembered food tile: (tx, ty, "grass"/"insects"/"carcass")
        self.food_target = None

        # hunting target: another Critter
        self.hunt_target = None

        # breeding mate
        self.breeding_with = None

        # death flag (for removal from world)
        self.dead = False

    # -------- movement helpers --------

    def _pick_idle_target(self, world):
        """Pick a random wander target roughly at the edge of vision."""
        vision_tiles = max(1, int(self.vision * CRITTER_MAX_VISION))
        angle = random.uniform(0, 2 * math.pi)
        dist = vision_tiles

        tx = self.x + int(round(math.cos(angle) * dist))
        ty = self.y + int(round(math.sin(angle) * dist))

        # clamp into world
        tx = max(0, min(world.w - 1, tx))
        ty = max(0, min(world.h - 1, ty))

        self.target_x = tx
        self.target_y = ty

    def _step_towards_target(self, world):
        """Move at most one tile in 8 directions toward target. Returns moved?"""
        if self.target_x is None or self.target_y is None:
            return False

        dx = self.target_x - self.x
        dy = self.target_y - self.y

        if dx == 0 and dy == 0:
            return False

        step_x = 0 if dx == 0 else (1 if dx > 0 else -1)
        step_y = 0 if dy == 0 else (1 if dy > 0 else -1)

        nx = self.x + step_x
        ny = self.y + step_y

        # bounds check
        if not (0 <= nx < world.w and 0 <= ny < world.h):
            # out of bounds → drop target
            self.target_x = None
            self.target_y = None
            return False

        # We allow passing through / standing together; we just keep occupancy
        # up to date so food-search can avoid "taken" tiles.
        old_key = (self.x, self.y)
        if world.occupancy.get(old_key) is self:
            del world.occupancy[old_key]

        new_key = (nx, ny)
        world.occupancy[new_key] = self

        # Move position
        self.x = nx
        self.y = ny
        return True

    def _try_move(self, world):
        """Apply speed stat as probability of moving this tick."""
        if random.random() <= self.speed:
            return self._step_towards_target(world)
        return False

    def _update_idle(self, world):
        """Wandering around when full (or not hungry yet). Returns moved?"""
        if self.target_x is None or self.target_y is None:
            # no target yet → pick one
            self._pick_idle_target(world)
            return False

        if self.x == self.target_x and self.y == self.target_y:
            # arrived → clear target, get a new one next tick
            self.target_x = None
            self.target_y = None
            return False

        # walk toward target with speed-based chance
        return self._try_move(world)

    def _die_of_old_age(self, world):
        """
        Natural death:
        - critter dies
        - drops a carcass worth 25% of its full energy_max
        """
        if self.dead:
            return  # already killed by something else

        # energy value to convert to carcass (25% of max)
        energy_value = 0.25 * self.energy_max

        # convert energy to carcass "food units" for the grid
        carcass_units = max(
            1,
            int(round(energy_value / CRITTER_ENERGY_PER_FOOD_UNIT))
        )

        world.spawn_carcass_patch(self.x, self.y,
                                  total_energy=carcass_units,
                                  radius=1)

        self.dead = True

    def _update_flee(self, world):
        """
        Run away from self.flee_from.
        """
        predator = self.flee_from
        if (
            predator is None
            or predator.dead
            or predator not in world.critters
        ):
            # Nothing obvious to run from this tick
            return False

        dx = self.x - predator.x
        dy = self.y - predator.y

        # If we're literally on the same tile, pick a random direction
        if dx == 0 and dy == 0:
            dx = random.choice([-1, 0, 1])
            dy = random.choice([-1, 0, 1])
            if dx == 0 and dy == 0:
                dx = 1

        step_x = 0
        if dx > 0:
            step_x = 1
        elif dx < 0:
            step_x = -1

        step_y = 0
        if dy > 0:
            step_y = 1
        elif dy < 0:
            step_y = -1

        # Run a decent distance away, based on our vision
        flee_dist = max(3, int(0.5 * self.vision * CRITTER_MAX_VISION))
        if flee_dist <= 0:
            flee_dist = 3

        tx = clamp(self.x + step_x * flee_dist, 0, world.w - 1)
        ty = clamp(self.y + step_y * flee_dist, 0, world.h - 1)

        self.target_x = tx
        self.target_y = ty

        # Reuse your normal move step (speed chance etc.)
        return self._try_move(world)
    # -------- energy logic --------

    def _energy_loss_per_tick(self, moved: bool) -> float:
        """
        Base metabolic drain scaled by metabolism, plus extra if we moved.
        Returns absolute energy loss (same units as self.energy).
        """
        base_frac = CRITTER_BASE_ENERGY_LOSS * (0.3 + 0.7 * self.metabolism)
        base = base_frac * self.energy_max

        move_extra = 0.0
        if moved:
            move_frac = CRITTER_BASE_ENERGY_LOSS * (0.2 + 0.8 * self.metabolism)
            move_extra = move_frac * self.energy_max

        return base + move_extra

    def _apply_energy_loss(self, moved: bool):
        loss = self._energy_loss_per_tick(moved)
        self.energy -= loss
        if self.energy < 0.0:
            self.energy = 0.0
        if self.energy > self.energy_max:
            self.energy = self.energy_max

    def _expected_energy_to_reach(self, dist_tiles: int) -> float:
        """
        Rough expected energy cost to travel 'dist_tiles' tiles, considering:
          - per-tick metabolic loss
          - per-step movement loss
          - chance to move each tick = speed
        Returns energy in same units as self.energy.
        """
        if dist_tiles <= 0:
            return 0.0

        # Prevent divide-by-zero for very slow critters
        speed = max(self.speed, 0.05)

        base_frac = CRITTER_BASE_ENERGY_LOSS * (0.3 + 0.7 * self.metabolism)
        move_frac = CRITTER_BASE_ENERGY_LOSS * (0.2 + 0.8 * self.metabolism)

        base = base_frac * self.energy_max
        move_extra = move_frac * self.energy_max

        # expected ticks ~ dist / speed
        ticks = dist_tiles / speed

        return ticks * base + dist_tiles * move_extra

    # -------- food scoring / tiles --------

    def _score_food_tile(self, world, tx, ty):
        """
        Return (score, food_type) for a tile, or None if not worth it.

        - Uses size+smell to compute a minimum required food amount:
            sense = 0.3 * size_factor + 0.7 * smell   (0..1)
          Bigger sense  ->  smaller minimum required.
        - If that tile has less than that minimum for a given food type,
          that type is ignored.
        - We skip tiles occupied by another critter.
        - score = (expected energy gain) - (expected energy cost to reach)
        """
        # Don't target tiles already occupied by another critter
        occ = world.occupancy.get((tx, ty))
        if occ is not None and occ is not self:
            return None

        g = world.grass_energy[tx][ty]
        i = world.insect_energy[tx][ty]
        c = world.carcass_energy[tx][ty]

        if g <= 0 and i <= 0 and c <= 0:
            return None

        # --- size+smell based minimum food requirement ---
        size_factor = self.stats["sizeF"]  # from compute_stats(...)
        sense = 0.3 * size_factor + 0.7 * self.smell
        sense = max(0.0, min(1.0, sense))

        # Bigger sense -> smaller required amount
        # sense = 0  -> min_required = MIN_FOOD
        # sense = 1  -> min_required = 0
        min_required = max(1, int(round((1.0 - sense) * MIN_FOOD)))

        dist = max(abs(tx - self.x), abs(ty - self.y))
        cost = self._expected_energy_to_reach(dist)

        best_gain = 0.0
        best_type = None

        # Grass
        if g >= min_required:
            gain = g * CRITTER_ENERGY_PER_FOOD_UNIT * self.grass_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "grass"

        # Insects
        if i >= min_required:
            gain = i * CRITTER_ENERGY_PER_FOOD_UNIT * self.insect_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "insects"

        # Carcass (meat)
        if c >= min_required:
            gain = c * CRITTER_ENERGY_PER_FOOD_UNIT * self.meat_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "carcass"

        if best_type is None:
            return None

        score = best_gain - cost
        if score <= 0.0:
            return None

        return score, best_type

    def _scan_food_tiles(self, world):
        """
        Scan within smell radius for the best food tile.
        Returns (best_score, (tx, ty, type)) or (None, None).
        """
        smell_tiles = int(self.smell * CRITTER_MAX_SMELL)
        if smell_tiles <= 0:
            return None, None

        best_score = None
        best_target = None

        for dx in range(-smell_tiles, smell_tiles + 1):
            tx = self.x + dx
            if tx < 0 or tx >= world.w:
                continue

            for dy in range(-smell_tiles, smell_tiles + 1):
                ty = self.y + dy
                if ty < 0 or ty >= world.h:
                    continue

                scored = self._score_food_tile(world, tx, ty)
                if scored is None:
                    continue

                score, ftype = scored
                if best_score is None or score > best_score:
                    best_score = score
                    best_target = (tx, ty, ftype)

        return best_score, best_target

    def _eat_at_current_tile(self, world) -> None:
        """Convert some food at (self.x, self.y) into energy."""
        x = self.x
        y = self.y

        # Look at all three types, take whichever gives best immediate gain
        best_gain = 0.0
        best_type = None
        best_units = 0

        # Grass
        g = world.grass_energy[x][y]
        if g > 0:
            units = min(g, CRITTER_EAT_UNITS_PER_TICK)
            gain = units * CRITTER_ENERGY_PER_FOOD_UNIT * self.grass_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "grass"
                best_units = units

        # Insects
        i = world.insect_energy[x][y]
        if i > 0:
            units = min(i, CRITTER_EAT_UNITS_PER_TICK)
            gain = units * CRITTER_ENERGY_PER_FOOD_UNIT * self.insect_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "insects"
                best_units = units

        # Carcass
        c = world.carcass_energy[x][y]
        if c > 0:
            units = min(c, CRITTER_EAT_UNITS_PER_TICK)
            gain = units * CRITTER_ENERGY_PER_FOOD_UNIT * self.meat_eff
            if gain > best_gain:
                best_gain = gain
                best_type = "carcass"
                best_units = units

        if best_type is None or best_units <= 0:
            return  # nothing here

        # Remove food from world
        if best_type == "grass":
            world.grass_energy[x][y] = max(0, world.grass_energy[x][y] - best_units)
        elif best_type == "insects":
            world.insect_energy[x][y] = max(0, world.insect_energy[x][y] - best_units)
        else:
            world.carcass_energy[x][y] = max(0, world.carcass_energy[x][y] - best_units)

        # Add energy to critter
        self.energy += best_gain
        if self.energy > self.energy_max:
            self.energy = self.energy_max

    # -------- hunting logic (other critters as food) --------

    def _scan_prey(self, world):
        """
        Look for other critters we can hunt.
        Returns (best_score, prey_critter) or (None, None).

        Only considers:
          - different species (no cannibalism)
          - targets with lower might
          - targets within vision range, reduced by their stealth
        """

        # --- Diet gate: only try hunting if meat is a big enough slice ---
        # Use the raw meat DNA fraction as "how carnivorous am I?"
        meat_ratio = self.dna.get("meat", self.meat_eff)

        if meat_ratio < CRITTER_HUNT_MEAT_THRESHOLD:
            # Diet is too plant/insect-heavy -> don't hunt at all
            return None, None

        vision_tiles = int(self.vision * CRITTER_MAX_VISION)
        if vision_tiles <= 0:
            return None, None

        best_score = None
        best_prey = None

        for other in world.critters:
            if other is self:
                continue
            if other.dead:
                continue
            if other.species_id == self.species_id:
                continue  # no cannibalism for now
            if self.might <= other.might:
                continue  # can't kill

            dx = other.x - self.x
            dy = other.y - self.y
            dist = max(abs(dx), abs(dy))

            # stealth makes them harder to see: effective range shrinks
            stealth_factor = 1.0 - other.stealth  # 0 = max stealth, 1 = none
            if stealth_factor < 0.1:
                stealth_factor = 0.1
            detect_range = int(max(1, vision_tiles * stealth_factor))

            if dist > detect_range:
                continue

            # Value = how much energy they'd have at full, scaled by our meat_eff
            full_energy = other.energy_max
            gain = full_energy * self.meat_eff

            cost = self._expected_energy_to_reach(dist)
            score = gain - cost
            if score <= 0.0:
                continue

            if best_score is None or score > best_score:
                best_score = score
                best_prey = other

        return best_score, best_prey
    
    def _scan_threats(self, world):
        """
        Look for predators that might eat us.

        A threat is:
          - different species
          - meat-biased (meat >= CRITTER_HUNT_MEAT_THRESHOLD)
          - higher might than us
          - within our vision range, reduced by their stealth

        Returns a single Critter (closest threat) or None.
        """
        vision_tiles = int(self.vision * CRITTER_MAX_VISION)
        if vision_tiles <= 0:
            return None

        closest = None
        closest_dist = None

        for other in world.critters:
            if other is self:
                continue
            if other.dead:
                continue
            if other.species_id == self.species_id:
                continue  # same species => not a predator (for now)

            # Must be carnivorous enough to be a real predator
            meat_ratio = other.dna.get("meat", other.meat_eff)
            if meat_ratio < CRITTER_HUNT_MEAT_THRESHOLD:
                continue

            # Must be stronger in might
            if other.might <= self.might:
                continue

            dx = other.x - self.x
            dy = other.y - self.y
            dist = max(abs(dx), abs(dy))

            # Use the same stealth math as _scan_prey, but from OUR perspective:
            stealth_factor = 1.0 - other.stealth  # 0 = very stealthy, 1 = obvious
            if stealth_factor < 0.1:
                stealth_factor = 0.1
            detect_range = int(max(1, vision_tiles * stealth_factor))

            if dist > detect_range:
                continue

            # This one is a visible predator
            if closest is None or dist < closest_dist:
                closest = other
                closest_dist = dist

        return closest


    # -------- HUNGRY behaviour --------

    def _update_hungry(self, world):
        """
        HUNGRY behaviour:
          - If no target, choose best of: food tile vs prey
          - If we choose prey, switch to HUNT state
          - Otherwise walk to / eat from food tile
        Returns moved? (bool)
        """
        # If no target yet, pick best option (food vs prey)
        if self.food_target is None:
            best_food_score, best_food_target = self._scan_food_tiles(world)
            best_prey_score, best_prey = self._scan_prey(world)

            if best_prey_score is not None and (
                best_food_score is None or best_prey_score > best_food_score
            ):
                # go hunting
                self.hunt_target = best_prey
                self.state = "HUNT"
                self.food_target = None
                return False  # hunting starts next tick
            else:
                self.food_target = best_food_target

        # Still no food target? Nothing worth it -> wander
        if self.food_target is None:
            return self._update_idle(world)

        tx, ty, ftype = self.food_target

        # If out-of-bounds or that food is now gone, clear and try again later
        if not (0 <= tx < world.w and 0 <= ty < world.h):
            self.food_target = None
            return False

        if ftype == "grass" and world.grass_energy[tx][ty] <= 0:
            self.food_target = None
            return False
        if ftype == "insects" and world.insect_energy[tx][ty] <= 0:
            self.food_target = None
            return False
        if ftype == "carcass" and world.carcass_energy[tx][ty] <= 0:
            self.food_target = None
            return False

        # If we're on the target tile, eat instead of moving
        if self.x == tx and self.y == ty:
            self._eat_at_current_tile(world)
            # If basically full or food gone, forget this target;
            # state switch back to IDLE is handled in update() based on energy.
            if self.energy >= self.energy_max * 0.99:
                self.food_target = None
            return False

        # Not there yet -> move toward food tile
        self.target_x = tx
        self.target_y = ty
        return self._try_move(world)

    # -------- HUNT behaviour --------

    def _update_hunt(self, world):
        """
        HUNT behaviour:
          - chase a specific prey critter
          - if caught, kill it and spawn carcass equal to its full energy
        Returns moved? (bool)
        """
        prey = self.hunt_target

        # lost or invalid prey?
        if (
            prey is None
            or prey.dead
            or prey not in world.critters
        ):
            self.hunt_target = None
            # stay hungry but with no hunt target; will pick new target next tick
            self.state = "HUNGRY"
            return False

        dx = prey.x - self.x
        dy = prey.y - self.y
        dist = max(abs(dx), abs(dy))

        if dist == 0:
            # caught prey
            full_energy = prey.energy_max

            # convert that to carcass "food units"
            carcass_units = max(
                1,
                int(round(full_energy / CRITTER_ENERGY_PER_FOOD_UNIT))
            )

            # spawn carcass on prey's tile
            world.spawn_carcass_patch(prey.x, prey.y,
                                      total_energy=carcass_units,
                                      radius=1)

            # mark prey dead; world will remove it after the update loop
            prey.dead = True

            # we now have carcass where prey was; switch back to HUNGRY
            self.hunt_target = None
            self.food_target = (prey.x, prey.y, "carcass")
            self.state = "HUNGRY"

            return False  # no movement this tick (spent attacking)

        # Not there yet -> move toward prey
        self.target_x = prey.x
        self.target_y = prey.y
        return self._try_move(world)

    # -------- breeding helpers --------

    def _can_attempt_breed(self):
        """
        Basic checks before we even try to find a mate.
        """
        if self.dead:
            return False

        # energy check
        if self.energy < self.energy_max * CRITTER_BREED_ENERGY_THRESHOLD:
            return False

        # age / cooldown check
        if self.age < self.next_breed_age:
            return False

        # if their Babies stat is basically zero, don't bother
        if self.babies <= 0.01:
            return False

        return True

    def _scan_mates(self, world):
        """
        Look for a compatible mate of the same species in vision range.
        Returns (partner, dist) or (None, None).
        """
        if not self._can_attempt_breed():
            return None, None

        vision_tiles = int(self.vision * CRITTER_MAX_VISION)
        if vision_tiles <= 0:
            return None, None

        best_partner = None
        best_dist = None

        for other in world.critters:
            if other is self:
                continue
            if other.dead:
                continue
            if other.species_id != self.species_id:
                continue
            if not other._can_attempt_breed():
                continue

            dx = other.x - self.x
            dy = other.y - self.y
            dist = max(abs(dx), abs(dy))
            if dist > vision_tiles:
                continue

            if best_dist is None or dist < best_dist:
                best_dist = dist
                best_partner = other

        return best_partner, best_dist

    def _make_offspring_dna(self, mate):
        """
        Make child DNA from two parents:

          1) For each gene, pick a random value between the parents' values.
          2) Apply a small group-wise mutation that keeps each 3-gene group sum = 1.

        This respects the triads:
          (Vision, Smell, Agility),
          (Size, Strength, Smart),
          (Meat, Grass, Insects)
        """
        # --- 1) random mix between parents per gene ---
        base = {}
        for key in (
            "vision", "smell", "agility",
            "size", "strength", "smart",
            "meat", "grass", "insects",
        ):
            a = self.dna[key]
            b = mate.dna[key]
            t = random.random()  # 0..1
            mixed = a + (b - a) * t
            base[key] = clamp01(mixed)

        # --- 2) group-wise mutation that preserves group sums ---
        child = mutate_dna_groups(base, CRITTER_MUTATION_STRENGTH)

        return child

    def _do_breed_with(self, mate, world):
        """
        Actually spawn babies and apply cooldown & energy cost.
        Called when we are standing on the same tile as mate.
        """
        # number of babies: based on average Babies stat, capped
        avg_babies_stat = 0.5 * (self.babies + mate.babies)
        max_n = CRITTER_MAX_BABIES_PER_EVENT
        num_babies = max(1, int(round(1 + avg_babies_stat * (max_n - 1))))

        for _ in range(num_babies):
            dna = self._make_offspring_dna(mate)
            ox = random.randint(-1, 1)
            oy = random.randint(-1, 1)
            x = clamp(self.x + ox, 0, world.w - 1)
            y = clamp(self.y + oy, 0, world.h - 1)
            baby = Critter(x, y, self.species_id, dna)
            world.critters.append(baby)

        # age-based cooldown: next breed allowed after breed_interval
        self.next_breed_age = self.age + self.breed_interval
        mate.next_breed_age = mate.age + mate.breed_interval

        # energy cost of breeding – scaled by babies stat a bit
        cost_frac = 0.25 + 0.25 * avg_babies_stat  # 25–50% of current energy
        self.energy *= (1.0 - cost_frac * 0.5)
        mate.energy *= (1.0 - cost_frac * 0.5)

    def _update_breed(self, world):
        """
        BREED behaviour:
          - walk toward mate
          - when overlapping, spawn babies
        """
        mate = self.breeding_with

        # lost mate?
        if (
            mate is None
            or mate.dead
            or mate not in world.critters
        ):
            self.breeding_with = None
            # fall back to normal behaviour
            self.state = "IDLE"
            return False

        # If we get too hungry, abandon breeding
        if self.energy < self.energy_max * (CRITTER_BREED_ENERGY_THRESHOLD * 0.5):
            self.breeding_with = None
            self.state = "HUNGRY"
            self.food_target = None
            return False

        dx = mate.x - self.x
        dy = mate.y - self.y
        dist = max(abs(dx), abs(dy))

        if dist == 0:
            # On same tile -> spawn babies
            # To avoid double-spawn, only let the "lower id" partner perform it
            if id(self) < id(mate):
                self._do_breed_with(mate, world)

            # both go back to non-breeding states
            self.breeding_with = None
            mate.breeding_with = None

            if self.energy < self.energy_max * 0.999:
                self.state = "HUNGRY"
            else:
                self.state = "IDLE"

            if mate.energy < mate.energy_max * 0.999:
                mate.state = "HUNGRY"
            else:
                mate.state = "IDLE"

            # no movement this tick
            return False

        # Not there yet -> move toward mate
        self.target_x = mate.x
        self.target_y = mate.y
        return self._try_move(world)
    
    # -------- per-tick update --------

    def update(self, world):
        """
        One simulation tick for this critter:
          - age & possible death by old age
          - check for predators and possibly FLEE
          - run behaviour for current state
          - apply energy loss
          - energy-based state transitions
          - possibly enter BREED if safe & ready
        """
        if self.dead:
            return

        # --- Aging ---
        self.age += 1
        if self.age >= getattr(self, "max_age", CRITTER_MAX_AGE):
            # die of old age: drop 25% of full-energy as carcass
            full_energy = self.energy_max * 0.25
            carcass_units = max(
                1, int(round(full_energy / CRITTER_ENERGY_PER_FOOD_UNIT))
            )
            world.spawn_carcass_patch(
                self.x, self.y,
                total_energy=carcass_units,
                radius=1
            )
            self.dead = True
            return

        # --- Threat detection: self-preservation comes first ---
        predator = self._scan_threats(world)
        if predator is not None:
            # Enter/continue fleeing, cancel hunt/breed while running
            if self.state != "FLEE":
                self.hunt_target = None
                self.breeding_with = None
            self.state = "FLEE"
            self.flee_from = predator
        else:
            # No visible predator; if we were fleeing, drop back to normal
            if self.state == "FLEE":
                self.flee_from = None
                if self.energy < self.energy_max * 0.999:
                    self.state = "HUNGRY"
                else:
                    self.state = "IDLE"

        moved = False

        # --- State-specific behaviour ---
        if self.state == "FLEE":
            moved = self._update_flee(world)
        elif self.state == "IDLE":
            moved = self._update_idle(world)
        elif self.state == "HUNGRY":
            moved = self._update_hungry(world)
        elif self.state == "HUNT":
            moved = self._update_hunt(world)
        elif self.state == "BREED":
            moved = self._update_breed(world)
        else:
            moved = self._update_idle(world)

        # --- Apply energy drain AFTER behaviour ---
        self._apply_energy_loss(moved)

        # --- Energy-based transitions (don't override FLEE) ---
        if self.state != "FLEE":
            if self.energy < self.energy_max * 0.999:
                if self.state in ("IDLE", "BREED"):
                    self.state = "HUNGRY"
                    self.food_target = None
                    self.breeding_with = None
            else:
                if self.state == "HUNGRY":
                    self.state = "IDLE"
                    self.food_target = None
                # if we're in HUNT and somehow become full, we still finish the hunt

            # --- Try to start breeding if we're in a good spot ---
            if self.state == "IDLE" and self._can_attempt_breed():
                mate, dist = self._scan_mates(world)
                if mate is not None:
                    self.state = "BREED"
                    self.breeding_with = mate
                    if mate.state == "IDLE" and mate._can_attempt_breed():
                        mate.state = "BREED"
                        mate.breeding_with = self

    # -------- drawing helper --------

    def get_color(self):
        """Color based on diet DNA: meat/grass/insects → R/G/B."""
        meat = self.dna["meat"]
        grass = self.dna["grass"]
        insects = self.dna["insects"]

        r = int(50 + 205 * meat)
        g = int(50 + 205 * grass)
        b = int(50 + 205 * insects)
        return (r, g, b)

# ======================
# World
# ======================

class World:
    def __init__(self, w, h, num_geysers=DEFAULT_START_GEYSERS):
        self.w = w
        self.h = h

        # Food energy grids
        self.grass_energy = [[0] * h for _ in range(w)]
        self.insect_energy = [[0] * h for _ in range(w)]
        self.carcass_energy = [[0] * h for _ in range(w)]

        # Per-tile caps
        self.GRASS_MAX = 50
        self.INSECT_MAX = 50
        self.CARCASS_MAX = 500

        # Geysers
        self.geysers = []
        self.default_geyser_count = num_geysers

        # Critters
        self.critters = []
        self.next_species_id = 1
        self.occupancy = {}

        # Spawn initial geysers
        self.regenerate(num_geysers)

    def in_bounds(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def clear_food(self):
        """Reset all food arrays to zero."""
        for x in range(self.w):
            row_g = self.grass_energy[x]
            row_i = self.insect_energy[x]
            row_c = self.carcass_energy[x]
            for y in range(self.h):
                row_g[y] = 0
                row_i[y] = 0
                row_c[y] = 0

    def regenerate(self, num_geysers=None):
        """
        Clear food and spawn a fresh set of random geysers.
        If num_geysers is None, reuse default_geyser_count.
        """
        self.clear_food()
        self.geysers = []

        if num_geysers is None:
            num_geysers = self.default_geyser_count

        margin = 10
        for _ in range(num_geysers):
            cx = random.randint(margin, self.w - margin - 1)
            cy = random.randint(margin, self.h - margin - 1)
            radius = random.randint(MIN_GEYSER_RADIUS, MAX_GEYSER_RADIUS)
            food_type = random.choice(["grass", "insects"])

            num_sources = pick_sources_for_radius(radius)
            spawn_per = random.randint(1, 4)

            g = FoodGeyser(
                cx,
                cy,
                radius,
                food_type,
                num_sources=num_sources,
                spawn_per_source=spawn_per,
            )
            self.geysers.append(g)

        # clear critters on regenerate
        self.critters = []

    def update(self):
        # --- rebuild occupancy from current critter positions ---
        self.occupancy.clear()
        for c in self.critters:
            key = (c.x, c.y)
            self.occupancy[key] = c

        # geysers
        for g in self.geysers:
            g.update(self)

        # critters
        for c in self.critters:
            c.update(self)

        # remove critters marked dead (e.g. eaten)
        self.critters = [c for c in self.critters if not c.dead]

        # optional: global random decay to prevent infinite buildup
        # self.random_decay(200)

    def random_decay(self, attempts):
        for _ in range(attempts):
            x = random.randrange(self.w)
            y = random.randrange(self.h)
            row_g = self.grass_energy[x]
            row_i = self.insect_energy[x]
            row_c = self.carcass_energy[x]
            if row_g[y] > 0:
                row_g[y] -= 1
            if row_i[y] > 0:
                row_i[y] -= 1
            if row_c[y] > 0:
                row_c[y] -= 1

    def find_geyser_at(self, wx, wy):
        """
        Return geyser nearest to (wx, wy) within PICK_RADIUS_TILES, or None.
        """
        best = None
        best_d2 = (PICK_RADIUS_TILES * PICK_RADIUS_TILES) + 1.0
        for g in self.geysers:
            dx = g.cx - wx
            dy = g.cy - wy
            d2 = dx * dx + dy * dy
            if d2 < best_d2:
                best_d2 = d2
                best = g
        if best_d2 <= PICK_RADIUS_TILES * PICK_RADIUS_TILES:
            return best
        return None

    def find_critter_at(self, wx, wy, max_dist_tiles=0.7):
        """
        Return the critter closest to (wx, wy) within max_dist_tiles,
        or None if none are close enough.
        """
        best = None
        best_d2 = max_dist_tiles * max_dist_tiles

        for c in self.critters:
            # critter drawn at tile center
            cx = c.x + 0.5
            cy = c.y + 0.5
            dx = cx - wx
            dy = cy - wy
            d2 = dx * dx + dy * dy
            if d2 <= best_d2:
                best_d2 = d2
                best = c

        return best

    def spawn_carcass_patch(self, cx, cy, total_energy=150, radius=1):
        """
        Add a blotchy carcass patch centered near (cx, cy).
        'total_energy' ~ how many +1 "drops" we try to place.
        """
        for _ in range(total_energy):
            ox = random.randint(-radius, radius)
            oy = random.randint(-radius, radius)
            x = cx + ox
            y = cy + oy
            if not self.in_bounds(x, y):
                continue
            row_c = self.carcass_energy[x]
            if row_c[y] < self.CARCASS_MAX:
                row_c[y] += 1

    def spawn_critters(self, x, y, dna_values, count):
        """
        Spawn `count` critters around (x,y) using the DNA from the
        right-click panel. All critters in this batch share a species_id,
        but each individual gets a small DNA mutation.

        dna_values: list of 9 floats [0..1], already group-normalized:
          [vision, smell, agility, size, strength, smart, meat, grass, insects]
        """
        if count <= 0:
            return

        # All of these belong to ONE species (one batch from the UI)
        species_id = self.allocate_species_id() if hasattr(self, "allocate_species_id") else self.next_species_id
        if not hasattr(self, "allocate_species_id"):
            self.next_species_id += 1

        # Base DNA from sliders
        base_dna = {
            "vision":  dna_values[0],
            "smell":   dna_values[1],
            "agility": dna_values[2],
            "size":    dna_values[3],
            "strength":dna_values[4],
            "smart":   dna_values[5],
            "meat":    dna_values[6],
            "grass":   dna_values[7],
            "insects": dna_values[8],
        }

        for _ in range(count):
            # small positional jitter so they don't all stack on one tile
            ox = random.randint(-1, 1)
            oy = random.randint(-1, 1)
            cx = int(clamp(x + ox, 0, self.w - 1))
            cy = int(clamp(y + oy, 0, self.h - 1))

            # mutate within each DNA group, preserving group sums
            indiv_dna = mutate_dna_groups(base_dna, CRITTER_MUTATION_STRENGTH)

            critter = Critter(cx, cy, species_id, indiv_dna)

            # optional: start them at partial energy instead of full
            # (you can comment this out if you want them born full)
            critter.energy = critter.energy_max * 0.5

            self.critters.append(critter)

# ======================
# Drawing
# ======================

def draw_food_overlay(screen, world, cam_x, cam_y, tile_size):
    tiles_x = SCREEN_WIDTH // tile_size + 2
    tiles_y = SCREEN_HEIGHT // tile_size + 2

    start_x = int(cam_x)
    start_y = int(cam_y)

    for sx in range(tiles_x):
        wx = start_x + sx
        if wx < 0 or wx >= world.w:
            continue

        row_g = world.grass_energy[wx]
        row_i = world.insect_energy[wx]
        row_c = world.carcass_energy[wx]

        for sy in range(tiles_y):
            wy = start_y + sy
            if wy < 0 or wy >= world.h:
                continue

            g = row_g[wy]
            i = row_i[wy]
            c = row_c[wy]

            # nothing here → skip drawing
            if g == 0 and i == 0 and c == 0:
                continue

            # --- choose color based on which food is present ---

            if c > 0:
                # Carcass: dark red → bright red
                c_norm = c / world.CARCASS_MAX if world.CARCASS_MAX else 0.0
                c_norm = max(0.0, min(1.0, c_norm))

                # dark red ~ (60, 10, 10) → bright red ~ (255, 40, 40)
                r = int(60 + 195 * c_norm)
                gcol = int(10 + 30 * c_norm)
                b = int(10 + 30 * c_norm)

            else:
                # Grass / insects: blend two contributions on top of a dark base
                g_norm = g / world.GRASS_MAX if world.GRASS_MAX else 0.0
                i_norm = i / world.INSECT_MAX if world.INSECT_MAX else 0.0
                g_norm = max(0.0, min(1.0, g_norm))
                i_norm = max(0.0, min(1.0, i_norm))

                # Base background
                base_r, base_g, base_b = 10, 10, 10

                # Grass contribution: dark green -> bright green
                # low grass:  (10, 50, 10)
                # high grass: (10, 220, 10)
                grass_r = 0
                grass_g = int(50 + 170 * g_norm)
                grass_b = 0

                # Insect contribution: dark yellow -> bright yellow
                # low insects:  (50, 50, 5)
                # high insects: (220, 220, 30)
                insect_r = int(50 + 170 * i_norm)
                insect_g = int(50 + 170 * i_norm)
                insect_b = int(5 + 25 * i_norm)

                r = base_r + grass_r + insect_r
                gcol = base_g + grass_g + insect_g
                b = base_b + grass_b + insect_b

            # clamp to valid color range
            r = max(0, min(255, r))
            gcol = max(0, min(255, gcol))
            b = max(0, min(255, b))

            color = (r, gcol, b)

            px = int((wx - cam_x) * tile_size)
            py = int((wy - cam_y) * tile_size)

            pygame.draw.rect(screen, color, (px, py, tile_size, tile_size))

def draw_geysers(screen, world, cam_x, cam_y, tile_size, selected=None):
    for g in world.geysers:
        sx = int((g.cx - cam_x) * tile_size)
        sy = int((g.cy - cam_y) * tile_size)
        if sx < -50 or sy < -50 or sx > SCREEN_WIDTH + 50 or sy > SCREEN_HEIGHT + 50:
            continue

        radius_px = int(g.radius * tile_size)

        # base color depends on type
        if g.food_type == "grass":
            col = (80, 230, 80)
        else:  # insects
            col = (230, 220, 80)

        # highlight selected
        width = 1
        center_radius = max(3, tile_size // 2)
        if g is selected:
            col = (255, 255, 255)
            width = 2
            center_radius = max(4, tile_size)

        # radius circle (outline)
        if radius_px > 3:
            pygame.draw.circle(screen, col, (sx, sy), radius_px, width=width)

        # center marker
        pygame.draw.circle(screen, col, (sx, sy), center_radius)

        # draw sources as tiny dots
        for s in g.sources:
            ssx = int((s[0] - cam_x) * tile_size)
            ssy = int((s[1] - cam_y) * tile_size)
            if -3 <= ssx <= SCREEN_WIDTH + 3 and -3 <= ssy <= SCREEN_HEIGHT + 3:
                pygame.draw.circle(screen, col, (ssx, ssy), max(2, tile_size // 4))

def draw_critters(screen, world, cam_x, cam_y, tile_size, selected=None):
    for c in world.critters:
        # skip dead critters just in case
        if getattr(c, "dead", False):
            continue

        px = int((c.x - cam_x) * tile_size)
        py = int((c.y - cam_y) * tile_size)

        if px < -tile_size or py < -tile_size or px > SCREEN_WIDTH or py > SCREEN_HEIGHT:
            continue

        center = (px + tile_size // 2, py + tile_size // 2)
        color = c.get_color()
        radius = max(3, tile_size // 2)

        pygame.draw.circle(screen, color, center, radius)

        if selected is c:
            pygame.draw.circle(screen, (255, 255, 255), center, radius + 2, width=1)

def get_context_menu_rects(menu_pos):
    """Return list of rects for context menu buttons."""
    x, y = menu_pos
    rects = []
    for i, _ in enumerate(MENU_OPTIONS):
        rect = pygame.Rect(
            x,
            y + i * (MENU_BUTTON_HEIGHT + MENU_BUTTON_MARGIN),
            MENU_BUTTON_WIDTH,
            MENU_BUTTON_HEIGHT,
        )
        rects.append(rect)
    return rects

def draw_context_menu(screen, font, menu_pos):
    rects = get_context_menu_rects(menu_pos)
    for rect, label in zip(rects, MENU_OPTIONS):
        pygame.draw.rect(screen, (40, 40, 60), rect)
        pygame.draw.rect(screen, (180, 180, 210), rect, width=1)
        text_surf = font.render(label, True, (230, 230, 240))
        screen.blit(text_surf, (rect.x + 4, rect.y + 4))

# ======================
# Critter spawn panel UI
# ======================

def get_critter_panel_layout():
    panel_w = 420
    panel_h = 390
    panel_x = (SCREEN_WIDTH - panel_w) // 2
    panel_y = (SCREEN_HEIGHT - panel_h) // 2
    panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)

    slider_rects = []
    row_height = 26
    top = panel_y + 50
    track_left = panel_x + 120
    track_width = panel_w - 140

    for i in range(9):
        y = top + i * row_height
        r = pygame.Rect(track_left, y, track_width, 10)
        slider_rects.append(r)

    count_y = top + 9 * row_height + 10
    count_rect = pygame.Rect(track_left, count_y, track_width, 10)

    btn_w = 100
    btn_h = 28
    btn_y = panel_y + panel_h - btn_h - 10
    spawn_rect = pygame.Rect(panel_x + 40, btn_y, btn_w, btn_h)
    cancel_rect = pygame.Rect(panel_x + panel_w - btn_w - 40, btn_y, btn_w, btn_h)

    return panel_rect, slider_rects, count_rect, spawn_rect, cancel_rect

def draw_critter_panel(screen, font, dna_values, count_value):
    """
    dna_values: list of 9 floats [0..1]
    count_value: float [0..1] mapped to 1..25 critters
    """
    panel_rect, slider_rects, count_rect, spawn_rect, cancel_rect = get_critter_panel_layout()

    # background
    pygame.draw.rect(screen, (5, 5, 8), panel_rect)
    pygame.draw.rect(screen, (200, 200, 220), panel_rect, 1)

    title = "Spawn Critters"
    surf = font.render(title, True, (230, 230, 255))
    screen.blit(surf, (panel_rect.x + 10, panel_rect.y + 10))

    # DNA sliders
    row_height = 26
    top = panel_rect.y + 50

    for i, name in enumerate(DNA_NAMES):
        label_y = top + i * row_height - 4
        label_surf = font.render(name, True, (220, 220, 230))
        screen.blit(label_surf, (panel_rect.x + 10, label_y))

        track = slider_rects[i]
        # track
        pygame.draw.rect(screen, (40, 40, 60), track)
        pygame.draw.rect(screen, (120, 120, 180), track, 1)

        # handle
        v = dna_values[i]
        v = max(0.0, min(1.0, v))
        hx = track.x + int(v * track.w)
        handle_rect = pygame.Rect(hx - 4, track.y - 3, 8, track.h + 6)
        pygame.draw.rect(screen, (230, 230, 255), handle_rect)

    # count slider
    count_label = "Count (1–25)"
    label_y = count_rect.y - 4
    label_surf = font.render(count_label, True, (220, 220, 230))
    screen.blit(label_surf, (panel_rect.x + 10, label_y))

    pygame.draw.rect(screen, (40, 40, 60), count_rect)
    pygame.draw.rect(screen, (120, 120, 180), count_rect, 1)
    count_v = max(0.0, min(1.0, count_value))
    hx = count_rect.x + int(count_v * count_rect.w)
    handle_rect = pygame.Rect(hx - 4, count_rect.y - 3, 8, count_rect.h + 6)
    pygame.draw.rect(screen, (230, 230, 255), handle_rect)

    # derived count number
    spawn_count = 1 + int(round(count_v * 24))  # 1..25
    count_text = f"Spawn: {spawn_count} critters"
    ct_surf = font.render(count_text, True, (250, 250, 250))
    screen.blit(ct_surf, (panel_rect.x + 10, count_rect.y + 20))

    # buttons
    pygame.draw.rect(screen, (40, 80, 40), spawn_rect)
    pygame.draw.rect(screen, (200, 255, 200), spawn_rect, 1)
    sp_surf = font.render("Spawn", True, (230, 255, 230))
    screen.blit(sp_surf, (spawn_rect.x + 20, spawn_rect.y + 5))

    pygame.draw.rect(screen, (80, 40, 40), cancel_rect)
    pygame.draw.rect(screen, (255, 200, 200), cancel_rect, 1)
    ca_surf = font.render("Cancel", True, (255, 230, 230))
    screen.blit(ca_surf, (cancel_rect.x + 15, cancel_rect.y + 5))

# ======================
# Main loop
# ======================

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Critter World V3")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 16)

    # Start with some random geysers
    world = World(WORLD_W, WORLD_H, num_geysers=DEFAULT_START_GEYSERS)

    # camera / zoom
    cam_x = 0.0
    cam_y = 0.0
    zoom = 1.0

    # panning
    panning = False
    pan_anchor_world = (0.0, 0.0)

    # geyser selection / dragging
    selected_geyser = None
    dragging_geyser = None
    selected_critter = None

    # context menu
    context_menu_visible = False
    context_menu_pos = (0, 0)        # screen coords
    context_menu_world = (0.0, 0.0)  # world coords where menu opened

    # overlay mode (1=none, 2=food, 3=all)
    overlay_mode = OVERLAY_ALL

    # simulation tick control
    sim_ticks_per_sec = 10           # start at 10 sim ticks per second
    sim_tick_interval = 1.0 / sim_ticks_per_sec
    sim_accumulator = 0.0
    sim_paused = False

    # controls overlay toggle
    show_controls = True

    # critter spawn panel state
    critter_panel_visible = False
    critter_panel_world_pos = (0.0, 0.0)
    critter_dna_values = [1.0 / 3.0] * 9  # start neutral per group
    critter_count_value = 0.25            # ~7 critters

    running = True
    while running:
        dt_ms = clock.tick(TARGET_FPS)
        dt = dt_ms / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # keys
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_r:
                    # Reset world with default geyser count
                    world.regenerate()
                    cam_x, cam_y = 0.0, 0.0
                    zoom = 1.0
                    selected_geyser = None
                    selected_critter = None
                    context_menu_visible = False
                    critter_panel_visible = False

                elif event.key == pygame.K_f:
                    # Cycle overlay: NONE -> FOOD -> ALL -> NONE ...
                    if overlay_mode == OVERLAY_NONE:
                        overlay_mode = OVERLAY_FOOD
                    elif overlay_mode == OVERLAY_FOOD:
                        overlay_mode = OVERLAY_ALL
                    else:
                        overlay_mode = OVERLAY_NONE

                elif event.key == pygame.K_h:
                    # Toggle controls overlay
                    show_controls = not show_controls

                elif event.key == pygame.K_LEFT:
                    # Decrease tick rate (min 1)
                    if sim_ticks_per_sec > 1:
                        sim_ticks_per_sec -= 1
                        sim_tick_interval = 1.0 / sim_ticks_per_sec
                        sim_accumulator = 0.0

                elif event.key == pygame.K_RIGHT:
                    # Increase tick rate (max 60)
                    if sim_ticks_per_sec < 60:
                        sim_ticks_per_sec += 1
                        sim_tick_interval = 1.0 / sim_ticks_per_sec
                        sim_accumulator = 0.0

                elif event.key == pygame.K_DOWN:
                    # Pause/unpause sim
                    sim_paused = not sim_paused
                    sim_accumulator = 0.0

                # editing selected geyser stats
                elif selected_geyser is not None and not critter_panel_visible:
                    if event.key == pygame.K_z:
                        selected_geyser.radius = max(
                            MIN_GEYSER_RADIUS, selected_geyser.radius - 1
                        )
                        selected_geyser.radius2 = selected_geyser.radius * selected_geyser.radius

                    elif event.key == pygame.K_x:
                        selected_geyser.radius = min(
                            MAX_GEYSER_RADIUS, selected_geyser.radius + 1
                        )
                        selected_geyser.radius2 = selected_geyser.radius * selected_geyser.radius

                    # spawn per source: B (down), N (up)
                    elif event.key == pygame.K_b:
                        selected_geyser.spawn_per_source = max(
                            0, selected_geyser.spawn_per_source - 1
                        )
                    elif event.key == pygame.K_n:
                        selected_geyser.spawn_per_source = min(
                            MAX_SPAWN_PER_SOURCE, selected_geyser.spawn_per_source + 1
                        )

                    # number of sources: C (down), V (up)
                    elif event.key == pygame.K_c:
                        if len(selected_geyser.sources) > MIN_SOURCES:
                            selected_geyser.sources.pop()
                    elif event.key == pygame.K_v:
                        if len(selected_geyser.sources) < MAX_SOURCES:
                            selected_geyser.add_random_source()

                    elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                        if selected_geyser in world.geysers:
                            world.geysers.remove(selected_geyser)
                        selected_geyser = None

            # zoom with mouse wheel
            elif event.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                old_zoom = zoom

                zoom *= (1.1 ** event.y)
                zoom = clamp(zoom, MIN_ZOOM, MAX_ZOOM)

                tile_size_old = TILE_BASE_SIZE * old_zoom
                tile_size_new = TILE_BASE_SIZE * zoom
                if tile_size_old > 0 and tile_size_new > 0:
                    world_x_under_mouse = cam_x + mx / tile_size_old
                    world_y_under_mouse = cam_y + my / tile_size_old

                    cam_x = world_x_under_mouse - mx / tile_size_new
                    cam_y = world_y_under_mouse - my / tile_size_new

                tile_size = max(1, int(TILE_BASE_SIZE * zoom))
                cam_x, cam_y = clamp_camera(
                    cam_x, cam_y, world, tile_size, SCREEN_WIDTH, SCREEN_HEIGHT
                )

            # mouse buttons
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                tile_size = max(1, int(TILE_BASE_SIZE * zoom))
                wx, wy = screen_to_world(mx, my, cam_x, cam_y, tile_size)

                if event.button == 1:  # left click
                    # If critter panel is open, it eats left clicks
                    if critter_panel_visible:
                        panel_rect, slider_rects, count_rect, spawn_rect, cancel_rect = get_critter_panel_layout()

                        # spawn button
                        if spawn_rect.collidepoint(mx, my):
                            v = max(0.0, min(1.0, critter_count_value))
                            spawn_count = 1 + int(round(v * 24))  # 1..25

                            wx_spawn = int(round(critter_panel_world_pos[0]))
                            wy_spawn = int(round(critter_panel_world_pos[1]))
                            wx_spawn = clamp(wx_spawn, 0, world.w - 1)
                            wy_spawn = clamp(wy_spawn, 0, world.h - 1)

                            world.spawn_critters(wx_spawn, wy_spawn, critter_dna_values, spawn_count)
                            critter_panel_visible = False

                        # cancel button
                        elif cancel_rect.collidepoint(mx, my):
                            critter_panel_visible = False

                        else:
                            # DNA sliders (with group rule)
                            hit = False
                            for i, r in enumerate(slider_rects):
                                if r.collidepoint(mx, my):
                                    rel = (mx - r.x) / float(r.w)
                                    group_idx = i // 3
                                    idx_in_group = i % 3
                                    adjust_group_even(
                                        critter_dna_values,
                                        group_idx * 3,
                                        idx_in_group,
                                        rel,
                                    )
                                    hit = True
                                    break

                            # count slider
                            if not hit and count_rect.collidepoint(mx, my):
                                rel = (mx - count_rect.x) / float(count_rect.w)
                                critter_count_value = clamp(rel, 0.0, 1.0)

                        # don't let this click also select geysers / menu
                        continue

                    # if menu is open, first check if we clicked a menu item
                    if context_menu_visible:
                        clicked_option = None
                        for idx, rect in enumerate(get_context_menu_rects(context_menu_pos)):
                            if rect.collidepoint(mx, my):
                                clicked_option = idx
                                break

                        if clicked_option is not None:
                            # handle menu choice
                            cx = clamp(int(round(context_menu_world[0])), 0, world.w - 1)
                            cy = clamp(int(round(context_menu_world[1])), 0, world.h - 1)
                            radius = random.randint(MIN_GEYSER_RADIUS, MAX_GEYSER_RADIUS)
                            spawn_per = random.randint(1, 4)
                            num_sources = pick_sources_for_radius(radius)

                            if clicked_option == 0:  # grass
                                g = FoodGeyser(
                                    cx, cy, radius, "grass",
                                    num_sources=num_sources,
                                    spawn_per_source=spawn_per,
                                )
                                world.geysers.append(g)
                                selected_geyser = g
                            elif clicked_option == 1:  # insects
                                g = FoodGeyser(
                                    cx, cy, radius, "insects",
                                    num_sources=num_sources,
                                    spawn_per_source=spawn_per,
                                )
                                world.geysers.append(g)
                                selected_geyser = g
                            elif clicked_option == 2:  # Spawn carcass patch
                                world.spawn_carcass_patch(cx, cy)
                            elif clicked_option == 3:  # Spawn critters panel
                                critter_panel_visible = True
                                critter_panel_world_pos = (cx, cy)

                            context_menu_visible = False
                        else:
                            # clicked outside menu -> close it
                            context_menu_visible = False
                        # Left click consumed by menu logic
                    else:
                        # Normal left click: select critter or geyser or clear selection
                        crit = world.find_critter_at(wx, wy)
                        if crit is not None:
                            # clicked a critter
                            selected_critter = crit
                            selected_geyser = None
                            dragging_geyser = None
                        else:
                            # try geyser next
                            geyser = world.find_geyser_at(wx, wy)
                            if geyser is not None:
                                selected_geyser = geyser
                                dragging_geyser = geyser
                                selected_critter = None
                            else:
                                # clicked empty space → clear selection
                                selected_geyser = None
                                selected_critter = None

                elif event.button == 2:  # middle mouse: start panning
                    panning = True
                    tile_size = max(1, int(TILE_BASE_SIZE * zoom))
                    pan_anchor_world = (cam_x + mx / tile_size,
                                        cam_y + my / tile_size)

                elif event.button == 3:  # right: show context menu
                    context_menu_visible = True
                    context_menu_pos = (mx, my)
                    context_menu_world = (wx, wy)

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    dragging_geyser = None
                elif event.button == 2:
                    panning = False

            elif event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                tile_size = max(1, int(TILE_BASE_SIZE * zoom))

                # dragging a geyser
                if dragging_geyser is not None and not critter_panel_visible:
                    wx, wy = screen_to_world(mx, my, cam_x, cam_y, tile_size)
                    wx = clamp(wx, 0, world.w - 1)
                    wy = clamp(wy, 0, world.h - 1)
                    dragging_geyser.move_center(wx, wy)

                # panning
                if panning:
                    anchor_world_x, anchor_world_y = pan_anchor_world
                    cam_x = anchor_world_x - mx / tile_size
                    cam_y = anchor_world_y - my / tile_size
                    cam_x, cam_y = clamp_camera(
                        cam_x, cam_y, world, tile_size, SCREEN_WIDTH, SCREEN_HEIGHT
                    )

        # ========== SIMULATION STEP(S) ==========
        if not sim_paused and sim_ticks_per_sec > 0:
            sim_accumulator += dt
            # Process fixed-size simulation steps
            while sim_accumulator >= sim_tick_interval:
                world.update()
                sim_accumulator -= sim_tick_interval

        # If selected critter died, clear selection
        if selected_critter is not None:
            if selected_critter.dead or selected_critter not in world.critters:
                selected_critter = None

        # ========== DRAW ==========
        screen.fill(BG_COLOR)
        tile_size = max(1, int(TILE_BASE_SIZE * zoom))

        # overlay modes:
        # 1 = none, 2 = food only, 3 = food + geysers
        if overlay_mode in (OVERLAY_FOOD, OVERLAY_ALL):
            draw_food_overlay(screen, world, cam_x, cam_y, tile_size)
        if overlay_mode == OVERLAY_ALL:
            draw_geysers(screen, world, cam_x, cam_y, tile_size, selected=selected_geyser)

        # critters always drawn
        draw_critters(screen, world, cam_x, cam_y, tile_size, selected=selected_critter)

        # --- NEW: line from selected critter to its current target ---
        if (
            selected_critter is not None
            and selected_critter.target_x is not None
            and selected_critter.target_y is not None
        ):
            # critter center in screen pixels
            sx = int((selected_critter.x - cam_x) * tile_size + tile_size / 2)
            sy = int((selected_critter.y - cam_y) * tile_size + tile_size / 2)

            # target tile center in screen pixels
            tx = int((selected_critter.target_x - cam_x) * tile_size + tile_size / 2)
            ty = int((selected_critter.target_y - cam_y) * tile_size + tile_size / 2)

            # draw a cyan line + small dot at the target
            pygame.draw.line(screen, (0, 255, 255), (sx, sy), (tx, ty), 2)
            pygame.draw.circle(screen, (0, 255, 255), (tx, ty), 3)

        fps = clock.get_fps()
        overlay_name = {
            OVERLAY_NONE: "none",
            OVERLAY_FOOD: "food only",
            OVERLAY_ALL:  "food + geysers",
        }[overlay_mode]
        tick_status = "paused" if sim_paused else f"{sim_ticks_per_sec} /s"

        # HUD panels (only if controls overlay is on)
        if show_controls:
            # Left panel: general info + controls
            info_lines = [
                f"FPS: {fps:4.1f} | zoom={zoom:.2f} | cam=({cam_x:.1f},{cam_y:.1f})",
                f"Tick rate: {tick_status} (LEFT/RIGHT, DOWN=pause)",
                f"Overlay (F): {overlay_name}",
                "Controls:",
                "  Mouse wheel = zoom, middle-drag = pan",
                "  Right-click = open create menu",
                "  Left-click = select geyser (and drag it)",
                "  R = reset world, ESC = quit",
                "  H = toggle this controls overlay",
                "  Selected geyser: Z/X radius, B/N spawn, C/V sources, Del delete",
                "  Right-click -> 'Spawn Critters...' for DNA sliders",
            ]
            line_height = 18
            pad = 6
            max_w = max(font.size(line)[0] for line in info_lines)
            panel_w = max_w + pad * 2
            panel_h = len(info_lines) * line_height + pad * 2
            panel_x = 8
            panel_y = 8

            # background box
            pygame.draw.rect(screen, (0, 0, 0), (panel_x, panel_y, panel_w, panel_h))

            y = panel_y + pad
            for line in info_lines:
                surf = font.render(line, True, (220, 220, 230))
                screen.blit(surf, (panel_x + pad, y))
                y += line_height

        # Right panel: selected geyser details (ALWAYS visible when one is selected)
        if selected_geyser is not None:
            g = selected_geyser
            lines = [
                "Selected geyser:",
                f"  Type: {g.food_type}",
                f"  Center: ({g.cx:.1f}, {g.cy:.1f})",
                f"  Radius: {g.radius:.1f} tiles  [Z/X]",
                f"  Spawn per source: {g.spawn_per_source}  [B/N]",
                f"  Sources: {len(g.sources)}  [C/V]",
                "  Delete = Del/Backspace",
            ]

        elif selected_critter is not None:
            c = selected_critter

            # --- derived ranges & thresholds for display ---
            vision_tiles = int(c.vision * CRITTER_MAX_VISION)
            smell_tiles = int(c.smell * CRITTER_MAX_SMELL)

            # same formula as in _score_food_tile
            size_factor = c.stats.get("sizeF", 0.0)
            sense = 0.3 * size_factor + 0.7 * c.smell
            if sense < 0.0:
                sense = 0.0
            elif sense > 1.0:
                sense = 1.0
            min_required = max(1, int(round((1.0 - sense) * MIN_FOOD)))

            # max energy gained per "bite" (per tick of eating), if plenty of food
            bite_grass = CRITTER_EAT_UNITS_PER_TICK * CRITTER_ENERGY_PER_FOOD_UNIT * c.grass_eff
            bite_insect = CRITTER_EAT_UNITS_PER_TICK * CRITTER_ENERGY_PER_FOOD_UNIT * c.insect_eff
            bite_meat = CRITTER_EAT_UNITS_PER_TICK * CRITTER_ENERGY_PER_FOOD_UNIT * c.meat_eff

            lines = [
                "Selected critter:",
                f"  Species: {c.species_id}",
                f"  Pos: ({c.x}, {c.y})",
                f"  State: {c.state}",
                f"  Energy: {c.energy:.3f}/{c.energy_max:.3f}",
                f"  Age: {c.age} / {c.max_age} ticks",


                # vision / smell + real ranges
                f"  Vision: {c.vision:.2f}  (~{vision_tiles} tiles)",
                f"  Smell:  {c.smell:.2f}  (~{smell_tiles} tiles)",

                # min food threshold used when scanning tiles
                f"  Min food/tile: {min_required}",

                # bite gains
                f"  Bite gain: G {bite_grass:.3f}  I {bite_insect:.3f}  M {bite_meat:.3f}",

                f"  Speed: {c.speed:.2f}",
                f"  Might: {c.might:.2f}",
                f"  Metabolism: {c.metabolism:.2f}",
                f"  Stealth: {c.stealth:.2f}",
                f"  Babies: {c.babies:.2f}",
                f"  Diet: G {c.grass_eff:.2f}  M {c.meat_eff:.2f}  I {c.insect_eff:.2f}",
            ]

        else:
            lines = None

        if lines is not None:
            line_height = 18
            pad = 6
            max_w = max(font.size(line)[0] for line in lines)
            panel_w = max_w + pad * 2
            panel_h = len(lines) * line_height + pad * 2
            panel_x = SCREEN_WIDTH - panel_w - 8
            panel_y = 8

            pygame.draw.rect(screen, (0, 0, 0),
                             (panel_x, panel_y, panel_w, panel_h))

            y = panel_y + pad
            for line in lines:
                surf = font.render(line, True, (200, 220, 255))
                screen.blit(surf, (panel_x + pad, y))
                y += line_height

        # critter spawn panel (drawn over world/HUD)
        if critter_panel_visible:
            draw_critter_panel(screen, font, critter_dna_values, critter_count_value)

        # context menu (drawn over everything)
        if context_menu_visible:
            draw_context_menu(screen, font, context_menu_pos)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
