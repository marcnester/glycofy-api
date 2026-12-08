"""Verify official Debian OpenSSL runtime metadata and native library fingerprints."""

import hashlib
import json
import re
import ssl
import sys
from pathlib import Path


def main():
    record = next(
        p for p in Path("/var/lib/dpkg/status").read_text().split("\n\n") if p.startswith("Package: libssl3t64\n")
    )
    version = next(line.removeprefix("Version: ") for line in record.splitlines() if line.startswith("Version: "))
    loaded_version = re.match(r"OpenSSL (\d+)\.(\d+)\.(\d+)", ssl.OPENSSL_VERSION)
    assert loaded_version is not None
    assert tuple(map(int, loaded_version.groups())) >= (3, 5, 10)
    assert "+glycofy" not in version
    assert ssl.create_default_context().get_ca_certs()
    assert ssl.HAS_TLSv1_3
    libraries = {}
    for name in ("libssl.so.3", "libcrypto.so.3"):
        paths = [path for root in ("/usr/lib", "/lib") for path in Path(root).glob("*/" + name)]
        assert paths, f"Missing native library: {name}"
        libraries[name] = hashlib.sha256(paths[0].read_bytes()).hexdigest()
    proof = {"package_version": version, "libraries": libraries}
    manifest = Path("/openssl-runtime.json")
    if "--record-build" in sys.argv:
        manifest.write_text(json.dumps(proof))
    else:
        assert json.loads(manifest.read_text()) == proof
        print("Official OpenSSL package, TLS support and runtime library fingerprints verified")


if __name__ == "__main__":
    main()
