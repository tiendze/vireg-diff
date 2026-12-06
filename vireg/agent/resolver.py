"""Reference Resolver (S6): a ReAct loop that decides whether an unchanged node changed indirectly
through the articles or glossary terms it points to. Steps are batched across candidates."""

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

from vireg.agent.tools import ResolverTools, resolver_candidates, subtree
from vireg.parsing.refs import term_usage
from vireg.schemas import Change, DocTree, Side, short_id

if TYPE_CHECKING:
    from vireg.llm.client import LLMClient

SYSTEM = (
    "Bạn phân tích văn bản quy định tiếng Việt, so sánh bản cũ và bản mới. "
    "Nhiệm vụ: quyết định node được giao có thay đổi GIÁN TIẾP hay không.\n"
    "Thay đổi gián tiếp: câu chữ của chính node không đổi, nhưng điều/khoản mà node dẫn chiếu, "
    "hoặc thuật ngữ trong \"Giải thích từ ngữ\" mà node dùng, đã thay đổi nghĩa, "
    "nên nghĩa áp dụng của node cũng đổi theo.\n"
    "Công cụ (id ngắn như d3/k1 là bản cũ; thêm tiền tố new: để chỉ bản mới):\n"
    "- get_node: arg là id; xem nội dung node và node tương ứng ở bản kia.\n"
    "- get_change: arg là id; xem thay đổi (nhãn, giải thích) chứa node đó.\n"
    "- get_term: arg là thuật ngữ; xem định nghĩa ở hai bản và thay đổi của khoản định nghĩa.\n"
    "- finish: kết luận. indirect=true/false; via_refs là id các điều/khoản đã thay đổi gây ra ảnh hưởng; "
    "explanation giải thích ngắn.\n"
    "Mỗi bước trả về đúng một JSON gồm thought, action, arg (và indirect, via_refs, explanation khi finish). "
    "Chỉ được finish sau khi đã xem thay đổi của điều/khoản được dẫn chiếu (get_change hoặc get_term). "
    "Nếu điều được dẫn chiếu không đổi nghĩa thì indirect=false."
)


class ResolverStep(BaseModel):
    thought: str
    action: Literal["get_node", "get_change", "get_term", "finish"]
    arg: str = ""
    indirect: bool | None = None
    via_refs: list[str] = Field(default_factory=list)
    explanation: str = ""


class ResolverFinish(ResolverStep):
    """Schema of the last step: only "finish" is allowed (so the backend constrains the output)."""

    action: Literal["finish"] = "finish"


LAST_STEP = "\n\nĐây là bước cuối: bắt buộc trả action \"finish\" và kết luận indirect dựa trên những gì đã xem."


def _start_message(c: Change, trees: dict[Side, DocTree]) -> str:
    """The candidate's nodes (old side, else new): body, refs as short ids and glossary terms used."""
    side: Side = "old" if c.old_ids else "new"
    tree = trees[side]
    prefix = "new:" if side == "new" else ""
    parts = []
    for nid in c.old_ids or c.new_ids:
        refs: list[str] = []
        terms: list[str] = []
        for n in subtree(tree, nid):
            refs += [prefix + short_id(r) for r in n.refs if prefix + short_id(r) not in refs]
            terms += [t for t in term_usage(n, tree) if t not in terms]
        node = tree.node(nid)
        parts.append(
            f"[{prefix}{short_id(nid)}] {node.title}".rstrip()
            + f"\n{node.text}\nDẫn chiếu: {', '.join(refs) or '-'}\nThuật ngữ dùng: {', '.join(terms) or '-'}"
        )
    return "Node cần xét:\n" + "\n\n".join(parts)


def _observe(tools: ResolverTools, step: ResolverStep) -> str:
    tool = {"get_node": tools.get_node, "get_change": tools.get_change, "get_term": tools.get_term}[step.action]
    return tool(step.arg)


def _finish(ch: Change, step: ResolverStep, tools: ResolverTools) -> None:
    """Keep only via_refs that are real nodes (as full ids); indirect without any of them is False.
    via_refs stays empty unless the final indirect is True."""
    via: list[str] = []
    for ref in step.via_refs:
        parsed = tools.parse_id(ref)
        if parsed is None:
            ch.verify_notes.append(f"resolver: dropped via_ref {ref}")
        elif parsed[1] not in via:
            via.append(parsed[1])
    indirect = bool(step.indirect)
    if indirect and not via:
        indirect = False
        ch.verify_notes.append("resolver: no valid via_refs")
    ch.indirect, ch.via_refs = indirect, via if indirect else []
    if step.explanation:
        extra = f"gián tiếp: {step.explanation}"
        ch.explanation = f"{ch.explanation} | {extra}" if ch.explanation else extra


def resolve_all(
    changes: list[Change], trees: dict[Side, DocTree], client: "LLMClient", max_steps: int = 4
) -> list[Change]:
    """Run the ReAct loop for every resolver candidate; step t of all active candidates is one
    complete_batch. Labels never change; non-candidates come back unchanged; inputs are not mutated."""
    out = [c.model_copy(deep=True) for c in changes]
    tools = ResolverTools(trees, changes)
    convs = {
        i: [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _start_message(c, trees)}]
        for i, c in enumerate(changes)
        if resolver_candidates([c], trees)
    }
    actions: dict[int, list[str]] = {i: [] for i in convs}
    active = list(convs)
    for step_no in range(1, max_steps + 1):
        if not active:
            break
        last = step_no == max_steps
        if last:  # force a conclusion: nudge in the final user message, schema allows only finish
            reqs = [(convs[i][:-1] + [{**convs[i][-1], "content": convs[i][-1]["content"] + LAST_STEP}], ResolverFinish) for i in active]
        else:
            reqs = [(convs[i], ResolverStep) for i in active]
        results = client.complete_batch(reqs)
        still = []
        for i, (step, log) in zip(active, results, strict=True):
            ch = out[i]
            ch.llm_calls.append(log.cache_key)
            if step is None:
                ch.indirect = False
                ch.verify_notes.append(f"resolver: {log.error}")
            else:
                actions[i].append(step.action)
                if step.action == "finish":
                    _finish(ch, step, tools)
                    if last:
                        ch.verify_notes.append("resolver: forced finish")
                else:
                    convs[i] = convs[i] + [
                        {"role": "assistant", "content": step.model_dump_json()},
                        {"role": "user", "content": f"Quan sát: {_observe(tools, step)}"},
                    ]
                    still.append(i)
                    continue
            ch.verify_notes.append(f"resolver: steps={step_no}, actions={','.join(actions[i])}")
        active = still
    return out
