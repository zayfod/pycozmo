import pytest

from pycozmo.window import BaseWindow, ReceiveWindow, SendWindow
from pycozmo.exception import NoSpace


class TestBaseWindowCreate:

    def test_create_1(self) -> None:
        w = BaseWindow(1)
        assert w.size == 1
        assert w.expected_seq == 0
        assert w.max_seq == 2

    def test_create_4(self) -> None:
        w = BaseWindow(4)
        assert w.size == 8
        assert w.expected_seq == 0
        assert w.max_seq == 16

    def test_create_4_limited(self) -> None:
        w = BaseWindow(4, size=8)
        assert w.size == 8
        assert w.expected_seq == 0
        assert w.max_seq == 16

    def test_create_invalid(self) -> None:
        with pytest.raises(ValueError):
            BaseWindow(-1)

    def test_create_invalid2(self) -> None:
        with pytest.raises(ValueError):
            BaseWindow(0)

    def test_create_limited_invalid(self) -> None:
        with pytest.raises(ValueError):
            BaseWindow(3, size=0)

    def test_create_limited_invalid2(self) -> None:
        with pytest.raises(ValueError):
            BaseWindow(3, size=10)


class TestBaseWindowIsValidSeq1:

    def setup_method(self) -> None:
        self.w = BaseWindow(1)

    def test_negative(self) -> None:
        assert not self.w.is_valid_seq(-1)

    def test_first_valid(self) -> None:
        assert self.w.is_valid_seq(0)

    def test_last_valid(self) -> None:
        assert self.w.is_valid_seq(1)

    def test_too_large(self) -> None:
        assert not self.w.is_valid_seq(2)

    def test_too_large2(self) -> None:
        assert not self.w.is_valid_seq(100)


class TestBaseWindowIsValidSeq4:

    def setup_method(self) -> None:
        self.w = BaseWindow(4)

    def test_negative(self) -> None:
        assert not self.w.is_valid_seq(-1)

    def test_first_valid(self) -> None:
        assert self.w.is_valid_seq(0)

    def test_last_valid(self) -> None:
        assert self.w.is_valid_seq(15)

    def test_too_large(self) -> None:
        assert not self.w.is_valid_seq(16)

    def test_too_large2(self) -> None:
        assert not self.w.is_valid_seq(100)


class TestBaseWindowIsValidSeq16:

    def setup_method(self) -> None:
        self.w = BaseWindow(16)

    def test_negative(self) -> None:
        assert not self.w.is_valid_seq(-1)

    def test_first_valid(self) -> None:
        assert self.w.is_valid_seq(0)

    def test_last_valid(self) -> None:
        assert self.w.is_valid_seq(65535)

    def test_too_large(self) -> None:
        assert not self.w.is_valid_seq(65536)

    def test_too_large2(self) -> None:
        assert not self.w.is_valid_seq(100000)


class TestReceiveWindow:

    def setup_method(self) -> None:
        self.w = ReceiveWindow(3, size=4)

    def test_is_out_of_order(self) -> None:
        assert not self.w.is_out_of_order(0)
        assert not self.w.is_out_of_order(3)
        assert self.w.is_out_of_order(4)
        assert self.w.is_out_of_order(7)

    def test_is_out_of_order_wrapped(self) -> None:
        self.w.expected_seq = 7
        self.w.last_seq = (self.w.expected_seq + self.w.size - 1) % self.w.max_seq
        assert self.w.is_out_of_order(6)
        assert not self.w.is_out_of_order(7)
        assert not self.w.is_out_of_order(0)
        assert not self.w.is_out_of_order(1)
        assert not self.w.is_out_of_order(2)
        assert self.w.is_out_of_order(3)

    def test_exists(self) -> None:
        assert not self.w.exists(0)
        assert not self.w.exists(1)
        self.w.put(1, "1")
        assert not self.w.exists(0)
        assert self.w.exists(1)

    def test_put_get(self) -> None:
        assert self.w.get() is None
        self.w.put(1, "1")
        self.w.put(0, "0")
        assert self.w.get() == "0"
        assert self.w.get() == "1"
        assert self.w.get() is None

    def test_sequence(self) -> None:
        sequence = list(range(1, 100))
        expected_sequence = list(range(1, 100))
        received_sequence = []
        for seq, data in enumerate(sequence):
            self.w.put(seq % self.w.max_seq, data)
            data = self.w.get()
            if data:
                received_sequence.append(data)
        assert received_sequence == expected_sequence

    def test_sequence2(self) -> None:
        sequence = [
            (0, 1),
            (1, 2),
            (2, 3),
            (4, 5),
            (3, 4),
            (5, 6),
            (7, 8),
            (6, 7),
            (0, 9),
            (1, 10),
        ]
        expected_sequence = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        received_sequence = []
        for seq, data in sequence:
            self.w.put(seq, data)
            while True:
                data = self.w.get()
                if data:
                    received_sequence.append(data)
                else:
                    break
        assert expected_sequence == received_sequence


class TestSendWindow:

    def setup_method(self) -> None:
        self.w = SendWindow(3, size=4)

    def test_is_out_of_order_empty(self) -> None:
        for i in range(-2, self.w.max_seq + 2):
            assert self.w.is_out_of_order(i)

    def test_is_out_of_order_full(self) -> None:
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        assert self.w.is_out_of_order(7)
        assert not self.w.is_out_of_order(0)
        assert not self.w.is_out_of_order(1)
        assert not self.w.is_out_of_order(2)
        assert self.w.is_out_of_order(3)

    def test_is_out_of_order_full_wrapped(self) -> None:
        self.w.expected_seq = 6
        self.w.next_seq = 6
        self.w.put("w")
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        assert not self.w.is_out_of_order(0)
        assert not self.w.is_out_of_order(1)
        assert self.w.is_out_of_order(2)
        assert self.w.is_out_of_order(5)
        assert not self.w.is_out_of_order(6)
        assert not self.w.is_out_of_order(7)

    def test_is_out_of_order_one(self) -> None:
        self.w.put("1")
        assert self.w.is_out_of_order(7)
        assert not self.w.is_out_of_order(0)
        assert self.w.is_out_of_order(1)

    def test_is_full(self) -> None:
        assert not self.w.is_full()
        self.w.put("w")
        assert not self.w.is_full()
        self.w.put("x")
        assert not self.w.is_full()
        self.w.put("y")
        assert not self.w.is_full()
        self.w.put("z")
        assert self.w.is_full()

    def test_is_full_wrapped(self) -> None:
        self.w.expected_seq = 6
        self.w.next_seq = 6
        assert not self.w.is_full()
        self.w.put("w")
        assert not self.w.is_full()
        self.w.put("x")
        assert not self.w.is_full()
        self.w.put("y")
        assert not self.w.is_full()
        self.w.put("z")
        assert self.w.is_full()

    def test_put(self) -> None:
        assert self.w.window == [None, None, None, None]
        self.w.put("x")
        assert self.w.expected_seq == 0
        assert self.w.next_seq == 1
        assert self.w.window == ["x", None, None, None]

    def test_put_full(self) -> None:
        self.w.put("w")
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        assert self.w.expected_seq == 0
        assert self.w.next_seq == 4
        assert self.w.window == ["w", "x", "y", "z"]

    def test_put_full_exception(self) -> None:
        self.w.put("w")
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        with pytest.raises(NoSpace):
            self.w.put("e")

    def test_acknowledge_empty(self) -> None:
        self.w.acknowledge(5)
        assert self.w.window == [None, None, None, None]
        assert self.w.expected_seq == 0
        assert self.w.next_seq == 0

    def test_acknowledge(self) -> None:
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        self.w.acknowledge(1)
        assert self.w.window == [None, None, "z", None]
        assert self.w.expected_seq == 2
        assert self.w.next_seq == 3

    def test_acknowledge_wrapped(self) -> None:
        self.w.expected_seq = 6
        self.w.next_seq = 6
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        self.w.acknowledge(7)
        assert self.w.window == ["z", None, None, None]
        assert self.w.expected_seq == 0
        assert self.w.next_seq == 1

    def test_get_empty(self) -> None:
        assert self.w.get() == []

    def test_get(self) -> None:
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        assert self.w.get() == [(0, "x"), (1, "y"), (2, "z")]

    def test_get_wrapped(self) -> None:
        self.w.expected_seq = 6
        self.w.next_seq = 6
        self.w.put("x")
        self.w.put("y")
        self.w.put("z")
        assert self.w.get() == [(6, "x"), (7, "y"), (0, "z")]
