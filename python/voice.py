"""VOICEVOXの合成と、任意モードでの音声出力を扱う。"""

import asyncio
import os
from pathlib import Path
import urllib.parse
import urllib.request


DEFAULT_URL = "http://127.0.0.1:50021"
DEFAULT_SPEAKER = 1
DEFAULT_TIMEOUT = 30.0
MAX_QUEUE_SIZE = 3
MAX_TEXT_LENGTH = 100
_STOP = object()


def _speaker_from_env() -> int:
    """VOICEVOX_SPEAKERを読み、整数でなければ既定値を使う。"""
    value = os.environ.get("VOICEVOX_SPEAKER")
    if value is None:
        return DEFAULT_SPEAKER
    try:
        return int(value)
    except ValueError:
        print("音声設定の警告: VOICEVOX_SPEAKERが整数ではないため既定値を使います")
        return DEFAULT_SPEAKER


def synthesize(
    text: str,
    speaker: int = DEFAULT_SPEAKER,
    base_url: str = DEFAULT_URL,
    timeout: float = DEFAULT_TIMEOUT,
) -> bytes:
    """VOICEVOXへ2段階のHTTPリクエストを行い、WAVを返す。"""
    query = urllib.parse.urlencode({"text": text, "speaker": speaker})
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/audio_query?{query}", method="POST"
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        audio_query = response.read()

    # query JSONを再構成せず、VOICEVOXから受け取った内容をそのまま送る。
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/synthesis?speaker={speaker}",
        data=audio_query,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _play_wav(wav_bytes: bytes) -> None:
    """Windowsの標準機能でメモリ上のWAVを同期再生する。"""
    import winsound

    winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)


class Voice:
    """sayをキューで受け取り、VOICEVOX音声を順番に処理する。"""

    def __init__(
        self,
        synth=None,
        player=None,
        mode=None,
        speaker=None,
        base_url=None,
        timeout=DEFAULT_TIMEOUT,
        output_dir=None,
    ):
        self.synth = synth or synthesize
        self.player = player or _play_wav
        self.mode = (mode or os.environ.get("VOICE_MODE", "off")).strip().lower()
        if self.mode not in {"off", "save", "play"}:
            print(f"音声設定の警告: 不明なVOICE_MODEのためoffにします: {self.mode}")
            self.mode = "off"
        self.speaker = _speaker_from_env() if speaker is None else int(speaker)
        self.base_url = base_url or os.environ.get("VOICEVOX_URL", DEFAULT_URL)
        self.timeout = timeout
        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else Path(__file__).resolve().parent / "voice_out"
        )

        self._queue = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
        self._worker_task = None
        self._stopping = False
        self._warning_active = False
        self._file_number = 1

    async def start(self) -> None:
        """音声キューのワーカーを開始する。"""
        if self._worker_task is None:
            self._stopping = False
            self._worker_task = asyncio.create_task(self._worker())

    def say(self, text: str) -> None:
        """文章をキューへ追加し、音声処理を待たずに戻る。"""
        if self.mode == "off" or self._stopping or not isinstance(text, str):
            return
        text = text.strip()
        if not text:
            return
        text = text[:MAX_TEXT_LENGTH]

        # 待ち行列が一杯なら最も古い未処理メッセージを捨てる。
        if self._queue.full():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except asyncio.QueueEmpty:
                pass
        try:
            self._queue.put_nowait(text)
        except asyncio.QueueFull:
            # 同一イベントループ内で使う想定だが、競合しても呼び出し元へ漏らさない。
            pass

    async def stop(self) -> None:
        """残っている音声を順に処理してからワーカーを終了する。"""
        task = self._worker_task
        if task is None:
            return
        self._stopping = True
        await self._queue.put(_STOP)
        await task
        self._worker_task = None

    async def _worker(self) -> None:
        """キューから取り出した文章を一つずつ合成・出力する。"""
        while True:
            text = await self._queue.get()
            try:
                if text is _STOP:
                    return
                await self._process(text)
            finally:
                self._queue.task_done()

    async def _process(self, text: str) -> None:
        """同期I/Oや同期再生を別スレッドで実行し、失敗後も処理を続ける。"""
        try:
            wav_bytes = await asyncio.to_thread(
                self.synth, text, self.speaker, self.base_url, self.timeout
            )
            if self.mode == "save":
                await asyncio.to_thread(self._save_wav, wav_bytes)
            elif self.mode == "play":
                await asyncio.to_thread(self.player, wav_bytes)
            self._warning_active = False
        except Exception as error:
            if not self._warning_active:
                message = str(error).replace("\r", " ").replace("\n", " ")
                print(f"音声処理の警告: {message or type(error).__name__}")
                self._warning_active = True

    def _save_wav(self, wav_bytes: bytes) -> None:
        """連番のWAVファイルをvoice_outに保存する。"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        while True:
            path = self.output_dir / f"voice_{self._file_number:06d}.wav"
            self._file_number += 1
            if not path.exists():
                path.write_bytes(wav_bytes)
                return

