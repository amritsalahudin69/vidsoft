import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from integration.tsavskill_visual import host_contract, STABLE_EOL_FILES

def sha(b):return hashlib.sha256(b).hexdigest()

class StableGate(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.pinned={"scene.md":sha(b"contract\n"),"routing.md":sha(b"routing\n")}
        for p,b in (("scene.md",b"contract\n"),("routing.md",b"routing\n")):
            (self.root/p).write_bytes(b)
        self.patch=patch("integration.tsavskill_visual.HOST_FILES",self.pinned)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.files=dict(self.pinned)
    def release(self,version="2.0.0",status="STABLE"):
        (self.root/"RELEASE_MANIFEST.json").write_text(json.dumps({"version":version,"status":status,"files":self.files}),encoding="utf-8")
    def test_stable_exact(self):
        self.release()
        self.assertEqual(host_contract(self.root)["release_integrity"]["status"],"PASS")
    def test_rc1_preserved(self):
        self.release("2.0.0-rc.1","CANDIDATE_NOT_STABLE")
        self.assertEqual(host_contract(self.root)["version"],"2.0.0-rc.1")
    def test_stable_status_required(self):
        self.release(status="CANDIDATE_NOT_STABLE")
        with self.assertRaises(ValueError):host_contract(self.root)
    def test_routing_contract_drift(self):
        self.release()
        (self.root/"routing.md").write_bytes(b"routing\r\n")
        with self.assertRaises(ValueError):host_contract(self.root)
    def test_known_line_endings_reported_not_pass(self):
        rel="CHANGELOG.md";self.assertIn(rel,STABLE_EOL_FILES)
        (self.root/rel).write_bytes(b"notes\n")
        self.files[rel]=sha(b"notes\r\n");self.release()
        r=host_contract(self.root)
        self.assertEqual(r["routing_contract_integrity"],"PASS")
        self.assertEqual(r["release_integrity"]["status"],"FAIL_LINE_ENDINGS")
        self.assertEqual(r["release_integrity"]["known_eol_mismatches"],[rel])
    def test_unexpected_drift_blocks(self):
        (self.root/"CHANGELOG.md").write_bytes(b"changed\n")
        self.files["CHANGELOG.md"]=sha(b"notes\r\n");self.release()
        with self.assertRaises(ValueError):host_contract(self.root)
    def test_outside_scope_line_endings_block(self):
        (self.root/"other.md").write_bytes(b"notes\n")
        self.files["other.md"]=sha(b"notes\r\n");self.release()
        with self.assertRaises(ValueError):host_contract(self.root)
    def test_unsafe_path_blocks(self):
        self.files["../outside"]=sha(b"untrusted");self.release()
        with self.assertRaises(ValueError):host_contract(self.root)
    def test_manifest_hash_drift_blocks(self):
        self.files["routing.md"]=sha(b"fake");self.release()
        with self.assertRaises(ValueError):host_contract(self.root)
