import pytest

from terminal_stream import ShellStartup, dimensions


@pytest.mark.parametrize('split',range(55))
def test_startup_marker_can_be_split_at_every_byte_without_leaking(split):
    stream=ShellStartup('a'*32)
    raw='banner\r\n'+stream.marker+'prompt # '
    first,ready1=stream.feed(raw[:split])
    second,ready2=stream.feed(raw[split:])
    assert first+second=='banner\r\nprompt # '
    assert ready1+ready2==1
    assert stream.ready
    assert stream.feed('{"type":"ready"}\r\n')==('{"type":"ready"}\r\n',False)


def test_wrong_marker_does_not_enable_input_or_remove_regular_output():
    stream=ShellStartup('a'*32)
    raw=ShellStartup('b'*32).marker
    output,ready=stream.feed(raw)
    assert not ready and not stream.ready
    assert output+stream.flush()==raw


def test_failed_startup_output_is_not_lost():
    stream=ShellStartup('a'*32)
    output,ready=stream.feed('failed\x1b]777;')
    assert output+stream.flush()=='failed\x1b]777;'
    assert not ready


def test_large_terminal_dimensions_do_not_silently_wrap_at_300_columns():
    assert dimensions(420,160)==(420,160)
    assert dimensions(-1,0)==(20,5)
    assert dimensions(100000,100000)==(1000,300)
