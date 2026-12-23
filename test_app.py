"""Check the local wrapper without starting a network listener."""
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import app
import engine


class LocalApp(TestCase):
    def test_inline_bundle(self):
        html = app.render(engine.build())
        self.assertIn("window.localReport=", html)
        self.assertIn("data:image/svg+xml;base64,", html)
        self.assertNotIn('src="./', html)
        self.assertNotIn('href="./', html)
        self.assertNotIn('http-equiv="Content-Security-Policy"', html)
        self.assertIn("ST-AUR-Q1-USD", html)

    def test_data_encoded(self):
        self.assertNotIn("</script><b>sample", app.render({"text": "</script><b>sample"}))

    def test_restore_after_failure(self):
        session = AppTest.from_file(str(app.WEB.parent / "app.py"))
        with patch.object(engine, "build", side_effect=ValueError("internal diagnostic")):
            session.run()
            self.assertEqual(len(session.error), 1)
            self.assertNotIn("internal diagnostic", session.error[0].value)
        session.button[0].click().run()
        self.assertFalse(session.error)
        self.assertFalse(session.exception)
