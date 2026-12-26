#!/usr/bin/env python3
"""Sign the update packages in a release and write the feeds Sparkle and WinSparkle read.

Usage: SPARKLE_PRIVATE_KEY=... make-appcast.py VERSION DIST_DIR NOTES_HTML

SPARKLE_PRIVATE_KEY is the base64 key exported by Sparkle's `generate_keys -x`. Needs OpenSSL 3+.
"""
import base64
import os
import re
import subprocess
import sys
from email.utils import formatdate
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS = "https://github.com/FurkanKaraketir/LGM/releases/download"
MACOS = "      <sparkle:minimumSystemVersion>13.0</sparkle:minimumSystemVersion>\n"
FEEDS = {  # feed: (package suffix, extra item XML, extra enclosure attributes)
    "appcast-macos-arm64.xml": ("macos-arm64-portable.zip", MACOS, ""),
    "appcast-macos-x86_64.xml": ("macos-x86_64-portable.zip", MACOS, ""),
    "appcast-windows.xml": ("win64-setup.exe", "", ' sparkle:os="windows-x64" sparkle:installerArguments="/SILENT"'),
}


def openssl(key_pem, *args):
    return subprocess.run(["openssl", *args], input=key_pem, stdout=subprocess.PIPE, check=True).stdout


def private_key_pem(secret):
    seed = base64.b64decode(secret, validate=True)
    if len(seed) != 32:
        raise SystemExit("SPARKLE_PRIVATE_KEY is not a base64 32-byte Ed25519 key.")
    der = bytes.fromhex("302e020100300506032b657004220420") + seed  # PKCS#8 header for Ed25519
    return b"-----BEGIN PRIVATE KEY-----\n" + base64.b64encode(der) + b"\n-----END PRIVATE KEY-----\n"


def make_feeds(version, dist, notes, secret, cmake):
    # Either mismatch would reach every installed copy: an endless update loop, or updates that never verify.
    built = re.search(r"project\(LGM VERSION ([\d.]+)", cmake).group(1)
    if built != version:
        raise SystemExit(f"Tag is {version} but CMakeLists.txt builds {built}.")
    key = private_key_pem(secret)
    public = base64.b64encode(openssl(key, "pkey", "-pubout", "-outform", "DER")[-32:]).decode()
    if public != re.search(r'LGM_UPDATE_PUBLIC_KEY "([^"]+)"', cmake).group(1):
        raise SystemExit("SPARKLE_PRIVATE_KEY does not match LGM_UPDATE_PUBLIC_KEY in CMakeLists.txt.")

    notes = notes.replace("]]>", "]]&gt;")
    for feed, (suffix, item, attributes) in FEEDS.items():
        package = dist / f"LGM-{version}-{suffix}"
        signature = base64.b64encode(
            openssl(key, "pkeyutl", "-sign", "-rawin", "-inkey", "/dev/stdin", "-in", str(package))).decode()
        (dist / feed).write_text(f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle">
  <channel>
    <title>LGM</title>
    <item>
      <title>LGM {version}</title>
      <pubDate>{formatdate()}</pubDate>
      <sparkle:version>{version}</sparkle:version>
      <sparkle:shortVersionString>{version}</sparkle:shortVersionString>
{item}      <description><![CDATA[{notes}]]></description>
      <enclosure url={quoteattr(f"{DOWNLOADS}/v{version}/{package.name}")} length="{package.stat().st_size}" \
type="application/octet-stream" sparkle:edSignature="{signature}"{attributes}/>
    </item>
  </channel>
</rss>
""", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    secret = os.environ.get("SPARKLE_PRIVATE_KEY", "").strip()
    if not secret:
        raise SystemExit("SPARKLE_PRIVATE_KEY is not set: installed copies would never see this release.")
    make_feeds(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]).read_text(encoding="utf-8"), secret,
               (ROOT / "CMakeLists.txt").read_text(encoding="utf-8"))
