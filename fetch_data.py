"""Download and verify the official FMA metadata archive."""

import argparse
import ssl
from hashlib import sha1
from pathlib import Path
from urllib.request import urlopen

import certifi

URL = "https://os.unil.cloud.switch.ch/fma/fma_metadata.zip"
PUBLISHED_SHA1 = "f0df49ffe5f2a6008d7dc83c6915b31835dfe733"


def fetch(path):
    """Verify the published checksum before moving the download into place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".download")
    digest = sha1()
    trust = ssl.create_default_context()
    trust.load_verify_locations(cafile=certifi.where())
    try:
        with urlopen(URL, timeout=60, context=trust) as response, temporary.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != PUBLISHED_SHA1:
            raise ValueError("The download did not match the FMA checksum.")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/fma_metadata.zip"))
    args = parser.parse_args()
    fetch(args.output)
    print(f"Saved {args.output}")
