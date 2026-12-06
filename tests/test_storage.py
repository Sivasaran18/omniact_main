import tempfile
import unittest
from pathlib import Path
import storage

class TestStorage(unittest.TestCase):
    def setUp(self):
        self.orig_db = storage.DB
        self.tmp = tempfile.TemporaryDirectory()
        storage.DB = Path(self.tmp.name) / 'test.db'
        storage.initialize()

    def tearDown(self):
        self.tmp.cleanup()
        storage.DB = self.orig_db
        storage.initialize()

    def test_isolated_actions_and_history(self):
        task = storage.add_task('alice', 'Study LangChain')
        self.assertTrue(task['saved'])
        self.assertEqual(len(storage.list_tasks('alice')), 1)
        self.assertEqual(len(storage.list_tasks('bob')), 0)
        self.assertFalse(storage.complete_task('bob', task['id'])['updated'])
        self.assertTrue(storage.complete_task('alice', task['id'])['updated'])
        self.assertEqual(len(storage.list_tasks('alice', 'completed')), 1)
        storage.save_turn('alice', 'Hello', 'Hi')
        self.assertEqual(len(storage.load_history('alice')), 2)
        storage.clear_history('alice')
        self.assertEqual(storage.load_history('alice'), [])
        self.assertTrue(storage.claim_message('msg1'))
        self.assertFalse(storage.claim_message('msg1'))

if __name__ == '__main__':
    unittest.main()
