"""Round-robin credentials. Per-key slots are shared by WFST workers on a POSIX host."""
import asyncio
from contextlib import asynccontextmanager
import hashlib
import os
from pathlib import Path
import tempfile
import time

try:
    import fcntl
except ImportError:  # Non-POSIX hosts still coordinate tasks within this client.
    fcntl = None


class CredentialUnavailable(Exception):
    pass


class CredentialPool:
    def __init__(self, config):
        self.config = config
        self.values = {}
        if not config.api_keys and config.env_file:
            try:
                with open(config.env_file, encoding="utf-8") as stream:
                    from dotenv import dotenv_values
                    self.values = dotenv_values(stream=stream, interpolate=False)
            except FileNotFoundError:
                pass  # An exported key also works without a file.
        self.cursor = 0
        self.denied = set()
        self.active = {}
        self.ready_at = {}
        self.directory = None

    def _keys(self):
        if self.config.api_keys:
            return self.config.api_keys
        name = self.config.api_key_env
        list_name = name + "_LIST"
        listed = os.environ.get(list_name, self.values.get(list_name)) or ""
        keys = tuple(dict.fromkeys(k.strip() for k in listed.split(",") if k.strip()))
        if keys:
            return keys
        key = os.environ.get(name, self.values.get(name)) or ""
        return (key.strip(),) if key.strip() else ()

    def _key_path(self, key):
        if self.directory is None:
            directory = Path(tempfile.gettempdir()) / f"prompt-lite-keys-{os.getuid()}"
            directory.mkdir(mode=0o700, exist_ok=True)
            stat = directory.stat()
            if directory.is_symlink() or stat.st_uid != os.getuid() or stat.st_mode & 0o077:
                raise PermissionError(f"Expected a private worker directory: {directory}")
            self.directory = directory
        return self.directory / hashlib.sha256(key.encode()).hexdigest()

    def _claim(self, key, number):
        token = (key, number)
        if token in self.active or self.ready_at.get(key, 0) > time.time():
            return False
        slot = None
        if fcntl is not None:
            path = self._key_path(key)
            # Slot zero uses the original filename. A crashed worker releases its flock.
            slot = (path if number == 0 else path.with_suffix(f".{number}")).open("a+b")
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with path.with_suffix(".cooldown").open("a+b") as timer:
                    fcntl.flock(timer, fcntl.LOCK_SH)
                    timer.seek(0)
                    self.ready_at[key] = float(timer.read() or 0)
                if self.ready_at[key] > time.time():
                    slot.close()
                    return False
            except BlockingIOError:
                slot.close()
                return False
            except BaseException:
                slot.close()
                raise
        self.active[token] = slot
        return True

    def cooldown(self, key, seconds):
        deadline = max(self.ready_at.get(key, 0), time.time() + seconds)
        if fcntl is not None:
            with self._key_path(key).with_suffix(".cooldown").open("a+b") as timer:
                fcntl.flock(timer, fcntl.LOCK_EX)
                timer.seek(0)
                deadline = max(deadline, float(timer.read() or 0))
                timer.seek(0)
                timer.truncate()
                timer.write(str(deadline).encode("ascii"))
        self.ready_at[key] = deadline

    def _next_slot(self, keys):
        # Fill one slot on each key before using the next slot on any key.
        for number in range(self.config.per_key_concurrency):
            for offset in range(len(keys)):
                index = (self.cursor + offset) % len(keys)
                key = keys[index]
                if key not in self.denied and self._claim(key, number):
                    self.cursor = (index + 1) % len(keys)
                    return key, number
        return None

    @asynccontextmanager
    async def acquire(self, allow_anonymous=False):
        keys = self._keys()
        if not keys:
            if not allow_anonymous:
                name = self.config.api_key_env
                raise CredentialUnavailable(f"Missing credential in {name} or {name}_LIST")
            yield "", False
            return

        while True:
            token = self._next_slot(keys)
            if token is not None:
                try:
                    yield token[0], True
                finally:
                    slot = self.active.pop(token)
                    if slot is not None:
                        slot.close()
                return
            remaining = [key for key in keys if key not in self.denied]
            if not remaining:
                raise CredentialUnavailable("All configured credentials rejected by endpoint (HTTP 401)")
            # Busy slots can also be released by another WFST process.
            earliest = min(self.ready_at.get(key, 0) for key in remaining)
            await asyncio.sleep(max(0.05, earliest - time.time()))
