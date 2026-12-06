import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import splus_test_bot as bot


class PurchaseBotTests(unittest.TestCase):
    def test_menu_sends_picture_with_new_text_and_payment_bot_button(self):
        with tempfile.TemporaryDirectory() as directory:
            photo=Path(directory)/'buy.jpg'; photo.write_bytes(b'fake image')
            calls=[]
            def multipart(method, fields, files):
                calls.append((method,dict(fields),files)); return {'message_id':1}
            with patch.object(bot,'BUY_PHOTO',photo), patch.object(bot,'api_call_multipart',side_effect=multipart), patch.object(bot,'log'):
                bot.handle_menu_text(12345,bot.MENU_BUY)
            method,fields,files=calls[0]
            self.assertEqual(method,'sendPhoto')
            self.assertEqual(fields['caption'],'ربات درگاه پرداخت خرید روباه')
            self.assertEqual(json.loads(fields['reply_markup']),{'inline_keyboard':[[{'text':'@foxpol_bot','url':'https://splus.ir/foxpol_bot'}]]})
            self.assertEqual(files[0][0],'photo')

    def test_missing_photo_text_fallback_has_same_button(self):
        with patch.object(bot,'BUY_PHOTO',Path('/nonexistent-image.jpg')), patch.object(bot,'send_with_retry') as send, patch.object(bot,'log'):
            bot.send_purchase_site(12345)
        self.assertEqual(send.call_args.args,(12345,'ربات درگاه پرداخت خرید روباه'))
        self.assertEqual(send.call_args.kwargs['reply_markup']['inline_keyboard'][0][0],{'text':'@foxpol_bot','url':'https://splus.ir/foxpol_bot'})

    def test_other_configured_site_links_are_not_changed(self):
        self.assertEqual(bot.site_inline_keyboard()['inline_keyboard'][0][0]['url'],bot.CFG['site_url'])
        self.assertEqual(bot.purchase_inline_keyboard()['inline_keyboard'][0][0]['url'],'https://splus.ir/foxpol_bot')

if __name__=='__main__': unittest.main()
