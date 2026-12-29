#!/usr/bin/env python3
"""Draw the pictures for user accounts:  gen.py OUT_DIR [SIZE]

One folder for each pack. Plasma's own Users page finds them there, and so does
Settings > Personal > Picture.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QByteArray, Qt  # noqa: E402
from PyQt6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PyQt6.QtSvg import QSvgRenderer  # noqa: E402

from packs import PACKS  # noqa: E402


def main():
    out, size = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 384
    app = QGuiApplication(sys.argv[:1])  # noqa: F841
    n = 0
    for pack, pictures in PACKS.items():
        (out / pack).mkdir(parents=True, exist_ok=True)
        for name, svg in pictures.items():
            q = QSvgRenderer(QByteArray(svg.encode()))
            if not q.isValid():
                sys.exit(f"{pack}/{name} is not a picture")
            i = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
            i.fill(Qt.GlobalColor.black)
            p = QPainter(i)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            q.render(p)
            p.end()
            i.convertToFormat(QImage.Format.Format_RGB32).save(str(out / pack / f"{name}.png"), "PNG", 60)
            n += 1
    print(f"{n} pictures in {len(PACKS)} packs")


if __name__ == "__main__":
    main()
