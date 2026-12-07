import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import splus_test_bot as bot

OWNER = 71465693
OLD = 37858988
USER = 998877


class SupportOwnerTests(unittest.TestCase):
    def setUp(self):
        self.config = patch.object(bot, 'CFG', dict(bot.DEFAULT_CONFIG, support_username='osine2'))
        self.state = patch.object(bot, 'STATE', {
            'learned': {'support_user_id': OLD}, 'users': {},
            'tickets': {'101': USER}, 'blocked': {},
        })
        self.config.start(); self.state.start()
        self.saves = patch.object(bot, 'save_state'); self.saves.start()
        self.logger = patch.object(bot, 'log'); self.logger.start()
        self.api = patch.object(bot, 'api_call'); self.call = self.api.start()
        self.call.side_effect = lambda method, params: {'message_id': 101}
        self.sender = patch.object(bot, 'send_with_retry', return_value=True); self.send = self.sender.start()
        self.start_page = patch.object(bot, 'send_start_page'); self.start_page.start()
        self.addCleanup(patch.stopall)

    def message(self):
        return {'message_id': 8, 'chat': {'id': USER, 'type': 'private'},
                'from': {'id': USER, 'username': 'person', 'first_name': 'X'},
                'text': 'گزارش آزمایشی'}

    def test_report_goes_to_numeric_owner_not_stale_support(self):
        bot.get_user_state(USER)['mode'] = 'report'
        bot.handle_report(self.message(), USER)
        method, params = self.call.call_args.args
        self.assertEqual(method, 'sendMessage')
        self.assertEqual(params['chat_id'], OWNER)
        self.assertIn('گزارش آزمایشی', params['text'])
        self.assertEqual(bot.STATE['tickets'][f'{OWNER}:101'], USER)
        self.assertEqual(bot.get_user_state(USER)['mode'], 'main')
        self.assertTrue(any(x.args[0] == USER and x.args[1] == bot.REPORT_OK_TEXT
                            for x in self.send.call_args_list))

    def test_only_numeric_owner_is_support(self):
        self.assertTrue(bot.is_support_sender({'id': OWNER, 'username': 'other'}))
        self.assertFalse(bot.is_support_sender({'id': OLD, 'username': 'osine2'}))
        self.assertFalse(bot.is_support_sender({'id': OLD, 'username': 'osine1'}))
        self.assertFalse(bot.is_support_sender({'username': 'osine1'}))

    def test_reply_works_only_for_ticket_in_owner_chat(self):
        msg = {'reply_to_message': {'message_id': 101}, 'text': 'پاسخ'}
        # Old-format IDs belong to the old chat and cannot be confused with a
        # new owner's unrelated message having the same ID.
        self.assertFalse(bot.handle_support_message(msg, OWNER))
        bot.STATE['tickets'][f'{OWNER}:101'] = USER
        self.assertTrue(bot.handle_support_message(msg, OWNER))
        self.assertTrue(any(x.args[0] == USER and 'پاسخ' in x.args[1]
                            for x in self.send.call_args_list))
        self.assertFalse(bot.handle_support_message(msg, OLD))

    def test_end_to_end_owner_reply_reaches_reporter(self):
        bot.handle_report(self.message(), USER)
        self.send.reset_mock()
        bot.handle_update({'message': {'message_id': 42,
            'chat': {'id': OWNER, 'type': 'private'},
            'from': {'id': OWNER, 'username': 'osine1'},
            'text': 'جواب شما', 'reply_to_message': {'message_id': 101}}})
        self.assertTrue(any(call.args[0] == USER and 'جواب شما' in call.args[1]
                            for call in self.send.call_args_list))
        self.assertTrue(any(call.args[0] == OWNER for call in self.send.call_args_list))

    def test_failed_delivery_does_not_confirm_success(self):
        self.call.side_effect = bot.BotError(403, 'not allowed')
        bot.get_user_state(USER)['mode'] = 'report'
        bot.handle_report(self.message(), USER)
        self.assertEqual(bot.get_user_state(USER)['mode'], 'report')
        self.assertFalse(any(x.args[1] == bot.REPORT_OK_TEXT for x in self.send.call_args_list))
        self.assertTrue(any(x.args[1] == bot.REPORT_FAIL_TEXT for x in self.send.call_args_list))

    def test_old_support_cannot_influence_runtime_on_update(self):
        bot.handle_update({'message': {'message_id': 1, 'chat': {'id': OLD, 'type': 'private'},
                                       'from': {'id': OLD, 'username': 'osine2'}, 'text': '/start'}})
        self.assertFalse(bot.is_support_sender({'id': OLD, 'username': 'osine2'}))
        self.assertEqual(bot.STATE['learned']['support_user_id'], OLD)


if __name__ == '__main__':
    unittest.main()
