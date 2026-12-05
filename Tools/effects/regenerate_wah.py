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


def regenerate():
    controls = [
        ('Depth', 100, 50), ('Rate', 100, 30), ('Volume', 100, 50), ('Low', 100, 25),
        ('Q', 100, 70), ('High', 100, 60), ('Sync', 1, 0),
    ]
    crier_source = EFFECTS / 'custom' / 'crier_fx1'
    rate_curve = None
    for group, (slot, digest) in CRIER_BINS.items():
        relative = f'{group}/{slot:02d}_Crier.bin'
        binary = (EFFECTS / 'stock' / relative).read_bytes()
        if sha256(binary).hexdigest() != digest:
            raise ValueError(f'Unexpected stock image for {relative}')
        curve = struct.unpack_from('<256f', binary, 0x100c)
        if rate_curve is None:
            rate_curve = curve
        elif curve != rate_curve:
            raise ValueError(f'Rate curve differs in {relative}')

        directory = EFFECTS / 'custom' / f'crier_{group.lower()}'
        directory.mkdir(parents=True, exist_ok=True)
        filename = 'crier.c' if directory == crier_source else '../crier_fx1/crier.c'
        meta = {
            'name': 'Crier', 'groups': [group], 'sources': [filename], 'rewrite_of': relative,
            'params': [dict(name=name, max=maximum, default=default)
                       for name, maximum, default in controls],
        }
        (directory / 'effect.json').write_text(json.dumps(meta, indent=2) + '\n')

    lines = [
        '/* Stock Crier rate control, extracted by Tools/effects/regenerate_wah.py. */',
        'static const float rate_curve[256] = {',
    ]
    for index in range(0, len(rate_curve), 4):
        values = [value.hex().replace('0000000p', 'p') + 'f'
                  for value in rate_curve[index:index + 4]]
        lines.append('    ' + ', '.join(values) + ',')
    lines.append('};')
    (crier_source / 'rate_curve.h').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    regenerate()
