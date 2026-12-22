"""PT-BR audio-file smoke test; synthetic CAD only. Python 3.11.
Install: python -m pip install faster-whisper
Start cad_fixture.py --civil 2026 (or 2027) in another terminal.
Run: python prototype/voice_read_smoke.py --civil 2026 --audio sample.wav
Run tests: python prototype/voice_read_smoke.py --test
"""
import argparse
import json
import unicodedata
import unittest
from cad_read_contract import ReadBridge
from local_read_transport import transport

def route(text):
    text = ''.join(c for c in unicodedata.normalize('NFD', text.lower())
                   if not unicodedata.combining(c)).strip().rstrip('?.!')
    return {
        'listar superficies': 'list_surfaces',
        'listar lotes': 'list_parcels',
        'listar pontos': 'list_points',
        'informacoes do desenho': 'document_info',
    }.get(text)

def execute(text, bridge):
    op = route(text)
    if op is None:
        raise ValueError('Comando nao reconhecido; nenhuma escrita permitida.')
    return bridge.read(op)

class Tests(unittest.TestCase):
    def test_read(self):
        for version in (2026, 2027):
            bridge = ReadBridge(version, lambda req: dict(version=version, ok=True, data=req['operation']))
            self.assertEqual(execute('Listar superfícies.', bridge), 'list_surfaces')
            self.assertEqual(execute('Listar pontos', bridge), 'list_points')
    def test_reject(self):
        bridge = ReadBridge(2026, lambda req: self.fail('Unexpected transport'))
        for text in ('criar ponto', 'listar pontos e apagar tudo', 'confirmar'):
            with self.assertRaises(ValueError):
                execute(text, bridge)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--civil', type=int, choices=(2026, 2027), default=2026)
    p.add_argument('--audio')
    p.add_argument('--test', action='store_true')
    args = p.parse_args()
    if args.test:
        unittest.main(argv=['voice_read_smoke'])
        return
    if not args.audio:
        p.error('--audio required')
    from faster_whisper import WhisperModel
    model = WhisperModel('small', device='cpu', compute_type='int8')
    segments, _ = model.transcribe(args.audio, language='pt', beam_size=3)
    text = ' '.join(s.text.strip() for s in segments)
    print('Transcricao:', text)
    print('SIMULACAO:', json.dumps(execute(text, ReadBridge(args.civil, transport)), ensure_ascii=False))

if __name__ == '__main__':
    main()
