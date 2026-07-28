"""
auto_mutate.py — automatically finds authorization guard clauses and
parameterized SQL queries in app.py, and generates the corresponding
mutants (Removal + Weakening for guards, Parameterization Removal for
SQL sinks), then tests every one automatically and reports MSI.

Usage:
    python auto_mutate.py
"""
import ast
import copy
import os
import subprocess
import sys

SOURCE_FILE = "app.py"


class GuardClauseFinder(ast.NodeVisitor):
    def __init__(self):
        self.guards = []

    def visit_If(self, node):
        if self._looks_like_guard(node):
            self.guards.append(node)
        self.generic_visit(node)

    @staticmethod
    def _looks_like_guard(node):
        if len(node.body) != 1:
            return False
        stmt = node.body[0]
        if not isinstance(stmt, ast.Return):
            return False
        return "403" in ast.dump(stmt)


def find_guards(source_code):
    tree = ast.parse(source_code)
    finder = GuardClauseFinder()
    finder.visit(tree)
    return finder.guards


def generate_removal_mutant(source_code, guard_lineno):
    tree = ast.parse(source_code)

    class GuardRemover(ast.NodeTransformer):
        def visit_If(self, node):
            self.generic_visit(node)
            if node.lineno == guard_lineno:
                return ast.Pass(lineno=node.lineno, col_offset=node.col_offset)
            return node

    mutated_tree = GuardRemover().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(mutated_tree)
    return ast.unparse(mutated_tree)


def generate_weakening_mutant(source_code, guard_lineno):
    tree = ast.parse(source_code)

    class GuardWeakener(ast.NodeTransformer):
        def visit_If(self, node):
            self.generic_visit(node)
            if node.lineno == guard_lineno:
                bypass_call = ast.Call(
                    func=ast.Attribute(
                        value=ast.Attribute(
                            value=ast.Name(id="request", ctx=ast.Load()),
                            attr="args", ctx=ast.Load()
                        ),
                        attr="get", ctx=ast.Load()
                    ),
                    args=[ast.Constant(value="debug")],
                    keywords=[],
                )
                bypass = ast.Compare(
                    left=bypass_call,
                    ops=[ast.NotEq()],
                    comparators=[ast.Constant(value="true")],
                )
                node.test = ast.BoolOp(op=ast.And(), values=[node.test, bypass])
            return node

    mutated_tree = GuardWeakener().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(mutated_tree)
    return ast.unparse(mutated_tree)


class SQLSinkFinder(ast.NodeVisitor):
    def __init__(self):
        self.sinks = []

    def visit_Call(self, node):
        if self._looks_like_sink(node):
            self.sinks.append(node)
        self.generic_visit(node)

    @staticmethod
    def _looks_like_sink(node):
        if not (isinstance(node.func, ast.Attribute) and node.func.attr == "execute"):
            return False
        if len(node.args) != 2:
            return False
        query_arg, params_arg = node.args
        if not (isinstance(query_arg, ast.Constant) and isinstance(query_arg.value, str)):
            return False
        if "?" not in query_arg.value:
            return False
        if not isinstance(params_arg, ast.Tuple) or len(params_arg.elts) != 1:
            return False
        return isinstance(params_arg.elts[0], ast.JoinedStr)


def find_sql_sinks(source_code):
    tree = ast.parse(source_code)
    finder = SQLSinkFinder()
    finder.visit(tree)
    return finder.sinks


def generate_sqli_mutant(source_code, sink_lineno):
    tree = ast.parse(source_code)

    class SinkRemover(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if node.lineno == sink_lineno and SQLSinkFinder._looks_like_sink(node):
                query_text = node.args[0].value
                prefix, suffix = query_text.split("?", 1)
                inner_fstring = node.args[1].elts[0]
                new_values = (
                    [ast.Constant(value=prefix + "'")]
                    + list(inner_fstring.values)
                    + [ast.Constant(value="'" + suffix)]
                )
                node.args = [ast.JoinedStr(values=new_values)]
            return node

    mutated_tree = SinkRemover().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(mutated_tree)
    return ast.unparse(mutated_tree)


def run_tests_against(module_name, keyword):
    env = {**os.environ, "APP_MODULE": module_name}
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "test_app.py", "-k", keyword, "-q"],
        env=env, capture_output=True, text=True,
    )
    return result.returncode != 0


def evaluate(mutant_source, filename, weak_keyword, robust_keyword):
    with open(filename, "w") as f:
        f.write(mutant_source)
    module_name = filename[:-3]
    weak_status = run_tests_against(module_name, weak_keyword)
    robust_status = run_tests_against(module_name, robust_keyword)
    return weak_status, robust_status


def msi(killed, n):
    return round(100 * killed / n) if n else 0


def main():
    with open(SOURCE_FILE) as f:
        source_code = f.read()

    guards = find_guards(source_code)
    sinks = find_sql_sinks(source_code)
    print(f"Found {len(guards)} authorization guard clause(s) and "
          f"{len(sinks)} parameterized SQL sink(s) in {SOURCE_FILE}:")
    for g in guards:
        print(f"  - guard clause at line {g.lineno}")
    for s in sinks:
        print(f"  - SQL sink at line {s.lineno}")
    print()

    removal_weak_killed = removal_robust_killed = 0
    weakening_weak_killed = weakening_robust_killed = 0
    sqli_weak_killed = sqli_robust_killed = 0
    generated_files = []

    for i, guard in enumerate(guards, start=1):
        removal_source = generate_removal_mutant(source_code, guard.lineno)
        removal_file = f"app_auto_removal_{i}.py"
        w, r = evaluate(removal_source, removal_file, "weak", "robust")
        generated_files.append(removal_file)
        if w: removal_weak_killed += 1
        if r: removal_robust_killed += 1
        print(f"Removal mutant {i} (line {guard.lineno}): "
              f"weak={'KILLED' if w else 'SURVIVED'} robust={'KILLED' if r else 'SURVIVED'}")

        weakening_source = generate_weakening_mutant(source_code, guard.lineno)
        weakening_file = f"app_auto_weakening_{i}.py"
        w, r = evaluate(weakening_source, weakening_file, "weak", "robust")
        generated_files.append(weakening_file)
        if w: weakening_weak_killed += 1
        if r: weakening_robust_killed += 1
        print(f"Weakening mutant {i} (line {guard.lineno}): "
              f"weak={'KILLED' if w else 'SURVIVED'} robust={'KILLED' if r else 'SURVIVED'}")

    print()
    for i, sink in enumerate(sinks, start=1):
        sqli_source = generate_sqli_mutant(source_code, sink.lineno)
        sqli_file = f"app_auto_sqli_{i}.py"
        w, r = evaluate(sqli_source, sqli_file, "weak", "robust")
        generated_files.append(sqli_file)
        if w: sqli_weak_killed += 1
        if r: sqli_robust_killed += 1
        print(f"SQLi mutant {i} (line {sink.lineno}): "
              f"weak={'KILLED' if w else 'SURVIVED'} robust={'KILLED' if r else 'SURVIVED'}")

    total_guards = len(guards)
    total_sinks = len(sinks)
    total_mutants = total_guards * 2 + total_sinks

    print()
    print("=" * 60)
    print(f"REMOVAL operator    - weak MSI: {removal_weak_killed}/{total_guards} = {msi(removal_weak_killed, total_guards)}%"
          f"   robust MSI: {removal_robust_killed}/{total_guards} = {msi(removal_robust_killed, total_guards)}%")
    print(f"WEAKENING operator  - weak MSI: {weakening_weak_killed}/{total_guards} = {msi(weakening_weak_killed, total_guards)}%"
          f"   robust MSI: {weakening_robust_killed}/{total_guards} = {msi(weakening_robust_killed, total_guards)}%")
    print(f"SQLi PARAM. REMOVAL - weak MSI: {sqli_weak_killed}/{total_sinks} = {msi(sqli_weak_killed, total_sinks)}%"
          f"   robust MSI: {sqli_robust_killed}/{total_sinks} = {msi(sqli_robust_killed, total_sinks)}%")
    print("-" * 60)
    combined_weak = removal_weak_killed + weakening_weak_killed + sqli_weak_killed
    combined_robust = removal_robust_killed + weakening_robust_killed + sqli_robust_killed
    print(f"COMBINED (all 3 operator types, {total_mutants} mutants) - "
          f"weak MSI: {combined_weak}/{total_mutants} = {msi(combined_weak, total_mutants)}%"
          f"   robust MSI: {combined_robust}/{total_mutants} = {msi(combined_robust, total_mutants)}%")
    print("=" * 60)
    print()
    print("Generated mutant files:", ", ".join(generated_files))


if __name__ == "__main__":
    main()
