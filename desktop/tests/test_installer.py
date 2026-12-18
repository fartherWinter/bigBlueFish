import subprocess

import pytest

from bluefish.paths import ROOT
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


@pytest.mark.parametrize("blocked", [False, True])
def test_upgrade_backs_up_before_installing(installer, tmp_path, blocked):
    profile = tmp_path / "test-profile"
    files = ("settings.ini", "memory.json", "sessions/shenshen/history.json")
    (tmp_path / "BigBlueFish.exe").touch()
    for name in files:
        path = profile / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"旧版数据：{name}", encoding="utf-8")
    backups = profile / "backups"
    if blocked:
        backups.touch()
    result = subprocess.run([installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                             "/NOICONS", "/CHECKONLY=1", f"/DIR={tmp_path}"], check=not blocked, timeout=60)
    for name in files:
        assert (profile / name).read_text(encoding="utf-8") == f"旧版数据：{name}"
    if blocked:
        assert result.returncode == 7
        assert not (tmp_path / "README.md").exists()
    else:
        assert (tmp_path / "README.md").is_file()
        backup, = backups.glob("before-*")
        for name in files:
            assert (backup / name).read_bytes() == (profile / name).read_bytes()
