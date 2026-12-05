import pytest

pytest.importorskip("google.adk")

from google.adk.tools import FunctionTool  # noqa: E402

from app.agent_tools import ALL_TOOLS  # noqa: E402


@pytest.mark.parametrize("fn", ALL_TOOLS, ids=lambda f: f.__name__)
def test_adk_can_build_tool_declaration(fn):
    decl = FunctionTool(fn)._get_declaration()
    assert decl.name == fn.__name__
