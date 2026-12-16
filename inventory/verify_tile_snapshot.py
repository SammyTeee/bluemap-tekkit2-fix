"""Check saved multipart, glass-cable and pipe samples in a rendered snapshot."""
import argparse
from pathlib import Path
from verify_powered_quarry import rendered_material

SAMPLES = (
    ('assets/tekkit2_snapshot/textures/blocks/redalloy.png', (-479, 111, 221)),
    ('assets/tekkit2_snapshot/textures/blocks/cable_153.png', (-456, 84, 162)),
    ('assets/tekkit2_snapshot/textures/blocks/pipe_gold_item.png', (-449, 64, 144)),
    ('assets/tekkit2_snapshot/textures/blocks/pipe_cobblestone_item.png', (-456, 82, 169)),
)

parser = argparse.ArgumentParser()
parser.add_argument('data', type=Path)
args = parser.parse_args()
for texture, position in SAMPLES:
    vertices = rendered_material(args.data, texture, {position}).get(position, set())
    if not vertices:
        raise SystemExit(f'Missing {texture} geometry at {position}')
    if texture.endswith('/redalloy.png'):
        x_values = {round(p[0] - position[0], 5) for p in vertices}
        if not x_values <= {0.9375, 1.0}:
            raise SystemExit(f'Wall wire is not on the east face: {x_values}')
    if texture.endswith('/pipe_gold_item.png'):
        heights = {round(p[1] - position[1], 5) for p in vertices}
        if not {0.0, 1.0} <= heights:
            raise SystemExit(f'Gold pipe does not connect vertically: {heights}')
print('Verified wall wire, glass cable, gold pipe and cobblestone pipe in the rendered world.')
