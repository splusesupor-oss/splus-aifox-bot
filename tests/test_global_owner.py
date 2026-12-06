import json
import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import splus_test_bot as bot


class GlobalOwnerTests(unittest.TestCase):
    def test_owner_in_shipped_config_and_default(self):
        config = json.loads((root / 'config.json').read_text(encoding='utf-8'))
        self.assertEqual(config['owner_user_id'], 71465693)
        self.assertEqual(bot.DEFAULT_CONFIG['owner_user_id'], 71465693)

    def test_only_new_owner_has_admin_authority(self):
        old = bot.CFG
        try:
            bot.CFG = dict(bot.DEFAULT_CONFIG)
            self.assertTrue(bot.is_owner(71465693))
            self.assertFalse(bot.is_owner(37858988))
            self.assertFalse(bot.is_owner(12345))
        finally:
            bot.CFG = old


if __name__ == '__main__': unittest.main()
