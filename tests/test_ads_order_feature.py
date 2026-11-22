#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for the «سفارش تبلیغات» menu flow (no network)."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import splus_test_bot as bot  # noqa: E402

ADS_URL = "https://robah-ads.foxora-ai.workers.dev/"


class FakeAPI:
    def __init__(self):
        self.calls = []

    def __call__(self, method, params=None):
        self.calls.append((method, dict(params or {})))
        return {"message_id": 123}

    def multipart(self, method, fields, files):
        params = dict(fields)
        params["_files"] = [name for name, _, _, _ in files]
        self.calls.append((method, params))
        return {"message_id": 123}


class AdsOrderTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeAPI()
        self.old_api = bot.api_call
        self.old_multipart = bot.api_call_multipart
        self.old_cfg = bot.CFG
        self.old_send_ads_order = bot.send_ads_order
        bot.api_call = self.api
        bot.api_call_multipart = self.api.multipart
        bot.CFG = dict(bot.DEFAULT_CONFIG)
        bot.CFG["ads_order_url"] = ADS_URL

    def tearDown(self):
        bot.api_call = self.old_api
        bot.api_call_multipart = self.old_multipart
        bot.CFG = self.old_cfg
        bot.send_ads_order = self.old_send_ads_order

    def test_menu_button_replaces_extend_button(self):
        rows = bot.main_reply_keyboard()["keyboard"]
        self.assertEqual(rows[1][0], "📣 سفارش تبلیغات")
        self.assertNotIn("🔄 تمدید اشتراک ربات", [label for row in rows for label in row])

    def test_click_sends_screenshot_copy_with_direct_site_button(self):
        bot.send_ads_order(12345)
        method, sent = self.api.calls[-1]
        self.assertEqual(method, "sendPhoto")
        self.assertEqual(sent["caption"], bot.ADS_ORDER_TEXT_HTML_QUOTE)
        self.assertEqual(sent["parse_mode"], "HTML")
        self.assertIn("<blockquote><b>سایت تبلیغات روباه 🛍️</b></blockquote>", sent["caption"])
        self.assertIn("<b>این سایت لینک گروه و کانال شمارو تبلیغ خواهد کرد اما از چه راهی ؟</b>", sent["caption"])
        self.assertIn("<blockquote><b>کد تخفیف 30 هزار تومنی 🎟️</b></blockquote>", sent["caption"])
        self.assertTrue(sent["caption"].endswith("ADSFOX32"))
        markup = json.loads(sent["reply_markup"])
        button = markup["inline_keyboard"][0][0]
        self.assertEqual(button["url"], ADS_URL)
        self.assertEqual(sent["_files"], ["photo"])

    def test_new_menu_label_routes_to_ad_order(self):
        bot.send_ads_order = lambda user_id: self.api.calls.append(("ads_order", {"user_id": user_id}))
        bot.handle_menu_text(99, bot.MENU_ADS_ORDER)
        self.assertEqual(self.api.calls, [("ads_order", {"user_id": 99})])

    def test_old_cached_extend_label_remains_supported(self):
        bot.send_ads_order = lambda user_id: self.api.calls.append(("ads_order", {"user_id": user_id}))
        bot.handle_menu_text(99, bot.OLD_MENU_EXTEND)
        self.assertEqual(self.api.calls, [("ads_order", {"user_id": 99})])


if __name__ == "__main__":
    unittest.main(verbosity=2)
