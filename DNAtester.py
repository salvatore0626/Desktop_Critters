import pygame
import sys
import math

pygame.init()

WIDTH, HEIGHT = 900, 840
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DNA Triangles with Hover Highlights")

FONT = pygame.font.SysFont("consolas", 18)
SMALL_FONT = pygame.font.SysFont("consolas", 14)

BACKGROUND_COLOR = (20, 20, 30)
SLIDER_TRACK_COLOR = (80, 80, 110)
SLIDER_HANDLE_COLOR = (200, 200, 240)
TEXT_COLOR = (230, 230, 245)
GROUP_COLORS = [
    (120, 180, 255),   # group 1 color
    (180, 255, 180),   # group 2 color
    (255, 210, 140),   # group 3 color
]

HIGHLIGHT_COLOR = (255, 255, 255)
STAT_BAR_BG = (50, 50, 70)
STAT_BAR_FILL = (140, 210, 255)
STAT_BAR_FILL_HIGHLIGHT = (255, 230, 120)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


class Slider:
    def __init__(self, x, y, w, label, color, initial=1.0 / 3.0):
        self.x = x
        self.y = y
        self.w = w
        self.h = 16
        self.label = label
        self.color = color
        self.value = initial  # display only; real values are in dna_vals

    @property
    def handle_x(self):
        return int(self.x + self.value * self.w)

    def mouse_value(self, mx):
        t = (mx - self.x) / float(self.w)
        return clamp01(t)

    def is_hovered(self, mx, my):
        return self.y - 6 <= my <= self.y + self.h + 6 and self.x <= mx <= self.x + self.w

    def draw(self, surface, highlight=False):
        label_color = HIGHLIGHT_COLOR if highlight else self.color

        # Label
        label_surf = FONT.render(f"{self.label}: {self.value:.2f}", True, label_color)
        surface.blit(label_surf, (self.x, self.y - 20))

        # Track
        track_color = SLIDER_TRACK_COLOR if not highlight else (120, 120, 170)
        pygame.draw.rect(surface, track_color, (self.x, self.y, self.w, self.h), border_radius=4)

        # Handle
        hx = self.handle_x
        handle_color = SLIDER_HANDLE_COLOR if not highlight else (240, 240, 255)
        pygame.draw.rect(surface, handle_color, (hx - 5, self.y - 4, 10, self.h + 8), border_radius=4)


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


def compute_stats(dna):
    """
    Accepts either CritterWorldV3-style lowercase DNA keys:
      vision/smell/agility, size/strength/smart, meat/grass/insects
    OR the older DNAtester-style TitleCase keys:
      Vision/Smell/Agility, Size/Strength/Smart, Meat/Grass/Insects

    Returns the same stat math + factor keys as CritterWorldV3.
    """

    def g(lower_key, upper_key, default=0.0):
        if lower_key in dna:
            return float(dna.get(lower_key, default))
        return float(dna.get(upper_key, default))

    visionF, smellF, agilityF = normalize3(
        g("vision", "Vision"), g("smell", "Smell"), g("agility", "Agility")
    )
    sizeF, strengthF, smartF = normalize3(
        g("size", "Size"), g("strength", "Strength"), g("smart", "Smart")
    )
    meatF, grassF, insectF = normalize3(
        g("meat", "Meat"), g("grass", "Grass"), g("insects", "Insects")
    )

    # Perception
    vision = clamp01(0.7 * visionF + 0.3 * smartF)
    smell  = clamp01(0.9 * smellF  + 0.1 * smartF)

    # Movement & body
    speed = clamp01(0.85 * agilityF + 0.15 * (1.0 - sizeF))
    energy_cap = clamp01(sizeF)
    might = clamp01(0.6 * strengthF + 0.25 * sizeF + 0.15 * agilityF)

    # Metabolism & stealth
    metabolism = clamp01((sizeF + agilityF + smartF) / 3.0)
    stealth = clamp01(0.3 * agilityF + 0.2 * smartF + 0.5 * (1.0 - sizeF))

    # Lifespan & babies
    lifespan = clamp01(0.4 * sizeF + 0.35 * (1.0 - metabolism) + 0.25 * (1.0 - agilityF))
    babies   = clamp01(0.5 * metabolism + 0.4 * (1.0 - sizeF) + 0.1 * agilityF)

    # Diet
    grass_eff  = clamp01(grassF)
    meat_eff   = clamp01(meatF)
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

        # Factors (CritterWorldV3 names)
        "visionF": visionF, "smellF": smellF, "agilityF": agilityF,
        "sizeF": sizeF, "strengthF": strengthF, "smartF": smartF,
        "meatF": meatF, "grassF": grassF, "insectF": insectF,

        # Back-compat so nothing explodes if something still references "sightF"
        "sightF": smellF,
    }


def draw_dna_triangle(surface, cx, cy, size, w1, w2, w3, labels, color, highlighted_label=None):
    """
    Draw an equilateral triangle and a barycentric point.
    Highlight one corner label if highlighted_label matches.
    """
    h = size * math.sqrt(3) / 2.0
    p1 = (cx, cy - h / 2.0)                 # top
    p2 = (cx - size / 2.0, cy + h / 2.0)    # bottom-left
    p3 = (cx + size / 2.0, cy + h / 2.0)    # bottom-right

    pygame.draw.polygon(surface, color, [p1, p2, p3], width=2)

    x = w1 * p1[0] + w2 * p2[0] + w3 * p3[0]
    y = w1 * p1[1] + w2 * p2[1] + w3 * p3[1]
    pygame.draw.circle(surface, color, (int(x), int(y)), 6)

    label1, label2, label3 = labels
    off = 16

    # helper
    def draw_label(text, pos, is_highlight):
        col = HIGHLIGHT_COLOR if is_highlight else color
        surf = SMALL_FONT.render(text, True, col)
        surface.blit(surf, pos)

    draw_label(label1,
               (p1[0] - SMALL_FONT.size(label1)[0] / 2, p1[1] - off),
               highlighted_label == label1)
    draw_label(label2,
               (p2[0] - SMALL_FONT.size(label2)[0] - 4, p2[1]),
               highlighted_label == label2)
    draw_label(label3,
               (p3[0] + 4, p3[1]),
               highlighted_label == label3)


def draw_stat_bar(surface, x, y, label, value, highlight=False):
    """Draw a labeled horizontal bar for a 0–1 stat and return new y."""
    bar_w = 220
    bar_h = 14

    text = f"{label}: {value:.2f}"
    label_color = HIGHLIGHT_COLOR if highlight else TEXT_COLOR
    label_surf = SMALL_FONT.render(text, True, label_color)
    surface.blit(label_surf, (x, y))
    bar_x = x
    bar_y = y + 18

    # background
    pygame.draw.rect(surface, STAT_BAR_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=3)
    # filled part
    fill_w = int(bar_w * clamp01(value))
    fill_color = STAT_BAR_FILL_HIGHLIGHT if highlight else STAT_BAR_FILL
    pygame.draw.rect(surface, fill_color, (bar_x, bar_y, fill_w, bar_h), border_radius=3)

    return bar_y + bar_h + 8


def main():
    clock = pygame.time.Clock()

    slider_width = 250
    left_x = 40
    gap_y = 60

    sliders = []

    # Slider/gene order matters for mapping
    gene_names = [
        "Vision", "Smell", "Agility",
        "Size", "Strength", "Smart",
        "Meat", "Grass", "Insects"
    ]

    # Group 1: Vision / Smell / Agility
    labels1 = ["Vision", "Smell", "Agility"]
    for i, label in enumerate(labels1):
        sliders.append(Slider(left_x, 60 + i * gap_y, slider_width, label, GROUP_COLORS[0]))

    # Group 2: Size / Strength / Smart
    labels2 = ["Size", "Strength", "Smart"]
    for i, label in enumerate(labels2):
        sliders.append(Slider(left_x, 60 + (i + 3) * gap_y, slider_width, label, GROUP_COLORS[1]))

    # Group 3: Meat / Grass / Insects
    labels3 = ["Meat", "Grass", "Insects"]
    for i, label in enumerate(labels3):
        sliders.append(Slider(left_x, 60 + (i + 6) * gap_y, slider_width, label, GROUP_COLORS[2]))

    # Which stats each gene influences (by stat key name)
    gene_effects = {
        "Vision": ["Vision"],
        "Smell": ["Smell"],
        "Agility": ["Speed", "Might", "Metabolism", "Stealth", "Lifespan", "Babies"],
        "Size": ["Speed", "EnergyCap", "Might", "Metabolism", "Stealth", "Lifespan", "Babies"],
        "Strength": ["Might"],
        "Smart": ["Vision", "Smell", "Metabolism", "Stealth"],
        "Meat": ["MeatEff"],
        "Grass": ["GrassEff"],
        "Insects": ["InsectEff"],
    }

    dna_vals = [1.0 / 3.0] * 9
    active_slider_index = None
    hovered_slider_index = None

    running = True
    while running:
        mx, my = pygame.mouse.get_pos()
        hovered_slider_index = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, s in enumerate(sliders):
                    if s.is_hovered(mx, my):
                        active_slider_index = i
                        group_idx = i // 3
                        idx_in_group = i % 3
                        target_val = s.mouse_value(mx)
                        adjust_group_even(dna_vals, group_idx * 3, idx_in_group, target_val)
                        break

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                active_slider_index = None

            elif event.type == pygame.MOUSEMOTION and active_slider_index is not None:
                i = active_slider_index
                s = sliders[i]
                group_idx = i // 3
                idx_in_group = i % 3
                target_val = s.mouse_value(mx)
                adjust_group_even(dna_vals, group_idx * 3, idx_in_group, target_val)

        # Hover detection (independent of clicks)
        for i, s in enumerate(sliders):
            if s.is_hovered(mx, my):
                hovered_slider_index = i
                break

        SCREEN.fill(BACKGROUND_COLOR)

        # update slider display
        for i, s in enumerate(sliders):
            s.value = dna_vals[i]

        # Titles
        g1 = FONT.render("Group 1: Vision / Smell / Agility", True, GROUP_COLORS[0])
        g2 = FONT.render("Group 2: Size / Strength / Smart", True, GROUP_COLORS[1])
        g3 = FONT.render("Group 3: Meat / Grass / Insects", True, GROUP_COLORS[2])
        SCREEN.blit(g1, (left_x, 20))
        SCREEN.blit(g2, (left_x, 20 + 3 * gap_y))
        SCREEN.blit(g3, (left_x, 20 + 6 * gap_y))

        # Draw sliders with hover highlight
        for i, s in enumerate(sliders):
            highlight = (i == hovered_slider_index)
            s.draw(SCREEN, highlight=highlight)

        # DNA dict
        dna = {
            "Vision": dna_vals[0],
            "Smell": dna_vals[1],
            "Agility": dna_vals[2],
            "Size": dna_vals[3],
            "Strength": dna_vals[4],
            "Smart": dna_vals[5],
            "Meat": dna_vals[6],
            "Grass": dna_vals[7],
            "Insects": dna_vals[8],
        }
        stats = compute_stats(dna)

        # Which gene (name) is hovered
        hovered_gene = gene_names[hovered_slider_index] if hovered_slider_index is not None else None
        affected_stats = set(gene_effects.get(hovered_gene, [])) if hovered_gene else set()

        # Stats with bars on the right
        stats_x = left_x + slider_width + 80
        y = 40
        title = FONT.render("Derived Stats (0–1)", True, TEXT_COLOR)
        SCREEN.blit(title, (stats_x, y))
        y += 30

        # (label, key) list for main stats
        main_stats = [
            ("Vision", "Vision"),
            ("Smell", "Smell"),
            ("Speed", "Speed"),
            ("Energy", "EnergyCap"),
            ("Might", "Might"),
            ("Metabolism", "Metabolism"),
            ("Stealth", "Stealth"),
            ("Lifespan", "Lifespan"),
            ("Babies", "Babies"),
        ]
        for label, key in main_stats:
            value = stats[key]
            highlight = key in affected_stats
            y = draw_stat_bar(SCREEN, stats_x, y, label, value, highlight=highlight)

        y += 8
        diet_title = SMALL_FONT.render("Diet efficiency (0–1)", True, TEXT_COLOR)
        SCREEN.blit(diet_title, (stats_x, y))
        y += 20

        diet_stats = [
            ("Grass", "GrassEff"),
            ("Meat", "MeatEff"),
            ("Insects", "InsectEff"),
        ]
        for label, key in diet_stats:
            value = stats[key]
            highlight = key in affected_stats
            y = draw_stat_bar(SCREEN, stats_x, y, label, value, highlight=highlight)

        # DNA triangles
        tri_y = 710
        tri_size = 180

        draw_dna_triangle(
            SCREEN,
            cx=int(WIDTH * 0.16),
            cy=tri_y,
            size=tri_size,
            w1=stats["visionF"],
            w2=stats["sightF"],
            w3=stats["agilityF"],
            labels=("Vision", "Smell", "Agility"),
            color=GROUP_COLORS[0],
        )

        draw_dna_triangle(
            SCREEN,
            cx=int(WIDTH * 0.514),
            cy=tri_y,
            size=tri_size,
            w1=stats["sizeF"],
            w2=stats["strengthF"],
            w3=stats["smartF"],
            labels=("Size", "Strength", "Smart"),
            color=GROUP_COLORS[1],
        )

        draw_dna_triangle(
            SCREEN,
            cx=int(WIDTH * 0.818),
            cy=tri_y,
            size=tri_size,
            w1=stats["meatF"],
            w2=stats["grassF"],
            w3=stats["insectF"],
            labels=("Meat", "Grass", "Insects"),
            color=GROUP_COLORS[2],
        )

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()