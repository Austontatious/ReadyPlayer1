from readyplayer1.computer_use.screen import Frame, frame_diff_score, frame_hash


def test_frame_hash_deterministic():
    rgb = b"\x00\x01\x02" * 10
    assert frame_hash(rgb) == frame_hash(rgb)


def test_frame_diff_score():
    rgb1 = b"\x00\x00\x00" * 10
    rgb2 = b"\xff\x00\x00" * 10
    f1 = Frame(width=1, height=10, rgb=rgb1, ts=0.0, hash=frame_hash(rgb1))
    f2 = Frame(width=1, height=10, rgb=rgb2, ts=0.0, hash=frame_hash(rgb2))
    diff = frame_diff_score(f1, f2, sample_stride=1)
    assert diff > 0.0
