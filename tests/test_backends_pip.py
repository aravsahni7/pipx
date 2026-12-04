from __future__ import annotations

import stat
import subprocess
from functools import partial
from itertools import groupby
from typing import TYPE_CHECKING, Final

import pytest

from harness import SKIP_IF_WINDOWS
from pipx.backends.pip import PipBackend, subprocess_post_check_handle_pip_error
from pipx.fanout import fan_out
from pipx.paths import CTX

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture, MockType


def test_pip_error_logs_of_concurrent_failures_stay_whole(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(CTX, "log_file", tmp_path / "cmd.log")
    tags: Final[str] = "ABCDEFGH"

    def fail(tag: str) -> None:
        output: Final[str] = f"{tag * 79}\n" * 2000
        subprocess_post_check_handle_pip_error(subprocess.CompletedProcess([], 1, output, output), streamed=False)

    fan_out([partial(fail, tag) for tag in tags], sequential=False)

    lines: Final[list[str]] = (tmp_path / "cmd_pip_errors.log").read_text(encoding="utf-8").splitlines()
    blocks: Final[list[str]] = [tag for tag, _ in groupby(line[0] for line in lines if line[:1] in set(tags))]
    assert sorted(blocks) == sorted(tags)


@SKIP_IF_WINDOWS
@pytest.mark.usefixtures("permissive_umask")
def test_pip_error_log_is_owner_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(CTX, "log_file", tmp_path / "cmd.log")

    subprocess_post_check_handle_pip_error(subprocess.CompletedProcess([], 1, "out", "err"), streamed=False)

    assert stat.S_IMODE((tmp_path / "cmd_pip_errors.log").stat().st_mode) == 0o600


def test_pip_runs_in_the_pipx_home_not_the_venv_root(tmp_path: Path, mocker: MockerFixture) -> None:
    run: Final[MockType] = mocker.patch(
        "pipx.backends.pip.run_subprocess",
        autospec=True,
        return_value=subprocess.CompletedProcess(args=[], returncode=0, stdout="[]", stderr=""),
    )
    backend: Final[PipBackend] = PipBackend()
    venv_root: Final[Path] = tmp_path / "app"
    venv_python: Final[Path] = venv_root / "bin" / "python"

    backend.install(venv_root=venv_root, venv_python=venv_python, requirements=["app"], pip_args=[], verbose=False)
    backend.upgrade_packaging_libraries(venv_python, pip_args=[])
    backend.list_outdated(venv_root=venv_root, venv_python=venv_python, index_args=[], exclude=[])

    # installed wheels unpack data files into the venv root, where pip would read them as relative paths
    assert [call.kwargs["run_dir"] for call in run.call_args_list] == [str(CTX.home)] * 3
