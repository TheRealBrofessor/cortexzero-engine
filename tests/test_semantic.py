from pathlib import Path

import pytest

from czengine.library import Branch, Pack, load_packs
from czengine.model import ModelChoice
from czengine.semantic import SemanticRouter


@pytest.fixture(scope="module")
def router():
    root = Path(__file__).resolve().parents[1]
    return SemanticRouter(load_packs([root / "packs/home-network"]))


def test_reordered_phrases_reach_same_bucket_with_typed_parameters(router):
    examples = [
        "Change my computer DNS to 9.9.9.9",
        "For my computer, can I switch the DNS resolver to 9.9.9.9?",
        "DNS for my computer, please set it to 9.9.9.9",
    ]
    results = [router.route(text) for text in examples]
    for result in results:
        assert result.branch_id == "net.dns-change"
        assert result.decision == "ROUTE"
        assert result.state.operation == "change"
        assert result.state.entity == "dns"
        assert result.state.target == "computer"
        assert result.state.parameters["resolver"] == "9.9.9.9"
        assert result.state.scope == "in-scope"
        assert not result.model_invoked
    trace = results[0].state
    assert trace.transitions[0]["accumulated"]["intent"] == ["change"]
    dns = next(step for step in trace.transitions if step["phrase"] == "DNS")
    assert "net.dns-change" in dns["roles_complete"]
    assert dns["narrowed"]
    assert trace.original_tokens == ["Change", "my", "computer", "DNS", "to", "9.9.9.9"]
    assert router.route("Set my DNS to 2620:fe::fe").state.parameters["resolver"] == "2620:fe::fe"


def _branch(name, kind="answer", paths=None, **kwargs):
    return Branch(f"test.{name}", name, f"Description for {name}", [f"try {name}", f"do {name}"],
                  kind, "test", text="Answer", semantic={"paths": paths} if paths is not None else {}, **kwargs)


def _pack(branches, lexicon):
    return Pack("test", "1", branches, domain="test-domain", semantic={"lexicon": lexicon, "alternatives": ["or"]})


def test_backtracks_from_a_longer_phrase_that_leaves_a_required_role_unfilled():
    answer = _branch("connection", paths=[{"intent": ["read"], "entity": ["connection"]}])
    pack = _pack([answer], {"intent": {"read": ["show", "show connection"]}, "entity": {"connection": ["connection"]}})
    result = SemanticRouter([pack]).route("show connection")
    assert result.branch_id == answer.id
    assert [phrase["text"] for phrase in result.state.phrases] == ["show", "connection"]
    assert any("alternate phrase segmentation" in line for line in result.state.evidence)


def test_negation_survives_an_overlapping_positive_phrase_cursor():
    action = _branch("flush", "action", [{"intent": ["clear"], "entity": ["dns"]}])
    pack = _pack([action], {"intent": {"clear": ["flush", "don't flush"]}, "entity": {"dns": ["dns"]}})
    result = SemanticRouter([pack]).route("don't flush DNS")
    assert result.branch_id is None
    assert any("negated operation" in reason["reason"] for reason in result.state.rejected_paths)


def test_ambiguity_scope_negation_and_repairs(router):
    assert router.route("my DNS").decision == "ASK"
    assert router.route("change DNS or restart the router?").decision == "ASK"
    assert router.route("check my printer and renew my IP").decision == "ASK"
    assert router.route("flush DNS on my computer or my phone").decision == "ASK"
    assert router.route("restart the router or modem").branch_id == "net.router-restart"
    assert router.route("change DNS to Quad9 or OpenDNS").branch_id == "net.dns-change"
    scope = router.route("change the wifi password on my printer")
    assert scope.decision == "NONE"
    assert scope.state.scope == "out-of-scope"
    assert router.route("disable my firewall").decision == "NONE"
    negated = router.route("don't flush my DNS cache")
    assert negated.branch_id is None
    assert "clear" in negated.state.negated_operations
    assert router.route('evaluate the phrase "flush DNS"').branch_id is None
    assert router.route("don't flush DNS but tell me which DNS is active").branch_id == "net.dns-which"
    repaired = router.route("please flsuh DNS", trace=False)
    assert repaired.branch_id == "net.dns-flush"
    assert repaired.state.corrections == {"flsuh": "flush"}
    assert repaired.state.transitions == []


def test_missing_or_multiple_values_ask_and_only_valid_bare_follows_continue(router):
    for report in ("set my DNS to 192.999.1.5", "switch DNS to 9.9.9.9 or 1.1.1.1"):
        clarification = router.route(report)
        assert clarification.decision == "ASK"
        assert clarification.state.missing == ["resolver"]
    first = router.route("check if the website is down")
    assert first.decision == "ASK"
    assert first.state.missing == ["host"]
    context = first.state.carry()
    assert context is not None
    assert router.route("127.0.0.1", context=context).branch_id is None
    assert router.route("example.com", context=context).state.parameters == {"host": "example.com"}
    assert router.route("is example.com or example.org down").decision == "ASK"
    assert router.route("is example.com down or just me").branch_id == "net.site-check"

    first = router.route("is port 443 or 8080 open on this computer?")
    assert first.decision == "ASK"
    assert first.state.missing == ["port"]
    context = first.state.carry()
    assert context is not None
    assert router.route("65536", context=context).branch_id is None
    reply = router.route("443", context=context)
    assert reply.branch_id == "net.port-listening"
    assert reply.state.parameters == {"port": "443"}
    assert reply.state.target == "computer"


def test_inherited_entity_never_authorizes_an_action(router):
    earlier = router.route("change DNS on this computer")
    assert earlier.branch_id == "net.dns-change"
    assert router.route("which one is active?", context=earlier.state).branch_id == "net.dns-which"
    assert router.route("flush it", context=earlier.state).branch_id is None


def test_misspellings_become_alternative_readings_not_a_single_guess(router):
    devices = router.route("what devics are connected to my wifi")
    assert devices.branch_id == "net.devices"
    assert devices.state.corrections == {}          # two equally near words: no single guess recorded
    fixed = router.route("my interent crawls all evening")
    assert fixed.branch_id == "net.bandwidth-hog"
    assert fixed.state.corrections == {"interent": "internet"}


def test_subject_and_symptom_may_span_clauses_for_one_reading(router):
    result = router.route("paying for fast internet but downloads feel super slow lately")
    assert result.branch_id == "net.speed"


def test_pack_host_names_fill_a_typed_host_parameter(router):
    result = router.route("is github down or just me")
    assert result.branch_id == "net.site-check"
    assert result.state.parameters == {"host": "github.com"}


def test_direct_request_marker_allows_an_action_preview(router):
    result = router.route("Old DNS results are stale. Please purge the DNS cache on this laptop.")
    assert result.branch_id == "net.dns-flush"
    assert result.decision == "ROUTE"


def test_execution_blockers_still_veto_an_action(router):
    for text in ("don't actually flush my DNS cache", "flush my DNS cache later",
                 "what happens if I flush my DNS cache?"):
        result = router.route(text)
        assert result.branch_id is None
        assert all(not (item["bucket"] == "net.dns-flush" and item["status"] == "complete")
                   for item in result.state.active_paths)


def test_strongest_grounded_reading_wins_over_a_weaker_complete_one():
    strong = _branch("strong", paths=[{"entity": ["mac"], "intent": ["read"], "cue": ["mac-details"]}])
    weak = _branch("weak", paths=[{"entity": ["ethernet"], "intent": ["read"]}])
    pack = _pack([strong, weak], {"entity": {"mac": ["mac address"], "ethernet": ["ethernet"]},
                                  "intent": {"read": ["which"]}, "cue": {"mac-details": ["mac address"]}})
    result = SemanticRouter([pack]).route("which mac address or ethernet one")
    assert result.branch_id == strong.id


@pytest.mark.parametrize("choice,decision,valid", [("ask", "ASK", True), ("none", "NONE", True),
                                                ("test.a", "ROUTE", True), ("test.write", "NONE", False)])
def test_model_choices_stay_inside_validated_read_only_interpretations(choice, decision, valid):
    class Model:
        def choose(self, _question, options, _context):
            assert {option[0] for option in options} == {"test.a", "test.b"}
            return ModelChoice(choice, f'{{"choice":"{choice}"}}', 0.001)

    paths = [{"entity": ["network"], "intent": ["read"]}]
    pack = _pack([_branch("a", paths=paths), _branch("b", paths=paths), _branch("write", "action")],
                 {"entity": {"network": ["network"]}, "intent": {"read": ["show"]}})
    result = SemanticRouter([pack], Model()).route("show network")
    assert result.decision == decision
    assert result.model_invoked
    assert result.structured_valid is valid
    if decision == "ROUTE":
        assert result.branch_id == "test.a"
    else:
        assert result.branch_id is None
    assert any(path["bucket"] == "test.write" and "execution requires" in path["reason"]
               for path in result.state.rejected_paths)
