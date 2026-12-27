import os
import queue
import tempfile
import threading
import time
import unittest
from concurrent.futures import Future
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

import numpy as np
import psutil
import win32event

import codex_chats
import friday
import listener_state
import setup_support
from localization import CATALOG, strings
from voice_replay import (
    REPLAY_REQUESTS,
    AutomaticReplay,
    PendingAnswer,
    ReplayConnection,
    eligible_work,
    wait_for_answer,
)
from voice_settings import default_phrases

CHAT = "019a0000-0000-7000-8000-000000000001"


class RecognitionTests(unittest.TestCase):
    def decode(self, *segments, speech=True):
        model = Mock()
        model.transcribe.return_value = iter(segments), SimpleNamespace(language="pl")
        audio = np.zeros(16000, dtype=np.float32)
        with patch("faster_whisper.vad.get_speech_timestamps", return_value=[{}] if speech else []):
            return friday.recognize(model, audio, ("Friday, jesteś?",), ("bez odbioru",))[0]

    def test_require_speech_and_confidence_for_start(self):
        start = SimpleNamespace(text="Friday, jesteś?", avg_logprob=-0.08, no_speech_prob=0.01)
        self.assertEqual(self.decode(start), "start")
        self.assertIsNone(self.decode(start, speech=False))
        self.assertIsNone(self.decode(start, SimpleNamespace(text="other", no_speech_prob=0.90)))
        start.avg_logprob = -0.95
        self.assertIsNone(self.decode(start))
        start.avg_logprob, start.no_speech_prob = -0.1, 0.41
        self.assertIsNone(self.decode(start))

    def test_stop_remains_accessible(self):
        stop = SimpleNamespace(text="Bez odbioru.", avg_logprob=-0.74, no_speech_prob=0.31)
        self.assertEqual(self.decode(stop, speech=False), "stop")

    def test_hotword_loop_requires_independent_confirmation(self):
        wake = "Start conversation"
        loop = (wake + " ") * 2 + "End conversation " * 4
        for plain, expected in [(wake, "start"), ("Hello", None), (loop, None), ("End conversation", None)]:
            model = Mock()
            model.transcribe.side_effect = [
                ([SimpleNamespace(text=t, avg_logprob=-0.35, no_speech_prob=0.1)], SimpleNamespace(language="en"))
                for t in (loop, plain)
            ]
            with patch("faster_whisper.vad.get_speech_timestamps", return_value=[{}]):
                command, _ = friday.recognize(model, np.zeros(16000), (wake,), ("End conversation",), "en")
            self.assertEqual(command, expected)
            self.assertIsNone(model.transcribe.call_args.kwargs["hotwords"])

    def test_steady_noise_at_start_does_not_swallow_first_phrase(self):
        rng = np.random.default_rng(42)
        detector = friday.Utterances(48000)
        clips = []
        for level in [0.0028] * 16 + [0.05] * 12 + [0.0028] * 18:
            samples = (rng.normal(0, level, 2400) * 32767).astype(np.int16)
            clips.extend(detector.add(samples.tobytes()))
        self.assertEqual(len(clips), 1)
        self.assertGreater(len(clips[0]), 0.6 * friday.RATE)

    def test_click_at_start_does_not_spoil_background_measurement(self):
        rng = np.random.default_rng(20261227)
        mic = friday.Microphone("test", 48000, 2, friday.Utterances(48000))
        t = np.arange(96000) / 48000
        audio = rng.normal(0, 0.00072, len(t)) + 0.0016 * np.sin(2 * np.pi * 100 * t)
        audio[7200:7880] += rng.normal(0, 0.007, 680)
        audio[42000:67200] += rng.normal(0, 0.04, 25200)
        stereo = np.column_stack([np.zeros_like(audio), audio])
        blocks = (stereo * 32767).astype(np.int16).reshape(-1, 2400, 2)
        clips = [clip for block in blocks for clip in mic.add(block.tobytes())]
        self.assertEqual(len(clips), 1)
        self.assertGreater(len(clips[0]), 0.5 * friday.RATE)
        self.assertLess(len(clips[0]), 1.4 * friday.RATE)

    def test_silence_and_sustained_loud_input(self):
        for sample in (0, 13000):
            detector = friday.Utterances(48000)
            for _ in range(160):
                self.assertFalse(detector.add(np.full(2400, sample, dtype=np.int16).tobytes()))

    def test_second_channel_speech_is_preserved(self):
        detector = Mock()
        audio = np.zeros((128, 2), dtype=np.int16)
        audio[:, 1] = 1234
        friday.Microphone("stereo", 48000, 2, detector).add(audio.tobytes())
        detector.add.assert_called_once_with(audio[:, 1].tobytes())

    def test_microphone_removed_during_enumeration_is_skipped(self):
        device = {"name": "mic", "hostapi": 0, "max_input_channels": 1, "default_samplerate": 48000}
        with (
            patch.object(friday.sd, "query_devices", side_effect=[[device, device], ValueError(), device]),
            patch.object(friday.sd, "query_hostapis", return_value=[{"name": "Windows WASAPI"}]),
            patch.object(friday.sd, "default", SimpleNamespace(device=(1, 1))),
            patch.object(friday.sd, "RawInputStream"),
        ):
            self.assertEqual(list(friday.open_microphones(Mock(), None, queue.Queue())), [1])

    def test_backlog_does_not_run_an_old_start(self):
        blocks = queue.Queue()
        blocks.put((1, b"old", time.monotonic() - 10))
        mic, desktop = Mock(), Mock()
        mic.name = "test"
        with (
            patch("friday.Desktop", return_value=desktop),
            patch("friday.queue.Queue", return_value=blocks),
            patch("friday.open_microphones", return_value={1: mic}),
            patch("friday.CodexAudioMeter"),
        ):
            friday.listen(None, default_phrases("pl-PL"), False, None, blocks.empty)
        mic.add.assert_not_called()
        mic.reset.assert_called_once()
        desktop.open_call.assert_not_called()


class WindowsIntegrationTests(unittest.TestCase):
    def test_dead_process_never_reaches_psutil(self):
        desktop = friday.Desktop.__new__(friday.Desktop)
        desktop.psutil = psutil
        desktop.win32process = Mock()
        desktop.window_error = OSError
        desktop.window_handle = 100
        desktop.window_pid = 200
        desktop.win32gui = Mock()
        with patch.object(psutil, "Process") as process:
            for pid in (0, -1):
                desktop.win32process.GetWindowThreadProcessId.return_value = (1, pid)
                self.assertIsNone(desktop.codex_window(100))
                self.assertTrue(desktop.call_window_disappeared())
                with patch.object(desktop, "codex_window", return_value=Mock()):
                    self.assertFalse(desktop.refresh_window())
            process.assert_not_called()

    def test_expired_connection_event_never_leaves_a_false_status(self):
        with patch.object(listener_state, "CONNECTED_EVENT", "Local\\CvcTest" + uuid4().hex):
            self.assertFalse(listener_state.listener_connected())
            handle = win32event.CreateEvent(None, True, False, listener_state.CONNECTED_EVENT)
            try:
                self.assertFalse(listener_state.listener_connected())
                win32event.SetEvent(handle)
                self.assertTrue(listener_state.listener_connected())
            finally:
                handle.Close()
            self.assertFalse(listener_state.listener_connected())

    def test_no_retry_after_unconfirmed_start(self):
        for error in (None, OSError("element unavailable")):
            desktop = friday.Desktop.__new__(friday.Desktop)
            desktop.select_call_window = Mock(return_value=True)
            desktop.controls = Mock(return_value=[])
            button = Mock()
            invoke = button.GetInvokePattern.return_value.Invoke
            invoke.side_effect = error
            desktop.wait_for = Mock(side_effect=[button, button, None])
            self.assertFalse(desktop.open_call())
            invoke.assert_called_once()

    def test_replay_never_switches_to_a_renamed_chat(self):
        desktop = friday.Desktop.__new__(friday.Desktop)
        with patch("friday.list_chats", return_value=[(CHAT, "Renamed")]), patch.object(os, "startfile") as launch:
            self.assertFalse(desktop.open_call(CHAT, expected_title="Test"))
            launch.assert_not_called()

    def test_rpc_ignores_server_requests_and_unrelated_ids(self):
        rpc = ReplayConnection(threading.Event())
        rpc.send = Mock()
        for msg in ({"id": 1, "method": "test"}, {"id": 9}, {"id": 1, "result": {"data": []}}):
            rpc.messages.put(msg)
        self.assertIsNone(rpc.latest_turn(CHAT))
        rpc.messages.put({"id": 2, "result": {"data": [None]}})
        with self.assertRaises(codex_chats.ChatAccessError):
            rpc.latest_turn(CHAT)

    def test_installer_only_resumes_enabled_owned_listener_when_requested(self):
        service, task, action = Mock(), Mock(), Mock()
        service.GetFolder.return_value.GetTasks.return_value = [task]
        task.Name = setup_support.TASK_NAME
        task.Definition.Actions.Count = 1
        task.Definition.Actions.Item.return_value = action
        action.Arguments = "listener"
        with patch("setup_support.Dispatch", return_value=service):
            for owned, enabled, resume in ((True, True, False), (False, True, True), (True, False, True)):
                action.Path = str(setup_support.EXECUTABLE) if owned else "C:/other/Cvc.exe"
                task.Enabled = enabled
                setup_support.migrate_autostart(resume)
            task.Run.assert_not_called()
            task.Enabled = True
            setup_support.migrate_autostart(True)
            task.Run.assert_called_once_with("")

    def test_store_process_with_current_codex_name(self):
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory) / "OpenAI.Codex_test" / "app"
            cli = app / "resources" / "codex.exe"
            cli.parent.mkdir(parents=True)
            cli.touch()
            instance = SimpleNamespace(info={"name": "Codex.exe", "exe": str(app / "Codex.exe")})
            with patch("codex_chats.psutil.process_iter", return_value=[instance]):
                self.assertEqual(codex_chats.codex_cli(), str(cli))


class ReplayTests(unittest.TestCase):
    def test_listener_round_trip_from_wake_to_readback_to_stop(self):
        settings = replace(default_phrases("pl-PL"), chat_id=CHAT)
        steps = iter(range(6))
        clock = SimpleNamespace(now=-1)
        states = []

        class Frames:
            def get(self, timeout):
                clock.now = next(steps)
                return 0, clock.now, clock.now

            def get_nowait(self):
                raise queue.Empty

        desktop, mic = Mock(), Mock()
        mic.name = "test"
        mic.add.side_effect = lambda frame: [frame] if frame in (0, 4) else []
        desktop.voice_chat_title.return_value = "Test"
        desktop.find_active_call.return_value = False
        desktop.call_window_disappeared.return_value = False
        desktop.call_state.return_value = "open"
        desktop.close_call.return_value = friday.CloseResult.REQUESTED_AND_CONFIRMED
        meter = SimpleNamespace(level=0, user_speaking=False, close=lambda: None)
        ticket, ready = Future(), Future()
        ticket.set_result(PendingAnswer(CHAT, "Test", "turn"))
        ready.set_result(True)
        with (
            patch.multiple(
                friday, queue=SimpleNamespace(Queue=lambda **_: Frames(), Empty=queue.Empty),
                time=SimpleNamespace(monotonic=lambda: clock.now, time=lambda: clock.now),
                Desktop=lambda: desktop, open_microphones=lambda *args: {0: mic},
                CodexAudioMeter=lambda: meter, phrase_revision=lambda: None, load_phrases=lambda: settings,
                take_notification=lambda: None,
            ),
            patch("friday.recognize", side_effect=[("start", settings.starts[1]), ("stop", settings.stops[0])]),
            patch("friday.play_chime"),
            patch("voice_replay.ThreadPoolExecutor") as executor,
        ):
            executor.return_value.submit.side_effect = [ticket, ready]
            friday.listen(None, settings, False, None, lambda: clock.now >= 5, states.append)
        self.assertEqual(states, [False, True, False, True, False])
        self.assertEqual([entry.args for entry in desktop.open_call.call_args_list], [(CHAT,), (CHAT,)])
        desktop.suspend_for_replay.assert_called_once()
        desktop.request_replay.assert_called_once_with("Test")
        desktop.close_call.assert_called_once()

    def test_replay_is_not_its_own_trigger(self):
        item = {"type": "userMessage", "content": [{"type": "text", "text": "Question"}]}
        turn = {"id": "turn", "items": [item], "startedAt": 100, "status": "inProgress"}
        self.assertTrue(eligible_work(turn, 100))
        self.assertFalse(eligible_work(turn, 101))
        self.assertFalse(eligible_work(dict(turn, status="interrupted", completedAt=200), 100))
        self.assertFalse(eligible_work(dict(turn, startedAt=int(time.time()) + 500), 100))
        for content in [None, 42, [], [None], [{"type": "text", "text": " "}]]:
            self.assertFalse(eligible_work(dict(turn, items=[dict(item, content=content)]), 100))
        for prompt in REPLAY_REQUESTS.values():
            item["content"][0]["text"] = prompt
            self.assertFalse(eligible_work(turn, 100))

    def test_explicit_interrupt_and_turn_replacement_cancel_readback(self):
        ticket = PendingAnswer(CHAT, "Test", "turn")
        with patch("voice_replay.ReplayConnection") as factory:
            connection = factory.return_value.__enter__.return_value
            for turn in ({"id": "turn", "status": "interrupted", "completedAt": 20},
                         {"id": "other", "status": "completed"}, {"id": "turn", "status": "failed"}):
                connection.latest_turn.return_value = turn
                self.assertFalse(wait_for_answer(ticket, threading.Event()))

    def test_manual_call_or_expired_ticket_beats_a_ready_answer(self):
        for active, expired in ((True, False), (False, True)):
            desktop = Mock()
            desktop.find_active_call.return_value = active
            replay = AutomaticReplay()
            self.addCleanup(replay.close)
            replay.ticket = PendingAnswer(CHAT, "Test", "turn")
            replay.phase = "wait"
            replay.future = Future()
            replay.future.set_result(True)
            replay.return_deadline = time.time() + (-1 if expired else 10)
            self.assertIsNone(replay.check(desktop, False, 0))
            self.assertIsNone(replay.phase)
            desktop.open_call.assert_not_called()

    def test_unconfirmed_suspension_never_arms_reconnection(self):
        desktop = Mock()
        desktop.voice_chat_title.return_value = "Test"
        desktop.suspend_for_replay.return_value = False
        replay = AutomaticReplay()
        self.addCleanup(replay.close)
        replay.phase = "identify"
        replay.future = Future()
        replay.future.set_result(PendingAnswer(CHAT, "Test", "turn"))
        self.assertIsNone(replay.check(desktop, True, 0))
        self.assertIsNone(replay.phase)
        desktop.open_call.assert_not_called()

    def test_all_locales_have_the_same_labels_and_a_readback_option(self):
        for locale in CATALOG:
            self.assertEqual(strings(locale).keys(), strings("en").keys(), locale)
            self.assertTrue(strings(locale)["auto_replay"].strip(), locale)


class PackageTests(unittest.TestCase):
    def test_modified_tokenizer_is_detected_before_packaging(self):
        import hashlib

        import build_assets

        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            data = b"expected"
            manifest = {filename: hashlib.sha256(data).hexdigest() for filename in build_assets.MODEL}
            for name in manifest:
                (folder / name).write_bytes(data)
            with patch.object(build_assets, "MODEL", manifest):
                build_assets.check_model(folder)
                (folder / "tokenizer.json").write_bytes(b"other")
                with self.assertRaisesRegex(ValueError, "tokenizer.json"):
                    build_assets.check_model(folder)
