"""Static checks on Python source using the ast module (no code is executed)."""
import ast
from dataclasses import dataclass, asdict


@dataclass
class Issue:
    line: int
    kind: str
    message: str

    def to_dict(self):
        return asdict(self)


class _Visitor(ast.NodeVisitor):
    def __init__(self):
        self.issues = []
        self.imported = {}
        self.used = set()
        self._loop_depth = 0

    def visit_Import(self, node):
        for a in node.names:
            self.imported[(a.asname or a.name).split(".")[0]] = node.lineno
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for a in node.names:
            self.imported[a.asname or a.name] = node.lineno
        self.generic_visit(node)

    def visit_Name(self, node):
        self.used.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        root = node
        while isinstance(root, ast.Attribute):
            root = root.value
        if isinstance(root, ast.Name):
            self.used.add(root.id)
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.issues.append(Issue(node.lineno, "bare-except",
                                     "Bare 'except:' hides real errors; catch a specific exception."))
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        for d in node.args.defaults + node.args.kw_defaults:
            if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                self.issues.append(Issue(node.lineno, "mutable-default",
                                         f"Function '{node.name}' uses a mutable default argument."))
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def _loop(self, node):
        self._loop_depth += 1
        if self._loop_depth == 3:
            self.issues.append(Issue(node.lineno, "deep-nesting",
                                     "Three nested loops (O(n^3)); consider a set/dict lookup or vectorisation."))
        for child in ast.walk(node):
            if (isinstance(child, ast.AugAssign) and isinstance(child.op, ast.Add)
                    and isinstance(child.value, (ast.JoinedStr, ast.Constant))
                    and isinstance(getattr(child.value, "value", ""), str)):
                self.issues.append(Issue(child.lineno, "str-concat-loop",
                                         "String built with += inside a loop; use ''.join()."))
                break
        self.generic_visit(node)
        self._loop_depth -= 1

    visit_For = visit_While = _loop

    def visit_Compare(self, node):
        for op, right in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant) and right.value is None:
                self.issues.append(Issue(node.lineno, "none-compare", "Use 'is None' / 'is not None'."))
        self.generic_visit(node)


def analyze(source: str) -> list:
    """Return a list of Issue objects. A syntax error is returned as a single issue."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [Issue(e.lineno or 0, "syntax-error", e.msg)]
    v = _Visitor()
    v.visit(tree)
    for name, line in v.imported.items():
        if name not in v.used and name != "*":
            v.issues.append(Issue(line, "unused-import", f"'{name}' is imported but never used."))
    return sorted(v.issues, key=lambda i: i.line)
