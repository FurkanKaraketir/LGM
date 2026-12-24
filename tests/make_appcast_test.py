"""Signs dummy packages with a throwaway key, then checks the feeds and the refusals of make-appcast.py."""
import base64
import importlib.util
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

script = Path(__file__).resolve().parent.parent / "scripts" / "make-appcast.py"
spec = importlib.util.spec_from_file_location("make_appcast", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

S = "{http://www.andymatuschak.org/xml-namespaces/sparkle}"
secret = base64.b64encode(os.urandom(32)).decode()
public_der = m.openssl(m.private_key_pem(secret), "pkey", "-pubout", "-outform", "DER")
cmake = (f'project(LGM VERSION 1.2.3 LANGUAGES CXX)\n'
         f'set(LGM_UPDATE_PUBLIC_KEY "{base64.b64encode(public_der[-32:]).decode()}")')


def refused(*args):
    try:
        m.make_feeds(*args)
    except SystemExit:
        return True
    return False


with tempfile.TemporaryDirectory() as tmp:
    dist = Path(tmp)
    (dist / "pub.der").write_bytes(public_der)
    for suffix, _, _ in m.FEEDS.values():
        (dist / f"LGM-1.2.3-{suffix}").write_bytes(suffix.encode() * 100)

    m.make_feeds("1.2.3", dist, "<p>a ]]> b</p>", secret, cmake)
    for feed, (suffix, _, _) in m.FEEDS.items():
        item = ET.parse(dist / feed).find("channel/item")
        enclosure = item.find("enclosure")
        assert item.findtext(S + "version") == "1.2.3"
        assert enclosure.get("url").endswith(f"/v1.2.3/LGM-1.2.3-{suffix}")
        (dist / "sig").write_bytes(base64.b64decode(enclosure.get(S + "edSignature")))
        subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-keyform", "DER",
                        "-inkey", dist / "pub.der", "-sigfile", dist / "sig", "-in", dist / f"LGM-1.2.3-{suffix}"],
                       check=True)

    assert refused("1.2.4", dist, "", secret, cmake), "tag and app version differ"
    assert refused("1.2.3", dist, "", base64.b64encode(os.urandom(32)).decode(), cmake), "wrong key"
print("ok")
