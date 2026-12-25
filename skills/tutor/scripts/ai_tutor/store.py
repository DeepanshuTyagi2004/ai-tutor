"""Subject folders, the config file, locking, and safe JSON loading and saving.

This is the only module that writes learner data, so every write goes through
a temporary file and os.replace, and a file that cannot be read is never
overwritten.
"""
import contextlib
import json
import os
import re
import tempfile
import time
import unicodedata
import uuid
from datetime import date
from pathlib import Path

SCHEMA = 1
STATE_FILE = "state.json"
SUBJECT_FOLDERS = (
    "specialists", "sessions", "lessons", "assignments", "tests", "interviews",
)
MAX_SLUG = 80
LOCK_WAIT = 5.0  # seconds to wait for another writer
LOCK_STALE = 30.0  # a lock older than this was left behind by a dead process

_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ID_RULE = "lower-case letters a-z, digits and single hyphens between them"
_WINDOWS_RESERVED = re.compile(r"\A(con|prn|aux|nul|com[0-9]|lpt[0-9])\Z")


class TutorError(Exception):
    """An error whose message is shown to the learner."""


# --- names and dates ------------------------------------------------------


def slugify(name: str) -> str:
    """Turn a subject name into a folder name that is safe on every system."""
    text = unicodedata.normalize("NFKC", name).lower()
    text = text.replace("+", "plus").replace("#", "sharp")
    kept = "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text)
    slug = "-".join(kept.split())[:MAX_SLUG].rstrip("-")
    if not any(unicodedata.category(c)[0] in "LN" for c in slug):
        raise TutorError("The subject name %r has no letters or numbers." % name)
    if _WINDOWS_RESERVED.match(slug):
        raise TutorError("Windows reserves the folder name %r. Use another name." % slug)
    return slug


def is_id(text) -> bool:
    """True for a concept id or area name. They go on command lines."""
    return isinstance(text, str) and bool(_ID.match(text))


def check_id(text: str, what: str) -> None:
    if not is_id(text):
        raise TutorError("%r is not %s: use only %s." % (text, what, ID_RULE))


def today() -> date:
    """Today's date. AI_TUTOR_TODAY overrides it for tests."""
    value = os.environ.get("AI_TUTOR_TODAY")
    if not value:
        return date.today()
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise TutorError("AI_TUTOR_TODAY must be YYYY-MM-DD, not %r." % value)


# --- files ----------------------------------------------------------------


def _retry(action):
    """Windows refuses to replace or open a file another process holds briefly."""
    for delay in (0.01, 0.05, 0.1, 0.2, 0.4):
        try:
            return action()
        except PermissionError:
            time.sleep(delay)
    return action()


def _atomic_write(path: Path, content: bytes) -> None:
    handle, temporary = tempfile.mkstemp(
        prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        _retry(lambda: os.replace(temporary, str(path)))
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)


def _encode(data) -> bytes:
    try:
        text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
        return (text + "\n").encode("utf-8")
    except (TypeError, ValueError, RecursionError) as error:
        raise TutorError("Refusing to save data that is not valid JSON: %s" % error)


def _save(path: Path, content: bytes) -> None:
    """Replace `path`, keeping its previous content as `<name>.bak`."""
    if path.exists():
        _atomic_write(path.with_name(path.name + ".bak"), _retry(path.read_bytes))
    _atomic_write(path, content)


def write_text(path: Path, content: str) -> None:
    """Atomically replace a generated file with UTF-8 text. No backup is kept."""
    try:
        encoded = content.encode("utf-8")
    except UnicodeError as error:
        raise TutorError("Refusing to save text that is not valid Unicode: %s" % error)
    _atomic_write(Path(path), encoded)


def _reject_constant(name):
    raise ValueError("%s is not valid JSON" % name)


def _parse(path: Path):
    text = _retry(path.read_bytes).decode("utf-8-sig")
    return json.loads(text, parse_constant=_reject_constant)


def read_json(path: Path, check=None) -> dict:
    """Read a JSON object. `check(data)` raises ValueError if it is damaged."""
    path = Path(path)
    try:
        data = _parse(path)
        if not isinstance(data, dict):
            raise ValueError("it does not hold a JSON object")
        if check:
            check(data)
    except FileNotFoundError:
        raise TutorError("%s does not exist." % path)
    except (ValueError, RecursionError) as error:
        raise TutorError(
            "%s is damaged (%s). Nothing was changed. The previous version is "
            "in %s.bak." % (path, error, path.name)
        )
    return data


# --- locking --------------------------------------------------------------


def _is_stale(lock: Path) -> bool:
    try:
        return time.time() - lock.lstat().st_mtime > LOCK_STALE
    except OSError:
        return False


def _create(path: Path, content: str) -> None:
    handle = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(content)


def _break_stale_lock(lock: Path) -> None:
    """Remove an abandoned lock.

    A second lock guards the removal. Without it, two waiting processes could
    both see the old lock, and the slower one would delete the new lock that
    the faster one had just created.
    """
    if not _is_stale(lock):
        return
    breaker = lock.with_name(lock.name + ".break")
    try:
        _create(breaker, "")
    except OSError:
        if _is_stale(breaker):
            with contextlib.suppress(OSError):
                breaker.unlink()
        return
    try:
        if _is_stale(lock):
            with contextlib.suppress(OSError):
                lock.unlink()
    finally:
        with contextlib.suppress(OSError):
            breaker.unlink()


@contextlib.contextmanager
def locked(path: Path):
    """Hold the lock for `path` (state.json uses state.lock).

    Yields a function that says whether this process still holds the lock.
    The lock is not reentrant.
    """
    lock = Path(path).with_suffix(".lock")
    token = uuid.uuid4().hex
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            _create(lock, token)
            break
        except (FileExistsError, PermissionError) as error:
            _break_stale_lock(lock)
            if time.monotonic() >= deadline:
                raise TutorError(
                    "Could not lock %s (%s). Another session may be saving. "
                    "Try again." % (path, error)
                )
            time.sleep(0.02)

    def owned() -> bool:
        try:
            return lock.read_text(encoding="utf-8") == token
        except (OSError, UnicodeError):
            return False

    try:
        yield owned
    finally:
        if owned():
            with contextlib.suppress(OSError):
                _retry(lock.unlink)


def write_json(path: Path, data: dict) -> None:
    """Create or replace a JSON file under its lock.

    Do not call this inside edit_json for the same file.
    """
    path = Path(path)
    content = _encode(data)
    with locked(path):
        if path.exists():
            read_json(path)  # never overwrite a damaged file
        _save(path, content)


def create_json(path: Path, data: dict) -> None:
    """Create a JSON file under its lock. An existing file is left as it is."""
    path = Path(path)
    content = _encode(data)
    with locked(path):
        if not path.exists():
            _save(path, content)


@contextlib.contextmanager
def edit_json(path: Path, check=None):
    """Lock a JSON file, yield its data, and save it if no exception occurs."""
    path = Path(path)
    if not path.is_file():  # before locking, so nothing is created
        raise TutorError("%s does not exist." % path)
    with locked(path) as owned:
        data = read_json(path, check)
        original = _encode(data)
        yield data
        if check:
            try:
                check(data)
            except ValueError as error:
                raise TutorError("Refusing to save %s: %s." % (path, error))
        content = _encode(data)
        if content == original:  # keep the backup of the last real change
            return
        if not owned():
            raise TutorError(
                "Another session took over %s. Nothing was saved. Try again." % path
            )
        _save(path, content)


# --- subject state --------------------------------------------------------


def _check_state(state: dict) -> None:
    schema = state.get("schema")
    if type(schema) is int and schema > SCHEMA:
        raise TutorError(
            "This subject was saved by a newer version of AI Tutor. Please "
            "update the plugin."
        )
    if type(schema) is not int or schema != SCHEMA:
        raise ValueError("unknown schema")
    for key, kind in (
        ("subject", str),
        ("concepts", dict),
        ("evidence", list),
        ("sessions", list),
    ):
        if not isinstance(state.get(key), kind):
            raise ValueError("%r is missing or has the wrong type" % key)


def _state_path(folder: Path) -> Path:
    path = Path(folder) / STATE_FILE
    if not path.is_file():
        raise TutorError("%s is not a subject folder: it has no state.json." % folder)
    return path


def load(folder: Path) -> dict:
    return read_json(_state_path(folder), _check_state)


@contextlib.contextmanager
def edit(folder: Path):
    """Lock the subject's state, yield it, and save it if no exception occurs."""
    with edit_json(_state_path(folder), _check_state) as state:
        yield state


def _has_notes(folder: Path, session: str) -> bool:
    """True if sessions/ already holds <id>.md or <id>-....md."""
    return any(
        path.name == session + ".md" or path.name.startswith(session + "-")
        for path in (Path(folder) / "sessions").glob("*.md")
    )


def new_session(state: dict, today: date, folder: "Path | None" = None) -> str:
    """Append and return the next session id for `today`, such as 2026-12-26-1.

    With `folder`, an id that already has notes there is skipped: notes can be
    written without Python, and a new session must not take them over.
    """
    prefix = today.isoformat() + "-"
    numbers = [
        int(session[len(prefix):])
        for session in state["sessions"]
        if session.startswith(prefix)
    ]
    number = max(numbers, default=0) + 1
    while folder is not None and _has_notes(folder, prefix + str(number)):
        number += 1
    session = prefix + str(number)
    state["sessions"].append(session)
    return session


def _is_record(base: Path, target: Path) -> bool:
    """True for state.json, points.json or a backup of one: never a source."""
    records = [base / STATE_FILE, base / (STATE_FILE + ".bak")]
    for name in ("points.json", "points.json.bak"):
        records.extend(base.glob("lessons/*/" + name))
    # samefile, because some file systems ignore case.
    return any(path.exists() and target.samefile(path) for path in records)


def check_source(folder: Path, source: str) -> Path:
    """Resolve a path, relative to the subject folder, to a file inside it."""
    refused = TutorError(
        "The source %r must be an existing file, given relative to %s and "
        "inside it, and not state.json, points.json or a backup of one."
        % (source, folder)
    )
    relative = Path(source)
    if relative.anchor:  # absolute, or a Windows drive or root
        raise refused
    try:
        base = Path(folder).resolve()
        target = (base / relative).resolve()
        target.relative_to(base)
        if not target.is_file() or _is_record(base, target):
            raise refused
    except (OSError, ValueError, RuntimeError):
        raise refused
    return target


def specialist_path(folder: Path, area: str) -> Path:
    """The file of one area. It must be a real file inside specialists/."""
    check_id(area, "an area name such as system-design (no folder or `.md`)")
    slugify(area)  # refuses names Windows reserves and names that are too long
    if len(area) > MAX_SLUG:
        raise TutorError("The area name %r is too long." % area)
    name = "specialists/%s.md" % area
    try:
        # Not resolved, so a specialists/ symlink that leads elsewhere is refused.
        specialists = Path(folder).resolve() / "specialists"
        target = (specialists / (area + ".md")).resolve()
        target.relative_to(specialists)
        if not target.exists():
            raise TutorError("%s does not exist in %s." % (name, folder))
        if target.is_file():
            return target
    except (OSError, ValueError, RuntimeError):
        pass
    raise TutorError("%s must be a file inside the specialists folder." % name)


# --- subject folders and the remembered root ------------------------------


def _new_state(slug: str) -> dict:
    return {
        "schema": SCHEMA,
        "subject": slug,
        "concepts": {},
        "evidence": [],
        "sessions": [],
    }


def _subject_path(root: Path, name: str):
    """(slug, the folder it names), under a root that must exist."""
    slug = slugify(name)
    root = Path(root).expanduser()
    if not root.is_dir():
        raise TutorError("The root folder %s does not exist." % root)
    return slug, root.resolve() / slug


def _adopt_problem(folder: Path) -> "str | None":
    """Why `folder` cannot be adopted, or None if it can."""
    if not folder.is_dir():
        return "There is no folder %s to adopt. Run init without --adopt." % folder
    if os.path.lexists(str(folder / STATE_FILE)):
        return "%s already has state.json, so there is nothing to adopt." % folder
    if os.path.lexists(str(folder / (STATE_FILE + ".bak"))):
        return (
            "%s has state.json.bak but no state.json. Restore state.json from the "
            "backup; adopting would start the levels again." % folder
        )
    if not (folder / "profile.md").is_file():
        return "%s has no profile.md, so it is not a subject to adopt." % folder
    for name in SUBJECT_FOLDERS:
        path = folder / name
        if os.path.lexists(str(path)) and not path.is_dir():
            return "%s must be a folder. Move that file, then try again." % path
    return None


def adopt_subject(root: Path, name: str) -> Path:
    """Add state.json and missing folders to a subject started without Python."""
    slug, folder = _subject_path(root, name)
    problem = _adopt_problem(folder)
    if problem:
        raise TutorError(problem)
    for subfolder in SUBJECT_FOLDERS:
        (folder / subfolder).mkdir(exist_ok=True)
    create_json(folder / STATE_FILE, _new_state(slug))
    return folder


def init_subject(root: Path, name: str) -> Path:
    """Create a new subject folder under an existing root. Never overwrites."""
    slug, folder = _subject_path(root, name)
    try:
        folder.mkdir()
    except FileExistsError:
        advice = "Continue that subject or use another name."
        if _adopt_problem(folder) is None:
            advice = (
                "It was started without Python: run init again with --adopt to "
                "add state.json and keep its files."
            )
        raise TutorError("%s already exists. %s" % (folder, advice))
    try:
        write_json(folder / STATE_FILE, _new_state(slug))
        (folder / "tests").mkdir()
    except BaseException:
        with contextlib.suppress(OSError):
            folder.rmdir()  # only succeeds while it is still empty
        raise
    return folder


def _config_path() -> Path:
    override = os.environ.get("AI_TUTOR_CONFIG")
    if override:
        return Path(override)
    return Path.home() / ".ai-tutor" / "config.json"


def remembered_root() -> "Path | None":
    """The last root folder used, or None if unknown or gone."""
    try:
        root = read_json(_config_path()).get("root")
        if isinstance(root, str) and Path(root).is_absolute() and Path(root).is_dir():
            return Path(root)
    except (TutorError, OSError, ValueError, RuntimeError):
        pass
    return None


def remember_root(root: Path) -> bool:
    """Save the root folder. Returns False if the config cannot be written."""
    try:
        config = _config_path()
        config.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(config, _encode({"root": str(Path(root).resolve())}))
    except (TutorError, OSError, RuntimeError):
        return False
    return True


def _is_subject(folder: Path) -> bool:
    """True for our subject folders, including damaged ones."""
    path = folder / STATE_FILE
    try:
        if not path.is_file():
            return False
    except OSError:  # an unreadable folder must not hide its neighbours
        return False
    try:
        if (folder / (STATE_FILE + ".bak")).is_file():
            return True
        data = _parse(path)
    except (OSError, ValueError, RecursionError):
        return True  # there, but unreadable or damaged
    # Other projects also keep a state.json.
    return isinstance(data, dict) and "schema" in data and "subject" in data


def is_safe_path(path: Path) -> bool:
    """False if the path holds what a shell could read as more than a name."""
    text = str(path)
    refused = "$`\"\u201c\u201d\u201e"  # PowerShell also ends a string at a curly quote
    if os.sep != "\\":  # Windows separates with it
        refused += "\\"
    return text.splitlines() == [text] and not any(c in text for c in refused)


def _subjects_in(folder: Path) -> list:
    try:
        return sorted(child for child in folder.iterdir() if _is_subject(child))
    except OSError:
        return []


def find_subjects(cwd: Path) -> list:
    """The current folder, else its children, else those under the remembered root."""
    cwd = Path(cwd).resolve()
    if _is_subject(cwd):
        return [cwd]
    found = _subjects_in(cwd)
    if found:
        return found
    root = remembered_root()
    return _subjects_in(root) if root else []
