import base64
import io
import json
import threading
import unittest
from unittest import mock
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

import app


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:' + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self, path, payload):
        req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json', 'Host': '127.0.0.1:8765'})
        return urllib.request.urlopen(req)

    def test_requirement_analysis_does_not_drop_extra_steps(self):
        with self.post('/api/analyze', {'text': 'Show message: Hello\nDelete all files'}) as r:
            self.assertFalse(json.load(r)['ready'])

    def test_docx_loading(self):
        doc = io.BytesIO()
        with zipfile.ZipFile(doc, 'w') as z:
            z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Show message: Hello</w:t></w:r></w:p></w:body></w:document>')
        with self.post('/api/document', {'filename': 'test.docx', 'data': base64.b64encode(doc.getvalue()).decode()}) as r:
            self.assertEqual(json.load(r)['text'], 'Show message: Hello')

    def test_local_interpretation_and_unsupported_step(self):
        plan = {'summary': 'Copy a file', 'steps': [{'description': 'Copy a file', 'action': 'unsupported', 'inputs': {}}], 'questions': [], 'assumptions': []}
        with mock.patch.dict('os.environ', {'BOT_GEMMA_PATH': 'model.gguf'}), mock.patch.object(app, 'local_completion', return_value=json.dumps(plan)) as inference:
            with self.post('/api/interpret', {'text': 'Copy the input file'}) as r:
                result = json.load(r)
        self.assertFalse(result['ready'])
        self.assertEqual(result['steps'][0]['action'], 'unsupported')
        inference.assert_called_once()

    def test_generate_package_and_reject_bad_name(self):
        with self.post('/api/generate', {'name': 'WebProof', 'text': 'Show message: Hello from the web'}) as r:
            with zipfile.ZipFile(io.BytesIO(r.read())) as z:
                manifest = json.loads(z.read('manifest.json'))
                bot = json.loads(z.read(manifest['files'][0]['path'].replace('\\', '/')))
                self.assertEqual(bot['nodes'][0]['attributes'][0]['value']['string'], 'Hello from the web')
                self.assertEqual(len(bot['nodes']), 2)
        with self.assertRaises(urllib.error.HTTPError):
            self.post('/api/generate', {'name': '../bad', 'text': 'Show message: Hello'})

    def test_copy_package_is_non_overwriting_and_uses_requested_paths(self):
        payload = {'mode': 'copy', 'name': 'FileCopyTest', 'source': r'C:\Test\source\a.txt', 'destination': r'C:\Test\target\a.txt'}
        with self.post('/api/generate', payload) as r:
            with zipfile.ZipFile(io.BytesIO(r.read())) as z:
                manifest = json.loads(z.read('manifest.json'))
                bot = json.loads(z.read(manifest['files'][0]['path'].replace('\\', '/')))
                self.assertEqual(bot['nodes'][0]['commandName'], 'copyFiles')
                self.assertFalse(next(a for a in bot['nodes'][0]['attributes'] if a['name'] == 'isOverwrite')['value']['boolean'])
                self.assertEqual([v['defaultValue']['string'] for v in bot['variables']], [payload['source'], payload['destination']])
        payload['source'] = r'C:\Test\*.*'
        with self.assertRaises(urllib.error.HTTPError):
            self.post('/api/generate', payload)


if __name__ == '__main__':
    unittest.main()
