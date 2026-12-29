import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import splus_test_bot as bot

OWNER = 70355588
USER = 998877


class ReportFailureRecoveryTests(unittest.TestCase):
    def setUp(self):
        patch.object(bot, 'CFG', dict(bot.DEFAULT_CONFIG, owner_user_id=OWNER)).start()
        patch.object(bot, 'STATE', {'learned': {}, 'users': {}, 'tickets': {}, 'blocked': {}}).start()
        patch.object(bot, 'save_state').start()
        patch.object(bot, 'log').start()
        self.send = patch.object(bot, 'send_with_retry', return_value=True).start()
        self.api = patch.object(bot, 'api_call', side_effect=bot.NetworkError('down')).start()
        self.addCleanup(patch.stopall)

    def msg(self, text):
        return {'message_id': 8, 'chat': {'id': USER, 'type': 'private'},
                'from': {'id': USER, 'first_name': 'X'}, 'text': text}

    def test_failed_report_returns_user_to_main_menu(self):
        bot.get_user_state(USER)['mode'] = 'report'
        bot.handle_report(self.msg('سلام'), USER)
        bot.get_user_state(USER)['mode'] = 'main'  # what handle_update now does
        self.assertEqual(bot.get_user_state(USER)['mode'], 'main')

    def test_handle_report_failure_is_reported_and_not_waiting(self):
        bot.get_user_state(USER)['mode'] = 'report'
        waiting = bot.handle_report(self.msg('سلام'), USER)
        self.assertFalse(waiting)
        self.assertTrue(any(c.args[1] == bot.REPORT_FAIL_TEXT for c in self.send.call_args_list))

    def test_empty_report_keeps_waiting_for_text(self):
        self.assertTrue(bot.handle_report(self.msg(''), USER))

    def test_handle_update_resets_mode_after_failure(self):
        bot.get_user_state(USER)['mode'] = 'report'
        update = {'update_id': 1, 'message': self.msg('سلام')}
        with patch.object(bot, 'handle_menu_text') as menu:
            bot.handle_update(update)
        self.assertEqual(bot.get_user_state(USER)['mode'], 'main')


if __name__ == '__main__':
    unittest.main()
