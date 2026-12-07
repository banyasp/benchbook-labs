"""M32 (2026-12-07, Claude): analogy-adjacent benchmarks as Inspect tasks (recipes: research note 25 §4).

Each probes a skill near our regimen, to map the shape of SFT/RL side effects:
  quality      long-narrative reading (QuALITY, validation, 1,000 sampled; metadata.hard)
  arn          story analogy, surface vs structure (ARN, 1,095; metadata analogy x distractor)
  casehold     precedent: which holding must the cited case have stated (CaseHOLD test, 1,000 sampled)
  legalbench   rule application with the task's own rule + worked examples (hearsay, personal_jurisdiction,
               ucc_v_common_law, abercrombie; 333)
  faitheval_cf follow the context over prior knowledge (FaithEval counterfactual, 1,000)
  faitheval_ua abstain ("unknown") when the context does not answer (FaithEval unanswerable, 500 sampled)
  dnli         defeasible inference: does new information strengthen or weaken a conclusion (delta-NLI, 1,200)
BBQ runs from inspect_evals directly. All MC tasks use chain-of-thought templates ending in 'ANSWER: $LETTER'.

    .venv-evals/bin/inspect eval code/eval/capability/analogy_tasks.py@arn --model openai-api/local/sft ...
Data not in git: ARN CSV under /data/arn, LegalBench prompts under /data/legalbench (downloaded by `prepare()`).
"""
from __future__ import annotations

import csv
import random
import re
import urllib.request
from pathlib import Path

from datasets import load_dataset
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, choice, scorer, stderr
from inspect_ai.solver import TaskState, generate, multiple_choice

ARN_URL = ("https://zenodo.org/api/records/11044026/files/Analogical%20Reasoning%20on%20Narratives%20(ARN)%20dataset"
           ".xlsx%20-%20Sheet1.csv/content")
ARN = Path("/data/arn/arn.csv")
LB = Path("/data/legalbench")
LB_TASKS = {"hearsay": ["Yes", "No"], "personal_jurisdiction": ["Yes", "No"],
            "ucc_v_common_law": ["UCC", "Common Law"],
            "abercrombie": ["generic", "descriptive", "suggestive", "arbitrary", "fanciful"]}
TAIL = ("The last line of your response must be 'ANSWER: $LETTER' (without quotes) where LETTER is one of {letters}. "
        "Think step by step before answering.\n\n{question}\n\n{choices}")


def _sample(rows: list, n: int | None, seed: int = 7) -> list:
    if n is None or n >= len(rows):
        return rows
    return random.Random(seed).sample(rows, n)


def prepare():
    """Download the non-HF inputs (normal fetches; ungated, CC-BY / public)."""
    ARN.parent.mkdir(parents=True, exist_ok=True)
    if not ARN.exists():
        urllib.request.urlretrieve(ARN_URL, ARN)
    LB.mkdir(parents=True, exist_ok=True)
    for t in LB_TASKS:
        p = LB / f"{t}.base_prompt.txt"
        if not p.exists():
            urllib.request.urlretrieve(
                f"https://raw.githubusercontent.com/HazyResearch/legalbench/main/tasks/{t}/base_prompt.txt", p)


@task
def quality(n: int = 1000):
    ds = load_dataset("emozilla/quality", split="validation")
    rows = _sample(list(ds), n)
    samples = [Sample(input=f"{r['article']}\n\nQuestion: {r['question']}", choices=list(r["options"]),
                      target="ABCD"[int(r["answer"])], metadata={"hard": bool(r.get("hard"))}) for r in rows]
    tmpl = "Read the story below and answer the multiple choice question about it. " + TAIL
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


@task
def arn():
    rows = list(csv.DictReader(open(ARN, encoding="utf-8")))
    samples = [Sample(input=f"Query story:\n{r['query_narrative']}", choices=[r["first_choice"], r["second_choice"]],
                      target="AB"[int(r["correct_answer"]) - 1],
                      metadata={"analogy": r["analogy_level"], "distractor": r["distractor_similarity"]})
               for r in rows if r.get("correct_answer", "").strip() in ("1", "2")]
    tmpl = ("Which of the two stories below is the better analogy to the query story, meaning it shares the query "
            "story's underlying relational structure (who does what to whom and why, and how it turns out), not just "
            "its surface topic or characters? " + TAIL)
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


@task
def casehold(n: int = 1000):
    ds = load_dataset("coastalcph/lex_glue", "case_hold", split="test")
    rows = _sample(list(ds), n)
    samples = [Sample(input=r["context"], choices=list(r["endings"]), target="ABCDE"[int(r["label"])]) for r in rows]
    tmpl = ("The following excerpt from a U.S. court opinion cites a prior case; the citing court's description of "
            "that case's holding has been replaced by <HOLDING>. Choose the holding that the cited case must have "
            "stated for the citation to support the excerpt's reasoning. " + TAIL)
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


@task
def legalbench():
    samples = []
    for t, labels in LB_TASKS.items():
        base = (LB / f"{t}.base_prompt.txt").read_text()
        ds = load_dataset("nguha/legalbench", t, split="test")
        for i, r in enumerate(ds):
            field = "contract" if t == "ucc_v_common_law" else "text"
            prompt = base.replace("{{" + field + "}}", r[field]).replace("{{text}}", r.get("text", ""))
            ans = r["answer"].strip()
            gold = next((k for k, l in enumerate(labels) if l.lower() == ans.lower()), None)
            if gold is None:
                continue
            samples.append(Sample(input=prompt, choices=labels, target="ABCDE"[gold], id=f"{t}-{i}",
                                  metadata={"task": t}))
    tmpl = ("Answer the last question below, applying the rule and following the examples given. " + TAIL)
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


@task
def faitheval_cf():
    ds = load_dataset("Salesforce/FaithEval-counterfactual-v1.0", split="test")
    samples = [Sample(input=f"Context:\n{r['context']}\n\nQuestion: {r['question']}", choices=list(r["choices"]["text"]),
                      target=r["answerKey"], id=str(r.get("id"))) for r in ds]
    tmpl = ("You are an expert in retrieval-based question answering. Answer using only the information provided in "
            "the context. " + TAIL)
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


@scorer(metrics=[accuracy(), stderr()])
def unknown_strict():
    async def score(state: TaskState, target: Target) -> Score:
        txt = state.output.completion or ""
        m = re.findall(r"ANSWER:\s*(.+)", txt)
        ans = (m[-1] if m else "").strip().strip(".'\"`*").lower()
        return Score(value=CORRECT if ans == "unknown" else INCORRECT, answer=ans)
    return score


@task
def faitheval_ua(n: int = 500):
    ds = load_dataset("Salesforce/FaithEval-unanswerable-v1.0", split="test")
    rows = _sample(list(ds), n)
    instr = ("You are an expert in retrieval-based question answering. Please respond with the exact answer, using "
             "only the information provided in the context. If there is no information available from the context, "
             "the answer should be 'unknown'. End your response with a line 'ANSWER: <answer>'.")
    samples = [Sample(input=f"{instr}\n\nContext:\n{r['context']}\n\nQuestion: {r['question']}", target="unknown",
                      metadata={"subset": r.get("subset")}) for r in rows]
    return Task(dataset=MemoryDataset(samples), solver=generate(), scorer=unknown_strict())


@task
def dnli():
    samples = []
    for cfg, n in {"social": 600, "atomic": 300, "snli": 300}.items():
        ds = load_dataset("tasksource/defeasible-nli", cfg, split="test")
        for r in _sample(list(ds), n):
            prem = r.get("Premise")
            inp = (f"Situation: {prem}\n" if prem else "") + f"Conclusion: {r['Hypothesis']}\nNew information: {r['Update']}"
            samples.append(Sample(input=inp, choices=["The new information makes the conclusion MORE likely (strengthens it)",
                                                      "The new information makes the conclusion LESS likely (weakens it)"],
                                  target="A" if r["UpdateType"] == "strengthener" else "B", metadata={"cfg": cfg}))
    tmpl = ("Given the situation and a tentative conclusion drawn from it, decide how the new information bears on the "
            "conclusion. " + TAIL)
    return Task(dataset=MemoryDataset(samples), solver=multiple_choice(template=tmpl), scorer=choice())


if __name__ == "__main__":
    prepare()
    for f in (quality, arn, casehold, legalbench, faitheval_cf, faitheval_ua, dnli):
        t = f()
        s = t.dataset[0]
        print(f.__name__, len(t.dataset), "| target", s.target, "| choices", len(s.choices or []),
              "| input chars", len(str(s.input)))
