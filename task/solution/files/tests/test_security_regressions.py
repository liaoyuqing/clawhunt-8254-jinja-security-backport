"""Hidden acceptance tests for the Jinja security backport task.

Run with the candidate's ``src`` on PYTHONPATH (see tests/test.sh).
"""

from __future__ import annotations

import pytest

from jinja2 import DictLoader
from jinja2 import Environment
from jinja2 import UndefinedError
from jinja2.exceptions import SecurityError
from jinja2.sandbox import ImmutableSandboxedEnvironment
from jinja2.sandbox import SandboxedEnvironment


@pytest.mark.parametrize("sep", ["\t", "\n", "\f", "\r", "\v", " ", "/", ">", "="])
def test_xmlattr_rejects_parser_state_changing_key(sep: str) -> None:
    env = Environment(autoescape=True)
    t = env.from_string("{{ {key: 'value'}|xmlattr }}")
    with pytest.raises(ValueError):
        t.render(key=f"data-x{sep}onclick=alert(1)")


def test_xmlattr_keeps_escaping_values_and_skips_empty_values() -> None:
    env = Environment(autoescape=True)
    t = env.from_string(
        "{{ {'class': 'my_list', 'data-x': 'a\"b<c', "
        "'empty': none, 'u': null}|xmlattr }}"
    )
    out = t.render()
    assert out == ' class="my_list" data-x="a&#34;b&lt;c"'


def test_xmlattr_accepts_namespaced_attributes() -> None:
    env = Environment(autoescape=True)
    out = env.from_string(
        "{{ {'xlink:href': '/x', 'aria-label': 'a b'}|xmlattr }}"
    ).render()
    assert out == ' xlink:href="/x" aria-label="a b"'


def test_immutable_sandbox_blocks_sequence_clear_and_pop() -> None:
    env = ImmutableSandboxedEnvironment()
    with pytest.raises(SecurityError):
        env.from_string("{{ [].clear() }}").render()
    with pytest.raises(SecurityError):
        env.from_string("{{ [1].pop() }}").render()


def test_immutable_sandbox_still_blocks_existing_mutations() -> None:
    env = ImmutableSandboxedEnvironment()
    for source in ("{{ [].append(23) }}", "{{ {1: 2}.clear() }}"):
        with pytest.raises(SecurityError):
            env.from_string(source).render()


def test_sandbox_blocks_format_reference_passed_to_filter() -> None:
    def run(value, arg):
        return value.run(arg)

    env = SandboxedEnvironment()
    env.filters["run"] = run
    t = env.from_string(
        '{% set ns = namespace(run="{0.__call__.__builtins__[__import__]}".format) %}'
        "{{ ns | run(not_here) }}"
    )
    with pytest.raises(SecurityError):
        t.render()


def test_sandbox_blocks_format_reference_obtained_by_subscript() -> None:
    env = SandboxedEnvironment()
    t = env.from_string(
        '{{ "{0.__call__.__builtins__[__import__]}"["format"](not_here) }}'
    )
    with pytest.raises(SecurityError):
        t.render()


def test_sandbox_blocks_format_map_reference_passed_to_filter() -> None:
    def run(value, arg):
        return value.run(arg)

    env = SandboxedEnvironment()
    env.filters["run"] = run
    t = env.from_string(
        '{% set ns = namespace(run="{x.__class__.__mro__}".format_map) %}'
        "{{ ns | run({'x': 1}) }}"
    )
    with pytest.raises(SecurityError):
        t.render()


def test_sandbox_attr_filter_wraps_str_format() -> None:
    env = SandboxedEnvironment()
    t = env.from_string(
        '{{ "{0.__call__.__builtins__[__import__]}"|attr("format")(not_here) }}'
    )
    with pytest.raises(SecurityError):
        t.render()


def test_sandbox_still_formats_plain_strings() -> None:
    env = SandboxedEnvironment()
    assert env.from_string('{{ "{0} {name}".format(1, name="x") }}').render() == "1 x"
    assert env.from_string('{{ "a{b}c".format(b=2) }}').render() == "a2c"


def test_sandbox_format_map_keeps_markup_escaping() -> None:
    env = SandboxedEnvironment(autoescape=True)
    t = env.from_string(
        '{{ ("a{x.foo}b{y}"|safe).format_map({"x":{"foo":42},"y":"<foo>"}) }}'
    )
    assert t.render() == "a42b&lt;foo&gt;"


def test_sandbox_attr_filter_still_reads_safe_attributes() -> None:
    class Thing:
        value = "ok"

    env = SandboxedEnvironment()
    assert env.from_string('{{ thing|attr("value") }}').render(thing=Thing()) == "ok"


def test_curly_template_name_does_not_break_undefined_error() -> None:
    env = Environment(
        loader=DictLoader(
            {
                "{bad}": "{% from 'macro' import m %}{{ m() }}",
                "macro": "",
            }
        )
    )
    with pytest.raises(UndefinedError):
        env.get_template("{bad}").render()


def test_template_name_cannot_execute_python(capsys) -> None:
    marker = "jinja_filename_poc_9f3c"
    name = "{__import__('builtins').print('" + marker + "')}"
    env = Environment(
        loader=DictLoader(
            {
                name: "{% from 'macro' import m %}{{ m() }}",
                "macro": "",
            }
        )
    )
    with pytest.raises(UndefinedError):
        env.get_template(name).render()
    captured = capsys.readouterr()
    assert marker not in captured.out + captured.err
