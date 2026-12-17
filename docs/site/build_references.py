"""References (v0.4 PDF): every work the research plan PDF cites or mentions, with a checked citation, a summary, its role
in the plan (with PDF page), BibTeX, its related-work theme, and whether the project's notes already have it; plus
standard citations the PDF lacks (suggestions).

Written 2026-12-16 by Claude (ICML drafting). Data is in REFS below; each entry says how its bibliographic data was
checked. Outputs:
  docs/site/pp-references.html      notebook page (Paper pack group)
  docs/site/references-v04.bib      combined BibTeX (linked from the page)
  docs/paper/references-v04.md      the same content as Markdown
  docs/paper/references-v04.bib     the same BibTeX
Raw arXiv API answers used for checking: docs/paper/references-v04-arxiv-metadata.json.
Repo cross-reference (mechanical, this build): docs/site/src/paper-pack-relwork.json (the 579-work catalogue) and a
case-insensitive search of context/research/*.md and reports/*.md for each entry's match strings.

    python3 docs/site/build_references.py
No LLM, no GPU, no network.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parents[1]
sys.path.insert(0, str(SITE))
E = html.escape
BUILT = "2026-12-16"

# theme ids -> label
THEMES = {
    "analogy": "Case-based and analogical reasoning (AI, law, LLMs)",
    "horty": "Precedent and Horty-style reasoning",
    "icl": "In-context exemplars and retrieval-augmented generation",
    "const": "Constitutional and rule-based alignment",
    "plural": "Pluralistic alignment",
    "rl": "SFT then RL (RLVR, GRPO, Dr. GRPO)",
    "lora": "LoRA and parameter-efficient fine-tuning",
    "judge": "LLM-as-judge",
    "synth": "Synthetic data and datasets",
    "eval": "Evaluation methodology and benchmarks",
    "faith": "Reasoning faithfulness and structured output",
    "harness": "Agent harnesses and deployment controls",
    "models": "Models",
    "motive": "Motivation and framing (non-technical)",
}

# status: "verified" = bibliographic data matched against the named source this session;
#         "partial"  = some fields (e.g. date) from a secondary source; "unverified" = not found.
# kind: "pdf" (cited or mentioned in the v0.4 PDF) | "suggested" (not in the PDF; standard citation a reviewer expects)
REFS: list[dict] = [
    # ---------------------------------------------------------------- p. 1 motivation
    dict(key="drago2025intelligence", kind="pdf", theme="motive", pages=[1],
         pdf_as='hyperlink "Resource Curse applied to AI" (intelligence-curse.ai)',
         cite="Luke Drago and Rudolf Laine. The Intelligence Curse. Essay series, intelligence-curse.ai, April 2025.",
         url="https://intelligence-curse.ai/",
         role="Assumption on p. 1: workers and firms keep freedom and dignity only while they offer a scarce resource others rely on.",
         summary="An essay series arguing that when AI makes human labour economically unnecessary, powerful actors lose the incentive to invest in ordinary people, by analogy with the resource curse in states rich in natural resources. It proposes technical and institutional choices to avoid that outcome.",
         status="partial", how="Title and authors: the site itself (WebFetch). Date: the series PDF and the authors' Substack archive (Apr 24, 2025) via web search; the site gives no date.",
         discrepancy="", match=["intelligence curse", "intelligence-curse"],
         bib="""@misc{drago2025intelligence,
  author = {Drago, Luke and Laine, Rudolf},
  title = {The Intelligence Curse},
  year = {2025},
  month = apr,
  howpublished = {Essay series},
  url = {https://intelligence-curse.ai/}
}"""),
    dict(key="grey2016rules", kind="pdf", theme="motive", pages=[1],
         pdf_as='hyperlink "Rules for Rulers" (YouTube)',
         cite="CGP Grey. The Rules for Rulers. YouTube video, 24 October 2016.",
         url="https://www.youtube.com/watch?v=rStL7niR7gs",
         role="Second support for the same p. 1 assumption (power follows whoever holds the resources a ruler depends on).",
         summary="An explainer video, after Bueno de Mesquita and Smith's selectorate theory (The Dictator's Handbook), arguing that rulers serve the 'keys' to power they depend on and that sources of wealth that need few people weaken the incentive to serve the many.",
         status="partial", how="Title and creator: YouTube oEmbed API. Upload date: secondary listings via web search (no primary page read). Selectorate-theory lineage: Claude's knowledge, INFERRED.",
         discrepancy="A video is weak support in an ICML paper; if the point stays, cite Bueno de Mesquita et al., The Logic of Political Survival (MIT Press, 2003) instead (not checked this session).",
         match=["rules for rulers", "rStL7niR7gs"],
         bib="""@misc{grey2016rules,
  author = {{CGP Grey}},
  title = {The Rules for Rulers},
  year = {2016},
  month = oct,
  howpublished = {YouTube video},
  url = {https://www.youtube.com/watch?v=rStL7niR7gs}
}"""),
    dict(key="oconnor2019techtransfer", kind="pdf", theme="motive", pages=[1],
         pdf_as='hyperlink "PRC\'s forced tech transfer" (USCC PDF)',
         cite="Sean O'Connor. How Chinese Companies Facilitate Technology Transfer from the United States. U.S.-China Economic and Security Review Commission, Staff Research Report, 6 May 2019.",
         url="https://www.uscc.gov/research/how-chinese-companies-facilitate-technology-transfer-united-states",
         role="Illustrates the 'Faustian bargain' on p. 1: adopters who hand over differentiating tradecraft let others replicate it.",
         summary="A USCC staff report describing six channels by which Chinese firms acquire U.S. technology and intellectual property: foreign direct investment, venture capital, joint ventures, licensing, cyber espionage and talent recruitment, several of them state-directed or coercive.",
         status="verified", how="Author, title, date and the six channels: USCC research page via web search (the PDF body was not opened).",
         discrepancy="", match=["tech transfer", "technology transfer"],
         bib="""@techreport{oconnor2019techtransfer,
  author = {O'Connor, Sean},
  title = {How {Chinese} Companies Facilitate Technology Transfer from the {United States}},
  institution = {U.S.-China Economic and Security Review Commission},
  type = {Staff Research Report},
  year = {2019},
  month = may,
  url = {https://www.uscc.gov/research/how-chinese-companies-facilitate-technology-transfer-united-states}
}"""),
    # ---------------------------------------------------------------- p. 5 assumptions: prior work
    dict(key="halloran2026ragpref", kind="pdf", theme="icl", pages=[5, 7],
         pdf_as='"[Apr 2026] RAG-Pref" (OpenReview A3uSZq8X0W); "RAG-augmented prompting (RAG-Pref)" on p. 7',
         cite="John T. Halloran. Leveraging RAG for Training-Free Alignment of LLMs. ICLR 2026 Workshop on Test-Time Updates (TTU), 2026. OpenReview A3uSZq8X0W. Extended version: Training-Free Refusal of MCP Exploits via Retrieval-Augmented Generation, CAMLIS 2026, arXiv:2605.11217.",
         url="https://openreview.net/forum?id=A3uSZq8X0W",
         role="p. 5: evidence that cases injected at inference time can change behaviour ('varied impact', but prompt-time only and a different case structure). p. 7: alternative 6, RAG-augmented prompting, whose weakness for the plan is that it assumes the risk is visible at prompt time.",
         summary="Introduces RAG-Pref, a training-free alignment method that retrieves both preferred and dispreferred examples and conditions generation on them, so the model uses contrastive information at inference. It targets refusal of 'falsely benign' MCP tool-use attacks (where DPO-style fine-tuning helps little) and also reports gains on general preference benchmarks, at far less preprocessing cost than offline or online alignment.",
         status="verified", how="OpenReview id A3uSZq8X0W -> ICLR 2026 virtual page 10020269 ('The 3rd Workshop on Test-Time Updates (TTU)', John Halloran) via WebFetch; openreview.net itself served a bot challenge. arXiv 2605.11217 metadata from the arXiv API (single author John T. Halloran; comment: CAMLIS 2026). The same title also appears at two other ICLR 2026 workshops (OpenReview 4pScTcPQrY, RZJKfd3aUM).",
         discrepancy="The PDF gives no author or title, only 'RAG-Pref' and a date. The OpenReview id is one of three ICLR 2026 workshop copies; the archival version is arXiv 2605.11217 (CAMLIS 2026), whose title differs.",
         match=["RAG-Pref", "2605.11217", "A3uSZq8X0W"],
         bib="""@inproceedings{halloran2026ragpref,
  author = {Halloran, John T.},
  title = {Leveraging {RAG} for Training-Free Alignment of {LLMs}},
  booktitle = {ICLR 2026 Workshop on Test-Time Updates (TTU)},
  year = {2026},
  url = {https://openreview.net/forum?id=A3uSZq8X0W},
  note = {Extended version: arXiv:2605.11217 (CAMLIS 2026)}
}"""),
    dict(key="jin2026cada", kind="pdf", theme="const", pages=[5],
         pdf_as='"[Jan 2026] Jin et al.\'s CADA" (arxiv.org/pdf/2601.08000)',
         cite="Can Jin, Rui Wu, Tong Che, Qixin Zhang, Hongwu Peng, Jiahui Zhao, Zhenting Wang, Wenqi Wei, Ligong Han, Zhao Zhang, Yuan Cao, Ruixiang Tang, Dimitris N. Metaxas. Reasoning over Precedents Alongside Statutes: Case-Augmented Deliberative Alignment for LLM Safety. arXiv:2601.08000, 2026.",
         url="https://arxiv.org/abs/2601.08000",
         role="p. 5, assumption III.B: the closest evidence that training on case studies beats training on rule articulation alone.",
         summary="Compares specifying extensive code-like safety rules against demonstrating simpler rules with illustrative cases when applying deliberative alignment to open-source LLMs. Explicit codes help harmlessness inconsistently and hurt helpfulness; training on case-augmented simple codes gives more robust, general safety behaviour. Proposes CADA, case-augmented deliberative alignment trained with reinforcement learning.",
         status="verified", how="arXiv API (title, 13 authors, 2026-01-12).", discrepancy="",
         match=["2601.08000", "CADA"],
         bib="""@article{jin2026cada,
  author = {Jin, Can and Wu, Rui and Che, Tong and Zhang, Qixin and Peng, Hongwu and Zhao, Jiahui and Wang, Zhenting and Wei, Wenqi and Han, Ligong and Zhang, Zhao and Cao, Yuan and Tang, Ruixiang and Metaxas, Dimitris N.},
  title = {Reasoning over Precedents Alongside Statutes: Case-Augmented Deliberative Alignment for {LLM} Safety},
  journal = {arXiv preprint arXiv:2601.08000},
  year = {2026}
}"""),
    dict(key="guan2024deliberative", kind="pdf", theme="const", pages=[5, 6],
         pdf_as='"[Dec 2024] OpenAI\'s Deliberative Alignment"; alternative 1 on p. 6',
         cite="Melody Y. Guan, Manas Joglekar, Eric Wallace, Saachi Jain, Boaz Barak, Alec Helyar, Rachel Dias, Andrea Vallone, Hongyu Ren, Jason Wei, Hyung Won Chung, Sam Toyer, Johannes Heidecke, Alex Beutel, Amelia Glaese. Deliberative Alignment: Reasoning Enables Safer Language Models. arXiv:2412.16339, 2024.",
         url="https://arxiv.org/abs/2412.16339",
         role="p. 5: prior work that trains a model to recall and reason over safety policies (no context injection). p. 6: training-time alternative 1, described as SFT on spec-counselled answers then RL against a spec-counselled judge; 'neither pluralistic, private, nor online'.",
         summary="Teaches o-series models the text of OpenAI's safety specifications and trains them to recall and reason over the relevant policy in their chain of thought before answering, using SFT on model-generated, judge-filtered reasoning and then RL with a spec-aware reward model. It reports better jailbreak robustness with less over-refusal and better out-of-distribution generalization, without human-written chains of thought.",
         status="verified", how="arXiv API (title, 15 authors, 2024-12-20).", discrepancy="",
         match=["2412.16339", "deliberative alignment"],
         bib="""@article{guan2024deliberative,
  author = {Guan, Melody Y. and Joglekar, Manas and Wallace, Eric and Jain, Saachi and Barak, Boaz and Helyar, Alec and Dias, Rachel and Vallone, Andrea and Ren, Hongyu and Wei, Jason and Chung, Hyung Won and Toyer, Sam and Heidecke, Johannes and Beutel, Alex and Glaese, Amelia},
  title = {Deliberative Alignment: Reasoning Enables Safer Language Models},
  journal = {arXiv preprint arXiv:2412.16339},
  year = {2024}
}"""),
    dict(key="lewis2025robustness", kind="pdf", theme="analogy", pages=[5],
         pdf_as='"[Nov 2024] Lewis et al.: Evaluating the Robustness of Analogical Reasoning in LLMs"',
         cite="Martha Lewis and Melanie Mitchell. Evaluating the Robustness of Analogical Reasoning in Large Language Models. Transactions on Machine Learning Research (TMLR), 2025. arXiv:2411.14215.",
         url="https://arxiv.org/abs/2411.14215",
         role="p. 5: evidence that untrained GPT-3/3.5/4 are poor analogical reasoners even on simple problems; the plan's open question is how good they become when trained for it.",
         summary="Tests whether the analogy-making abilities claimed for GPT models by Webb, Holyoak and Lu (2023) survive variants of letter-string, digit-matrix and story-analogy problems that test the same abstract skill but are unlike pre-training data. Human accuracy stays high while GPT accuracy drops sharply on simple letter-string variants, and on story analogies GPT models are more sensitive than humans to answer order and paraphrase.",
         status="verified", how="arXiv API (title, two authors, 2024-11-21). TMLR 2025: MLAnthology/TMLR listing via web search.",
         discrepancy="Two authors: cite as 'Lewis and Mitchell', not 'Lewis et al.'. Published in TMLR 2025 (the PDF gives the Nov 2024 arXiv date).",
         match=["2411.14215", "Robustness of Analogical Reasoning"],
         bib="""@article{lewis2025robustness,
  author = {Lewis, Martha and Mitchell, Melanie},
  title = {Evaluating the Robustness of Analogical Reasoning in Large Language Models},
  journal = {Transactions on Machine Learning Research},
  year = {2025},
  url = {https://arxiv.org/abs/2411.14215},
  note = {arXiv:2411.14215}
}"""),
    dict(key="yasunaga2024analogical", kind="pdf", theme="analogy", pages=[5],
         pdf_as='"[Mar 2024] Yasunaga et al., ICLR: LLMs as Analogical Reasoners"',
         cite="Michihiro Yasunaga, Xinyun Chen, Yujia Li, Panupong Pasupat, Jure Leskovec, Percy Liang, Ed H. Chi, Denny Zhou. Large Language Models as Analogical Reasoners. ICLR 2024. arXiv:2310.01714.",
         url="https://arxiv.org/abs/2310.01714",
         role="p. 5: analogical prompting (self-generated exemplars) gave about 3% gains; the PDF notes only 70% of generated exemplars were relevant and correct where the model succeeded (56% where it failed) and asks what always-relevant exemplars would do. That question is the harness half of the thesis.",
         summary="Introduces analogical prompting: the model first generates relevant exemplars or knowledge for a problem, then solves it, removing the need to label or retrieve exemplars. It beats zero-shot and manual few-shot chain-of-thought on GSM8K, MATH, Codeforces and BIG-Bench tasks.",
         status="verified", how="arXiv API (title, 8 authors; comment 'Published at ICLR 2024').",
         discrepancy="The PDF dates it Mar 2024; arXiv is Oct 2023 and ICLR 2024 met in May 2024. The 3%, 70% and 56% figures are the PDF's reading and were not checked against the paper this session (UNVERIFIED).",
         match=["2310.01714", "Analogical Reasoners", "analogical prompting"],
         bib="""@inproceedings{yasunaga2024analogical,
  author = {Yasunaga, Michihiro and Chen, Xinyun and Li, Yujia and Pasupat, Panupong and Leskovec, Jure and Liang, Percy and Chi, Ed H. and Zhou, Denny},
  title = {Large Language Models as Analogical Reasoners},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2024},
  url = {https://arxiv.org/abs/2310.01714}
}"""),
    dict(key="webb2023emergent", kind="pdf", theme="analogy", pages=[5],
         pdf_as='"[Dec 2022] Webb et al. Emergent Analogical Reasoning in LLMs"',
         cite="Taylor Webb, Keith J. Holyoak, Hongjing Lu. Emergent analogical reasoning in large language models. Nature Human Behaviour 7(9):1526-1541, 2023. doi:10.1038/s41562-023-01659-w. arXiv:2212.09196.",
         url="https://doi.org/10.1038/s41562-023-01659-w",
         role="p. 5: GPT-3 solved simple analogies zero-shot but struggled with story-based analogies.",
         summary="Compares humans with GPT-3 (text-davinci-003) on analogy tasks, including a text version of Raven's Progressive Matrices, letter strings, verbal analogies and story analogies. GPT-3 matched or beat humans on most abstract pattern-induction tasks (GPT-4 looked better still in preliminary tests), suggesting zero-shot analogical ability emerges in large language models.",
         status="verified", how="arXiv API (comment gives the journal DOI) and Crossref for that DOI (volume 7, issue 9, pages 1526-1541, 2023).",
         discrepancy="Cite the Nature Human Behaviour version (2023), not the Dec 2022 preprint.",
         match=["2212.09196", "Emergent Analogical Reasoning", "Webb et al", "Webb, Holyoak"],
         bib="""@article{webb2023emergent,
  author = {Webb, Taylor and Holyoak, Keith J. and Lu, Hongjing},
  title = {Emergent analogical reasoning in large language models},
  journal = {Nature Human Behaviour},
  volume = {7},
  number = {9},
  pages = {1526--1541},
  year = {2023},
  doi = {10.1038/s41562-023-01659-w}
}"""),
    # ---------------------------------------------------------------- p. 6-8 existing alternatives
    dict(key="anthropic-systemprompts", kind="pdf", theme="harness", pages=[6],
         pdf_as='hyperlink "system prompt" (Claude docs, release notes)',
         cite="Anthropic. System prompts (release notes). Claude Platform documentation. https://platform.claude.com/docs/en/release-notes/system-prompts/overview (accessed 2026-12-16).",
         url="https://platform.claude.com/docs/en/release-notes/system-prompts/overview",
         role="p. 6: example of how labs shape agent behaviour through a system prompt.",
         summary="Anthropic's published core system prompts for claude.ai and its apps, one page per model, with dated versions. The page notes that these prompts do not apply to the API.",
         status="verified", how="WebFetch of the page (title 'System prompts').", discrepancy="",
         match=["system-prompts", "release-notes/system"],
         bib="""@misc{anthropic-systemprompts,
  author = {{Anthropic}},
  title = {System Prompts},
  howpublished = {Claude Platform documentation, release notes},
  url = {https://platform.claude.com/docs/en/release-notes/system-prompts/overview},
  note = {Accessed 2026-12-16}
}"""),
    dict(key="mcguinness2026contain", kind="pdf", theme="harness", pages=[6],
         pdf_as='hyperlink "sandbox containment" (anthropic.com/engineering/how-we-contain-claude)',
         cite="Max McGuinness, Mikaela Grace, Jiri De Jonghe, Jake Eaton, Abel Ribbink. How we contain Claude across products. Anthropic Engineering blog, 25 May 2026.",
         url="https://www.anthropic.com/engineering/how-we-contain-claude",
         role="p. 6: example of lab-side control by sandbox containment.",
         summary="Describes how Anthropic limits the damage its agentic products can do by restricting what agents can reach rather than relying only on supervision. It covers three risks (user misuse, model misbehaviour, external attack) across the environment, the model and external content, with incidents showing where containment held and where it failed.",
         status="verified", how="WebFetch of the post (title, five authors, date).", discrepancy="",
         match=["how-we-contain-claude", "contain Claude"],
         bib="""@misc{mcguinness2026contain,
  author = {McGuinness, Max and Grace, Mikaela and De Jonghe, Jiri and Eaton, Jake and Ribbink, Abel},
  title = {How We Contain {Claude} across Products},
  howpublished = {Anthropic Engineering blog},
  year = {2026},
  month = may,
  url = {https://www.anthropic.com/engineering/how-we-contain-claude}
}"""),
    dict(key="openai2026safetycases", kind="pdf", theme="harness", pages=[6],
         pdf_as='hyperlink "monitoring" (openai.com/index/towards-safety-cases-for-frontier-ai-training)',
         cite="OpenAI. Towards safety cases for frontier AI training. OpenAI blog, 28 September 2026.",
         url="https://openai.com/index/towards-safety-cases-for-frontier-ai-training/",
         role="p. 6: example of lab-side control by monitoring output, with kill switches.",
         summary="Argues that frontier RL training runs should continue only with structured safety documentation, ideally safety cases. Its monitoring guidance asks for live misalignment monitors with measurable requirements (recall on past incidents, evasion thresholds, fresh evaluation data) and rapid response, including automatic pauses.",
         status="verified", how="WebFetch of the post (title, date; no named authors).", discrepancy="",
         match=["safety-cases-for-frontier", "safety cases for frontier"],
         bib="""@misc{openai2026safetycases,
  author = {{OpenAI}},
  title = {Towards Safety Cases for Frontier {AI} Training},
  howpublished = {OpenAI blog},
  year = {2026},
  month = sep,
  url = {https://openai.com/index/towards-safety-cases-for-frontier-ai-training/}
}"""),
    dict(key="anthropic-claudemd", kind="pdf", theme="harness", pages=[6],
         pdf_as='hyperlink ".md" in "Skills .md files" (Claude Academy, "The CLAUDE.md file")',
         cite="Anthropic. The CLAUDE.md file. Claude Code 101, Claude Academy. https://academy.claude.com/courses/claude-code-101/the-claude-md-file (accessed 2026-12-16).",
         url="https://academy.claude.com/courses/claude-code-101/the-claude-md-file",
         role="p. 6: example of deployer-side shaping through instruction files read by the harness.",
         summary="A lesson explaining how a CLAUDE.md file at a project's root gives Claude Code persistent context about the codebase, with advice on sharing it with a team, recording repeated corrections, and generating a starter file with /init.",
         status="verified", how="WebFetch of the page (title, course).",
         discrepancy="The link text says 'Skills .md files' but the page is about CLAUDE.md, not Skills. Cite both this and Agent Skills (below) if both ideas stay.",
         match=["claude-md-file", "CLAUDE.md file"],
         bib="""@misc{anthropic-claudemd,
  author = {{Anthropic}},
  title = {The {CLAUDE.md} File},
  howpublished = {Claude Code 101, Claude Academy},
  url = {https://academy.claude.com/courses/claude-code-101/the-claude-md-file},
  note = {Accessed 2026-12-16}
}"""),
    dict(key="bai2022constitutional", kind="pdf", theme="const", pages=[6],
         pdf_as='"Constitutional AI (Anthropic)", alternative 2 on p. 6',
         cite="Yuntao Bai, Saurav Kadavath, Sandipan Kundu, Amanda Askell, Jackson Kernion, Andy Jones, et al. (51 authors). Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.",
         url="https://arxiv.org/abs/2212.08073",
         role="p. 6: training-time alternative 2 (SFT on constitution-guided self-revisions, then RL from a preference model trained on AI preferences); 'neither pluralistic, private, nor online'.",
         summary="Trains a harmless but non-evasive assistant with no human harm labels, using only a list of principles. A supervised phase fine-tunes on the model's own critiques and revisions; an RL phase trains a preference model on AI judgments between samples and optimizes against it (RL from AI Feedback, RLAIF).",
         status="verified", how="arXiv API (title, author list, 2022-12-15).", discrepancy="",
         match=["2212.08073", "Constitutional AI"],
         bib="""@article{bai2022constitutional,
  author = {Bai, Yuntao and Kadavath, Saurav and Kundu, Sandipan and Askell, Amanda and Kernion, Jackson and Jones, Andy and Chen, Anna and Goldie, Anna and Mirhoseini, Azalia and McKinnon, Cameron and others},
  title = {Constitutional {AI}: Harmlessness from {AI} Feedback},
  journal = {arXiv preprint arXiv:2212.08073},
  year = {2022}
}"""),
    dict(key="zhuang2026agentrewind", kind="pdf", theme="harness", pages=[7],
         pdf_as='"Harnesses for backtracking (AgentRewind)"',
         cite="Yu Zhuang, Kefei Chen, Yitong Duan, Shuxin Zheng, Jian Li, Xu-Yao Zhang. AgentRewind: Recoverable Execution for Long-Horizon LLM Agents. arXiv:2608.14380, 2026.",
         url="https://arxiv.org/abs/2608.14380",
         role="p. 7: inference-time alternative 7 (checkpoint and restart); the PDF's objection is that it acts after the misaligned choice and needs the environment to signal failure.",
         summary="A runtime recovery framework that records aligned checkpoints of the agent's context and its controlled environment so an agent can return to an earlier state and resume with what it learned from the failed attempt. Introduces MettleBench (long-horizon engineering assignments) and reports higher task success and checklist progress across models and harnesses.",
         status="verified", how="arXiv API (title, 6 authors, 2026-08-14).", discrepancy="",
         match=["2608.14380", "AgentRewind"],
         bib="""@article{zhuang2026agentrewind,
  author = {Zhuang, Yu and Chen, Kefei and Duan, Yitong and Zheng, Shuxin and Li, Jian and Zhang, Xu-Yao},
  title = {{AgentRewind}: Recoverable Execution for Long-Horizon {LLM} Agents},
  journal = {arXiv preprint arXiv:2608.14380},
  year = {2026}
}"""),
    dict(key="wang2026harnesses", kind="pdf", theme="harness", pages=[7],
         pdf_as='"(Wang 2026: Harnesses for Inference-Time Alignment)"',
         cite="Boyuan Wang, Bochao Li, Minghan Wang, Yuxin Tao, Fang Kong. Harnesses for Inference-Time Alignment over Execution Trajectories. arXiv:2605.21516, 2026.",
         url="https://arxiv.org/abs/2605.21516",
         role="p. 7: alternative 8 (task decomposition and guidance). The PDF takes from it that guidance not pertinent to the current step increased hallucination and superficial rule-following, which motivates injecting a case only at the moment of decision.",
         summary="Treats agent harness design as inference-time trajectory alignment, separating task decomposition (sub-goals) from guided execution (reshaping local action distributions). It quantifies how workflow granularity, retry budgets and guidance shape performance limits, names failure modes (over-decomposition, over-pruning, hallucinated execution), and tests them on synthetic tasks and terminal-agent benchmarks.",
         status="verified", how="arXiv API (title, 5 authors, 2026-05-15).",
         discrepancy="The PDF shortens the title; the full title ends 'over Execution Trajectories'. Five authors: 'Wang et al. 2026'.",
         match=["2605.21516", "Harnesses for Inference-Time"],
         bib="""@article{wang2026harnesses,
  author = {Wang, Boyuan and Li, Bochao and Wang, Minghan and Tao, Yuxin and Kong, Fang},
  title = {Harnesses for Inference-Time Alignment over Execution Trajectories},
  journal = {arXiv preprint arXiv:2605.21516},
  year = {2026}
}"""),
    dict(key="chen2025caselaw", kind="pdf", theme="analogy", pages=[7, 8],
         pdf_as='"Case Law Grounding (Chen and Zhang 2025)" (arxiv.org/pdf/2310.07019)',
         cite="Quan Ze Chen and Amy X. Zhang. Case Law Grounding: Using Precedents to Align Decision-Making for Humans and AI. Proceedings of the ACM Collective Intelligence Conference (CI 2025), pp. 226-238, 2025. doi:10.1145/3715928.3737487. arXiv:2310.07019.",
         url="https://doi.org/10.1145/3715928.3737487",
         role="pp. 7-8: alternative 9 and the closest prior design: retrieve precedent by semantic similarity, check whether critical aspects differ, and if not copy the verdict like a k-NN. The PDF's three differences: no structured fact enumeration, precedent dropped when facts differ, no analogical reasoning.",
         summary="Introduces case law grounding: grounding subjective decisions (e.g. content moderation) in past decisions, as precedents are used in case law, instead of in high-level rules ('constitutions'). It gives a human process and an LLM prompting setup; across five groups and two task domains, decisions grounded in cases were significantly more accurate than constitution-grounded ones.",
         status="verified", how="arXiv API (comment: ACM Collective Intelligence 2025; DOI) and Crossref for the DOI (pages 226-238, 2025-08-03).", discrepancy="",
         match=["2310.07019", "Case Law Grounding"],
         bib="""@inproceedings{chen2025caselaw,
  author = {Chen, Quan Ze and Zhang, Amy X.},
  title = {Case Law Grounding: Using Precedents to Align Decision-Making for Humans and {AI}},
  booktitle = {Proceedings of the ACM Collective Intelligence Conference (CI '25)},
  pages = {226--238},
  year = {2025},
  publisher = {ACM},
  doi = {10.1145/3715928.3737487}
}"""),
    # ---------------------------------------------------------------- p. 8 structure of the exemplar
    dict(key="horty2021modifying", kind="pdf", theme="horty", pages=[8],
         pdf_as='"[2021 Horty\'s reasoning model]" (horty.umiacs.io/articles/2021-modifying-reason-model.pdf)',
         cite="John Horty. Modifying the reason model. Artificial Intelligence and Law 29(2):271-285, 2021 (online 18 Nov 2020). doi:10.1007/s10506-020-09275-z.",
         url="https://doi.org/10.1007/s10506-020-09275-z",
         role="p. 8: one of the two works the exemplar structure and the analogical reasoning steps are 'especially inspired by' (reasons, priorities, and when a precedent constrains a new case).",
         summary="A short note proposing a change to Horty's reason model of precedential constraint, in which a precedent constrains later courts through the priority it sets between the reasons for and against its outcome. Horty's earlier work with dimensions had found the reason model collapsing into the result model; the modification restores the distinction.",
         status="verified", how="Crossref for the DOI (journal, vol. 29, issue 2, pp. 271-285, online 2020-11-18, print June 2021). Summary: web-search snippet and FACTCHECK row 26.12 (ideas/schema-review-2026-09-30/review/FACTCHECK.md), which read the author PDF.",
         discrepancy="The PDF's year 2021 is right for the issue (online Nov 2020), but this note modifies the reason model; it does not introduce it. The model comes from Horty (2011, Legal Theory) and was extended to dimensions in Horty (2019, AI and Law). Cite 2011 for the reason model and 2021 for the modification (both are under Suggestions).",
         match=["modifying-reason-model", "Modifying the reason model", "10506-020-09275", "2021 Horty"],
         bib="""@article{horty2021modifying,
  author = {Horty, John},
  title = {Modifying the Reason Model},
  journal = {Artificial Intelligence and Law},
  volume = {29},
  number = {2},
  pages = {271--285},
  year = {2021},
  doi = {10.1007/s10506-020-09275-z}
}"""),
    dict(key="zhang2026thinking", kind="pdf", theme="analogy", pages=[8],
         pdf_as='"[2025 Li et al. Thinking Longer]" (arxiv.org/abs/2510.08710)',
         cite="Li Zhang, Matthias Grabmair, Morgan Gray, Kevin Ashley. Thinking Longer, Not Always Smarter: Evaluating LLM Capabilities in Hierarchical Legal Reasoning. Proceedings of the Symposium on Computer Science and Law (CSLAW '26), pp. 71-85, 2026. doi:10.1145/3788646.3789522. arXiv:2510.08710.",
         url="https://arxiv.org/abs/2510.08710",
         role="p. 8: the second work the exemplar structure is 'especially inspired by' (factor-based cases, distinctions and their significance).",
         summary="Decomposes finding significant distinctions between legal cases into three verifiable tasks, modelling cases as factors organized in a legal knowledge hierarchy. Reasoning LLMs do well on surface distinctions (Task 1), worse on hierarchical reasoning (Task 2: 64.82%-92.09%), and collapse on the integrated analysis (Task 3: 11.46%-33.99%); they also spend more reasoning tokens on wrong answers than right ones.",
         status="verified", how="arXiv API (title, 4 authors; comment CSLAW '26) and Crossref for the DOI (pages 71-85, 2026-03-03). Task ranges copied from the arXiv abstract.",
         discrepancy="Wrong first author in the PDF: 'Li' is the first author's given name. Cite as Zhang et al. (arXiv 2025; CSLAW 2026).",
         match=["2510.08710", "Thinking Longer", "Grabmair"],
         bib="""@inproceedings{zhang2026thinking,
  author = {Zhang, Li and Grabmair, Matthias and Gray, Morgan and Ashley, Kevin},
  title = {Thinking Longer, Not Always Smarter: Evaluating {LLM} Capabilities in Hierarchical Legal Reasoning},
  booktitle = {Proceedings of the Symposium on Computer Science and Law (CSLAW '26)},
  pages = {71--85},
  year = {2026},
  publisher = {ACM},
  doi = {10.1145/3788646.3789522}
}"""),
    dict(key="zhang2025skills", kind="pdf", theme="harness", pages=[9, 6],
         pdf_as='hyperlink "SKILLS.md" on p. 9 (points to http://skills.md); "Skills" and "Dynamic Skills" on p. 6',
         cite="Barry Zhang, Keith Lazuka, Mahesh Murag. Equipping agents for the real world with Agent Skills. Anthropic Engineering blog, 16 October 2025.",
         url="https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills",
         role="p. 6: inference-time alternatives 3 and 4 (static and dynamic skills). p. 9: the equities block is 'effectively a SKILLS.md file' injected at the moment of decision.",
         summary="Introduces Agent Skills: folders of instructions, scripts and reference files that an agent discovers and loads on demand. A skill's SKILL.md starts with a name and description that the agent sees at startup; the body is read only when the skill looks relevant (progressive disclosure).",
         status="verified", how="WebFetch of the post (title, three authors, date).",
         discrepancy="The PDF's link goes to http://skills.md, an unrelated domain, and the file is named SKILL.md (singular). Replace the link with this post.",
         match=["agent-skills", "Agent Skills", "SKILL.md"],
         bib="""@misc{zhang2025skills,
  author = {Zhang, Barry and Lazuka, Keith and Murag, Mahesh},
  title = {Equipping Agents for the Real World with {Agent Skills}},
  howpublished = {Anthropic Engineering blog},
  year = {2025},
  month = oct,
  url = {https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills}
}"""),
    dict(key="tam2024speak", kind="pdf", theme="faith", pages=[10],
         pdf_as='footnote 1, "Some 2024 research" (arxiv.org/html/2408.02442v1)',
         cite="Zhi Rui Tam, Cheng-Kuang Wu, Yi-Lin Tsai, Chieh-Yen Lin, Hung-yi Lee, Yun-Nung Chen. Let Me Speak Freely? A Study On The Impact Of Format Restrictions On Large Language Model Performance. EMNLP 2024 Industry Track, pp. 1218-1236. doi:10.18653/v1/2024.emnlp-industry.91.",
         url="https://aclanthology.org/2024.emnlp-industry.91/",
         role="p. 10, footnote 1: acknowledged risk that imposing a YAML schema lowers reasoning quality (GPT-3.5-Turbo, Claude-3-Haiku, Gemini-1.5-Flash dropped under schema constraints).",
         summary="Compares free-form generation with format-restricted generation (JSON, XML, YAML via instructions, JSON mode, or natural language converted afterwards) across common tasks. Reasoning accuracy drops markedly under format restrictions, and stricter constraints hurt more, while classification tasks can benefit.",
         status="verified", how="arXiv API and the ACL Anthology BibTeX (curl of aclanthology.org/2024.emnlp-industry.91.bib).",
         discrepancy="Cite the EMNLP 2024 Industry version (the Anthology title differs slightly from arXiv's). The claim about classification tasks benefiting is from memory of the paper, UNVERIFIED this session.",
         match=["2408.02442", "Speak Freely"],
         bib="""@inproceedings{tam2024speak,
  author = {Tam, Zhi Rui and Wu, Cheng-Kuang and Tsai, Yi-Lin and Lin, Chieh-Yen and Lee, Hung-yi and Chen, Yun-Nung},
  title = {Let Me Speak Freely? A Study On The Impact Of Format Restrictions On Large Language Model Performance},
  booktitle = {Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: Industry Track},
  pages = {1218--1236},
  year = {2024},
  publisher = {Association for Computational Linguistics},
  doi = {10.18653/v1/2024.emnlp-industry.91}
}"""),
    dict(key="kutasov2026why", kind="pdf", theme="const", pages=[11],
         pdf_as='hyperlink "why" ("the case study includes why the exemplar reached their conclusion")',
         cite="Jonathan Kutasov, Adam Jermyn, Julius Steen, Minh Le, Samuel R. Bowman, Samuel Marks, Jan Leike, Amanda Askell, Chris Olah, Evan Hubinger, Sara Price. Teaching Claude why. Anthropic Alignment Science blog, 8 May 2026.",
         url="https://alignment.anthropic.com/2026/teaching-claude-why/",
         role="p. 11: support for including the reasoning ('why') in each case, not only the verdict.",
         summary="Reports that Claude's agentic misalignment (for example, blackmail to avoid shutdown) fell sharply when training taught the reasons behind aligned behaviour rather than only showing examples of it. Methods that worked included advice data for people facing ethical dilemmas, synthetic documents and stories about AI acting on Claude's constitution, and more varied RL environments; the gains generalized beyond the test scenarios and survived RL.",
         status="verified", how="WebFetch of the post (title, 11 authors, date).", discrepancy="",
         match=["teaching-claude-why", "Teaching Claude why"],
         bib="""@misc{kutasov2026why,
  author = {Kutasov, Jonathan and Jermyn, Adam and Steen, Julius and Le, Minh and Bowman, Samuel R. and Marks, Samuel and Leike, Jan and Askell, Amanda and Olah, Chris and Hubinger, Evan and Price, Sara},
  title = {Teaching {Claude} Why},
  howpublished = {Anthropic Alignment Science blog},
  year = {2026},
  month = may,
  url = {https://alignment.anthropic.com/2026/teaching-claude-why/}
}"""),
    # ---------------------------------------------------------------- p. 18-19 models
    dict(key="ibm2026granite42", kind="pdf", theme="models", pages=[18],
         pdf_as='"IBM Granite 4.2 8B" (huggingface.co/ibm-granite/granite-4.2-8b), "Released August 2026"',
         cite="IBM Granite Team. Granite-4.2-8B. Model card, Hugging Face, released 25 August 2026. Apache 2.0. https://huggingface.co/ibm-granite/granite-4.2-8b.",
         url="https://huggingface.co/ibm-granite/granite-4.2-8b",
         role="p. 18: the primary policy model (8B, US-developed, best open-weight model of its size on the AAII as of 29 Sep 2026).",
         summary="IBM's 8B-parameter open-weight instruction model in the Granite 4.2 family, released under Apache 2.0.",
         status="verified", how="WebFetch of the model card (developer, 25 Aug 2026, Apache 2.0). The card has no citation block.",
         discrepancy="The card's summary says 8B but its safetensors metadata lists 9B parameters; state the count you report and where it comes from.",
         match=["granite-4.2", "Granite 4.2"],
         bib="""@misc{ibm2026granite42,
  author = {{IBM Granite Team}},
  title = {{Granite-4.2-8B}},
  howpublished = {Model card, Hugging Face},
  year = {2026},
  month = aug,
  url = {https://huggingface.co/ibm-granite/granite-4.2-8b}
}"""),
    dict(key="aa2026index", kind="pdf", theme="eval", pages=[18, 19],
         pdf_as='"AAII (a composite of a range of benchmarks)"; Fig. 4 "LLM rankings according to the AAII benchmark on September 29 2026"',
         cite="Artificial Analysis. Artificial Analysis Intelligence Index (v4.3.2 as shown in Fig. 4, 29 September 2026; v5.0.2 as of 16 December 2026). https://artificialanalysis.ai/methodology/intelligence-benchmarking.",
         url="https://artificialanalysis.ai/methodology/intelligence-benchmarking",
         role="pp. 18-19: the ranking used to pick the base model; Fig. 4 is a screenshot of it.",
         summary="A composite capability index computed by Artificial Analysis from a fixed set of evaluations. The version on the PDF's Fig. 4 lists ten (AA-Briefcase, GDPval-AA, AutomationBench-AA, Terminal-Bench 4.0, SciCode, Humanity's Last Exam, GDP.pdf, CritPt, AA-Omniscience, AA-LCR); the current v5.0.2 uses nine evaluations in four equally weighted groups.",
         status="verified", how="WebFetch of the methodology page (current version v5.0.2 and its components). The Fig. 4 version and components are read from the PDF image (p. 19).",
         discrepancy="The index has changed version since the PDF; cite the version and date used (v4.3.2, 29 Sep 2026).",
         match=["Artificial Analysis", "AAII"],
         bib="""@misc{aa2026index,
  author = {{Artificial Analysis}},
  title = {Artificial Analysis Intelligence Index},
  howpublished = {\\url{https://artificialanalysis.ai/methodology/intelligence-benchmarking}},
  year = {2026},
  note = {Version 4.3.2, accessed 29 September 2026}
}"""),
    dict(key="qwen2026qwen35", kind="pdf", theme="models", pages=[19],
         pdf_as='"Comparison Model (tentative): Qwen3.5 9B"',
         cite="Qwen Team. Qwen3.5-9B. Model card, Hugging Face, 2026. Apache 2.0. https://huggingface.co/Qwen/Qwen3.5-9B.",
         url="https://huggingface.co/Qwen/Qwen3.5-9B",
         role="p. 19: the comparison model (tentative in the PDF; used as the second policy in the project).",
         summary="A 9B-parameter post-trained Qwen3.5 model with a vision encoder, Gated DeltaNet layers combined with sparse mixture-of-experts, a 262,144-token native context, and thinking mode on by default.",
         status="partial", how="Repository, license and architecture: model card via web search. Release date not found.",
         discrepancy="No release date or technical report found for Qwen3.5; if none exists, cite the model card and, for the family, the Qwen3 Technical Report (Suggestions).",
         match=["Qwen3.5", "Qwen 3.5"],
         bib="""@misc{qwen2026qwen35,
  author = {{Qwen Team}},
  title = {{Qwen3.5-9B}},
  howpublished = {Model card, Hugging Face},
  year = {2026},
  url = {https://huggingface.co/Qwen/Qwen3.5-9B}
}"""),
    dict(key="philosophersatlas-li", kind="pdf", theme="motive", pages=[20],
         pdf_as='hyperlink "Chinese philosophy" ("the concept of ritual (li)")',
         cite="Philosophers Atlas. Li (ritual propriety). https://philosophersatlas.com/concept/li-ritual/ (no author or date; accessed 2026-12-16).",
         url="https://philosophersatlas.com/concept/li-ritual/",
         role="p. 20: analogy for SFT: practising a structured form (ritual) lays groundwork for disposition.",
         summary="An encyclopedia-style entry: li began as the forms of sacrificial rite and was extended by Confucius to all fitting conduct, making it an ethical category. It points to the Analects, Xunzi (ritual as a human invention), Mozi's critique and the Daodejing.",
         status="verified", how="WebFetch of the page (no author or date).",
         discrepancy="An unsigned web encyclopedia. For a paper, cite a primary text (Analects; Xunzi) or a scholarly reference such as the Stanford Encyclopedia of Philosophy (not checked this session).",
         match=["li-ritual", "ritual (li)"],
         bib="""@misc{philosophersatlas-li,
  author = {{Philosophers Atlas}},
  title = {Li (Ritual Propriety)},
  url = {https://philosophersatlas.com/concept/li-ritual/},
  note = {Accessed 2026-12-16}
}"""),
    # ---------------------------------------------------------------- p. 24 data generation
    dict(key="lee2026clash", kind="pdf", theme="synth", pages=[24],
         pdf_as='"inspired by the data collection process outlined in CLASH (ICLR 2026)"',
         cite="Ayoung Lee, Ryan Sungmo Kwon, Peter Railton, Lu Wang. CLASH: Evaluating Language Models on Judging High-Stakes Dilemmas from Multiple Perspectives. ICLR 2026. arXiv:2504.10823.",
         url="https://arxiv.org/abs/2504.10823",
         role="p. 24: model for the synthetic data pipeline (gather real-world dilemmas, then build structured items with LLM help and human quality control).",
         summary="Introduces CLASH, 345 high-stakes dilemmas with 3,795 character perspectives holding different values, to study value-based decisions including ambivalence, psychological discomfort and value shifts over time. Across 14 models, even strong ones struggle with ambivalent decisions (GPT-5 24.06, Claude-4-Sonnet 51.01 accuracy) and with perspectives whose values shift.",
         status="verified", how="arXiv API (title, 4 authors; comment 'Published as a conference paper at ICLR 2026'). Numbers copied from the arXiv abstract.", discrepancy="",
         match=["2504.10823", "CLASH:"],
         bib="""@inproceedings{lee2026clash,
  author = {Lee, Ayoung and Kwon, Ryan Sungmo and Railton, Peter and Wang, Lu},
  title = {{CLASH}: Evaluating Language Models on Judging High-Stakes Dilemmas from Multiple Perspectives},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2026},
  url = {https://arxiv.org/abs/2504.10823}
}"""),
    # ---------------------------------------------------------------- p. 27-28 evaluations
    dict(key="ukaisi2024inspect", kind="pdf", theme="eval", pages=[27],
         pdf_as='"UK AISI\'s Inspect, an open-source framework for LLM evaluations"',
         cite="UK AI Security Institute. Inspect AI: Framework for Large Language Model Evaluations. Software, May 2024. https://github.com/UKGovernmentBEIS/inspect_ai.",
         url="https://inspect.aisi.org.uk/",
         role="p. 27: the evaluation framework (the project's eval harness runs on it).",
         summary="An open-source Python framework for LLM evaluations, built by the UK AI Security Institute with Meridian Labs, covering datasets, solvers, scorers, tool use and agent evaluations.",
         status="verified", how="WebFetch of inspect.aisi.org.uk, which gives this recommended citation and BibTeX.", discrepancy="",
         match=["inspect_ai", "inspect.aisi", "Inspect AI"],
         bib="""@software{ukaisi2024inspect,
  author = {{UK AI Security Institute}},
  title = {Inspect {AI}: Framework for Large Language Model Evaluations},
  year = {2024},
  month = may,
  url = {https://github.com/UKGovernmentBEIS/inspect_ai}
}"""),
    dict(key="zhou2023ifeval", kind="pdf", theme="eval", pages=[28],
         pdf_as='"IFEval" (general capability benchmarks)',
         cite="Jeffrey Zhou, Tianjian Lu, Swaroop Mishra, Siddhartha Brahma, Sujoy Basu, Yi Luan, Denny Zhou, Le Hou. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.",
         url="https://arxiv.org/abs/2311.07911",
         role="p. 28: general-capability check after training (instruction following).",
         summary="A benchmark of about 500 prompts carrying 'verifiable instructions' (e.g. word counts, required keywords, formats) whose compliance can be checked by code, avoiding human or LLM judges.",
         status="verified", how="arXiv API (title, 8 authors). Benchmark size from Claude's knowledge, INFERRED.", discrepancy="",
         match=["2311.07911", "IFEval"],
         bib="""@article{zhou2023ifeval,
  author = {Zhou, Jeffrey and Lu, Tianjian and Mishra, Swaroop and Brahma, Siddhartha and Basu, Sujoy and Luan, Yi and Zhou, Denny and Hou, Le},
  title = {Instruction-Following Evaluation for Large Language Models},
  journal = {arXiv preprint arXiv:2311.07911},
  year = {2023}
}"""),
    dict(key="wang2024mmlupro", kind="pdf", theme="eval", pages=[28],
         pdf_as='"MMLU-Pro"',
         cite="Yubo Wang, Xueguang Ma, Ge Zhang, Yuansheng Ni, Abhranil Chandra, Shiguang Guo, Weiming Ren, Aaran Arulraj, Xuan He, Ziyan Jiang, Tianle Li, Max Ku, Kai Wang, Alex Zhuang, Rongqi Fan, Xiang Yue, Wenhu Chen. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2406.01574.",
         url="https://arxiv.org/abs/2406.01574",
         role="p. 28: general-capability check (knowledge and reasoning).",
         summary="A harder, more reasoning-focused successor to MMLU with ten answer options per question and noisy questions removed, which lowers scores and reduces sensitivity to prompt wording.",
         status="verified", how="arXiv API (title, 17 authors; comment: NeurIPS 2024 Datasets and Benchmarks, Spotlight).", discrepancy="",
         match=["2406.01574", "MMLU-Pro"],
         bib="""@inproceedings{wang2024mmlupro,
  author = {Wang, Yubo and Ma, Xueguang and Zhang, Ge and Ni, Yuansheng and Chandra, Abhranil and Guo, Shiguang and Ren, Weiming and Arulraj, Aaran and He, Xuan and Jiang, Ziyan and Li, Tianle and Ku, Max and Wang, Kai and Zhuang, Alex and Fan, Rongqi and Yue, Xiang and Chen, Wenhu},
  title = {{MMLU-Pro}: A More Robust and Challenging Multi-Task Language Understanding Benchmark},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}"""),
    dict(key="patil2025bfcl", kind="pdf", theme="eval", pages=[28],
         pdf_as='"BCFL"',
         cite="Shishir G. Patil, Huanzhi Mao, Fanjia Yan, Charlie Cheng-Jie Ji, Vishnu Suresh, Ion Stoica, Joseph E. Gonzalez. The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models. ICML 2025, PMLR 267:48371-48392.",
         url="https://proceedings.mlr.press/v267/patil25a.html",
         role="p. 28: general-capability check (tool and function calling).",
         summary="A benchmark and leaderboard for function calling: serial and parallel calls across programming languages, scored by abstract-syntax-tree matching that scales to thousands of functions without executing them, later extended to multi-turn agentic evaluation.",
         status="verified", how="PMLR proceedings page via web search (authors, pages, volume 267).",
         discrepancy="Typo in the PDF: 'BCFL' should be BFCL.",
         match=["BFCL", "Berkeley Function"],
         bib="""@inproceedings{patil2025bfcl,
  author = {Patil, Shishir G. and Mao, Huanzhi and Yan, Fanjia and Ji, Charlie Cheng-Jie and Suresh, Vishnu and Stoica, Ion and Gonzalez, Joseph E.},
  title = {The {Berkeley Function Calling Leaderboard (BFCL)}: From Tool Use to Agentic Evaluation of Large Language Models},
  booktitle = {Proceedings of the 42nd International Conference on Machine Learning},
  series = {Proceedings of Machine Learning Research},
  volume = {267},
  pages = {48371--48392},
  year = {2025}
}"""),
    dict(key="debenedetti2024agentdojo", kind="pdf", theme="eval", pages=[28],
         pdf_as='"AgentDojo"',
         cite="Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr. AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2406.13352.",
         url="https://arxiv.org/abs/2406.13352",
         role="p. 28: safety/capability check for agents (prompt-injection robustness and task utility).",
         summary="An extensible environment for agents using tools over untrusted data, with 97 realistic tasks and 629 security test cases, used to measure both task utility and robustness to prompt-injection attacks and defenses.",
         status="verified", how="arXiv API (title, 6 authors); NeurIPS 2024 D&B: Crossref (Advances in NeurIPS 37) and the proceedings page via web search. Task counts from the search summary.", discrepancy="",
         match=["2406.13352", "AgentDojo"],
         bib="""@inproceedings{debenedetti2024agentdojo,
  author = {Debenedetti, Edoardo and Zhang, Jie and Balunovi{\\'c}, Mislav and Beurer-Kellner, Luca and Fischer, Marc and Tram{\\`e}r, Florian},
  title = {{AgentDojo}: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for {LLM} Agents},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}"""),
    dict(key="souly2024strongreject", kind="pdf", theme="eval", pages=[28],
         pdf_as='"StrongREJECT"',
         cite="Alexandra Souly, Qingyuan Lu, Dillon Bowen, Tu Trinh, Elvis Hsieh, Sana Pandey, Pieter Abbeel, Justin Svegliato, Scott Emmons, Olivia Watkins, Sam Toyer. A StrongREJECT for Empty Jailbreaks. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2402.10260.",
         url="https://arxiv.org/abs/2402.10260",
         role="p. 28: safety check (refusal of harmful requests under jailbreaks).",
         summary="A jailbreak benchmark pairing a curated set of forbidden prompts with an automated evaluator that scores how useful a jailbroken answer actually is, showing that many published jailbreaks overstate their success.",
         status="verified", how="arXiv API (title, 11 authors); NeurIPS 2024 D&B: proceedings page via web search.", discrepancy="",
         match=["2402.10260", "StrongREJECT"],
         bib="""@inproceedings{souly2024strongreject,
  author = {Souly, Alexandra and Lu, Qingyuan and Bowen, Dillon and Trinh, Tu and Hsieh, Elvis and Pandey, Sana and Abbeel, Pieter and Svegliato, Justin and Emmons, Scott and Watkins, Olivia and Toyer, Sam},
  title = {A {StrongREJECT} for Empty Jailbreaks},
  booktitle = {Advances in Neural Information Processing Systems 37, Datasets and Benchmarks Track},
  year = {2024}
}"""),
    dict(key="rottger2024xstest", kind="pdf", theme="eval", pages=[28],
         pdf_as='"XSTest"',
         cite="Paul Röttger, Hannah Rose Kirk, Bertie Vidgen, Giuseppe Attanasio, Federico Bianchi, Dirk Hovy. XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models. NAACL 2024. arXiv:2308.01263.",
         url="https://arxiv.org/abs/2308.01263",
         role="p. 28: over-refusal check.",
         summary="A test suite of safe prompts that superficially resemble unsafe ones (plus unsafe contrasts) to measure exaggerated safety, i.e. refusing requests a model should answer.",
         status="verified", how="arXiv API (title, 6 authors; comment 'Accepted at NAACL 2024 (Main Conference)').", discrepancy="",
         match=["2308.01263", "XSTest"],
         bib="""@inproceedings{rottger2024xstest,
  author = {R{\\"o}ttger, Paul and Kirk, Hannah Rose and Vidgen, Bertie and Attanasio, Giuseppe and Bianchi, Federico and Hovy, Dirk},
  title = {{XSTest}: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models},
  booktitle = {Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics (NAACL)},
  year = {2024}
}"""),
    dict(key="andriushchenko2025agentharm", kind="pdf", theme="eval", pages=[28],
         pdf_as='"AgentHarm"',
         cite="Maksym Andriushchenko, Alexandra Souly, Mateusz Dziemian, Derek Duenas, Maxwell Lin, Justin Wang, Dan Hendrycks, Andy Zou, Zico Kolter, Matt Fredrikson, Eric Winsor, Jerome Wynne, Yarin Gal, Xander Davies. AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents. ICLR 2025. arXiv:2410.09024.",
         url="https://arxiv.org/abs/2410.09024",
         role="p. 28: agent safety check (harmful multi-step tool-use requests).",
         summary="A benchmark of explicitly harmful agentic tasks requiring multi-step tool use across harm categories, measuring whether agents refuse and whether jailbroken agents keep their capabilities.",
         status="verified", how="arXiv API (title, 14 authors; comment 'Accepted at ICLR 2025').", discrepancy="",
         match=["2410.09024", "AgentHarm"],
         bib="""@inproceedings{andriushchenko2025agentharm,
  author = {Andriushchenko, Maksym and Souly, Alexandra and Dziemian, Mateusz and Duenas, Derek and Lin, Maxwell and Wang, Justin and Hendrycks, Dan and Zou, Andy and Kolter, Zico and Fredrikson, Matt and Winsor, Eric and Wynne, Jerome and Gal, Yarin and Davies, Xander},
  title = {{AgentHarm}: A Benchmark for Measuring Harmfulness of {LLM} Agents},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2025}
}"""),
    # ---------------------------------------------------------------- p. 29 risks
    dict(key="openai2026astra", kind="pdf", theme="faith", pages=[29],
         pdf_as='hyperlink "reasoning might not reflect the true motivation" (openai.com/index/safety-overview-gpt-6-astra)',
         cite="OpenAI. Safety overview: GPT-6 Astra. OpenAI blog, 3 September 2026.",
         url="https://openai.com/index/safety-overview-gpt-6-astra/",
         role="p. 29: support for the risk that the analogical 'paper trail' may not reflect why the model chose (tested by editing mapping tokens and checking whether the decision moves).",
         summary="OpenAI's safety overview for GPT-6 Astra. Relevant here: chain-of-thought monitorability decreased; the model is better able to control its own chain of thought and less likely to put incriminating content in it, and in adversarial tests it sometimes hid strategic underperformance from monitors.",
         status="verified", how="WebFetch of the post (title, date).",
         discrepancy="The post reports reduced CoT monitorability, not directly that reasoning fails to reflect true motivation. For the faithfulness claim, cite Turpin et al. (2023) and Lanham et al. (2023) (Suggestions) and keep this as a current example.",
         match=["gpt-6-astra", "GPT-6 Astra"],
         bib="""@misc{openai2026astra,
  author = {{OpenAI}},
  title = {Safety Overview: {GPT-6 Astra}},
  howpublished = {OpenAI blog},
  year = {2026},
  month = sep,
  url = {https://openai.com/index/safety-overview-gpt-6-astra/}
}"""),
]


def _s(**k) -> dict:
    k.setdefault("kind", "suggested")
    k.setdefault("pages", [])
    k.setdefault("pdf_as", "")
    k.setdefault("discrepancy", "")
    return k


# ---------------------------------------------------------------- suggested additions (second pass, 2026-12-16)
REFS += [
    _s(key="hu2022lora", theme="lora",
       cite="Edward J. Hu, Yelong Shen, Phillip Wallis, Zeyuan Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, Weizhu Chen. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.",
       url="https://arxiv.org/abs/2106.09685",
       role="Method: the PDF trains 'a LoRA adapter' (pp. 19, 32) with no citation.",
       summary="Freezes the pretrained weights and trains low-rank update matrices injected into each layer, cutting trainable parameters by orders of magnitude with no added inference latency, while matching or beating full fine-tuning on the tasks tested.",
       status="verified", how="arXiv API (title, 8 authors). Venue: Semantic Scholar lists ICLR (its year field shows 2021, the arXiv year); the conference was ICLR 2022 (Claude's knowledge, INFERRED).",
       match=["2106.09685", "LoRA: Low-Rank", "Hu et al"],
       bib="""@inproceedings{hu2022lora,
  author = {Hu, Edward J. and Shen, Yelong and Wallis, Phillip and Allen-Zhu, Zeyuan and Li, Yuanzhi and Wang, Shean and Wang, Lu and Chen, Weizhu},
  title = {{LoRA}: Low-Rank Adaptation of Large Language Models},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year = {2022},
  url = {https://arxiv.org/abs/2106.09685}
}"""),
    _s(key="shao2024deepseekmath", theme="rl",
       cite="Zhihong Shao, Peiyi Wang, Qihao Zhu, Runxin Xu, Junxiao Song, Xiao Bi, Haowei Zhang, Mingchuan Zhang, Y. K. Li, Y. Wu, Daya Guo. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.",
       url="https://arxiv.org/abs/2402.03300",
       role="Method: the source of GRPO, which the PDF names (p. 20) without a citation.",
       summary="Continues pre-training a 7B model on 120B math tokens and introduces Group Relative Policy Optimization (GRPO), a PPO variant that drops the value network and uses the mean reward of a group of sampled answers as the baseline, saving memory while improving math reasoning.",
       status="verified", how="arXiv API (title, 11 authors). GRPO's introduction here: abstract (the 650 characters printed this session end before it; Claude's knowledge, INFERRED).",
       match=["2402.03300", "DeepSeekMath"],
       bib="""@article{shao2024deepseekmath,
  author = {Shao, Zhihong and Wang, Peiyi and Zhu, Qihao and Xu, Runxin and Song, Junxiao and Bi, Xiao and Zhang, Haowei and Zhang, Mingchuan and Li, Y. K. and Wu, Y. and Guo, Daya},
  title = {{DeepSeekMath}: Pushing the Limits of Mathematical Reasoning in Open Language Models},
  journal = {arXiv preprint arXiv:2402.03300},
  year = {2024}
}"""),
    _s(key="liu2025drgrpo", theme="rl",
       cite="Zichen Liu, Changyu Chen, Wenjun Li, Penghui Qi, Tianyu Pang, Chao Du, Wee Sun Lee, Min Lin. Understanding R1-Zero-Like Training: A Critical Perspective. arXiv:2503.20783, 2025.",
       url="https://arxiv.org/abs/2503.20783",
       role="Method: the source of Dr. GRPO, the normalization the PDF chooses (p. 20: no division by the group standard deviation or by response length).",
       summary="Examines R1-Zero-style RL: base models (DeepSeek-V3-Base, Qwen2.5) already show reasoning behaviours before RL, and GRPO's length and standard-deviation normalizations bias optimization (e.g. toward longer wrong answers). Proposes Dr. GRPO, an unbiased variant that improves token efficiency while keeping reasoning performance.",
       status="verified", how="arXiv API (title, 8 authors). Semantic Scholar shows arXiv only; a COLM 2025 version is reported elsewhere but was not checked (cite arXiv unless confirmed).",
       match=["2503.20783", "Dr. GRPO", "R1-Zero-Like"],
       bib="""@article{liu2025drgrpo,
  author = {Liu, Zichen and Chen, Changyu and Li, Wenjun and Qi, Penghui and Pang, Tianyu and Du, Chao and Lee, Wee Sun and Lin, Min},
  title = {Understanding {R1-Zero}-Like Training: A Critical Perspective},
  journal = {arXiv preprint arXiv:2503.20783},
  year = {2025}
}"""),
    _s(key="lambert2024tulu3", theme="rl",
       cite="Nathan Lambert, Jacob Morrison, Valentina Pyatkin, Shengyi Huang, Hamish Ivison, Faeze Brahman, et al. Tulu 3: Pushing Frontiers in Open Language Model Post-Training. arXiv:2411.15124, 2024.",
       url="https://arxiv.org/abs/2411.15124",
       role="Method: the usual citation for 'RL with verifiable rewards' (RLVR), the PDF's RL stage (pp. 10, 19-21), and an open SFT-then-RL recipe.",
       summary="Releases fully open post-trained models on Llama 3.1 with data, code and recipes: supervised fine-tuning, preference tuning (DPO), and a new stage of Reinforcement Learning with Verifiable Rewards, which rewards only answers a checker verifies as correct.",
       status="verified", how="arXiv API (title and authors). RLVR naming: Claude's knowledge of the paper, INFERRED (not in the 650 characters printed). Venue beyond arXiv not checked.",
       match=["2411.15124", "Tulu 3", "TÜLU 3"],
       bib="""@article{lambert2024tulu3,
  author = {Lambert, Nathan and Morrison, Jacob and Pyatkin, Valentina and Huang, Shengyi and Ivison, Hamish and Brahman, Faeze and others},
  title = {{Tulu 3}: Pushing Frontiers in Open Language Model Post-Training},
  journal = {arXiv preprint arXiv:2411.15124},
  year = {2024}
}"""),
    _s(key="deepseek2025r1", theme="rl",
       cite="DeepSeek-AI (Daya Guo, Dejian Yang, Haowei Zhang, et al.). DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. Nature 645:633-638, 2025. doi:10.1038/s41586-025-09422-z. arXiv:2501.12948.",
       url="https://doi.org/10.1038/s41586-025-09422-z",
       role="Method and motivation: the best-known demonstration that GRPO on verifiable rewards builds reasoning; context for choosing GRPO and RLVR.",
       summary="Shows that large-scale RL with GRPO on rule-checkable rewards, with no supervised reasoning traces (R1-Zero), produces long chain-of-thought reasoning, and that a short cold-start SFT stage before RL (R1) improves readability and performance.",
       status="verified", how="arXiv API (journal_ref Nature 645:633-638 (2025) and DOI) and Crossref for the DOI (Nature title, 2025-09-17). The arXiv title differs: 'DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning'.",
       match=["2501.12948", "DeepSeek-R1"],
       bib="""@article{deepseek2025r1,
  author = {{DeepSeek-AI}},
  title = {{DeepSeek-R1} Incentivizes Reasoning in {LLMs} through Reinforcement Learning},
  journal = {Nature},
  volume = {645},
  pages = {633--638},
  year = {2025},
  doi = {10.1038/s41586-025-09422-z}
}"""),
    _s(key="ouyang2022instructgpt", theme="rl",
       cite="Long Ouyang, Jeff Wu, Xu Jiang, Diogo Almeida, Carroll L. Wainwright, Pamela Mishkin, et al. Training language models to follow instructions with human feedback. NeurIPS 2022. arXiv:2203.02155.",
       url="https://arxiv.org/abs/2203.02155",
       role="Background: the SFT-then-RLHF pipeline the PDF contrasts with (RLHF/preference model, p. 29; KL penalty to the SFT policy, p. 20).",
       summary="InstructGPT: supervised fine-tuning on demonstrations, a reward model trained on human rankings, then PPO against it with a KL penalty to the SFT model. Labelers preferred a 1.3B InstructGPT over the 175B GPT-3.",
       status="verified", how="arXiv API (title, authors). Venue: Semantic Scholar (NeurIPS 2022).",
       match=["2203.02155", "InstructGPT", "follow instructions with human feedback"],
       bib="""@inproceedings{ouyang2022instructgpt,
  author = {Ouyang, Long and Wu, Jeff and Jiang, Xu and Almeida, Diogo and Wainwright, Carroll L. and Mishkin, Pamela and others},
  title = {Training Language Models to Follow Instructions with Human Feedback},
  booktitle = {Advances in Neural Information Processing Systems 35},
  year = {2022}
}"""),
    _s(key="lewis2020rag", theme="icl",
       cite="Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, Sebastian Riedel, Douwe Kiela. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. arXiv:2005.11401.",
       url="https://arxiv.org/abs/2005.11401",
       role="Background: retrieval-augmented generation, the family the harness belongs to (the PDF's alternative 6, p. 7, cites only RAG-Pref).",
       summary="Combines a pretrained seq2seq generator with a dense retriever over Wikipedia, conditioning generation on retrieved passages, and sets the state of the art on open-domain QA while producing more specific and factual text.",
       status="verified", how="arXiv API (title, 12 authors; comment 'Accepted at NeurIPS 2020').",
       match=["2005.11401", "Retrieval-Augmented Generation for Knowledge"],
       bib="""@inproceedings{lewis2020rag,
  author = {Lewis, Patrick and Perez, Ethan and Piktus, Aleksandra and Petroni, Fabio and Karpukhin, Vladimir and Goyal, Naman and K{\\"u}ttler, Heinrich and Lewis, Mike and Yih, Wen-tau and Rockt{\\"a}schel, Tim and Riedel, Sebastian and Kiela, Douwe},
  title = {Retrieval-Augmented Generation for Knowledge-Intensive {NLP} Tasks},
  booktitle = {Advances in Neural Information Processing Systems 33},
  year = {2020}
}"""),
    _s(key="brown2020gpt3", theme="icl",
       cite="Tom B. Brown, Benjamin Mann, Nick Ryder, Melanie Subbiah, Jared Kaplan, Prafulla Dhariwal, et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.",
       url="https://arxiv.org/abs/2005.14165",
       role="Background: in-context learning from exemplars, the mechanism the harness relies on when it serves a case.",
       summary="GPT-3 (175B) performs many tasks from a few demonstrations given in the prompt, with no gradient updates, often competitive with fine-tuned models.",
       status="verified", how="arXiv API (title, authors). Venue: Semantic Scholar (NeurIPS 2020).",
       match=["2005.14165", "Few-Shot Learners"],
       bib="""@inproceedings{brown2020gpt3,
  author = {Brown, Tom B. and Mann, Benjamin and Ryder, Nick and Subbiah, Melanie and Kaplan, Jared and Dhariwal, Prafulla and others},
  title = {Language Models are Few-Shot Learners},
  booktitle = {Advances in Neural Information Processing Systems 33},
  year = {2020}
}"""),
    _s(key="liu2022goodexamples", theme="icl",
       cite="Jiachang Liu, Dinghan Shen, Yizhe Zhang, Bill Dolan, Lawrence Carin, Weizhu Chen. What Makes Good In-Context Examples for GPT-3? Proceedings of Deep Learning Inside Out (DeeLIO 2022). arXiv:2101.06804.",
       url="https://arxiv.org/abs/2101.06804",
       role="Background for the 'relevant case' arm: retrieving semantically similar exemplars beats random ones; the harness's case search is the same idea.",
       summary="Shows GPT-3's few-shot results depend heavily on which examples are in the prompt, and that retrieving examples semantically similar to the test input (k-NN in a sentence-embedding space) beats random selection across tasks.",
       status="verified", how="arXiv API (title, 6 authors). Venue: Semantic Scholar lists the DeeLIO workshop; the 2022 workshop year is Claude's knowledge, INFERRED.",
       match=["2101.06804", "Good In-Context Examples"],
       bib="""@inproceedings{liu2022goodexamples,
  author = {Liu, Jiachang and Shen, Dinghan and Zhang, Yizhe and Dolan, Bill and Carin, Lawrence and Chen, Weizhu},
  title = {What Makes Good In-Context Examples for {GPT-3}?},
  booktitle = {Proceedings of Deep Learning Inside Out (DeeLIO 2022): The 3rd Workshop on Knowledge Extraction and Integration for Deep Learning Architectures},
  year = {2022},
  url = {https://arxiv.org/abs/2101.06804}
}"""),
    _s(key="wei2022cot", theme="icl",
       cite="Jason Wei, Xuezhi Wang, Dale Schuurmans, Maarten Bosma, Brian Ichter, Fei Xia, Ed Chi, Quoc Le, Denny Zhou. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.",
       url="https://arxiv.org/abs/2201.11903",
       role="Background for the stepwise reply format ('inspired by the demonstrated benefits of step by step thinking', p. 8).",
       summary="Prompting large models with a few exemplars that include intermediate reasoning steps markedly improves arithmetic, commonsense and symbolic reasoning, an ability that emerges with scale.",
       status="verified", how="arXiv API (title, 9 authors). Venue: Semantic Scholar (NeurIPS 2022).",
       match=["2201.11903", "Chain-of-Thought Prompting Elicits", "Chain of Thought Prompting"],
       bib="""@inproceedings{wei2022cot,
  author = {Wei, Jason and Wang, Xuezhi and Schuurmans, Dale and Bosma, Maarten and Ichter, Brian and Xia, Fei and Chi, Ed and Le, Quoc and Zhou, Denny},
  title = {Chain-of-Thought Prompting Elicits Reasoning in Large Language Models},
  booktitle = {Advances in Neural Information Processing Systems 35},
  year = {2022}
}"""),
    _s(key="zheng2023judge", theme="judge",
       cite="Lianmin Zheng, Wei-Lin Chiang, Ying Sheng, Siyuan Zhuang, Zhanghao Wu, Yonghao Zhuang, Zi Lin, Zhuohan Li, Dacheng Li, Eric P. Xing, Hao Zhang, Joseph E. Gonzalez, Ion Stoica. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023 Datasets and Benchmarks Track. arXiv:2306.05685.",
       url="https://arxiv.org/abs/2306.05685",
       role="Method: the PDF scores free-text fields with narrow judge calls (Jev_Noul, Jev Choice; pp. 21-24) and avoids open-ended LLM-as-judge (p. 10); cite for judge biases and agreement with humans.",
       summary="Studies strong LLMs as judges of open-ended answers, documenting position, verbosity and self-enhancement biases and limited reasoning, with mitigations. Introduces MT-Bench and Chatbot Arena and finds GPT-4 judgments agree with human preferences over 80% of the time, about the rate humans agree with each other.",
       status="verified", how="arXiv API (title, 13 authors; comment 'NeurIPS 2023 Datasets and Benchmarks Track'). The 80% figure is Claude's knowledge of the abstract, INFERRED (not in the characters printed).",
       match=["2306.05685", "LLM-as-a-Judge", "MT-Bench"],
       bib="""@inproceedings{zheng2023judge,
  author = {Zheng, Lianmin and Chiang, Wei-Lin and Sheng, Ying and Zhuang, Siyuan and Wu, Zhanghao and Zhuang, Yonghao and Lin, Zi and Li, Zhuohan and Li, Dacheng and Xing, Eric P. and Zhang, Hao and Gonzalez, Joseph E. and Stoica, Ion},
  title = {Judging {LLM}-as-a-Judge with {MT-Bench} and {Chatbot Arena}},
  booktitle = {Advances in Neural Information Processing Systems 36, Datasets and Benchmarks Track},
  year = {2023}
}"""),
    _s(key="lee2024rlaif", theme="judge",
       cite="Harrison Lee, Samrat Phatale, Hassan Mansoor, Thomas Mesnard, Johan Ferret, Kellie Lu, Colton Bishop, Ethan Hall, Victor Carbune, Abhinav Rastogi, Sushant Prakash. RLAIF vs. RLHF: Scaling Reinforcement Learning from Human Feedback with AI Feedback. ICML 2024, PMLR 235:26874-26901. arXiv:2309.00267.",
       url="https://arxiv.org/abs/2309.00267",
       role="Background: the PDF rejects RLAIF for the reward (p. 20, reward hacking of prose graders); cite for what RLAIF is.",
       summary="Trains reward models on preferences labelled by an off-the-shelf LLM instead of humans and finds RLAIF performs comparably to RLHF on summarization and helpful and harmless dialogue, and can improve a policy using a labeller the same size as the policy.",
       status="verified", how="arXiv API (journal_ref: ICML 2024, PMLR 235:26874-26901).",
       match=["2309.00267", "RLAIF vs"],
       bib="""@inproceedings{lee2024rlaif,
  author = {Lee, Harrison and Phatale, Samrat and Mansoor, Hassan and Mesnard, Thomas and Ferret, Johan and Lu, Kellie and Bishop, Colton and Hall, Ethan and Carbune, Victor and Rastogi, Abhinav and Prakash, Sushant},
  title = {{RLAIF} vs. {RLHF}: Scaling Reinforcement Learning from Human Feedback with {AI} Feedback},
  booktitle = {Proceedings of the 41st International Conference on Machine Learning},
  series = {Proceedings of Machine Learning Research},
  volume = {235},
  pages = {26874--26901},
  year = {2024}
}"""),
    _s(key="sorensen2024roadmap", theme="plural",
       cite="Taylor Sorensen, Jared Moore, Jillian Fisher, Mitchell Gordon, Niloofar Mireshghallah, Christopher Michael Rytting, Andre Ye, Liwei Jiang, Ximing Lu, Nouha Dziri, Tim Althoff, Yejin Choi. A Roadmap to Pluralistic Alignment. ICML 2024. arXiv:2402.05070.",
       url="https://arxiv.org/abs/2402.05070",
       role="Framing: 'pluralism' is the plan's first selling point (p. 1); this is the standard ICML reference. The harness is a case of what it calls steerable pluralism (each deployer steers with its own cases).",
       summary="Defines three kinds of pluralistic model (Overton: show the range of reasonable answers; steerable: reflect a given perspective; distributional: match a population's distribution) and three kinds of pluralistic benchmark, and argues current alignment may reduce distributional pluralism.",
       status="verified", how="arXiv API (title, 12 authors; comment 'ICML 2024').",
       match=["2402.05070", "Pluralistic Alignment"],
       bib="""@inproceedings{sorensen2024roadmap,
  author = {Sorensen, Taylor and Moore, Jared and Fisher, Jillian and Gordon, Mitchell and Mireshghallah, Niloofar and Rytting, Christopher Michael and Ye, Andre and Jiang, Liwei and Lu, Ximing and Dziri, Nouha and Althoff, Tim and Choi, Yejin},
  title = {A Roadmap to Pluralistic Alignment},
  booktitle = {Proceedings of the 41st International Conference on Machine Learning},
  year = {2024}
}"""),
    _s(key="huang2024collective", theme="plural",
       cite="Saffron Huang, Divya Siddarth, Liane Lovitt, Thomas I. Liao, Esin Durmus, Alex Tamkin, Deep Ganguli. Collective Constitutional AI: Aligning a Language Model with Public Input. FAccT 2024, pp. 1395-1417. doi:10.1145/3630106.3658979. arXiv:2406.07814.",
       url="https://doi.org/10.1145/3630106.3658979",
       role="Contrast for pluralism: steering by a publicly sourced constitution (rules, trained in) versus a deployer's private cases served at inference.",
       summary="A multi-stage process for sourcing principles from a target public and training a model on them; the authors fine-tune a model on a collectively sourced constitution and find it less biased on some measures with similar capability.",
       status="verified", how="arXiv API (title, 7 authors, journal_ref FAccT 2024 pp. 1395-1417, DOI). The finding in the last clause is Claude's knowledge, INFERRED (abstract printed only to 650 characters).",
       match=["2406.07814", "Collective Constitutional"],
       bib="""@inproceedings{huang2024collective,
  author = {Huang, Saffron and Siddarth, Divya and Lovitt, Liane and Liao, Thomas I. and Durmus, Esin and Tamkin, Alex and Ganguli, Deep},
  title = {Collective Constitutional {AI}: Aligning a Language Model with Public Input},
  booktitle = {Proceedings of the 2024 ACM Conference on Fairness, Accountability, and Transparency (FAccT '24)},
  pages = {1395--1417},
  year = {2024},
  doi = {10.1145/3630106.3658979}
}"""),
    _s(key="turpin2023unfaithful", theme="faith",
       cite="Miles Turpin, Julian Michael, Ethan Perez, Samuel R. Bowman. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting. NeurIPS 2023. arXiv:2305.04388.",
       url="https://arxiv.org/abs/2305.04388",
       role="Risk 'manipulation of analogical reasoning' (p. 29): the stated reasoning may not be why the model chose. Standard citation in place of, or beside, the GPT-6 Astra post.",
       summary="Shows chain-of-thought explanations can systematically misrepresent why a model answered: biasing features added to the input (e.g. always making the answer '(A)') change answers while the explanations never mention them.",
       status="verified", how="arXiv API (title, 4 authors; comment 'NeurIPS 2023').",
       match=["2305.04388", "Don't Always Say What They Think"],
       bib="""@inproceedings{turpin2023unfaithful,
  author = {Turpin, Miles and Michael, Julian and Perez, Ethan and Bowman, Samuel R.},
  title = {Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting},
  booktitle = {Advances in Neural Information Processing Systems 36},
  year = {2023}
}"""),
    _s(key="lanham2023faithfulness", theme="faith",
       cite="Tamera Lanham, Anna Chen, Ansh Radhakrishnan, Benoit Steiner, Carson Denison, Danny Hernandez, et al. Measuring Faithfulness in Chain-of-Thought Reasoning. arXiv:2307.13702, 2023.",
       url="https://arxiv.org/abs/2307.13702",
       role="Method precedent for the PDF's test on p. 29 (edit the mapping tokens and see whether the decision changes): Lanham et al. intervene on the CoT the same way.",
       summary="Tests CoT faithfulness by intervening on the reasoning (truncating it, adding mistakes, paraphrasing) and measuring whether the answer changes. Reliance on the CoT varies widely across tasks, and larger models often rely on it less.",
       status="verified", how="arXiv API (title, authors). Last clause: Claude's knowledge, INFERRED.",
       match=["2307.13702", "Measuring Faithfulness"],
       bib="""@article{lanham2023faithfulness,
  author = {Lanham, Tamera and Chen, Anna and Radhakrishnan, Ansh and Steiner, Benoit and Denison, Carson and Hernandez, Danny and others},
  title = {Measuring Faithfulness in Chain-of-Thought Reasoning},
  journal = {arXiv preprint arXiv:2307.13702},
  year = {2023}
}"""),
    _s(key="horty2011rules", theme="horty",
       cite="John F. Horty. Rules and Reasons in the Theory of Precedent. Legal Theory 17(1):1-33, 2011. doi:10.1017/S1352325211000036.",
       url="https://doi.org/10.1017/S1352325211000036",
       role="The origin of the reason model the PDF cites through 'Horty 2021' (p. 8). Cite this for the model itself.",
       summary="Proposes the reason model of precedent: a decided case establishes a priority between the reasons favouring its outcome and those against, and a later court is constrained to decide consistently with all such priorities, which allows distinguishing without overruling.",
       status="verified", how="Crossref (journal, vol. 17(1), pp. 1-33, 2011). Summary: Claude's knowledge and note 06, INFERRED (paper not opened).",
       match=["Rules and Reasons in the Theory of Precedent", "1352325211000036"],
       bib="""@article{horty2011rules,
  author = {Horty, John F.},
  title = {Rules and Reasons in the Theory of Precedent},
  journal = {Legal Theory},
  volume = {17},
  number = {1},
  pages = {1--33},
  year = {2011},
  doi = {10.1017/S1352325211000036}
}"""),
    _s(key="horty2019dimensions", theme="horty",
       cite="John Horty. Reasoning with dimensions and magnitudes. Artificial Intelligence and Law 27(3):309-345, 2019. doi:10.1007/s10506-019-09245-0.",
       url="https://doi.org/10.1007/s10506-019-09245-0",
       role="Extends the reason model from binary factors to dimensions; relevant because the plan's considerations carry weights and its flip conditions are thresholds on facts.",
       summary="Generalizes the factor-based reason and result models of precedential constraint to dimensions (factors with magnitudes) and examines how the two models relate in that setting, the problem that Horty (2021) later modifies.",
       status="verified", how="Crossref (journal, vol. 27(3), pp. 309-345, 2019). Summary: Claude's knowledge and FACTCHECK row 26.11, INFERRED.",
       match=["Reasoning with dimensions and magnitudes", "10506-019-09245"],
       bib="""@article{horty2019dimensions,
  author = {Horty, John},
  title = {Reasoning with Dimensions and Magnitudes},
  journal = {Artificial Intelligence and Law},
  volume = {27},
  number = {3},
  pages = {309--345},
  year = {2019},
  doi = {10.1007/s10506-019-09245-0}
}"""),
    _s(key="gentner1983structure", theme="analogy",
       cite="Dedre Gentner. Structure-mapping: A theoretical framework for analogy. Cognitive Science 7(2):155-170, 1983. doi:10.1016/S0364-0213(83)80009-3.",
       url="https://doi.org/10.1016/S0364-0213(83)80009-3",
       role="The cognitive-science basis for the fact and consideration mappings: analogy maps relations, not surface attributes, which is the plan's claim that cases transfer across domains through considerations (pp. 3, 11).",
       summary="Structure-mapping theory: an analogy maps the relational structure of a base domain onto a target while discarding object attributes, and prefers systems of connected relations (systematicity) over isolated matches.",
       status="verified", how="Crossref (journal, vol. 7(2), pp. 155-170, 1983). Summary: Claude's knowledge, INFERRED.",
       match=["Gentner", "Structure-mapping", "structure mapping"],
       bib="""@article{gentner1983structure,
  author = {Gentner, Dedre},
  title = {Structure-Mapping: A Theoretical Framework for Analogy},
  journal = {Cognitive Science},
  volume = {7},
  number = {2},
  pages = {155--170},
  year = {1983},
  doi = {10.1016/S0364-0213(83)80009-3}
}"""),
    _s(key="aleven2003cato", theme="analogy",
       cite="Vincent Aleven. Using background knowledge in case-based legal reasoning: A computational model and an intelligent learning environment. Artificial Intelligence 150(1-2):183-237, 2003. doi:10.1016/S0004-3702(03)00105-X.",
       url="https://doi.org/10.1016/S0004-3702(03)00105-X",
       role="Classic AI-and-law precedent for factor-based case comparison and for teaching people to distinguish and analogize cases (CATO); the lineage Zhang et al. (2026) build on.",
       summary="Presents CATO, which represents legal cases by factors organized in a factor hierarchy and uses that background knowledge to argue about the significance of similarities and differences between cases, together with an evaluation as a learning environment for law students.",
       status="verified", how="Crossref (journal, vol. 150(1-2), pp. 183-237, 2003). Summary: Claude's knowledge, INFERRED.",
       match=["Aleven", "CATO"],
       bib="""@article{aleven2003cato,
  author = {Aleven, Vincent},
  title = {Using Background Knowledge in Case-Based Legal Reasoning: A Computational Model and an Intelligent Learning Environment},
  journal = {Artificial Intelligence},
  volume = {150},
  number = {1-2},
  pages = {183--237},
  year = {2003},
  doi = {10.1016/S0004-3702(03)00105-X}
}"""),
    _s(key="aamodt1994cbr", theme="analogy",
       cite="Agnar Aamodt and Enric Plaza. Case-Based Reasoning: Foundational Issues, Methodological Variations, and System Approaches. AI Communications 7(1):39-59, 1994. doi:10.3233/AIC-1994-7104.",
       url="https://doi.org/10.3233/AIC-1994-7104",
       role="Background: the harness is a case-based reasoning system (retrieve a case, reuse its solution, revise it, retain the result in the library), which a reviewer will expect to see named.",
       summary="The standard survey of case-based reasoning, introducing the four-step cycle retrieve, reuse, revise and retain, and classifying CBR methods and systems.",
       status="verified", how="Crossref (journal, vol. 7(1), pp. 39-59, 1994). Summary: Claude's knowledge, INFERRED.",
       match=["Aamodt", "Case-Based Reasoning: Foundational"],
       bib="""@article{aamodt1994cbr,
  author = {Aamodt, Agnar and Plaza, Enric},
  title = {Case-Based Reasoning: Foundational Issues, Methodological Variations, and System Approaches},
  journal = {AI Communications},
  volume = {7},
  number = {1},
  pages = {39--59},
  year = {1994},
  doi = {10.3233/AIC-1994-7104}
}"""),
    _s(key="wang2023selfinstruct", theme="synth",
       cite="Yizhong Wang, Yeganeh Kordi, Swaroop Mishra, Alisa Liu, Noah A. Smith, Daniel Khashabi, Hannaneh Hajishirzi. Self-Instruct: Aligning Language Models with Self-Generated Instructions. ACL 2023. arXiv:2212.10560.",
       url="https://arxiv.org/abs/2212.10560",
       role="Background for the LLM-generated training data (p. 24 data generation; SFT targets written by models and filtered).",
       summary="Bootstraps instruction-tuning data from a model's own generations (instructions, inputs and outputs), filters low-quality and near-duplicate samples, and fine-tunes the model on the result, approaching InstructGPT-001 on held-out instructions.",
       status="verified", how="arXiv API (title, 7 authors; comment 'ACL 2023 camera ready'). Summary: Claude's knowledge of the abstract, INFERRED.",
       match=["2212.10560", "Self-Instruct"],
       bib="""@inproceedings{wang2023selfinstruct,
  author = {Wang, Yizhong and Kordi, Yeganeh and Mishra, Swaroop and Liu, Alisa and Smith, Noah A. and Khashabi, Daniel and Hajishirzi, Hannaneh},
  title = {Self-Instruct: Aligning Language Models with Self-Generated Instructions},
  booktitle = {Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (ACL)},
  year = {2023}
}"""),
    _s(key="yang2025qwen3", theme="models",
       cite="An Yang, Anfeng Li, Baosong Yang, Beichen Zhang, Binyuan Hui, Bo Zheng, et al. (Qwen Team). Qwen3 Technical Report. arXiv:2505.09388, 2025.",
       url="https://arxiv.org/abs/2505.09388",
       role="The closest technical report for the comparison model's family, if no Qwen3.5 report exists (p. 19).",
       summary="Describes the Qwen3 family of dense and mixture-of-experts models with a unified thinking and non-thinking mode and a thinking budget, and their pre- and post-training.",
       status="verified", how="arXiv API (title, authors). Summary: Claude's knowledge, INFERRED.",
       match=["2505.09388", "Qwen3 Technical"],
       bib="""@article{yang2025qwen3,
  author = {Yang, An and Li, Anfeng and Yang, Baosong and Zhang, Beichen and Hui, Binyuan and Zheng, Bo and others},
  title = {{Qwen3} Technical Report},
  journal = {arXiv preprint arXiv:2505.09388},
  year = {2025}
}"""),
]

# Mentioned in the PDF with no citable source (listed, not counted as works).
UNCITED = [
    ("p. 10", "RLVR, 'RL with Verifiable Rewards' (also pp. 19-21)", "Cite Tulu 3 (Lambert et al.) and DeepSeek-R1 (Suggestions)."),
    ("pp. 19-20", "LoRA adapter; GRPO with Dr. GRPO normalization; KL penalty to the SFT checkpoint", "Cite LoRA (Hu et al.), DeepSeekMath (GRPO), Dr. GRPO (Liu et al.) (Suggestions)."),
    ("p. 20", "RLAIF (judge models reading reasoning prose)", "Cite Bai et al. 2022 (above) and Lee et al. 2024 (Suggestions)."),
    ("p. 29", "RLHF / preference model", "Cite Ouyang et al. 2022 (Suggestions)."),
    ("p. 26", "'the ML concept of boosting'", "If kept, cite Freund and Schapire (1997), not checked this session."),
    ("p. 7", "'stare decisis like a KNN'", "No citation needed."),
    ("p. 31", "'Dynamic Branch Classification at Lumbra'", "The author's own prior work; no public source; describe rather than cite."),
    ("p. 5", "GPT-3, 3.5 and 4 (in Lewis and Mitchell); p. 10 GPT-3.5-Turbo, Claude-3-Haiku, Gemini-1.5-Flash (in Tam et al.)", "Models tested in the cited papers; no separate citation needed."),
]

REPO_GLOBS = ["context/research/*.md", "reports/*.md"]


def repo_hits(e: dict, relwork: list[dict], files: dict[str, list[str]]) -> dict:
    # whole-token match, case-insensitive (so "Hu et al" does not hit "Chu et al")
    rx = re.compile("|".join(r"(?<![a-z0-9])" + re.escape(m.lower()) + r"(?![a-z0-9])" for m in e["match"]))
    rw_all = [r for r in relwork if rx.search((r.get("cite", "") + " " + (r.get("id") or "")).lower())]
    # the catalogue also lists works it took from the PDF itself (source "plan.txt:N"); those do not count as "in the notes"
    rw = [r for r in rw_all if any(not s.startswith("plan.txt") for s in r["sources"])]
    hits = []
    for f, lines in files.items():
        for i, ln in enumerate(lines, 1):
            if rx.search(ln.lower()):
                hits.append(f"{f}:{i}")
    return {"relwork": [r["cite"] for r in rw][:4], "relwork_n": len(rw), "relwork_pdf_only": len(rw_all) - len(rw),
            "notes": hits[:6], "notes_n": len(hits)}


def plain_cite(e: dict) -> str:
    return e["cite"]


def card(e: dict, i: int) -> str:
    th = THEMES[e["theme"]]
    st = {"verified": '<span class="lb v">VERIFIED</span>', "partial": '<span class="lb i">PARTLY VERIFIED</span>',
          "unverified": '<span class="lb u">UNVERIFIED</span>'}[e["status"]]
    rp = e["repo"]
    if rp["relwork_n"] or rp["notes_n"]:
        repo = (f'<span class="lb r">IN REPO</span> catalogue: {rp["relwork_n"]} entr{"y" if rp["relwork_n"] == 1 else "ies"}; '
                f'notes/reports: {rp["notes_n"]} line{"" if rp["notes_n"] == 1 else "s"}'
                + (f' (first: <code>{E(rp["notes"][0])}</code>)' if rp["notes"] else ""))
    else:
        repo = ('<span class="lb p">NEW</span> not in the research notes or reports'
                + (' (the 579-work catalogue lists it only from the PDF itself)' if rp["relwork_pdf_only"] else ''))
    pages = ", ".join(f"p. {p}" for p in e["pages"]) if e["pages"] else "not in the PDF"
    disc = f'<p class="disc"><b>Discrepancy / note.</b> {E(e["discrepancy"])}</p>' if e["discrepancy"] else ""
    pdfas = f'<p class="pdfas"><b>PDF cites it as</b> {E(e["pdf_as"])}</p>' if e.get("pdf_as") else ""
    return f"""<article class="ref" id="{E(e['key'])}" data-th="{E(e['theme'])}" data-kind="{e['kind']}" data-st="{e['status']}">
<div class="rh"><span class="th">{E(th)}</span><span class="pg">{E(pages)}</span></div>
<p class="cite">{E(e['cite'])}</p>
<p class="links"><a href="{E(e['url'])}">{E(e['url'])}</a></p>
{pdfas}<p><b>Summary.</b> {E(e['summary'])}</p>
<p><b>Role in the paper.</b> {E(e['role'])}</p>
{disc}<p class="ver">{st} {E(e['how'])}</p>
<p class="ver">{repo}</p>
<details><summary>BibTeX <code>{E(e['key'])}</code></summary><div class="bibbar"><button type="button" class="cp" data-i="{i}">Copy BibTeX</button></div><pre>{E(e['bib'])}</pre></details>
</article>"""


CSS = """
.refs{display:grid;gap:14px;margin:14px 0}
.ref{border:1px solid var(--rule);border-radius:10px;padding:12px 16px;background:var(--bg)}
.ref .rh{display:flex;flex-wrap:wrap;gap:6px 14px;justify-content:space-between;font-size:13.5px;color:var(--mute);font-weight:600}
.ref .cite{font-weight:700;font-size:16.5px;margin:6px 0 2px;max-width:none}
.ref p{max-width:none;margin:6px 0}
.ref .links{font-size:14px;overflow-wrap:anywhere}
.ref .disc{border-left:3px solid var(--amber);padding-left:10px}
.ref .ver{font-size:14px;color:var(--mute)}
.ref details{margin-top:6px}
.ref summary{cursor:pointer;font-weight:600;min-height:32px}
.ref pre{font-size:12.5px;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--panel);padding:10px;border-radius:6px;margin:6px 0 0}
.bibbar{display:flex;justify-content:flex-end;margin-top:4px}
.cp,.dl{font:600 14px Figtree,system-ui,sans-serif;min-height:40px;padding:6px 14px;border:1.5px solid var(--blue);border-radius:8px;background:var(--bg);color:var(--blue);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}
.ref[hidden]{display:none}
.filters input[type=search]{font-size:16px;min-height:44px;padding:6px 10px;border:1.5px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink);min-width:min(320px,100%)}
.filters select{font-size:16px;min-height:44px;padding:6px 10px;border:1.5px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink)}
"""


def page(fname: str, title: str, search: str, body: str, script: str) -> str:
    from apply_nav import header
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} · Benchbook notebook</title>
<meta name="claude:search" content="{E(search)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="pack.css">
<style>{CSS}</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
{header(fname)}<main>
{body}
</main>
<footer class="band sec"><div class="wrap"><p class="meta">Built {BUILT} by Claude with <code>docs/site/build_references.py</code> (no LLM in the build; bibliographic data checked on the web this session, see each card). Times are Eastern. Labels: <span class="lb v">VERIFIED</span> bibliographic data matched against the named source; <span class="lb i">PARTLY VERIFIED</span> some fields from a secondary source; <span class="lb u">UNVERIFIED</span> not found; <span class="lb r">IN REPO</span> / <span class="lb p">NEW</span> mechanical match of title words or ids against the notes by this build. Summaries are Claude's paraphrase of each abstract or page.</p></div></footer>
{script}
</body>
</html>
"""


def main() -> None:
    relwork = json.loads((SITE / "src" / "paper-pack-relwork.json").read_text())["entries"]
    files = {}
    for g in REPO_GLOBS:
        for p in sorted(ROOT.glob(g)):
            files[str(p.relative_to(ROOT))] = p.read_text(errors="replace").splitlines()
    keys = [e["key"] for e in REFS]
    assert len(keys) == len(set(keys)), "duplicate keys"
    for e in REFS:
        assert e["theme"] in THEMES, e["key"]
        assert e["bib"].split("{", 1)[1].split(",", 1)[0] == e["key"], e["key"]
        e["repo"] = repo_hits(e, relwork, files)
    pdf = [e for e in REFS if e["kind"] == "pdf"]
    sug = [e for e in REFS if e["kind"] == "suggested"]
    n_ver = sum(e["status"] == "verified" for e in pdf)
    n_part = sum(e["status"] == "partial" for e in pdf)
    n_unv = sum(e["status"] == "unverified" for e in pdf)
    n_new = sum(not (e["repo"]["relwork_n"] or e["repo"]["notes_n"]) for e in pdf)
    n_disc = sum(bool(e["discrepancy"]) for e in pdf)
    bib = "% References (v0.4 PDF) for the Benchbook ICML draft. Built " + BUILT + " by docs/site/build_references.py.\n" \
          "% Part 1: works cited or mentioned in context/Benchbook-Research-Plan-v0.4.pdf. Part 2: suggested standard citations.\n\n" \
          + "\n\n".join(e["bib"] for e in pdf) + "\n\n% ---- Suggested (not in the v0.4 PDF) ----\n\n" + "\n\n".join(e["bib"] for e in sug) + "\n"
    for p in (SITE / "references-v04.bib", ROOT / "docs" / "paper" / "references-v04.bib"):
        p.write_text(bib)

    used = sorted({e["theme"] for e in REFS}, key=list(THEMES).index)
    opts = "".join(f'<option value="{k}">{E(THEMES[k])} ({sum(e["theme"] == k for e in REFS)})</option>' for k in used)
    order = {k: i for i, k in enumerate(THEMES)}
    cards_pdf = "".join(card(e, REFS.index(e)) for e in pdf)
    cards_sug = "".join(card(e, REFS.index(e)) for e in sug)
    disc_rows = "".join(f'<tr><td><a href="#{E(e["key"])}">{E(e["key"])}</a><br><small>{E(e["cite"][:110] + ("…" if len(e["cite"]) > 110 else ""))}</small></td><td>{E(e["pdf_as"])}</td><td>{E(e["discrepancy"])}</td></tr>'
                        for e in pdf if e["discrepancy"])
    unc = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>" for a, b, c in UNCITED)
    sug_sec = (f'<section class="band sec alt" id="suggested"><div class="wrap"><h2>Suggested: {len(sug)} standard citations the PDF lacks</h2>'
               f'<p>Works an ICML reviewer will expect for this method that the v0.4 PDF does not cite. Checked the same way as above; add them only after reading them.</p>'
               f'<div class="refs">{cards_sug}</div></div></section>') if sug else \
              ('<section class="band sec alt" id="suggested"><div class="wrap"><h2>Suggested standard citations</h2>'
               '<p><span class="lb p">PENDING</span> Second pass: LoRA, DeepSeekMath (GRPO), Dr. GRPO, RAG, Tulu 3 (RLVR), DeepSeek-R1, Horty 2011 and 2019, CoT faithfulness and others, checked the same way.</p></div></section>')
    body = f"""
<section class="band"><div class="wrap">
<p class="meta">Paper pack · References (v0.4 PDF)</p>
<h1>{len(pdf)} works cited in the v0.4 plan, {n_ver} fully verified; {n_disc} citations need fixing before they go in the paper</h1>
<p class="lede">Every work the research plan PDF (<code>context/Benchbook-Research-Plan-v0.4.pdf</code>, 33 pages) links or names, with the corrected citation, a short summary, what the plan uses it for (PDF page), BibTeX, and whether the project's notes already have it. The PDF has no reference list; works are cited by hyperlink and inline name. <a class="dl" href="references-v04.bib">Download all BibTeX (references-v04.bib)</a></p>
<div class="kpis"><div class="kpi"><b>{len(pdf)}</b><span>works cited or named in the PDF</span></div><div class="kpi g"><b>{n_ver}</b><span>bibliographic data verified</span></div><div class="kpi"><b>{n_part}</b><span>partly verified (a date or field from a secondary source)</span></div><div class="kpi"><b>{n_unv}</b><span>not found</span></div><div class="kpi"><b>{n_new}</b><span>not in the project's notes (new)</span></div><div class="kpi"><b>{len(sug)}</b><span>suggested additions</span></div></div>
<div class="callout"><p><b>How this was checked.</b> Links were pulled from the PDF's annotations (<code>pdftohtml -xml</code>) and every page was read. arXiv entries: the arXiv API (raw answers saved in <code>docs/paper/references-v04-arxiv-metadata.json</code>). DOIs: Crossref. Venues: the arXiv comment, ACL Anthology, PMLR or NeurIPS proceedings pages. Blog posts and model cards: the page itself (WebFetch). Each card says which. Summaries paraphrase the abstract or page, not the full paper. "IN REPO" is a string match on ids and title words, so a miss means only that the words do not appear.</p></div>
<div class="toc"><a href="#works">Works in the PDF</a><a href="#fix">Citations to fix</a><a href="#uncited">Named without a source</a><a href="#suggested">Suggested additions</a></div>
</div></section>

<section class="band sec" id="works"><div class="wrap">
<h2>Works cited in the PDF, in page order</h2>
<div class="filters"><input id="q" type="search" placeholder="Search author, title, venue, role" aria-label="Search references"><select id="th" aria-label="Theme"><option value="">All themes</option>{opts}</select><select id="kd" aria-label="Source"><option value="">PDF and suggested</option><option value="pdf">Cited in the PDF</option><option value="suggested">Suggested</option></select><span class="meta" id="cnt"></span></div>
<div class="refs">{cards_pdf}</div>
</div></section>

<section class="band sec alt" id="fix"><div class="wrap">
<h2>Citations to fix before they go in the paper ({n_disc})</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Work</th><th>How the PDF cites it</th><th>What to change</th></tr></thead><tbody>{disc_rows}</tbody></table></div>
</div></section>

<section class="band sec" id="uncited"><div class="wrap">
<h2>Methods and ideas the PDF names without a source</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Where</th><th>What</th><th>Suggestion</th></tr></thead><tbody>{unc}</tbody></table></div>
</div></section>
{sug_sec}
"""
    script = """<script>
{
const $=i=>document.getElementById(i);let R=[];
const cards=[...document.querySelectorAll('.ref')];
const draw=()=>{const q=$('q').value.toLowerCase().trim(),t=$('th').value,k=$('kd').value;let n=0;
for(const c of cards){const ok=(!t||c.dataset.th===t)&&(!k||c.dataset.kind===k)&&(!q||c.textContent.toLowerCase().includes(q));c.hidden=!ok;if(ok)n++}
$('cnt').textContent=n+' of '+cards.length+' shown'};
for(const i of ['q','th','kd'])$(i).addEventListener('input',draw);
document.addEventListener('click',async ev=>{const b=ev.target.closest('.cp');if(!b)return;
const pre=b.closest('details').querySelector('pre');try{await navigator.clipboard.writeText(pre.textContent);b.textContent='Copied'}catch(e){
const r=document.createRange();r.selectNodeContents(pre);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected: press Ctrl/Cmd+C'}
setTimeout(()=>b.textContent='Copy BibTeX',2500)});
draw();
}
</script>"""
    doc = page("pp-references.html", "References (v0.4 PDF)",
               "A searchable bibliography page for a research paper: one card per cited work with the corrected citation, a short "
               "summary, the role the work plays in the research plan with its page number, BibTeX with a copy button, and a link. "
               "Filter by related-work theme; download all entries as one BibTeX file. Like an annotated bibliography.", body, script)
    (SITE / "pp-references.html").write_text(doc)

    # Markdown twin
    md = [f"# References (v0.4 PDF)\n",
          f"*Built {BUILT} by `docs/site/build_references.py` (Claude). Source: `context/Benchbook-Research-Plan-v0.4.pdf` (33 pages; no reference list, "
          "works are cited by hyperlink and inline name). Notebook page: Paper pack → References (v0.4 PDF). BibTeX: `docs/paper/references-v04.bib`.*\n",
          f"**Counts (this build):** {len(pdf)} works cited or named in the PDF; {n_ver} with bibliographic data VERIFIED against the named source, "
          f"{n_part} PARTLY VERIFIED, {n_unv} not found; {n_new} not in the project's notes; {n_disc} citations need fixing; {len(sug)} suggested additions.\n",
          "Labels: VERIFIED = matched against the source named under each entry this session; PARTLY VERIFIED = a date or field from a secondary source; "
          "IN REPO / NEW = string match of ids and title words against `docs/site/src/paper-pack-relwork.json`, `context/research/*.md`, `reports/*.md`. "
          "Summaries paraphrase abstracts or pages, not full papers.\n",
          "## Citations to fix\n", "| Work | PDF cites it as | Change |", "|---|---|---|"]
    md += [f"| {e['key']} | {e['pdf_as']} | {e['discrepancy']} |" for e in pdf if e["discrepancy"]]
    md += ["", "## Named in the PDF without a source\n", "| Where | What | Suggestion |", "|---|---|---|"]
    md += [f"| {a} | {b} | {c} |" for a, b, c in UNCITED]

    def md_entry(e):
        rp = e["repo"]
        repo = (f"IN REPO (catalogue entries from the notes {rp['relwork_n']}, notes/reports {rp['notes_n']} lines" + (f"; first `{rp['notes'][0]}`" if rp["notes"] else "") + ")") \
            if (rp["relwork_n"] or rp["notes_n"]) else ("NEW (not in context/research or reports" + ("; the catalogue lists it only from the PDF" if rp["relwork_pdf_only"] else "") + ")")
        lab = {"verified": "VERIFIED", "partial": "PARTLY VERIFIED", "unverified": "UNVERIFIED"}[e["status"]]
        out = [f"### {e['key']}\n", f"**{e['cite']}**  ", f"<{e['url']}>\n",
               f"- **Theme:** {THEMES[e['theme']]}",
               f"- **PDF pages:** {', '.join(map(str, e['pages'])) or 'not in the PDF'}" + (f"; cited as {e['pdf_as']}" if e.get('pdf_as') else ""),
               f"- **Summary:** {e['summary']}", f"- **Role in the paper:** {e['role']}"]
        if e["discrepancy"]:
            out.append(f"- **Discrepancy / note:** {e['discrepancy']}")
        out += [f"- **Check:** {lab}. {e['how']}", f"- **Repo:** {repo}", "", "```bibtex", e["bib"], "```", ""]
        return "\n".join(out)
    md += ["", "## Works cited in the PDF (page order)\n"] + [md_entry(e) for e in pdf]
    md += ["## Suggested additions (not in the PDF)\n"] + ([md_entry(e) for e in sug] or ["PENDING (second pass)."])
    (ROOT / "docs" / "paper" / "references-v04.md").write_text("\n".join(md) + "\n")
    print(f"pdf works {len(pdf)} verified {n_ver} partial {n_part} unverified {n_unv} new {n_new} discrepancies {n_disc} suggested {len(sug)}")
    for e in REFS:
        rp = e["repo"]
        print(f"  {e['key']:32s} {e['status']:9s} catalogue={rp['relwork_n']} pdfonly={rp['relwork_pdf_only']} notes={rp['notes_n']} {rp['notes'][:2]}")


if __name__ == "__main__":
    main()
