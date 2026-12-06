import asyncio
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from moroop_mcp.services.assistant import (
    openai_tool_definitions, AssistantService, MAX_TOOL_ROUNDS, SYSTEM_INSTRUCTIONS,
    groq_relevant_tools, _model_tool_result,
)


class AssistantTests(unittest.TestCase):
    def test_groq_limits_tool_schemas_to_question_domain(self):
        names = [
            "search_jobs", "search_operations", "get_job_evidence",
            "search_dispatch_events", "search_robot_states", "list_shifts",
            "search_kits", "search_investigations",
        ]
        tools = [{"name": name, "annotations": {"readOnlyHint": True}} for name in names]

        selected = groq_relevant_tools(
            "On 27 July, where exactly did the failed job fail?", tools,
        )

        self.assertEqual(
            [tool["name"] for tool in selected],
            ["search_jobs", "search_operations", "get_job_evidence", "search_dispatch_events", "list_shifts"],
        )

    def test_groq_gets_dispatch_events_for_refusal_and_denial_wording(self):
        # Regression: "dispatcher refuse" and "starts were denied" once matched no
        # dispatch keyword, so the model never saw the only tool with the answer.
        tools = [{"name": name, "annotations": {"readOnlyHint": True}}
                 for name in ("search_operations", "search_dispatch_events", "list_shifts")]
        for question in (
            "How many times did the dispatcher refuse to start an operation by 23:00 UTC on 31 July 2026?",
            "When did the dispatcher first refuse to start an operation?",
            "How many operation starts were denied in the evening shift on 27 July 2026?",
            "Was any operation start denial recorded?",
        ):
            with self.subTest(question=question):
                selected = [tool["name"] for tool in groq_relevant_tools(question, tools)]
                self.assertIn("search_dispatch_events", selected)

    def test_model_receives_structured_result_without_duplicate_text(self):
        result = {
            "structuredContent": {"total": 1},
            "content": [{"type": "text", "text": "duplicate text rendering"}],
            "isError": False,
        }
        self.assertEqual(_model_tool_result(result), {"structuredContent": {"total": 1}})

    def test_job_outcome_is_constrained_to_database_values(self):
        from typing import get_type_hints, get_args, get_origin, Literal
        from moroop_mcp.mcp_server.tools import search_jobs

        annotation = get_type_hints(search_jobs, include_extras=True)["outcome"]
        outcome_union = get_args(annotation)[0]
        literal = next(arg for arg in get_args(outcome_union) if get_origin(arg) is Literal)
        self.assertEqual(get_args(literal), ("SUCCESS", "FAILURE"))

    def test_robot_obstacle_query_uses_dataset_semantics(self):
        from moroop_mcp.mcp_server.tools import search_robot_states

        self.assertIn("stuck_reason='ObstacleInTheWay'", search_robot_states.__doc__)
        self.assertIn("cannot identify a robot", search_robot_states.__doc__)
        self.assertIn("sample IDs but no robot_id", SYSTEM_INSTRUCTIONS)

    def test_every_mcp_tool_has_domain_guidance_and_parameter_descriptions(self):
        from typing import Annotated, get_origin, get_type_hints
        from moroop_mcp.mcp_server import tools as mcp_tools

        functions = [
            mcp_tools.search_jobs, mcp_tools.search_operations, mcp_tools.get_job_evidence,
            mcp_tools.search_dispatch_events, mcp_tools.search_robot_states,
            mcp_tools.list_shifts, mcp_tools.get_shift_summary, mcp_tools.search_kits, mcp_tools.get_kit_job_references,
            mcp_tools.compare_shifts, mcp_tools.open_investigation, mcp_tools.update_investigation,
            mcp_tools.search_investigations,
        ]
        for function in functions:
            with self.subTest(tool=function.__name__):
                self.assertGreaterEqual(len(function.__doc__ or ""), 180)
                hints = get_type_hints(function, include_extras=True)
                for name in function.__annotations__:
                    if name == "return":
                        continue
                    if name == "ctx":
                        continue
                    self.assertIs(get_origin(hints[name]), Annotated, f"{function.__name__}.{name} needs a parameter description")

    def test_mcp_registration_exposes_robot_guidance_in_wire_schema(self):
        from moroop_mcp.mcp_server.server import mcp

        tools = asyncio.run(mcp.list_tools())
        robot_tool = next(tool for tool in tools if tool.name == "search_robot_states")
        schema = robot_tool.input_schema
        self.assertIn("ObstacleInTheWay", robot_tool.description)
        self.assertIn("no robot_id", robot_tool.description)
        stuck_reason = json.dumps(schema["properties"]["stuck_reason"])
        self.assertIn('"enum": ["None", "ObstacleInTheWay", "GoalObstructed"]', stuck_reason)

    def test_category_filters_advertise_the_real_values_so_the_model_cannot_invent_them(self):
        from moroop_mcp.mcp_server.server import mcp

        tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}

        def schema_for(tool_name: str, parameter: str) -> str:
            return json.dumps(tools[tool_name].input_schema["properties"][parameter])

        self.assertIn('"kitting"', schema_for("search_operations", "goal"))
        self.assertNotIn('"Kitting"', schema_for("search_operations", "goal"))
        self.assertIn('"operation_start_denied"', schema_for("search_dispatch_events", "event_type"))
        self.assertNotIn("START_DENIED", schema_for("search_operations", "state"))
        self.assertIn("search_dispatch_events", tools["search_operations"].description)
        self.assertIn("pattern", schema_for("get_shift_summary", "shift_id"))
        for name, tool in tools.items():
            with self.subTest(tool=name):
                self.assertIs(tool.input_schema.get("additionalProperties"), False)

    def test_mcp_tools_advertise_titles_annotations_and_typed_outputs(self):
        from moroop_mcp.mcp_server.server import mcp

        tools = asyncio.run(mcp.list_tools())
        self.assertEqual(len(tools), 13)
        for tool in tools:
            with self.subTest(tool=tool.name):
                self.assertTrue(tool.title)
                self.assertIsNotNone(tool.annotations)
                self.assertEqual(tool.output_schema.get("type"), "object")
                self.assertNotEqual(tool.output_schema.get("additionalProperties"), True)
        write_tool = next(tool for tool in tools if tool.name == "open_investigation")
        self.assertFalse(write_tool.annotations.read_only_hint)
        self.assertIn("evidence", write_tool.input_schema["properties"])
        self.assertEqual(write_tool.input_schema["required"], ["title", "summary", "priority", "evidence"])
        self.assertNotIn("approval", write_tool.input_schema["properties"])
        self.assertNotIn("created_by", write_tool.input_schema["properties"])
        self.assertTrue(write_tool.meta["anthropic/requiresUserInteraction"])
        update_tool = next(tool for tool in tools if tool.name == "update_investigation")
        self.assertFalse(update_tool.annotations.read_only_hint)
        self.assertTrue(update_tool.meta["anthropic/requiresUserInteraction"])
        self.assertIn("expected_status", update_tool.input_schema["properties"])
        self.assertNotIn("approval", update_tool.input_schema["properties"])
        self.assertTrue(next(tool for tool in tools if tool.name == "search_investigations").annotations.read_only_hint)

    def test_web_mcp_client_approval_is_scoped_to_exact_target_and_note(self):
        from types import SimpleNamespace
        from moroop_mcp.host import gateway

        async def run():
            message = 'Approval details: {"actor":"northgate-mcp","note":"reviewed note","target":"job-1"}'
            token = gateway._host_approval.set({
                "details": '{"actor":"northgate-mcp","note":"reviewed note","target":"job-1"}',
            })
            try:
                accepted = await gateway._host_elicitation(None, SimpleNamespace(message=message))
                rejected = await gateway._host_elicitation(
                    None, SimpleNamespace(message=message.replace("job-1", "job-2")),
                )
                return accepted, rejected
            finally:
                gateway._host_approval.reset(token)

        accepted, rejected = asyncio.run(run())
        self.assertEqual(accepted.action, "accept")
        self.assertEqual(accepted.content, {"approved": True})
        self.assertEqual(rejected.action, "decline")

    def test_model_sees_only_tools_marked_read_only(self):
        tools = [
            {"name": "search_jobs", "description": "Search jobs", "inputSchema": {"type": "object"},
             "annotations": {"readOnlyHint": True}},
            {"name": "open_investigation", "description": "Open investigation", "inputSchema": {"type": "object"},
             "annotations": {"readOnlyHint": False}},
        ]
        definitions = openai_tool_definitions(tools)
        self.assertEqual([item["function"]["name"] for item in definitions], ["search_jobs"])

    def test_model_tool_loop_calls_mcp_and_returns_evidence(self):
        class FakeGateway:
            called = []

            async def list_tools(self):
                return [{
                    "name": "search_jobs", "description": "Search jobs",
                    "inputSchema": {"type": "object", "properties": {}},
                    "annotations": {"readOnlyHint": True},
                }]

            async def call_tool(self, name, arguments):
                self.called.append((name, arguments))
                return {"items": [{"id": "J-1"}]}

        class FakeCompletions:
            def __init__(self, messages):
                self.items = iter(messages)
                self.requests = []

            async def create(self, **kwargs):
                self.requests.append(kwargs)
                return SimpleNamespace(choices=[SimpleNamespace(message=next(self.items))])

        async def run():
            gateway = FakeGateway()
            call = SimpleNamespace(id="call_1", function=SimpleNamespace(
                name="search_jobs", arguments='{"shift_id":"s1"}',
            ))
            reasoning_details = [{"type": "reasoning.test", "data": "preserve-me"}]
            completions = FakeCompletions([
                SimpleNamespace(content="Searching.", tool_calls=[call], reasoning_details=reasoning_details),
                SimpleNamespace(content="Job J-1 is present in shift s1.", tool_calls=[], reasoning_details=None),
            ])
            client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
            with patch("moroop_mcp.services.assistant.AI_PROVIDER", "openrouter"):
                result = await AssistantService(gateway, client=client).ask("Find job J-1")
            return gateway, completions, result, reasoning_details

        from moroop_mcp.services.assistant import AssistantService

        gateway, completions, result, reasoning_details = asyncio.run(run())
        self.assertEqual(gateway.called, [("search_jobs", {"shift_id": "s1"})])
        self.assertEqual(result["answer"], "Job J-1 is present in shift s1.")
        self.assertEqual(result["tool_calls"][0]["result"], {"items": [{"id": "J-1"}]})
        second_messages = completions.requests[1]["messages"]
        self.assertEqual(second_messages[-1]["role"], "tool")
        self.assertEqual(second_messages[-1]["tool_call_id"], "call_1")
        self.assertEqual(second_messages[-2]["reasoning_details"], reasoning_details)
        self.assertIn("reasoning", completions.requests[0]["extra_body"])

    def test_empty_model_reply_is_retried_once_then_reported(self):
        from moroop_mcp.services.assistant import AssistantService, EmptyAnswerError

        class FakeGateway:
            async def list_tools(self):
                return [{"name": "search_jobs", "description": "Search jobs",
                         "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": True}}]

        class FakeCompletions:
            def __init__(self, replies):
                self.replies = iter(replies)
                self.requests = []

            async def create(self, **kwargs):
                self.requests.append(kwargs)
                return SimpleNamespace(choices=[SimpleNamespace(message=next(self.replies))])

        empty = SimpleNamespace(content="", tool_calls=[], reasoning_details=None)
        answer = SimpleNamespace(content="One job failed.", tool_calls=[], reasoning_details=None)

        async def ask(replies):
            completions = FakeCompletions(replies)
            client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
            with patch("moroop_mcp.services.assistant.AI_PROVIDER", "openrouter"):
                return await AssistantService(FakeGateway(), client=client).ask("How many jobs failed?"), completions

        result, completions = asyncio.run(ask([empty, answer]))
        self.assertEqual(result["answer"], "One job failed.")
        self.assertEqual(completions.requests[1]["messages"][-1]["role"], "user")

        with self.assertRaises(EmptyAnswerError):
            asyncio.run(ask([empty, empty]))

    def test_tool_round_limit_forces_final_answer_from_collected_evidence(self):
        class FakeGateway:
            def __init__(self):
                self.calls = []

            async def list_tools(self):
                return [{"name": "search_jobs", "description": "Search jobs",
                         "inputSchema": {"type": "object", "properties": {}},
                         "annotations": {"readOnlyHint": True}}]

            async def call_tool(self, name, arguments):
                self.calls.append((name, arguments))
                return {"items": [{"id": f"J-{len(self.calls)}"}]}

        class FakeCompletions:
            def __init__(self):
                self.count = 0
                self.requests = []

            async def create(self, **kwargs):
                self.count += 1
                self.requests.append(kwargs)
                if kwargs["tool_choice"] == "none":
                    message = SimpleNamespace(content="The retrieved robot records show the requested results.",
                                              tool_calls=[], reasoning_details=None)
                    return SimpleNamespace(choices=[SimpleNamespace(message=message)])
                call = SimpleNamespace(id=f"call_{self.count}", function=SimpleNamespace(
                    name="search_jobs", arguments="{}"))
                return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                    content=None, tool_calls=[call], reasoning_details=None))])

        async def run():
            gateway = FakeGateway()
            completions = FakeCompletions()
            client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
            result = await AssistantService(gateway, client=client).ask("Which jobs failed?")
            return gateway, completions, result

        gateway, completions, result = asyncio.run(run())
        self.assertNotIn("incomplete", result)
        self.assertEqual(result["answer"], "The retrieved robot records show the requested results.")
        self.assertEqual(len(result["tool_calls"]), MAX_TOOL_ROUNDS)
        self.assertEqual(len(gateway.calls), MAX_TOOL_ROUNDS)
        self.assertEqual(completions.count, MAX_TOOL_ROUNDS + 1)
        self.assertEqual(completions.requests[-1]["tool_choice"], "none")
        self.assertIn('"id": "J-6"', completions.requests[-1]["messages"][-1]["content"])


if __name__ == "__main__":
    unittest.main()
