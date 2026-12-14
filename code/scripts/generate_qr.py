"""Generate the stable mobile-access QR PNG without exposing server secrets."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        import qrcode
    except ModuleNotFoundError:
        print(
            "QR_DEPENDENCY_MISSING: install with "
            'python -m pip install "qrcode[pil]"',
            file=sys.stderr,
        )
        return 2

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(args.url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    image.save(output)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
