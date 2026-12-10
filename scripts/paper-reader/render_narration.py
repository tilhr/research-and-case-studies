"""Build approved British narration from the staged paper text, with no runtime network."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import file_digest
from multiprocessing import get_context
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro

from narration_pacing import spoken_phrases

MODELS = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
VOICE, LANGUAGE, SPEED = "bm_george", "en-gb", .94
SAMPLE_RATE = 24_000


def model(directory):
    for name, expected in MODELS.items():
        with (directory / name).open('rb') as stream:
            if file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError('Narrator model checksum mismatch: ' + name)
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    session = ort.InferenceSession(str(directory / next(iter(MODELS))), sess_options=options,
                                   providers=['CPUExecutionProvider'])
    return Kokoro.from_session(session, str(directory / 'voices-v1.0.bin'))


def phoneme_chunks(phonemes):
    """Bound the model input without truncating words or phonemes."""
    chunk = ''
    for word in phonemes.split():
        if len(word) > 340:
            raise ValueError('Narration contains an overlong phoneme word')
        if chunk and len(chunk) + len(word) + 1 > 340:
            yield chunk
            chunk = ''
        chunk = f'{chunk} {word}' if chunk else word
    if chunk:
        yield chunk


def write_paragraph(wav, engine, paragraph):
    for phrase, pause in spoken_phrases(paragraph):
        phonemes = engine.tokenizer.phonemize(phrase, LANGUAGE)
        chunks = tuple(phoneme_chunks(phonemes))
        if not chunks:
            raise ValueError('Narration phrase produced no phonemes')
        for j, chunk in enumerate(chunks):
            samples, rate = engine.create(chunk, voice=VOICE, speed=SPEED, lang=LANGUAGE, is_phonemes=True)
            if rate != SAMPLE_RATE or not .07 * rate < len(samples) < 85 * rate or not np.isfinite(samples).all():
                raise ValueError('Narration segment is empty, non-finite, or outside bounds')
            # Tiny tapered joins prevent clicks without flattening speech dynamics.
            ramp = np.linspace(0, 1, num=min(int(.004 * rate), len(samples)//2), dtype=np.float32)
            samples = samples.copy()
            samples[:len(ramp)] *= ramp
            samples[-len(ramp):] *= ramp[::-1]
            wav.writeframes(np.clip(samples * 32767, -32768, 32767).astype('<i2').tobytes())
            gap = pause if j == len(chunks)-1 else .085
            wav.writeframes(bytes(round(rate * gap) * 2))


def render(engine, groups, target):
    with TemporaryDirectory(prefix='provenloom-speech-') as work:
        pcm = Path(work) / 'paper.wav'
        with wave.open(str(pcm), 'wb') as wav:
            wav.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
            for group in groups:
                for paragraph in group.strip().split('\n\n'):
                    write_paragraph(wav, engine, paragraph)
            if not SAMPLE_RATE * 45 < wav.getnframes() < SAMPLE_RATE * 2700:
                raise ValueError('Narration duration is outside bounds')
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', str(pcm),
                        '-af', 'loudnorm=I=-18:TP=-2:LRA=7,aresample=24000',
                        '-map_metadata', '-1', '-codec:a', 'libmp3lame', '-b:a', '48k', str(target)],
                       check=True, timeout=90)
        data = target.read_bytes()
        if not 10000 < len(data) < 15_000_000 or not data.startswith(b'ID3'):
            raise ValueError('Narration MP3 is outside bounds or malformed')


def initialize_worker(model_dir):
    global ENGINE
    ENGINE = model(model_dir)


def render_paper(slug, groups, output_dir):
    if not groups or sum(len(x.encode()) for x in groups) > 50_000:
        raise ValueError('Narration text outside bounds')
    render(ENGINE, groups, output_dir / (slug + '.mp3'))
    print('Rendered narration:', slug, file=sys.stderr, flush=True)


def main():
    model_dir, input_path, output_dir = map(Path, sys.argv[1:])
    papers = json.loads(input_path.read_text())
    if not 1 <= len(papers) <= 5 or any(not re.fullmatch('[a-z][a-z0-9-]{1,80}', s) for s in papers):
        raise ValueError('Unexpected paper list')
    # Use separate processes: their eSpeak state and ONNX sessions must not be shared.
    with ProcessPoolExecutor(max_workers=min(2, len(papers)), mp_context=get_context('spawn'),
                             initializer=initialize_worker, initargs=(model_dir,)) as pool:
        futures = [pool.submit(render_paper, slug, groups, output_dir) for slug, groups in papers.items()]
        for future in as_completed(futures):
            future.result()


if __name__ == '__main__':
    main()
