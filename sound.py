from pathlib import Path
import shutil
import subprocess
import sys


class Sound:

    def __init__(self, folder=None):
        folder = folder or Path(__file__).parent / "assets" / "sound"
        self.files = {}
        for name in ("bgm", "jump", "shoot", "hurt", "clear"):
            for ext in (".ogg", ".wav"):
                candidate = folder / (name + ext)
                if candidate.is_file():
                    self.files[name] = candidate
                    break
        self.player = shutil.which("ffplay") if self.files else None
        self.processes = {}
        if self.files and not self.player:
            print("Sound: install FFmpeg with ffplay on PATH to enable audio.", file=sys.stderr)

    def play(self, name):
        if not self.player or name not in self.files:
            return
        previous = self.processes.get(name)
        if previous and previous.poll() is None:
            return
        args = [self.player, "-loglevel", "error", "-nodisp", "-autoexit"]
        if name == "bgm":
            args.extend(["-loop", "0"])
        args.extend(["-i", str(self.files[name])])
        try:
            self.processes[name] = subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as error:
            print(f"Sound: {error}", file=sys.stderr)
            self.player = None

    def close(self):
        for process in self.processes.values():
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        self.processes.clear()
