import logging
import requests
import os
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import yaml
from dotenv import load_dotenv
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetMikoAuthenticationException,
    NetMikoTimeoutException,
)

# ---------------------------------------------------------------------
# Load config
# ---------------------------------------------------------------------

load_dotenv()

with open("config.yaml", encoding="utf-8") as f:
    CONFIG = yaml.safe_load(f)

with open("routers.yaml", encoding="utf-8") as f:
    ROUTERS = yaml.safe_load(f)["routers"]

with open("credentials.yaml", encoding="utf-8") as f:
    CREDENTIALS = yaml.safe_load(f)["credentials"]

# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

BACKUP_DIR = Path(CONFIG["backup"]["directory"])
EXPORT_COMMAND = CONFIG["backup"]["export_command"]

BACKUP_DIR.mkdir(exist_ok=True)

Path(CONFIG["logging"]["file"]).parent.mkdir(exist_ok=True)

# ---------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, CONFIG["logging"]["level"]),
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(CONFIG["logging"]["file"], encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

# ---------------------------------------------------------------------
# Build connection
# ---------------------------------------------------------------------

def build_device(router: dict) -> dict:
    cred = CREDENTIALS[router["credentials"]]

    device = {
        "device_type": router["device_type"],
        "host": router["host"],
        "port": router.get("port", 22),
        "username": os.getenv(cred["username_env"]),
    }

    auth_type = cred.get("auth", "password")

    # ---------------- SSH KEY ----------------
    if auth_type == "key":
        key_file = os.getenv(cred["key_env"])

        if not key_file:
            raise ValueError(f"No SSH key path for {router['name']}")

        device.update({
            "use_keys": True,
            "key_file": key_file,
        })

    # ---------------- PASSWORD ----------------
    else:
        password = os.getenv(cred["password_env"])

        if not password:
            raise ValueError(f"No password for {router['name']}")

        device["password"] = password

    return device

# ---------------------------------------------------------------------
# Backup single router
# ---------------------------------------------------------------------

def backup_router(router: dict):

    device = build_device(router)

    filename = BACKUP_DIR / router["name"] / "export.rsc"
    filename.parent.mkdir(parents=True, exist_ok=True)

    try:
        logging.info("Connecting to %s", router["host"])

        conn = ConnectHandler(**device)

        config = conn.send_command(EXPORT_COMMAND)

        # remove first line (MikroTik header)
        lines = config.splitlines()
        if lines:
            config = "\n".join(lines[1:])

        with open(filename, "w", encoding="utf-8") as f:
            f.write(config)

        conn.disconnect()

        logging.info("Saved %s", filename)

        return True, router["name"]

    except NetMikoAuthenticationException:
        logging.error("Auth failed: %s", router["host"])
        return False, router["name"]

    except NetMikoTimeoutException:
        logging.error("Timeout: %s", router["host"])
        return False, router["name"]

    except Exception as e:
        logging.exception("Error %s", e)
        return False, router["name"]

# ---------------------------------------------------------------------
# Git
# ---------------------------------------------------------------------

def git_has_changes():
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True,
        text=True,
    )
    return bool(result.stdout.strip())


def git_push():
    if not CONFIG["git"]["enabled"]:
        return

    if not git_has_changes():
        logging.info("No changes")
        return

    subprocess.run(["git", "add", "."], check=True)

    subprocess.run(
        ["git", "commit", "-m", CONFIG["git"]["commit_message"]],
        check=True,
    )

    subprocess.run(
        ["git", "push", CONFIG["git"]["remote"], CONFIG["git"]["branch"]],
        check=True,
    )

    logging.info("Git updated")

# ---------------------------------------------------------------------
# Parallel execution
# ---------------------------------------------------------------------

def run_backups():
    results = []

    workers = CONFIG.get("workers", 5)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(backup_router, r) for r in ROUTERS]

        for f in as_completed(futures):
            results.append(f.result())

    return results

# ---------------------------------------------------------------------
# Telegram (optional)
# ---------------------------------------------------------------------

def send_telegram(message: str):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        logging.warning("Telegram config missing in .env")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(
            url,
            json={"chat_id": chat_id, "text": message},
            timeout=10
        )

        if response.status_code != 200:
            logging.error(f"Telegram error {response.status_code}: {response.text}")

    except Exception as e:
        logging.exception(f"Telegram send failed: {e}")

# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------

def main():

    results = run_backups()

    success = sum(1 for r in results if r[0])
    failed = len(results) - success

    git_push()

    msg = f"MikroTik backup done: OK={success}, FAIL={failed}"
    logging.info(msg)

    send_telegram(msg)


if __name__ == "__main__":
    main()