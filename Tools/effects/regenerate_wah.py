"""Extract the stock wah control curves and write the slot metadata."""

from hashlib import sha256
from pathlib import Path
import json
import struct


EFFECTS = Path(__file__).resolve().parents[2] / 'Effects'
CRIER_BINS = {
    'FX1': (9, '22162570b2a41b7bf0aec78f0a21a57f1b9f49a6b9538521af6c826aa83fa96a'),
    'FX2_DRV': (25, 'c089607cf479a30ce6cb99013dc15ea803ddb8843b7774f2788f9730f3fe0583'),
    'FX3_MOD': (20, '16e6bfbd07265be887c828a8ffaa39b026dc57b492ed9b6e0ad51d615d14f84f'),
}

TOUCHER_BINS = {
    'FX1': (8, '5a2ff86d6eac8e2f79788f7f78e96d2f5b6f02c10f116b3db68441a8f80c6cc6'),
    'FX2_DRV': (24, '2c8e06e98ad3a3fdc8084894ba6efd3321da0368e67eb5edce8e9df24360a230'),
    'FX3_MOD': (19, 'dc5b18f7087632afcb37c43dbf9154118a408cca0356811aa80f4533bade43f5'),
}


def write_metadata(name, bins, controls):
    source = f'{name.lower()}_fx1'
    filename = f'{name.lower()}.c'
    images = {}
    for group, (slot, digest) in bins.items():
        relative = f'{group}/{slot:02d}_{name}.bin'
        binary = (EFFECTS / 'stock' / relative).read_bytes()
        if sha256(binary).hexdigest() != digest:
            raise ValueError(f'Unexpected stock image for {relative}')
        directory = EFFECTS / 'custom' / f'{name.lower()}_{group.lower()}'
        directory.mkdir(parents=True, exist_ok=True)
        meta = {
            'name': name, 'groups': [group],
            'sources': [filename if directory.name == source else f'../{source}/{filename}'],
            'rewrite_of': relative,
            'params': [dict(name=label, max=maximum, default=default)
                       for label, maximum, default in controls],
        }
        (directory / 'effect.json').write_text(json.dumps(meta, indent=2) + '\n')
        images[relative] = binary
    return images


def regenerate():
    controls = [
        ('Depth', 100, 50), ('Rate', 100, 30), ('Volume', 100, 50), ('Low', 100, 25),
        ('Q', 100, 70), ('High', 100, 60), ('Sync', 1, 0),
    ]
    rate_curve = None
    for relative, binary in write_metadata('Crier', CRIER_BINS, controls).items():
        curve = struct.unpack_from('<256f', binary, 0x100c)
        if rate_curve is None:
            rate_curve = curve
        elif curve != rate_curve:
            raise ValueError(f'Rate curve differs in {relative}')

    lines = [
        '/* Stock Crier rate control, extracted by Tools/effects/regenerate_wah.py. */',
        'static const float rate_curve[256] = {',
    ]
    for index in range(0, len(rate_curve), 4):
        values = [value.hex().replace('0000000p', 'p') + 'f'
                  for value in rate_curve[index:index + 4]]
        lines.append('    ' + ', '.join(values) + ',')
    lines.append('};')
    (EFFECTS / 'custom' / 'crier_fx1' / 'rate_curve.h').write_text('\n'.join(lines) + '\n')

    controls = [
        ('Sens', 100, 50), ('Range', 100, 80), ('Q', 100, 50), ('Mix', 100, 100), ('Mode', 1, 0),
    ]
    write_metadata('Toucher', TOUCHER_BINS, controls)


if __name__ == '__main__':
    regenerate()
