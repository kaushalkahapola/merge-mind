import pytest
from app.parser.conflict_parser import parse_conflicts


def test_parse_simple_conflict():
    content = """def hello():
<<<<<<< HEAD
    print("hello ours")
=======
    print("hello theirs")
>>>>>>> branch-name
"""
    conflicts = parse_conflicts(content)
    assert len(conflicts) == 1
    assert conflicts[0].index == 0
    assert conflicts[0].start_line == 2
    assert conflicts[0].end_line == 6
    assert conflicts[0].ours_raw == '    print("hello ours")'
    assert conflicts[0].theirs_raw == '    print("hello theirs")'
    assert conflicts[0].base_raw is None


def test_parse_3way_conflict():
    content = """def hello():
<<<<<<< HEAD
    print("hello ours")
||||||| base
    print("hello base")
=======
    print("hello theirs")
>>>>>>> branch-name
"""
    conflicts = parse_conflicts(content)
    assert len(conflicts) == 1
    assert conflicts[0].ours_raw == '    print("hello ours")'
    assert conflicts[0].base_raw == '    print("hello base")'
    assert conflicts[0].theirs_raw == '    print("hello theirs")'


def test_parse_multiple_conflicts():
    content = """<<<<<<< HEAD
ours 1
=======
theirs 1
>>>>>>> branch-1

middle text

<<<<<<< HEAD
ours 2
=======
theirs 2
>>>>>>> branch-2
"""
    conflicts = parse_conflicts(content)
    assert len(conflicts) == 2
    assert conflicts[0].ours_raw == "ours 1"
    assert conflicts[1].ours_raw == "ours 2"
    assert conflicts[0].index == 0
    assert conflicts[1].index == 1


def test_no_conflicts():
    content = "def hello():\n    print('hello')"
    conflicts = parse_conflicts(content)
    assert len(conflicts) == 0


def test_incomplete_conflict():
    content = """<<<<<<< HEAD
ours only
"""
    conflicts = parse_conflicts(content)
    assert len(conflicts) == 0
