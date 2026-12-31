"""El metainfo del Flatpak debe declarar la versión de package.json.

`flatpak info` muestra como versión el último `<release>` del metainfo. Si al
cortar una versión se olvida actualizarlo, la app instalada dice una versión
vieja aunque el binario sea la nueva.
"""
import json
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
METAINFO = (
    RAIZ / "packaging" / "flatpak" / "io.github.lpardo303.CatFlip.metainfo.xml"
)


def test_metainfo_flatpak_usa_la_version_de_package_json():
    version = json.loads((RAIZ / "package.json").read_text(encoding="utf-8"))["version"]
    raiz = ET.parse(METAINFO).getroot()
    releases = raiz.findall("./releases/release")
    assert releases, "el metainfo no declara ninguna release"

    ultima = releases[0]
    assert ultima.get("version") == version
    assert date.fromisoformat(ultima.get("date", ""))
