import threading
import time
from collections.abc import Callable
from functools import partial
from typing import Any
from unittest.mock import Mock

import pytest

from pycozmo import event
from pycozmo import exception
from pycozmo import robot


class EvtTest(event.Event):
    """ Test event. """


class EvtOther(event.Event):
    """ Another test event. """


class Recorder:
    """ Records handler calls. """

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def handler(self, name: str) -> Callable[..., None]:
        def f(*args: Any, **kwargs: Any) -> None:
            self.calls.append((name, args, kwargs))
        return f

    def method(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(("method", args, kwargs))

    def names(self) -> list[str]:
        return [name for name, _, _ in self.calls]


class TestDispatch:

    def setup_method(self) -> None:
        self.d = event.Dispatcher()
        self.r = Recorder()

    def test_dispatch_args(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.dispatch(EvtTest, 1, 2, key="value")
        assert self.r.calls == [("a", (1, 2), {"key": "value"})]

    def test_dispatch_order(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.add_handler(EvtTest, self.r.handler("b"))
        self.d.add_handler(EvtTest, self.r.handler("c"))
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a", "b", "c"]

    def test_dispatch_other_event(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.dispatch(EvtOther)
        assert self.r.names() == []

    def test_dispatch_to_children(self) -> None:
        child = event.Dispatcher()
        self.d.add_child_dispatcher(child)
        child.add_handler(EvtTest, self.r.handler("child"))
        self.d.dispatch(EvtTest, 1)
        assert self.r.calls == [("child", (1,), {})]
        self.d.del_child_dispatcher(child)
        self.d.dispatch(EvtTest, 2)
        assert len(self.r.calls) == 1

    def test_child_detaching_itself_does_not_skip_sibling(self) -> None:
        first = event.Dispatcher()
        second = event.Dispatcher()
        self.d.add_child_dispatcher(first)
        self.d.add_child_dispatcher(second)
        first.add_handler(EvtTest, self.r.handler("first"))
        first.add_handler(EvtTest, partial(self.d.del_child_dispatcher, first))
        second.add_handler(EvtTest, self.r.handler("second"))

        self.d.dispatch(EvtTest)
        self.d.dispatch(EvtTest)

        assert self.r.names() == ["first", "second", "second"]

    def test_failing_handler_does_not_stop_dispatch(self, caplog: pytest.LogCaptureFixture) -> None:
        # E.g. a handler that takes fewer arguments than the event passes.
        child = event.Dispatcher()
        self.d.add_child_dispatcher(child)
        self.d.add_handler(EvtTest, lambda: None)
        self.d.add_handler(EvtTest, self.r.handler("after"))
        child.add_handler(EvtTest, self.r.handler("child"))

        self.d.dispatch(EvtTest, 1)

        assert self.r.names() == ["after", "child"]
        assert "Failed to handle EvtTest" in caplog.text


class TestOneShot:

    def setup_method(self) -> None:
        self.d = event.Dispatcher()
        self.r = Recorder()

    def test_one_shot(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"), one_shot=True)
        self.d.dispatch(EvtTest)
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a"]

    def test_handler_after_one_shot(self) -> None:
        # A regular handler that follows a one-shot handler must not be skipped.
        self.d.add_handler(EvtTest, self.r.handler("one_shot"), one_shot=True)
        self.d.add_handler(EvtTest, self.r.handler("regular"))
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["one_shot", "regular"]
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["one_shot", "regular", "regular"]

    def test_consecutive_one_shots(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"), one_shot=True)
        self.d.add_handler(EvtTest, self.r.handler("b"), one_shot=True)
        self.d.add_handler(EvtTest, self.r.handler("c"), one_shot=True)
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a", "b", "c"]
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a", "b", "c"]
        assert self.d.dispatch_handlers[EvtTest] == []

    def test_mixed_handlers(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.add_handler(EvtTest, self.r.handler("b"), one_shot=True)
        self.d.add_handler(EvtTest, self.r.handler("c"))
        self.d.add_handler(EvtTest, self.r.handler("d"), one_shot=True)
        self.d.add_handler(EvtTest, self.r.handler("e"))
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a", "b", "c", "d", "e"]
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a", "b", "c", "d", "e", "a", "c", "e"]

    def test_handler_added_during_dispatch(self) -> None:
        # Handlers added by a handler take effect from the next dispatch.
        def add_more(*args: Any) -> None:
            self.d.add_handler(EvtTest, self.r.handler("added"))
        self.d.add_handler(EvtTest, add_more, one_shot=True)
        self.d.dispatch(EvtTest)
        assert self.r.names() == []
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["added"]


class TestDelHandler:

    def setup_method(self) -> None:
        self.d = event.Dispatcher()
        self.r = Recorder()

    def test_del_by_handler(self) -> None:
        handler = self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.del_handler(EvtTest, handler)
        self.d.dispatch(EvtTest)
        assert self.r.names() == []

    def test_del_by_function(self) -> None:
        f = self.r.handler("a")
        self.d.add_handler(EvtTest, f)
        self.d.del_handler(EvtTest, f)
        self.d.dispatch(EvtTest)
        assert self.r.names() == []

    def test_del_by_bound_method(self) -> None:
        # Each attribute access creates a new bound method object, equal to the previous ones.
        self.d.add_handler(EvtTest, self.r.method)
        self.d.del_handler(EvtTest, self.r.method)
        self.d.dispatch(EvtTest)
        assert self.r.names() == []

    def test_del_keeps_other_handlers(self) -> None:
        f = self.r.handler("a")
        self.d.add_handler(EvtTest, f)
        self.d.add_handler(EvtTest, self.r.handler("b"))
        self.d.add_handler(EvtOther, f)
        self.d.del_handler(EvtTest, f)
        self.d.dispatch(EvtTest)
        self.d.dispatch(EvtOther)
        assert self.r.names() == ["b", "a"]

    def test_del_during_dispatch(self) -> None:
        # A handler can remove itself while being dispatched, as Client._on_nv_storage_op_result does.
        def f(*args: Any) -> None:
            self.r.calls.append(("f", args, {}))
            self.d.del_handler(EvtTest, f)
        self.d.add_handler(EvtTest, f)
        self.d.add_handler(EvtTest, self.r.handler("b"))
        self.d.dispatch(EvtTest)
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["f", "b", "b"]

    def test_del_unknown(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.del_handler(EvtTest, self.r.handler("other"))
        self.d.del_handler(EvtOther, self.r.handler("a"))
        self.d.dispatch(EvtTest)
        assert self.r.names() == ["a"]

    def test_del_all(self) -> None:
        self.d.add_handler(EvtTest, self.r.handler("a"))
        self.d.add_handler(EvtOther, self.r.handler("b"))
        self.d.del_all_handlers()
        self.d.dispatch(EvtTest)
        self.d.dispatch(EvtOther)
        assert self.r.names() == []


class TestWaitFor:

    def setup_method(self) -> None:
        self.d = event.Dispatcher()
        self.waiter = threading.Thread(target=self.d.wait_for, args=(EvtTest, 5.0))

    def start_waiter(self) -> None:
        """ Start wait_for() in a thread and wait until it has registered its handler. """
        self.waiter.start()
        deadline = time.monotonic() + 5.0
        while not self.d.dispatch_handlers[EvtTest] and time.monotonic() < deadline:
            time.sleep(0.001)
        assert self.d.dispatch_handlers[EvtTest]

    def test_wait_for(self) -> None:
        self.start_waiter()
        self.d.dispatch(EvtTest, 1)
        self.waiter.join(timeout=5.0)
        assert not self.waiter.is_alive()
        assert self.d.dispatch_handlers[EvtTest] == []

    def test_wait_for_timeout(self) -> None:
        r = Recorder()
        regular = self.d.add_handler(EvtTest, r.method)
        once = self.d.add_handler(EvtTest, r.handler("once"), one_shot=True)
        for _ in range(3):
            with pytest.raises(exception.Timeout):
                self.d.wait_for(EvtTest, timeout=0)
        assert self.d.dispatch_handlers[EvtTest] == [regular, once]
        self.d.dispatch(EvtTest)
        assert r.names() == ["method", "once"]

    def test_wait_for_keyword_event(self) -> None:
        self.start_waiter()
        self.d.dispatch(EvtTest, value=1)
        self.waiter.join(timeout=5.0)
        assert not self.waiter.is_alive()
        assert self.d.dispatch_handlers[EvtTest] == []

    def test_interrupted_wait_removes_listener(self, monkeypatch: pytest.MonkeyPatch) -> None:
        regular = self.d.add_handler(EvtTest, Mock())
        waiter = Mock()
        waiter.wait.side_effect = KeyboardInterrupt
        monkeypatch.setattr(threading, "Event", Mock(return_value=waiter))
        with pytest.raises(KeyboardInterrupt):
            self.d.wait_for(EvtTest)
        assert self.d.dispatch_handlers[EvtTest] == [regular]

    def dispatch_before_removal(self, evt: Any, handler: event.Handler) -> None:
        self.d.dispatch(evt)
        event.Dispatcher.del_handler(self.d, evt, handler)

    def test_wait_for_event_during_timeout_cleanup(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Deliver the event after wait() times out but before the waiter is removed.
        monkeypatch.setattr(self.d, "del_handler", self.dispatch_before_removal)
        self.d.wait_for(EvtTest, timeout=0)
        assert self.d.dispatch_handlers[EvtTest] == []

    def test_wait_for_keeps_other_handlers(self) -> None:
        # wait_for() uses a one-shot handler, which must not cause the following handlers to be skipped.
        r = Recorder()
        self.start_waiter()
        self.d.add_handler(EvtTest, r.handler("b"))
        self.d.dispatch(EvtTest)
        self.waiter.join(timeout=5.0)
        assert not self.waiter.is_alive()
        assert r.names() == ["b"]


class TestStatusEvents:

    def test_status_events_are_unique(self) -> None:
        # Each status flag must have its own event, or flag changes are reported as other flags.
        assert len(set(event.STATUS_EVENTS.values())) == len(event.STATUS_EVENTS)

    def test_animating_idle(self) -> None:
        assert event.STATUS_EVENTS[robot.RobotStatusFlag.IS_ANIMATING_IDLE] is event.EvtRobotAnimatingIdleChange
