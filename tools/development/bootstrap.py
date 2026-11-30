import subprocess


def main() -> int:
    result = subprocess.run(["uv", "lock"], check=False)
    if result.returncode:
        return result.returncode
    return subprocess.call(["uv", "sync", "--all-packages", "--all-groups"])


if __name__ == "__main__":
    raise SystemExit(main())
