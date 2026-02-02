import sys
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import subprocess
import threading
from collections import deque
import os
from fastapi.responses import PlainTextResponse

app = FastAPI()

# ---------------- STATE ----------------
if os.name == "nt":  # Windows
    VENV_PYTHON = os.path.join("venv", "Scripts", "python.exe")
else:  # Linux / Ubuntu VPS
    VENV_PYTHON = os.path.join("venv", "bin", "python")

processes = {
    "main": None,
    "kernel": None
}

LOG_FILES = {
    "main": "main_logging.txt",
    "kernel": "kernal_logging.txt"
}


def stream_logs(name, process, logfile_path):
    with open(logfile_path, "a", encoding="utf-8") as f:
        for line in iter(process.stdout.readline, ''):
            f.write(line)
            f.flush()


def start_script(name, file, dataset=None):

    if processes[name] and processes[name].poll() is None:
        return False

    logfile = LOG_FILES[name]

    # ⭐ OVERWRITE OLD LOG FILE
    open(logfile, "w", encoding="utf-8").close()

    process = subprocess.Popen(
        [VENV_PYTHON, "-u", "-X", "utf8", file, dataset],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    processes[name] = process

    thread = threading.Thread(
        target=stream_logs,
        args=(name, process, logfile)
    )
    thread.daemon = True
    thread.start()

    return True

def stop_script(name):

    process = processes.get(name)

    if not process:
        return False, "Not started"

    if process.poll() is not None:
        return False, "Already stopped"

    try:
        process.terminate()

        try:
            process.wait(timeout=5)
        except:
            process.kill()

        processes[name] = None
        return True, "Stopped successfully"

    except Exception as e:
        return False, str(e)


# ---------------- API ROUTES ----------------

@app.post("/start/main/{dataset}")
def start_main(dataset: str):
    ok = start_script("main", "main.py", dataset.upper())
    return {"started": ok}


@app.post("/start/kernel/{dataset}")
def start_kernel(dataset: str):
    ok = start_script("kernel", "kernal_boy.py", dataset.upper())
    return {"started": ok}


@app.get("/logs/main", response_class=PlainTextResponse)
def get_main_logs():
    if not os.path.exists("main_logging.txt"):
        return ""

    with open("main_logging.txt", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/logs/kernel", response_class=PlainTextResponse)
def get_kernel_logs():
    if not os.path.exists("kernal_logging.txt"):
        return ""

    with open("kernal_logging.txt", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/status")
def status():
    return {
        "main_running": processes["main"] and processes["main"].poll() is None,
        "kernel_running": processes["kernel"] and processes["kernel"].poll() is None
    }

@app.post("/stop/main")
def stop_main():
    ok, msg = stop_script("main")
    return {"stopped": ok, "message": msg}


@app.post("/stop/kernel")
def stop_kernel():
    ok, msg = stop_script("kernel")
    return {"stopped": ok, "message": msg}

