import re
import subprocess
from datetime import date

import pytest
from PySide6.QtCore import QSettings

from bluefish.diving import Dive
from bluefish.paths import ROOT
from bluefish.postoffice import PostOffice
from bluefish.starbook import STARBOOK, StarCard, read_cards
from bluefish.tides import MAIL
from prepare import INNO

COMPILER = INNO / "ISCC.exe"


@pytest.fixture(scope="module")
def installer(tmp_path_factory):
    if not COMPILER.is_file():
        pytest.skip("Run prepare.py --installer to test the Windows installer")
    output = tmp_path_factory.mktemp("installer")
    # Keep the real installer code and documentation, omitting only the frozen payload.
    script = (ROOT / "BigBlueFish.iss").read_text(encoding="utf-8")
    script = "\n".join(line for line in script.splitlines() if not line.startswith('Source: "dist\\'))
    subprocess.run([COMPILER, "--quiet", f"--output-dir={output}", "-"], cwd=ROOT,
                   input=script.encode("utf-8"), check=True, timeout=60)
    return output / "BigBlueFish-Setup.exe"


def v3_profile(profile):
    # Keep the old keys and wire format literal, independent of current serializers.
    profile.mkdir()
    settings = QSettings(str(profile / "settings.ini"), QSettings.IniFormat)
    settings.setValue("stories/postoffice/v1",
                      '{"pending":{"route":"moon","sent_on":"2026-12-29","hinted":false},"received":["sea"]}')
    settings.setValue("stories/starbook/v1", '[[[3,0,2],"2026-12-28",true]]')
    settings.setValue("stories/diving/drawing", "partial")
    settings.sync()
    assert settings.status() == QSettings.NoError
    files = ("settings.ini", "memory.json", "sessions/shenshen/history.json")
    for name in files[1:]:
        path = profile / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"旧版数据：{name}", encoding="utf-8")
    return {name: (profile / name).read_bytes() for name in files}


def check_profile(profile, originals):
    for name, data in originals.items():
        assert (profile / name).read_bytes() == data
    settings = QSettings(str(profile / "settings.ini"), QSettings.IniFormat)
    assert PostOffice.loads(settings.value(MAIL)) == PostOffice(
        pending="moon", sent_on=date(2026, 12, 29), received=frozenset({"sea"}))
    assert read_cards(settings.value(STARBOOK)) == (StarCard((3, 0, 2), date(2026, 12, 28), True),)
    assert Dive(settings).saved == "partial"


@pytest.mark.parametrize("blocked", [False, True])
def test_upgrade_backs_up_before_installing(installer, tmp_path, blocked):
    profile = tmp_path / "test-profile"
    (tmp_path / "BigBlueFish.exe").touch()
    originals = v3_profile(profile)
    backups = profile / "backups"
    if blocked:
        backups.touch()
    result = subprocess.run([installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                             "/NOICONS", "/CHECKONLY=1", f"/DIR={tmp_path}"], check=not blocked, timeout=60)
    check_profile(profile, originals)
    if blocked:
        assert result.returncode == 7
        assert not (tmp_path / "README.md").exists()
    else:
        assert (tmp_path / "README.md").is_file()
        backup, = backups.glob("before-*")
        assert re.fullmatch(r"before-3\.1\.0-\d{8}-\d{6}", backup.name)
        check_profile(backup, originals)
