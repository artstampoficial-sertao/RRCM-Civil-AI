import unittest
from unittest.mock import patch, MagicMock
import io
import json
from voice import ask

class VoiceTests(unittest.TestCase):
    @patch("voice.urllib.request.urlopen")
    def test_local_request(self, open_url):
        open_url.return_value.__enter__.return_value=io.BytesIO(b'{"message":{"content":"OK"}}')
        self.assertEqual(ask("teste"),"OK")
        request=open_url.call_args.args[0]
        self.assertEqual(request.full_url,"http://127.0.0.1:11434/api/chat")
        payload=json.loads(request.data)
        self.assertEqual(payload["model"],"qwen2.5:3b")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["messages"][-1]["content"],"teste")

if __name__=="__main__":
    unittest.main()
