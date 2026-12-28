import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sync  # noqa: E402

# Made-up values
KEY = "9f1c2d3e-aaaa-4bbb-8ccc-1234567890ab"
SECRET = "sup3rS3cretValue42"
PACKED = base64.b64encode(json.dumps({"torbox": KEY}).encode()).decode()


def addon(instance, name, enabled=True, kind="custom", **options):
    return {"type": kind, "instanceId": instance, "enabled": enabled, "options": {"name": name, **options}}


def config(**extra):
    return {
        "uuid": KEY,
        "tmdbApiKey": SECRET,
        "addonName": "Test",
        "someFutureField": SECRET,
        "parentConfig": {"uuid": KEY, "password": SECRET},
        "profiles": [{"id": "x", "name": "Someone"}],
        "proxy": {"credentials": SECRET, "url": "https://proxy.example.com"},
        "services": [{"id": "torbox", "enabled": True, "credentials": {"apiKey": KEY}}],
        "presets": [
            addon("aaa", "Open", manifestUrl="https://open.example.com/manifest.json"),
            addon("bbb", "Packed", manifestUrl=f"https://packed.example.com/{PACKED}/manifest.json"),
            addon("ccc", "Home", manifestUrl="http://192.168.1.9:8002/manifest.json"),
            addon("ddd", "Indexer", False, "newznab", api={"url": "https://nzb.example.com/api", "apiKey": SECRET}),
            addon("eee", "Diary", False, manifestUrl="https://diary.example.com/manifest.json"),
            addon("fff", "Mine", manifestUrl="https://aio.example.org/manifest.json"),
        ],
        "catalogModifications": [
            {"id": "aaa1234.top", "type": "movie", "name": "Top"},
            {"id": "eee1234.diary", "type": "movie", "name": "Someone's diary"},
        ],
        "variants": [
            {"id": "debrid", "script": f'enable presets[instanceId="ddd"] # Indexer\nset services[id=torbox].credentials.apiKey = "{KEY}"'},
            {"id": "private", "script": 'use variant debrid\nenable presets[instanceId="eee"]'},
        ],
        **extra,
    }


class Sanitise(unittest.TestCase):
    def setUp(self):
        self.raw = config()
        self.public, self.incomplete = sync.sanitise(self.raw, {"aio.example.org"})
        self.text = json.dumps(self.public)

    def names(self):
        return [p["options"]["name"] for p in self.public["presets"]]

    def test_no_secret_survives(self):
        for secret in (KEY, SECRET, PACKED, "Someone"):
            self.assertNotIn(secret, self.text)
        sync.check(self.public, sync.private_values(self.raw))

    def test_unknown_fields_are_dropped(self):
        for field in ("someFutureField", "parentConfig", "profiles", "proxy", "uuid"):
            self.assertNotIn(field, self.public)

    def test_personal_addons_are_dropped(self):
        self.assertEqual(self.names(), ["Open", "Packed", "Indexer"])
        self.assertEqual([c["name"] for c in self.public["catalogModifications"]], ["Top"])

    def test_addons_needing_a_key_are_turned_off(self):
        self.assertEqual(self.incomplete, ["Packed", "Indexer"])
        packed = self.public["presets"][1]
        self.assertFalse(packed["enabled"])
        self.assertEqual(packed["options"]["manifestUrl"], "https://packed.example.com/manifest.json")

    def test_variants(self):
        self.assertEqual([v["id"] for v in self.public["variants"]], ["debrid"])
        self.assertNotIn("credentials", self.public["variants"][0]["script"])

    def test_finds_secrets_packed_in_links(self):
        self.assertIn(KEY, sync.private_values({"manifestUrl": f"https://a.example.com/{PACKED}/manifest.json"}))


class Check(unittest.TestCase):
    def test_refuses_leaks(self):
        for text in (
            f"note {SECRET}",
            f"https://a.example.com/{PACKED}/manifest.json",
            "id 9f1c2d3e-aaaa-4bbb-8ccc-1234567890ab",
            "0123456789abcdef0123456789abcdef",
            "http://192.168.1.9:8002/",
            "someone@example.com",
        ):
            with self.subTest(text), self.assertRaises(sync.Leak) as caught:
                sync.check({"field": text}, {SECRET})
            self.assertNotIn(text, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
