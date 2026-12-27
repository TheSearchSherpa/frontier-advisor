"""No shell interpolation, EOF on stdin, bounded output and elapsed time."""
import os
import signal
import subprocess
import threading
import time
from pathlib import Path


def terminate_tree(proc):
    if os.name == "nt":
        # Best-effort process-tree cleanup; not a Windows Job Object security boundary.
        subprocess.run(["taskkill.exe", "/PID", str(proc.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=5, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if proc.poll() is None:
        proc.kill()


def execute(argv, cwd, input_path, timeout, output_limit=262144, env=None):
    start = time.monotonic()
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    chunks = [bytearray(), bytearray()]
    overflow = threading.Event()

    def drain(stream, target):
        try:
            while True:
                chunk = stream.read(4096)
                if not chunk:
                    return
                remaining = output_limit - len(target)
                target.extend(chunk[:max(0, remaining)])
                if len(chunk) > remaining:
                    overflow.set()
                    return
        finally:
            stream.close()

    proc = None
    threads = []
    status = None
    loop_completed = False
    try:
        try:
            with open(input_path, "rb") if input_path else open(os.devnull, "rb") as source:
                proc = subprocess.Popen(argv, cwd=str(cwd), stdin=source,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        shell=False, env=env, **flags)
        except OSError as exc:
            return {"status": "unavailable", "exit_code": None, "stdout": "", "stderr": str(exc), "elapsed_seconds": 0}
        # Cleanup protection includes partially constructed/started drain threads.
        for stream, buf in zip((proc.stdout, proc.stderr), chunks):
            thread = threading.Thread(target=drain, args=(stream, buf), daemon=True)
            threads.append(thread)
            thread.start()
        while proc.poll() is None or any(t.is_alive() for t in threads):
            if overflow.is_set():
                status = "output_limit"
                break
            if time.monotonic() - start >= timeout:
                status = "timeout"
                break
            time.sleep(0.02)
        loop_completed = True
    finally:
        if proc is not None and (not loop_completed or status or proc.poll() is None):
            try:
                terminate_tree(proc)
            except (OSError, subprocess.TimeoutExpired):
                proc.kill()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        for thread in threads:
            if thread.ident is not None:
                thread.join(timeout=0.2)
        if proc is not None and not any(t.is_alive() for t in threads):
            proc.stdout.close()
            proc.stderr.close()
    if overflow.is_set():
        status = "output_limit"
    return {"status": status or ("completed" if proc.returncode == 0 else "failed"),
            "exit_code": proc.poll(), "stdout": chunks[0].decode("utf-8", errors="replace"),
            "stderr": chunks[1].decode("utf-8", errors="replace"),
            "elapsed_seconds": round(time.monotonic() - start, 3)}
