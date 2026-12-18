#!/usr/bin/env python3
"""Tests for the Foxora support contact menu entry — no network."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import splus_test_bot as bot  # noqa: E402

USER_A = 111111
SUPPORT_URL = "https://splus.ir/support_fox"
SUPPORT_TEXT = (
    "پاسخگوی در مورد ربات سوال در مورد دستورات پیشنهادات و انتقادات یا "
    "فعال سازی ربات به پشتیبانی مجموعه ربات پیام بدید"
)


class FakeAPI:
    """Record API requests without making network calls."""

    def __init__(self):
        self.calls = []

    def __call__(self, method, params=None):
        params = dict(params or {})
        self.calls.append((method, params))
        if method in ("sendMessage", "copyMessage"):
            return {"message_id": 5000, "chat": {"id": params.get("chat_id")}}
        return {}

    def params_of(self, method):
        return [params for name, params in self.calls if name == method]

    def last_sent(self):
        messages = self.params_of("sendMessage")
        return messages[-1] if messages else None


class SupportGroupFeatureTests(unittest.TestCase):
    def setUp(self):
        bot.STATE = {"learned": {}, "users": {}, "tickets": {}, "blocked": {}}
        self.api = FakeAPI()
        self._real_api_call = bot.api_call
        self._real_save_state = bot.save_state
        self._real_log = bot.log
        bot.api_call = self.api
        bot.save_state = lambda: None
        bot.log = lambda *args, **kwargs: None

    def tearDown(self):
        bot.api_call = self._real_api_call
        bot.save_state = self._real_save_state
        bot.log = self._real_log

    def make_verified(self, user_id=USER_A, *, kb_version=None):
        state = bot.get_user_state(user_id)
        state["verified"] = True
        state["mode"] = "main"
        state["kb_version"] = (bot.MENU_KEYBOARD_VERSION
                               if kb_version is None else kb_version)
        return state

    def send_text(self, text, user_id=USER_A):
        bot.handle_update({
            "update_id": 1,
            "message": {
                "message_id": user_id % 1000,
                "from": {"id": user_id, "first_name": "Tester"},
                "chat": {"id": user_id, "type": "private"},
                "text": text,
            },
        })

    def test_menu_label_keyboard_version_and_legacy_label(self):
        self.assertEqual(bot.MENU_SUPPORT_GROUP, "پشتیبانی مجموعه روباه")
        self.assertEqual(bot.MENU_KEYBOARD_VERSION, 9)
        rows = bot.main_reply_keyboard()["keyboard"]
        self.assertEqual(rows[2], [bot.MENU_SUPPORT_GROUP, bot.MENU_GUIDE])
        self.assertIn(bot.MENU_SUPPORT_GROUP, bot.MENU_BUTTONS)
        self.assertIn(bot.OLD_MENU_AIBOT, bot.OLD_MEMBER_BUTTONS)

    def test_click_sends_bold_message_and_glass_button(self):
        self.make_verified()
        self.send_text(bot.MENU_SUPPORT_GROUP)

        sent = self.api.last_sent()
        self.assertIsNotNone(sent)
        self.assertEqual(sent["text"], f"<b>{SUPPORT_TEXT}</b>")
        self.assertEqual(sent["parse_mode"], "HTML")
        self.assertEqual(
            sent["reply_markup"],
            {"inline_keyboard": [[{"text": "@support_fox", "url": SUPPORT_URL}]]},
        )
        self.assertEqual(len(self.api.params_of("sendMessage")), 1)

    def test_old_cached_menu_label_still_opens_support(self):
        self.make_verified()
        self.send_text(bot.OLD_MENU_AIBOT)
        self.assertEqual(self.api.last_sent()["text"], f"<b>{SUPPORT_TEXT}</b>")
        self.assertEqual(self.api.last_sent()["reply_markup"]["inline_keyboard"][0][0]["url"], SUPPORT_URL)

    def test_slash_ai_command_routes_to_new_support_message(self):
        self.make_verified()
        self.send_text("/ai")
        self.assertEqual(self.api.last_sent()["text"], f"<b>{SUPPORT_TEXT}</b>")
        ai_command = next(item for item in bot.BOT_COMMANDS if item["command"] == "ai")
        self.assertEqual(ai_command["description"], "پشتیبانی مجموعه روباه")

    def test_old_keyboard_is_refreshed_to_new_label(self):
        self.make_verified(kb_version=8)
        self.send_text(bot.MENU_SUPPORT_GROUP)
        messages = self.api.params_of("sendMessage")
        self.assertEqual(len(messages), 2)
        menu_buttons = [text for row in messages[0]["reply_markup"]["keyboard"] for text in row]
        self.assertIn(bot.MENU_SUPPORT_GROUP, menu_buttons)
        self.assertNotIn(bot.OLD_MENU_AIBOT, menu_buttons)
        self.assertEqual(messages[-1]["text"], f"<b>{SUPPORT_TEXT}</b>")
        self.assertEqual(bot.get_user_state(USER_A)["kb_version"], bot.MENU_KEYBOARD_VERSION)

    def test_fresh_unverified_user_still_needs_membership_confirmation(self):
        bot.get_user_state(USER_A)["fresh_start"] = True
        self.send_text(bot.MENU_SUPPORT_GROUP)
        sent = self.api.last_sent()
        self.assertNotIn("@support_fox", sent["text"])
        self.assertIn(bot.VERIFY_CALLBACK, str(sent["reply_markup"]))

    def test_old_user_with_lost_state_can_use_legacy_button(self):
        self.send_text(bot.OLD_MENU_AIBOT)
        self.assertTrue(bot.get_user_state(USER_A)["verified"])
        self.assertEqual(self.api.last_sent()["text"], f"<b>{SUPPORT_TEXT}</b>")


if __name__ == "__main__":
    unittest.main(verbosity=2)
