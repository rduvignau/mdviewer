"""Install Md Viewer and its desktop entry for the current Linux user."""
import argparse
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parents[1]
DESKTOP_ID = "local-markdown-viewer.desktop"
MARKER = ".mdviewer-install"
MARKER_TEXT = "Md Viewer managed installation\n"
APPLICATION_FILES = (
    "ALERTS.md", "CREDITS.md", "DIAGRAMS.md", "LICENSE", "MATH.md",
    "NOTEBOOK.ipynb", "WELCOME.md", "requirements-lock.txt", "run.sh", "uninstall.sh",
)
MIME_TYPES = (
    "text/markdown;text/x-markdown;text/plain;text/x-python;application/x-python;"
    "text/x-csrc;text/x-chdr;text/x-c++src;text/x-c++hdr;text/x-java;text/javascript;"
    "application/javascript;application/json;text/x-shellscript;application/x-shellscript;"
    "text/css;text/html;application/xml;text/x-rust;text/x-go;text/x-yaml;application/yaml;"
    "text/x-makefile;application/x-ipynb+json;text/csv;text/tab-separated-values;"
)


def xdg_directory(name, default):
    path = Path(os.environ.get(name, ""))
    return path if path.is_absolute() else Path.home() / default


def desktop_value(value):
    return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def desktop_exec(launcher):
    argument = str(launcher).replace("%", "%%")
    for character in ('\\', '"', '`', '$'):
        argument = argument.replace(character, '\\' + character)
    # Desktop launchers can validate the executable before expanding %% in arguments.
    return 'Exec=/bin/sh ' + desktop_value(f'"{argument}"') + ' %f'


def replace_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        staged = Path(directory) / path.name
        staged.write_text(text, encoding="utf-8")
        if path.exists():
            staged.chmod(path.stat().st_mode & 0o777)
        staged.replace(path)


def update_associations(install):
    path = xdg_directory("XDG_CONFIG_HOME", ".config") / "mimeapps.list"
    path = path.resolve()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = text.splitlines(keepends=True)
    section = ""
    if install and not any(line.strip() == "[Added Associations]" for line in lines):
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines.extend(["\n[Added Associations]\n", f"text/markdown={DESKTOP_ID};\n"])
    else:
        updated = []
        added = False
        for line in lines + ["[]"]:
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                if install and section == "[Added Associations]" and not added:
                    if updated and not updated[-1].endswith("\n"):
                        updated[-1] += "\n"
                    updated.append(f"text/markdown={DESKTOP_ID};\n")
                section = stripped
            key, equals, value = stripped.partition("=")
            if equals and section in {"[Added Associations]", "[Default Applications]"}:
                apps = [app.strip() for app in value.split(";") if app.strip()]
                if install and section == "[Added Associations]" and key.strip() == "text/markdown":
                    added = True
                    if DESKTOP_ID not in apps:
                        line = f"text/markdown={';'.join(apps + [DESKTOP_ID])};\n"
                elif not install and DESKTOP_ID in apps:
                    remaining = [app for app in apps if app != DESKTOP_ID]
                    line = f"{key}={';'.join(remaining)};\n" if remaining else ""
            updated.append(line)
        lines = updated[:-1]
    result = "".join(lines)
    if result != text:
        replace_text(path, result)


def refresh_desktop(applications):
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(applications)], check=False)
    if "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":"):
        commands = ("kbuildsycoca6", "kbuildsycoca5")
        if os.environ.get("KDE_SESSION_VERSION") == "5":
            commands = commands[::-1]
        cache_builder = next((name for name in commands if shutil.which(name)), None)
        if cache_builder:
            subprocess.run([cache_builder], check=False)


def installed_desktop_text(path):
    previous = path.read_text(encoding="utf-8") if path.is_file() else ""
    if path.is_symlink() or (path.exists() and "StartupWMClass=Md Viewer" not in previous.splitlines()):
        raise RuntimeError(f"Refusing to replace an unrelated desktop entry at {path}")
    return previous


def register_desktop(applications, launcher, icon):
    path = applications / DESKTOP_ID
    previous = installed_desktop_text(path)
    entry = f"""[Desktop Entry]
Type=Application
Name=Md Viewer
Comment=Read Markdown, data tables, notebooks, and source code offline
Keywords=Markdown;Reader;MD;Source;Code;Python;My document;Jupyter;Notebook;CSV;TSV;
{desktop_exec(launcher)}
Icon={desktop_value(icon)}
Terminal=false
Categories=Office;Viewer;
MimeType={MIME_TYPES}
StartupNotify=true
StartupWMClass=Md Viewer
"""
    if previous != entry:
        replace_text(path, entry)
    update_associations(install=True)
    refresh_desktop(applications)


def unregister_desktop(applications, launcher):
    path = applications / DESKTOP_ID
    if path.is_symlink() or not path.is_file():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    command = desktop_exec(launcher)
    legacy_command = command.replace("Exec=/bin/sh ", "Exec=", 1)
    if "StartupWMClass=Md Viewer" in lines and (command in lines or legacy_command in lines):
        path.unlink()
        update_associations(install=False)
        refresh_desktop(applications)


@contextmanager
def installation_lock(data):
    data.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(data, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def check_installation_directory(root):
    marker = root / MARKER
    if root.is_symlink() or (root.exists() and
                            (marker.is_symlink() or not marker.is_file() or
                             marker.read_text(encoding="utf-8") != MARKER_TEXT)):
        raise RuntimeError(f"Refusing to use an unmanaged path at {root}")


def launcher_matches(path, target):
    return path.is_symlink() and path.readlink() == target


def install(root, applications, launchers):
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 or newer is required.")
    result = subprocess.run([sys._base_executable, "-I", "-c", "from PyQt5 import QtWebEngineWidgets"],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("Install the system PyQt5 Qt WebEngine package for this Python interpreter. "
                           "On Ubuntu 24.04, install python3-pyqt5.qtwebengine and python3-venv.")
    check_installation_directory(root)
    installed_desktop_text(applications / DESKTOP_ID)
    for path, target in launchers.items():
        if (path.exists() or path.is_symlink()) and not launcher_matches(path, target):
            raise RuntimeError(f"Refusing to replace an unrelated launcher at {path}")

    if not root.exists():
        root.mkdir()
        (root / MARKER).write_text(MARKER_TEXT, encoding="utf-8")
    current = root / "current"
    previous = current.readlink() if current.is_symlink() else None
    payload = Path(tempfile.mkdtemp(prefix="payload-", dir=root))
    try:
        for name in APPLICATION_FILES:
            shutil.copy2(SOURCE / name, payload)
        shutil.copytree(SOURCE / "mdviewer", payload / "mdviewer",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (payload / "tools").mkdir()
        shutil.copy2(__file__, payload / "tools")
        subprocess.run([sys._base_executable, "-m", "venv", "--system-site-packages",
                        str(payload / ".venv")], check=True)
        python = payload / ".venv/bin/python"
        subprocess.run([str(python), "-I", "-m", "pip", "install", "--ignore-installed",
                        "-r", str(payload / "requirements-lock.txt")], check=True)
        subprocess.run([str(payload / "run.sh"), "--version"], check=True,
                       cwd=payload, env={**os.environ, "MDVIEWER_QT_API": "pyqt5"})
        with tempfile.TemporaryDirectory(dir=root) as directory:
            staged = Path(directory) / "current"
            staged.symlink_to(payload.name)
            staged.replace(current)
    finally:
        if not launcher_matches(current, Path(payload.name)):
            shutil.rmtree(payload)

    for path, target in launchers.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not launcher_matches(path, target):
            path.symlink_to(target)
    launcher = next(iter(launchers))
    register_desktop(applications, launcher, current / "mdviewer/assets/app.svg")
    if previous and previous.parent == Path(".") and previous.name.startswith("payload-"):
        old = root / previous
        if old.is_dir() and not old.is_symlink():
            shutil.rmtree(old)
    print(f"Installed Md Viewer. Launch with {launcher}")


def uninstall(root, applications, launchers):
    check_installation_directory(root)
    if root.exists():
        unregister_desktop(applications, next(iter(launchers)))
        for path, target in launchers.items():
            if launcher_matches(path, target):
                path.unlink()
        shutil.rmtree(root)
    print("Md Viewer is uninstalled. Document files and viewer preferences were kept.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall", "desktop-install", "desktop-uninstall"))
    action = parser.parse_args().action
    if os.geteuid() == 0:
        parser.exit(1, "Run this command as your regular user.\n")
    data = xdg_directory("XDG_DATA_HOME", ".local/share")
    applications = data / "applications"
    root = data / "mdviewer"
    bin_directory = Path.home() / ".local/bin"
    launchers = {
        bin_directory / "mdviewer": root / "current/run.sh",
        bin_directory / "mdviewer-uninstall": root / "current/uninstall.sh",
    }
    try:
        if action == "uninstall" and not data.exists():
            return
        with installation_lock(data):
            if action == "install":
                install(root, applications, launchers)
            elif action == "uninstall":
                uninstall(root, applications, launchers)
            elif action == "desktop-install":
                register_desktop(applications, SOURCE / "run.sh", SOURCE / "mdviewer/assets/app.svg")
                print("Registered Md Viewer in Open With.")
            else:
                unregister_desktop(applications, SOURCE / "run.sh")
    except (OSError, RuntimeError, UnicodeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Md Viewer: {error}\n")


if __name__ == "__main__":
    main()
