import unittest

from corpus.app.auth import check, issue_token, logout, touch


class SessionTests(unittest.TestCase):
    def test_expiry(self):
        token = issue_token(0)
        self.assertTrue(check(token, 29))
        self.assertFalse(check(token, 30))
        self.assertIsNone(touch(token, 30))

    def test_active_only(self):
        token = issue_token(0)
        updated = touch(token, 7)
        self.assertEqual(updated["expires_at"], 37)
        self.assertEqual(token["expires_at"], 30)

    def test_logout_is_a_draft(self):
        with self.assertRaises(NotImplementedError):
            logout(issue_token(0))
