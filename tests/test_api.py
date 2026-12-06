import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
import storage
import ecosystem_core
from api import app, extract_artifacts


class TestTaskPilotAPI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old_db = storage.DB
        storage.DB = Path(self.tmp.name) / "test_api.db"
        self.addCleanup(setattr, storage, "DB", self.old_db)

        self.old_ws = os.environ.get("TASKPILOT_WORKSPACE")
        self.ws_dir = Path(self.tmp.name) / "ws"
        os.environ["TASKPILOT_WORKSPACE"] = str(self.ws_dir)

        def restore():
            if self.old_ws is None:
                os.environ.pop("TASKPILOT_WORKSPACE", None)
            else:
                os.environ["TASKPILOT_WORKSPACE"] = self.old_ws

        self.addCleanup(restore)

        storage.initialize()
        ecosystem_core.init_db()
        self.client = TestClient(app)

    def test_get_status(self):
        res = self.client.get("/api/status")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("ollama", data)
        self.assertIn("google", data)
        self.assertIn("tools", data)
        self.assertIn("workspace", data)

    def test_conversation_crud(self):
        # Create
        create_res = self.client.post("/api/conversations", json={"title": "Test Chat"})
        self.assertEqual(create_res.status_code, 200)
        cid = create_res.json()["id"]
        self.assertTrue(cid)

        # List
        list_res = self.client.get("/api/conversations")
        self.assertEqual(list_res.status_code, 200)
        convs = list_res.json()["conversations"]
        self.assertTrue(any(c["id"] == cid for c in convs))

        # Rename
        rename_res = self.client.patch(f"/api/conversations/{cid}", json={"title": "Renamed Chat"})
        self.assertEqual(rename_res.status_code, 200)

        # Get details
        detail_res = self.client.get(f"/api/conversations/{cid}")
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.json()["conversation_id"], cid)

        # Delete
        del_res = self.client.delete(f"/api/conversations/{cid}")
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.json()["ok"])

    def test_tasks_crud(self):
        # Create
        add_res = self.client.post("/api/tasks", json={"title": "Learn FastAPI", "due_text": "Tomorrow"})
        self.assertEqual(add_res.status_code, 200)
        task_id = add_res.json()["id"]

        # List
        list_res = self.client.get("/api/tasks?status=pending")
        self.assertEqual(list_res.status_code, 200)
        tasks = list_res.json()["tasks"]
        self.assertTrue(any(t["id"] == task_id for t in tasks))

        # Complete
        comp_res = self.client.post(f"/api/tasks/{task_id}/complete")
        self.assertEqual(comp_res.status_code, 200)

        # Verify completed
        list_comp = self.client.get("/api/tasks?status=completed")
        self.assertTrue(any(t["id"] == task_id for t in list_comp.json()["tasks"]))

        # Delete
        del_res = self.client.delete(f"/api/tasks/{task_id}")
        self.assertEqual(del_res.status_code, 200)

    def test_memory_crud(self):
        # Remember
        mem_res = self.client.post("/api/memory", json={"key": "favorite_editor", "value": "VS Code"})
        self.assertEqual(mem_res.status_code, 200)

        # Get
        get_res = self.client.get("/api/memory?q=favorite")
        self.assertEqual(get_res.status_code, 200)
        mems = get_res.json()["memories"]
        self.assertTrue(any(m["key"] == "favorite_editor" for m in mems))

        # Forget
        del_res = self.client.delete("/api/memory/favorite_editor")
        self.assertEqual(del_res.status_code, 200)

    def test_files_security_and_listing(self):
        from ecosystem_documents import user_workspace
        ws = user_workspace("local-demo")
        (ws / "generated").mkdir(parents=True, exist_ok=True)
        test_file = ws / "generated" / "sample.md"
        test_file.write_text("# Test Document Content", encoding="utf-8")

        # List
        res = self.client.get("/api/files")
        self.assertEqual(res.status_code, 200)
        files = res.json()["files"]
        self.assertTrue(any(f["name"] == "sample.md" for f in files))

        # Preview
        prev_res = self.client.get("/api/files/preview?path=generated/sample.md")
        self.assertEqual(prev_res.status_code, 200)
        self.assertIn("Test Document Content", prev_res.json()["content"])

        # Path traversal security test
        trav_res = self.client.get("/api/files/download?path=../../etc/passwd")
        self.assertEqual(trav_res.status_code, 404)

    def test_extract_artifacts_helper(self):
        from ecosystem_documents import user_workspace
        ws = user_workspace("local-demo")
        (ws / "generated").mkdir(parents=True, exist_ok=True)
        pdf = ws / "generated" / "test_itinerary.pdf"
        pdf.write_bytes(b"%PDF-1.4 mock pdf content")

        reply = f"PDF CREATED & VERIFIED\nFilename: test_itinerary.pdf\nPages: 3\nFull Mac path: {pdf}"
        artifacts = extract_artifacts("local-demo", reply)
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0]["name"], "test_itinerary.pdf")
        self.assertEqual(artifacts[0]["type"], "pdf")


if __name__ == "__main__":
    unittest.main()

