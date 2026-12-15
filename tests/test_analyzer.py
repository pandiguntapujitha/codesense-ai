from core.analyzer import analyze


def kinds(src):
    return {i.kind for i in analyze(src)}


def test_syntax_error():
    assert kinds("def f(:\n  pass") == {"syntax-error"}


def test_mutable_default_and_unused_import():
    k = kinds("import os\ndef f(x=[]):\n    return x\n")
    assert {"mutable-default", "unused-import"} <= k


def test_bare_except_none_compare():
    src = "try:\n    a = 1\nexcept:\n    a = None\nif a == None:\n    pass\n"
    assert {"bare-except", "none-compare"} <= kinds(src)


def test_clean_code_has_no_issues():
    assert analyze("import math\nprint(math.pi)\n") == []
