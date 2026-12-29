"""Checks for renamed parts: some LDraw '~Moved to' files also shift or turn the new part.
From the brickbuilder-mcp folder:
    uv run python tests/test_moved_parts.py
"""
import numpy as np

from brickbuilder import geometry, ldraw
from brickbuilder.model import Model, legacy_part_id

SHIFTED, TURNED = "2879c01", "3464"        # wheels on an axle: 34 LDU; a wheel: turned 90 degrees


def corners(polys):
    return np.unique(np.round(polys.reshape(-1, 3), 2), axis=0)


def same_place(part, **where):
    """The placed part must fill the same box as the old part file drawn at that position."""
    m = Model("moved")
    p = m.add(part, 0, 0, 0, 0, ldu=[10, -200, 30], **where)
    g = m.geometry(p.id)
    base = np.array(where.get("matrix", np.eye(3)), float)
    want = geometry.load(part).polys @ base.T + [10, -200, 30]
    got = geometry.load(p.part).polys @ g.matrix.T + g.pos
    assert np.allclose([corners(want).min(0), corners(want).max(0)],
                       [corners(got).min(0), corners(got).max(0)], atol=0.05), part
    return p


def test_shift_is_kept():
    assert np.allclose(ldraw.moved_frame(SHIFTED)[1], [0, 34, 0])
    p = same_place(SHIFTED)
    assert p.part == "70720c01" and np.allclose(p.ldu, [10, -166, 30])


def test_turn_is_kept():
    assert not np.allclose(ldraw.moved_frame(TURNED)[2], np.eye(3))
    same_place(TURNED)


def test_both_on_a_tilted_part():
    t = np.radians(30)
    tilt = [[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]
    same_place(SHIFTED, matrix=tilt)
    same_place(TURNED, matrix=tilt)
    same_place("2714", matrix=tilt)                       # shifted and turned


def test_plain_renames_are_untouched():
    p = same_place("3023")
    assert p.part == "3023b" and p.ldu == [10, -200, 30] and p.matrix is None
    p = same_place("70720c01")                             # the new number itself
    assert p.ldu == [10, -200, 30] and p.matrix is None


def test_export_with_old_numbers_keeps_the_place():
    """to_ldr writes old numbers for older programs, at the position that draws the same part."""
    t = np.radians(30)
    tilt = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    for new, old in (("3464b", "3464"), ("3855b", "3855"), ("3023b", "3023")):
        assert legacy_part_id(new) == old
        m = Model("export")
        g = m.geometry(m.add(new, 0, 0, 0, 0, ldu=[10, -200, 30], matrix=tilt).id)
        tok = next(ln.split() for ln in m.to_ldr(legacy_ids=True).splitlines() if ln.startswith("1 "))
        assert tok[14] == old + ".dat"
        nums = np.array(tok[2:14], float)
        drawn = geometry.load(old).polys @ nums[3:].reshape(3, 3).T + nums[:3]
        want = geometry.load(new).polys @ g.matrix.T + g.pos
        assert np.allclose([corners(want).min(0), corners(want).max(0)],
                           [corners(drawn).min(0), corners(drawn).max(0)], atol=0.1), new


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
