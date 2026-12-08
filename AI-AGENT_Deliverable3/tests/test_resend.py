import io
import json
import os
import unittest
from unittest.mock import patch
import career

class ResendTests(unittest.TestCase):
    def test_request(self):
        with patch.dict(os.environ, {'RESEND_API_KEY':'test-key','EMAIL_FROM':'onboarding@resend.dev','ALERT_EMAIL':'me@example.com'}, clear=True), patch('career.urlopen', return_value=io.BytesIO(b'{"id":"test-id"}')) as send:
            career.send_email('me@example.com','jobs')
            request = send.call_args.args[0]
            self.assertEqual(request.full_url,'https://api.resend.com/emails')
            self.assertEqual(request.get_header('Authorization'),'Bearer test-key')
            self.assertEqual(json.loads(request.data)['to'],['me@example.com'])
            with self.assertRaises(ValueError):
                career.send_email('other@example.com','jobs')
            self.assertEqual(send.call_count,1)
    def test_missing_config(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(career.email_ready())
            with self.assertRaises(ValueError):
                career.send_email('me@example.com','jobs')
